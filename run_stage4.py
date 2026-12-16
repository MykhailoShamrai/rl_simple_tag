"""Eksperymenty etapu 4: ulepszenia agentów, podatność na wykorzystanie i zmiany środowiska.

Grupy treningów (kolejność = priorytet; zaczęte, a nieukończone treningi idą przed nowymi):
  pool   self-play równoczesny z pulą przeciwników (--opponent-pool 0.5): w połowie środowisk
         jedna z drużyn gra losową wcześniejszą wersją (kopie co 500 tys. kroków); IPPO i MAPPO
         × 3 seedy, 10 mln kroków – porównanie z self-play równoczesnym z etapu 3,
  env    self-play równoczesny (najlepszy schemat etapu 3) w zmienionych środowiskach (ENV_VARIANTS),
         IPPO i MAPPO × 3 seedy, 5 mln kroków – odniesienie: runy sim z etapu 3 po 5 mln kroków,
  mem    drapieżniki vs losowa ofiara przy częściowej obserwacji (k = 1, 2) z pamięcią: wejście =
         4 ostatnie obserwacje (--frame-stack 4); IPPO i MAPPO × 3 seedy, 3 mln kroków –
         porównanie z grupą po z etapu 3 (ta sama konfiguracja bez pamięci),
  br     najlepsza odpowiedź: nowa drużyna MAPPO uczy się 2 mln kroków przeciw zamrożonej
         drużynie z self-play równoczesnego (etap 3) albo z pulą (etap 4) – im lepiej jej idzie,
         tym łatwiej wykorzystać daną politykę; startuje, gdy cel ma już final.pt.
Gdy wszystkie treningi są ukończone: ewaluacja krzyżowa (evaluate.py --cross), analiza strategii
i uogólniania na prędkość ofiary (analyze_stage4.py), wykresy (plot_stage4.py) -> results/stage4/.

Przerwanie i wznowienie jak w run_stage3.py (Ctrl+C / kill / --hours, potem ta sama komenda).

    python run_stage4.py --dry-run           # stan treningów i co zostanie uruchomione
    python run_stage4.py --quick             # test całego potoku (~10 min, runs_quick4/)
    mkdir -p runs_stage4 && nohup systemd-inhibit --what=sleep:idle nice -n 5 \\
        python run_stage4.py --hours 20 >> runs_stage4/run.log 2>&1 &
    python run_stage4.py --only env,mem      # tylko wybrane grupy (bez analizy na końcu)
    python run_stage4.py --analyze-only      # tylko ewaluacja, analiza i wykresy
"""

from __future__ import annotations

import argparse
import csv
import signal
import subprocess
import time
from pathlib import Path

from ppo import Config, default_run_name
from run_experiments import PY, command, finished, on_stop_signal, run_pool
from run_stage3 import REF_PRED, REF_PREY, SELFPLAY_LOGGING

SEEDS = (0, 1, 2)
ALGOS = ("ippo", "mappo")
NEIGHBORS = (1, 2)
GROUPS = ("pool", "env", "mem", "br")
POOL = dict(team="both", schedule="simultaneous", opponent_pool=0.5, pool_every=500_000)
ENV_VARIANTS = {"adv2": dict(num_adversaries=2), "adv4": dict(num_adversaries=4),
                "spd1.5": dict(prey_speed=1.5), "good2": dict(num_good=2),
                "obs0": dict(num_obstacles=0), "obs4": dict(num_obstacles=4)}
MEMORY = 4
BR_ALGO = "mappo"
QUICK = dict(eval_every=5, eval_episodes=10, snapshot_every=10_000)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", default=",".join(GROUPS), help="grupy oddzielone przecinkami")
    ap.add_argument("--hours", type=float, help="po tylu godzinach zatrzymaj (z checkpointami)")
    ap.add_argument("--parallel", type=int, default=10, help="liczba równoległych treningów")
    ap.add_argument("--pool-steps", type=float, default=10e6)
    ap.add_argument("--env-steps", type=float, default=5e6)
    ap.add_argument("--mem-steps", type=float, default=3e6)
    ap.add_argument("--br-steps", type=float, default=2e6)
    ap.add_argument("--runs-dir", default="runs_stage4")
    ap.add_argument("--br-dir", default="runs_stage4_br")
    ap.add_argument("--stage3-dir", default="runs_stage3")
    ap.add_argument("--results-dir", default="results/stage4")
    ap.add_argument("--cross-episodes", type=int, default=200)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--analyze-only", action="store_true")
    ap.add_argument("--quick", action="store_true", help="mini-test potoku (runs_quick4/)")
    args = ap.parse_args()

    groups = set(args.only.split(","))
    logging, selfplay_logging, pool = {}, SELFPLAY_LOGGING, POOL
    if args.quick:
        args.runs_dir, args.br_dir, args.results_dir = "runs_quick4", "runs_quick4_br", "results_quick4"
        args.pool_steps, args.env_steps, args.mem_steps, args.br_steps = 40_000, 20_000, 20_000, 10_000
        logging, selfplay_logging, args.cross_episodes = QUICK, QUICK, 10
        pool = {**POOL, "pool_every": 8_000}
    root, br_root, stage3 = Path(args.runs_dir), Path(args.br_dir), Path(args.stage3_dir)
    refs = dict(ref_pred=str(REF_PRED), ref_prey=str(REF_PREY))

    planned = []                                   # (grupa, katalog, ustawienia Config, kroki, warunek)
    for seed in SEEDS:
        for algo in ALGOS:
            if "pool" in groups:
                settings = dict(algo=algo, seed=seed, **pool, **refs, **selfplay_logging)
                planned.append(("pool", root, settings, args.pool_steps, None))
            if "env" in groups:
                for variant in ENV_VARIANTS.values():
                    settings = dict(team="both", schedule="simultaneous", algo=algo, seed=seed,
                                    **variant, **selfplay_logging)
                    planned.append(("env", root, settings, args.env_steps, None))
            if "mem" in groups:
                for k in NEIGHBORS:
                    settings = dict(team="predator", algo=algo, seed=seed, num_agent_neighbors=k,
                                    frame_stack=MEMORY, **logging)
                    planned.append(("mem", root, settings, args.mem_steps, None))
            if "br" in groups:
                targets = [stage3 / default_run_name(Config(team="both", algo=algo, seed=seed)),
                           root / default_run_name(Config(algo=algo, seed=seed, **pool))]
                for target in targets:
                    for exploiter in ("predator", "prey"):
                        settings = dict(team=exploiter, algo=BR_ALGO, seed=0,
                                        opponent=str(target / "final.pt"), **logging)
                        planned.append(("br", br_root, settings, args.br_steps, target / "final.pt"))
    priority = {group: i for i, group in enumerate(GROUPS)}
    planned.sort(key=lambda job: priority[job[0]])

    jobs, remaining_steps = [], 0
    print(f"== {len(planned)} treningów w {root}/ i {br_root}/ (grupy: {', '.join(sorted(groups))})")
    for group, run_root, settings, total, needs in planned:
        total = int(total)
        run_dir = run_root / default_run_name(Config(**settings))
        done_steps = 0
        if (run_dir / "log.csv").exists():
            with open(run_dir / "log.csv") as f:
                rows = list(csv.DictReader(f))
            done_steps = int(rows[-1]["env_steps"]) if rows else 0
        if args.dry_run:
            print(f"  {group:5s} {run_dir.name:60s} {done_steps / 1e6:6.2f} / {total / 1e6:5.2f} mln")
        if finished(run_dir, total):
            continue
        remaining_steps += max(0, total - done_steps)
        flags = [x for k, v in settings.items() for x in ("--" + k.replace("_", "-"), str(v))]
        job = (run_dir, command(run_dir, total, flags))
        jobs.append(job + (needs,) if needs else job)
    jobs.sort(key=lambda job: not (job[0] / "latest.pt").exists())

    hours_left = remaining_steps / (700 * min(args.parallel, max(len(jobs), 1))) / 3600
    print(f"   do wykonania: {len(jobs)} treningów, {remaining_steps / 1e6:.0f} mln kroków "
          f"(ok. {hours_left:.1f} h przy --parallel {args.parallel})")
    if args.dry_run:
        run_pool(jobs, args.parallel, dry=True)
        return

    signal.signal(signal.SIGINT, on_stop_signal)
    signal.signal(signal.SIGTERM, on_stop_signal)
    if not args.analyze_only:
        root.mkdir(parents=True, exist_ok=True)
        deadline = time.time() + args.hours * 3600 if args.hours else None
        if not run_pool(jobs, args.parallel, dry=False, deadline=deadline):
            print("przerwano – kontynuacja: ta sama komenda jeszcze raz")
            return
        if groups != set(GROUPS):
            print("gotowe (bez analizy: nie wszystkie grupy).")
            return

    results = Path(args.results_dir)
    results.mkdir(parents=True, exist_ok=True)
    steps = [
        ("ewaluacja krzyżowa", [PY, "evaluate.py", "--cross", "--dirs", "models", str(stage3), str(root),
                                "--episodes", str(args.cross_episodes), "--workers", str(args.parallel),
                                "--out", str(results / "cross_eval.csv")]),
        ("analiza strategii", [PY, "analyze_stage4.py", "--stage3-dir", str(stage3), "--runs-dir", str(root),
                               "--out-dir", str(results), "--workers", str(args.parallel)]
         + (["--episodes", "10"] if args.quick else [])),
        ("wykresy", [PY, "plot_stage4.py", "--stage3-dir", str(stage3), "--runs-dir", str(root),
                     "--br-dir", str(br_root), "--results-dir", str(results)]),
    ]
    for title, cmd in steps:
        print(f"{time.strftime('%H:%M:%S')} == {title}", flush=True)
        subprocess.run(cmd, check=True)
    print("gotowe.")


if __name__ == "__main__":
    main()

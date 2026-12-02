"""Eksperymenty etapu 3: self-play i częściowa obserwowalność – na kilka nocy, z przerywaniem.

Grupy treningów (kolejność = priorytet; zaczęte, a nieukończone treningi idą przed nowymi):
  sp     self-play w konfiguracji domyślnej (3 drapieżniki, ofiara 1.0×), IPPO i MAPPO × 3 seedy,
         trzy harmonogramy: sim (obie drużyny uczą się równocześnie), alt500k (na zmianę co
         500 tys. kroków), altwin (na zmianę, gdy ucząca się drużyna wygrywa ≥ 60% epizodów);
         ewaluacja okresowa obejmuje też mecze z zamrożonymi modelami etapu 2 (models/),
  sp-init  self-play naprzemienny (--init-schedule) startujący z modeli etapu 2 zamiast od zera:
         drapieżniki predator_<algo>_..._s<seed> i ofiara prey_<algo>_..._s<seed> – kolejne
         iteracje schematu z etapu 2 (najpierw uczą się drapieżniki, bo ofiara uczyła się ostatnia),
  po     drapieżniki vs losowa ofiara przy częściowej obserwowalności: każdy agent widzi tylko
         k = 1 albo 2 najbliższych agentów (krytyk MAPPO dostaje pełny stan świata),
  po-sp  self-play przy częściowej obserwowalności (harmonogram: --po-schedule).
Gdy wszystkie treningi są ukończone: ewaluacja krzyżowa z modelami etapu 2 (evaluate.py --cross).

Przerwanie w dowolnym momencie: Ctrl+C, `kill <PID>` albo limit --hours – każdy trening zapisuje
checkpoint, a ponowne uruchomienie tej samej komendy kontynuuje (ukończone pomija, przerwane
wznawia). Większe --sp-steps / --po-steps dotrenowuje także runy już ukończone.

    python run_stage3.py --dry-run           # stan wszystkich treningów i co zostanie uruchomione
    python run_stage3.py --quick             # test całego potoku (~5 min, runs_quick3/)
    mkdir -p runs_stage3 && nohup systemd-inhibit --what=sleep:idle \\
        python run_stage3.py --hours 8.5 >> runs_stage3/night.log 2>&1 &     # jedna noc
    python run_stage3.py --only po           # tylko wybrane grupy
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

SEEDS = (0, 1, 2)
ALGOS = ("ippo", "mappo")
NEIGHBORS = (1, 2)
SCHEDULES = {"sim": dict(schedule="simultaneous"),
             "alt500k": dict(schedule="alternating", switch_every=500_000),
             "altwin": dict(schedule="alternating", switch_every=0)}
REF_PRED = Path("models/predator_mappo_adv3_spd1.0_s1")
REF_PREY = Path("models/prey_mappo_adv3_spd1.0_vs-predator_mappo_adv3_spd1.0_s1_s0")
INIT_PRED = "models/predator_{algo}_adv3_spd1.0_s{seed}"
INIT_PREY = "models/prey_{algo}_adv3_spd1.0_vs-predator_mappo_adv3_spd1.0_s1_s{seed}"
# ewaluacja self-play to 5 meczów po 100 epizodów – co 50 iteracji kosztuje ok. 7% czasu
SELFPLAY_LOGGING = dict(eval_every=50, snapshot_every=1_000_000)
QUICK = dict(eval_every=5, eval_episodes=10, snapshot_every=10_000)
QUICK_SCHEDULES = {"sim": dict(schedule="simultaneous"),
                   "alt500k": dict(schedule="alternating", switch_every=6_000),
                   "altwin": dict(schedule="alternating", switch_every=0, min_phase_steps=4_000,
                                  max_phase_steps=10_000, switch_window=2)}


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", default="sp,sp-init,po,po-sp", help="grupy oddzielone przecinkami")
    ap.add_argument("--hours", type=float, help="po tylu godzinach zatrzymaj (z checkpointami)")
    ap.add_argument("--parallel", type=int, default=10, help="liczba równoległych treningów")
    ap.add_argument("--sp-steps", type=float, default=10e6, help="kroki na trening self-play")
    ap.add_argument("--po-steps", type=float, default=3e6, help="kroki drapieżników vs losowa ofiara")
    ap.add_argument("--po-schedule", default="alt500k", choices=list(SCHEDULES))
    ap.add_argument("--init-schedule", default="alt500k", choices=list(SCHEDULES))
    ap.add_argument("--runs-dir", default="runs_stage3")
    ap.add_argument("--cross-episodes", type=int, default=300)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--quick", action="store_true", help="mini-test potoku (runs_quick3/)")
    args = ap.parse_args()

    groups = set(args.only.split(","))
    schedules, logging, selfplay_logging = SCHEDULES, {}, SELFPLAY_LOGGING
    if args.quick:
        args.runs_dir, args.sp_steps, args.po_steps = "runs_quick3", 30_000, 20_000
        schedules, logging, selfplay_logging, args.cross_episodes = QUICK_SCHEDULES, QUICK, QUICK, 20
    root = Path(args.runs_dir)
    sp_total, po_total = int(args.sp_steps), int(args.po_steps)
    refs = {}
    if REF_PRED.is_dir() and REF_PREY.is_dir():
        refs = dict(ref_pred=str(REF_PRED), ref_prey=str(REF_PREY))
    else:
        print(f"uwaga: brak {REF_PRED} / {REF_PREY} – self-play bez meczów z modelami etapu 2")

    # seed w zewnętrznej pętli: pierwsza fala treningów obejmuje wszystkie warianty po równo
    planned = []                                   # (grupa, ustawienia Config, kroki)
    for seed in SEEDS:
        for algo in ALGOS:
            if "sp" in groups:
                for sched in schedules.values():
                    planned.append(("sp", dict(team="both", algo=algo, seed=seed, **sched, **refs,
                                               **selfplay_logging), sp_total))
            if "sp-init" in groups:
                planned.append(("sp-init", dict(team="both", algo=algo, seed=seed,
                                                init_pred=INIT_PRED.format(algo=algo, seed=seed),
                                                init_prey=INIT_PREY.format(algo=algo, seed=seed),
                                                **schedules[args.init_schedule], **refs,
                                                **selfplay_logging), sp_total))
            for k in NEIGHBORS:
                if "po" in groups:
                    planned.append(("po", dict(team="predator", algo=algo, seed=seed,
                                               num_agent_neighbors=k, **logging), po_total))
                if "po-sp" in groups:
                    planned.append(("po-sp", dict(team="both", algo=algo, seed=seed,
                                                  num_agent_neighbors=k,
                                                  **schedules[args.po_schedule],
                                                  **selfplay_logging), sp_total))
    priority = {"sp": 0, "sp-init": 0, "po": 1, "po-sp": 2}
    planned.sort(key=lambda job: priority[job[0]])

    jobs, remaining_steps = [], 0
    print(f"== {len(planned)} treningów w {root}/ (grupy: {', '.join(sorted(groups))})")
    for group, settings, total in planned:
        run_dir = root / default_run_name(Config(**settings))
        done_steps = 0
        if (run_dir / "log.csv").exists():
            with open(run_dir / "log.csv") as f:
                rows = list(csv.DictReader(f))
            done_steps = int(rows[-1]["env_steps"]) if rows else 0
        if args.dry_run:
            print(f"  {group:6s} {run_dir.name:45s} {done_steps / 1e6:6.2f} / {total / 1e6:5.2f} mln")
        if finished(run_dir, total):
            continue
        remaining_steps += max(0, total - done_steps)
        flags = [x for k, v in settings.items() for x in ("--" + k.replace("_", "-"), str(v))]
        jobs.append((run_dir, command(run_dir, total, flags)))
    # zaczęte treningi najpierw – żeby kolejne noce kończyły runy, zamiast zaczynać nowe
    jobs.sort(key=lambda job: not (job[0] / "latest.pt").exists())

    # ~700 kroków/s na proces przy 10 równoległych (6 rdzeni / 12 wątków), z ewaluacją
    hours_left = remaining_steps / (700 * min(args.parallel, max(len(jobs), 1))) / 3600
    print(f"   do wykonania: {len(jobs)} treningów, {remaining_steps / 1e6:.0f} mln kroków "
          f"(ok. {hours_left:.1f} h przy --parallel {args.parallel})")
    if args.dry_run:
        run_pool(jobs, args.parallel, dry=True)
        return

    signal.signal(signal.SIGINT, on_stop_signal)
    signal.signal(signal.SIGTERM, on_stop_signal)
    root.mkdir(parents=True, exist_ok=True)
    deadline = time.time() + args.hours * 3600 if args.hours else None
    if not run_pool(jobs, args.parallel, dry=False, deadline=deadline):
        print("przerwano po limicie czasu – kontynuacja: ta sama komenda jeszcze raz")
        return

    if groups == set(priority):
        out = Path("results_quick3" if args.quick else "results") / "cross_eval.csv"
        print("== ewaluacja krzyżowa", flush=True)
        subprocess.run([PY, "evaluate.py", "--cross", "--dirs", "models", str(root),
                        "--episodes", str(args.cross_episodes), "--workers", str(args.parallel),
                        "--out", str(out)], check=True)
    print("gotowe.")


if __name__ == "__main__":
    main()

"""Analiza etapu 4: strategie wyuczonych polityk i uogólnianie na zmianę prędkości ofiary.

1. Strategie (results/stage4/strategy_episodes.csv, strategy_heatmaps.npz). Każda grupa
   (sposób treningu + algorytm) gra przeciw WSPÓLNEMU przeciwnikowi, żeby różnice w zachowaniu
   wynikały z polityki, a nie z przeciwnika:
     kind=pred  drapieżniki grupy (seed s) vs ofiara z self-play równoczesnego IPPO (etap 3,
                seed (s+1) % 3) albo vs losowa ofiara,
     kind=prey  drapieżniki z self-play równoczesnego IPPO (seed (s+1) % 3) albo losowe vs ofiara
                grupy (seed s),
     kind=env   zmienione środowiska: drapieżniki i ofiara z różnych seedów tej samej grupy
                (wspólnego przeciwnika nie ma, bo inne środowisko zmienia wymiar obserwacji);
                konfiguracja domyślna = self-play równoczesny etapu 3 po 5 mln kroków.
   Mapa ciepła: pozycje drapieżników względem ofiary w układzie, w którym ofiara biegnie w prawo.
2. Uogólnianie (results/stage4/zeroshot_speed.csv): drapieżniki trenowane przy ofierze 1.0×
   (bez dotrenowania) przy prędkości ofiary 0.5–1.5×, vs losowa i vs wyuczona ofiara; dla
   porównania drapieżniki trenowane przy 1.5× (grupa env).

    python analyze_stage4.py               # ok. 10 min na 10 procesach
"""

from __future__ import annotations

import argparse
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from evaluate import env_config, load
from ppo import EVAL_SEED0, Config, default_run_name
from run_stage4 import ENV_VARIANTS, POOL
from tag_utils import make_env, random_policy, run_episode

SEEDS = (0, 1, 2)
SPEEDS = (0.5, 0.75, 1.0, 1.25, 1.5)
CLOSE = 0.5                     # drapieżnik "w akcji": bliżej ofiary niż pół szerokości planszy
MOVING = 0.05                   # poniżej tej prędkości kierunek ruchu ofiary jest nieokreślony
EDGE = 0.8
HEAT_RANGE, HEAT_BINS = 1.2, 48
DEFAULT_STEPS = "ckpt_5000k.pt"


def strategy_metrics(trace, landmarks):
    """Miary zachowania z jednego epizodu i pozycje drapieżników w układzie ofiary (x = kierunek
    jej ruchu) do mapy ciepła; trace = lista krotek z run_episode(positions=...)."""
    pred = np.stack([t[0] for t in trace])                    # (T, P, 2)
    prey = np.stack([t[1] for t in trace])                    # (T, G, 2)
    vel = np.stack([t[2] for t in trace])                     # (T, G, 2)
    contact = np.stack([t[3] for t in trace])                 # (T, P, G)
    rel = pred[:, :, None, :] - prey[:, None, :, :]           # (T, P, G, 2)
    dist = np.linalg.norm(rel, axis=-1)                       # (T, P, G)
    n_pred = pred.shape[1]

    angle = np.arctan2(rel[..., 1], rel[..., 0])              # (T, P, G)
    sorted_angle = np.sort(angle, axis=1)
    max_gap = np.diff(np.concatenate([sorted_angle, sorted_angle[:, :1] + 2 * np.pi], axis=1),
                      axis=1).max(axis=1)                     # (T, G): największa luka wokół ofiary
    close = dist < CLOSE
    three_close = close.sum(axis=1) >= 3                      # (T, G)
    enclosed = np.zeros(three_close.shape, bool)              # ofiara wewnątrz trójkąta bliskich
    for t, g in zip(*np.nonzero(three_close)):
        a = np.sort(angle[t, close[t, :, g], g])
        enclosed[t, g] = np.diff(np.append(a, a[0] + 2 * np.pi)).max() < np.pi

    speed = np.linalg.norm(vel, axis=-1)                      # (T, G)
    heading = vel / np.maximum(speed, 1e-9)[..., None]
    chasing = close & (speed > MOVING)[:, None, :]
    # układ ofiary: oś x = kierunek jej ruchu, do mapy ciepła pozycji drapieżników
    forward = (rel * heading[:, None]).sum(-1)
    sideways = rel[..., 1] * heading[:, None, :, 0] - rel[..., 0] * heading[:, None, :, 1]
    moving_mask = np.broadcast_to((speed > MOVING)[:, None, :], forward.shape)

    per_pred_dist = dist.mean(axis=(0, 2))                    # (P,): średni dystans każdego agenta
    sorted_dist = np.sort(per_pred_dist)
    pair_dist = [np.linalg.norm(pred[:, i] - pred[:, j], axis=-1).mean()
                 for i in range(n_pred) for j in range(i + 1, n_pred)]
    contact_steps = contact.any(axis=(1, 2))
    lm_pos, lm_size = landmarks
    to_obstacle = (np.linalg.norm(prey[:, :, None, :] - lm_pos[None, None], axis=-1)
                   - lm_size[None, None]).min(axis=-1) if len(lm_size) else np.full(speed.shape, np.inf)

    return dict(
        collisions=int(contact.sum()),
        caught=int(contact.any()),
        max_gap_deg=float(np.degrees(max_gap).mean()),
        enclosed_frac=float(enclosed.mean()),
        three_close_frac=float(three_close.mean()),
        ahead_frac=float((forward[chasing] > 0).mean()) if chasing.any() else np.nan,
        nearest_dist=float(dist.min(axis=1).mean()),
        near_pred_dist=float(sorted_dist[0]),
        far_pred_dist=float(sorted_dist[-1]),
        role_gap=float(sorted_dist[-1] - sorted_dist[0]),
        farthest_idx=int(per_pred_dist.argmax()),
        pred_spread=float(np.mean(pair_dist)) if pair_dist else np.nan,
        catchers=int(contact.any(axis=(0, 2)).sum()),
        preds_per_contact=float(contact.any(axis=2).sum(axis=1)[contact_steps].mean())
        if contact_steps.any() else np.nan,
        prey_mean_speed=float(speed.mean()),
        prey_center_dist=float(np.linalg.norm(prey, axis=-1).mean()),
        prey_edge_frac=float((np.abs(prey) > EDGE).any(axis=-1).mean()),
        prey_out_frac=float((np.abs(prey) > 1.0).any(axis=-1).mean()),
        prey_obstacle_frac=float((to_obstacle < 0.1).mean()),
    ), np.stack([forward[moving_mask], sideways[moving_mask]], axis=-1)


def _job(job):
    meta, pred_spec, prey_spec, overrides, episodes = job
    torch.set_num_threads(1)
    try:
        pred, prey = load(pred_spec, "predator"), load(prey_spec, "prey")
    except FileNotFoundError as e:
        print(f"pomijam {meta}: {e}")
        return [], None
    env = make_env(**env_config(pred, prey, overrides))
    adv_fn = random_policy if pred is None else pred.as_policy_fn()
    prey_fn = random_policy if prey is None else prey.as_policy_fn()
    world = env.unwrapped.world
    rows, points = [], []
    for i in range(episodes):
        trace = []
        run_episode(env, adv_fn, prey_fn, EVAL_SEED0 + i, positions=trace)
        landmarks = (np.array([lm.state.p_pos for lm in world.landmarks]).reshape(-1, 2),
                     np.array([lm.size for lm in world.landmarks]))
        m, pts = strategy_metrics(trace, landmarks)
        rows.append({**meta, "episode": i, **m})
        points.append(pts)
    env.close()
    edges = np.linspace(-HEAT_RANGE, HEAT_RANGE, HEAT_BINS + 1)
    pts = np.concatenate(points)
    hist = np.histogram2d(pts[:, 0], pts[:, 1], bins=[edges, edges])[0] if len(pts) else None
    return rows, hist


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stage3-dir", default="runs_stage3")
    ap.add_argument("--runs-dir", default="runs_stage4")
    ap.add_argument("--out-dir", default="results/stage4")
    ap.add_argument("--episodes", type=int, default=200)
    ap.add_argument("--workers", type=int, default=10)
    args = ap.parse_args()
    s3, s4, out = Path(args.stage3_dir), Path(args.runs_dir), Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    groups = {"losowe": (["random"] * 3, ["random"] * 3)}   # grupa -> (drapieżniki[s], ofiara[s])
    for algo in ("ippo", "mappo"):
        label = algo.upper()
        groups[f"seq {label}"] = (
            [f"models/predator_{algo}_adv3_spd1.0_s{s}" for s in SEEDS],
            [f"models/prey_{algo}_adv3_spd1.0_vs-predator_mappo_adv3_spd1.0_s1_s{s}" for s in SEEDS])
        for sched in ("sim", "alt500k", "altwin"):
            runs = [str(s3 / f"selfplay_{sched}_{algo}_adv3_spd1.0_s{s}") for s in SEEDS]
            groups[f"sp-{sched} {label}"] = (runs, runs)
        runs = [str(s4 / default_run_name(Config(algo=algo, seed=s, **POOL))) for s in SEEDS]
        groups[f"sp-simpool50 {label}"] = (runs, runs)
    ref = groups["sp-sim IPPO"][0]

    jobs = []
    for group, (preds, preys) in groups.items():
        for s in SEEDS:
            other = (s + 1) % 3
            base = dict(group=group, seed=s)
            jobs.append(({**base, "kind": "pred", "opponent": "sp-sim IPPO"}, preds[s], ref[other], {}))
            jobs.append(({**base, "kind": "pred", "opponent": "random"}, preds[s], "random", {}))
            jobs.append(({**base, "kind": "prey", "opponent": "sp-sim IPPO"}, ref[other], preys[s], {}))
            jobs.append(({**base, "kind": "prey", "opponent": "random"}, "random", preys[s], {}))
    for variant, env in {"domyślne": {}, **ENV_VARIANTS}.items():
        for algo in ("ippo", "mappo"):
            if variant == "domyślne":
                runs = [str(s3 / f"selfplay_sim_{algo}_adv3_spd1.0_s{s}" / DEFAULT_STEPS) for s in SEEDS]
            else:
                runs = [str(s4 / default_run_name(Config(team="both", algo=algo, seed=s, **env)))
                        for s in SEEDS]
            for s in SEEDS:
                base = dict(group=f"{variant} {algo.upper()}", variant=variant, algo=algo, seed=s)
                jobs.append(({**base, "kind": "env", "opponent": "self-play"},
                             runs[s], runs[(s + 1) % 3], {}))
                jobs.append(({**base, "kind": "env", "opponent": "random"}, runs[s], "random", {}))
    zeroshot = []
    pred_groups = ["seq IPPO", "seq MAPPO", "sp-sim IPPO", "sp-sim MAPPO", "sp-simpool50 IPPO",
                   "sp-simpool50 MAPPO"]
    for group in pred_groups:
        for s in SEEDS:
            for speed in SPEEDS:
                for opp, prey_spec in (("random", "random"), ("sp-sim IPPO", ref[(s + 1) % 3])):
                    zeroshot.append((dict(group=group, seed=s, prey_speed=speed, opponent=opp,
                                          trained_speed=1.0),
                                     groups[group][0][s], prey_spec, {"prey_speed": speed}))
    for algo in ("ippo", "mappo"):
        for s in SEEDS:
            pred_spec = str(s4 / default_run_name(Config(team="both", algo=algo, seed=s,
                                                         **ENV_VARIANTS["spd1.5"])))
            for opp, prey_spec in (("random", "random"), ("sp-sim IPPO", ref[(s + 1) % 3])):
                zeroshot.append((dict(group=f"sp-sim {algo.upper()} (trening 1.5×)", seed=s,
                                      prey_speed=1.5, opponent=opp, trained_speed=1.5),
                                 pred_spec, prey_spec, {"prey_speed": 1.5}))

    tasks = [job + (args.episodes,) for job in jobs + zeroshot]
    print(f"{len(jobs)} meczów analizy strategii + {len(zeroshot)} uogólniania, "
          f"po {args.episodes} epizodów...", flush=True)
    with Pool(args.workers) as pool:
        results = pool.map(_job, tasks, chunksize=1)

    strategy_rows, zeroshot_rows, heatmaps = [], [], {}
    for (meta, *_), (rows, hist) in zip(tasks, results):
        if "prey_speed" in meta:
            zeroshot_rows += rows
            continue
        strategy_rows += rows
        if hist is not None and (meta["kind"] == "env" and meta["opponent"] == "self-play"
                                 or meta["kind"] == "pred"):
            key = f"{meta['kind']}|{meta['group']}|{meta['opponent']}"
            heatmaps[key] = heatmaps.get(key, 0) + hist
    pd.DataFrame(strategy_rows).to_csv(out / "strategy_episodes.csv", index=False)
    zs = pd.DataFrame(zeroshot_rows)
    if len(zs):
        zs.groupby(["group", "trained_speed", "opponent", "prey_speed", "seed"], as_index=False)[
            ["collisions", "caught"]].mean().to_csv(out / "zeroshot_speed.csv", index=False)
    np.savez_compressed(out / "strategy_heatmaps.npz", range=HEAT_RANGE,
                        **{k: v for k, v in heatmaps.items()})
    print(f"zapisano {out}/strategy_episodes.csv ({len(strategy_rows)} epizodów), "
          f"zeroshot_speed.csv, strategy_heatmaps.npz")


if __name__ == "__main__":
    main()

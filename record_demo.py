"""Film do prezentacji: dwie plansze obok siebie, te same seedy, płynna animacja 60 kl./s.

Środowisko liczy 1 krok co 0.1 s czasu symulacji, więc klatki pośrednie powstają z liniowej
interpolacji pozycji między kolejnymi krokami (nic nie zmienia się w samej grze).

    python record_demo.py --left-pred random --right-pred models/predator_mappo_adv3_spd1.0_s1 \
        --left-title "losowe drapieżniki" --right-title "wytrenowane drapieżniki (MAPPO)" \
        --out media/demo_predators.mp4

`--*-pred` / `--*-prey`: `random`, katalog runu albo plik checkpointu (jak w demo.py).
"""

from __future__ import annotations

import argparse
from pathlib import Path

import imageio.v2 as imageio
import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont

from evaluate import env_config, load
from tag_utils import make_env, random_policy

WIDTH, HEIGHT = 1920, 1080
PANEL = 820
PANEL_TOP = 190
PANEL_LEFTS = (100, WIDTH - 100 - PANEL)
VIEW_RANGE = 1.25
SUPERSAMPLE = 2
TRAIL_STEPS = 6

BACKGROUND = (246, 245, 240)
BOARD = (252, 251, 248)
BOARD_EDGE = (200, 196, 184)
INK = (23, 32, 51)
MUTED = (71, 80, 106)
PREDATOR = (216, 84, 52)
PREY = (46, 140, 87)
LANDMARK = (110, 114, 126)
CATCH = (200, 40, 40)

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")


def play_episode(env, adv_fn, prey_fn, seed):
    """Rozgrywa epizod jak tag_utils.run_episode i zwraca trajektorię: pozycje (T+1, n, 2),
    kolizje w każdym kroku (T+1,) oraz rozmiary i typy obiektów."""
    rng = np.random.default_rng(seed)
    obs, _ = env.reset(seed=seed)
    scen, world = env.unwrapped.scenario, env.unwrapped.world
    entities = world.agents + world.landmarks
    advs = [a for a in world.agents if a.adversary]
    prey = [a for a in world.agents if not a.adversary]
    positions = [np.array([e.state.p_pos.copy() for e in entities])]
    collisions = [0]
    while env.agents:
        actions = {a: (adv_fn if a.startswith("adversary") else prey_fn)(env, a, rng, obs[a])
                   for a in env.agents}
        obs, *_ = env.step(actions)
        positions.append(np.array([e.state.p_pos.copy() for e in entities]))
        collisions.append(sum(scen.is_collision(p, a) for p in prey for a in advs))
    kinds = ["landmark" if e in world.landmarks else "predator" if e.adversary else "prey"
             for e in entities]
    return np.array(positions), np.array(collisions), [e.size for e in entities], kinds


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--left-pred", default="random")
    ap.add_argument("--left-prey", default="random")
    ap.add_argument("--right-pred", default="random")
    ap.add_argument("--right-prey", default="random")
    ap.add_argument("--left-title", required=True)
    ap.add_argument("--right-title", required=True)
    ap.add_argument("--headline", default="")
    ap.add_argument("--episodes", type=int, default=4)
    ap.add_argument("--seed", type=int, default=10_000)
    ap.add_argument("--steps-per-second", type=float, default=6.0,
                    help="tempo odtwarzania w krokach środowiska na sekundę filmu")
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--pause", type=float, default=0.8, help="pauza po epizodzie [s]")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    torch.set_num_threads(1)

    sides = []
    for pred_spec, prey_spec, title in ((args.left_pred, args.left_prey, args.left_title),
                                        (args.right_pred, args.right_prey, args.right_title)):
        pred, prey = load(pred_spec, "predator"), load(prey_spec, "prey")
        env = make_env(**env_config(pred, prey, {}))
        adv_fn = random_policy if pred is None else pred.as_policy_fn()
        prey_fn = random_policy if prey is None else prey.as_policy_fn()
        episodes = [play_episode(env, adv_fn, prey_fn, args.seed + i) for i in range(args.episodes)]
        env.close()
        sides.append(dict(title=title, episodes=episodes))
        print(title, [int(ep[1].sum()) for ep in episodes])

    font_title = ImageFont.truetype(str(FONT_DIR / "DejaVuSans-Bold.ttf"), 40)
    font_text = ImageFont.truetype(str(FONT_DIR / "DejaVuSans.ttf"), 30)
    font_headline = ImageFont.truetype(str(FONT_DIR / "DejaVuSans-Bold.ttf"), 44)
    frames_per_step = args.fps / args.steps_per_second
    pause_frames = round(args.pause * args.fps)
    big = PANEL * SUPERSAMPLE
    to_px = lambda xy: ((xy + VIEW_RANGE) / (2 * VIEW_RANGE) * np.array([big, -big])
                        + np.array([0, big]))

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    writer = imageio.get_writer(out, fps=args.fps, codec="libx264", quality=8,
                                macro_block_size=1)
    running = [dict(collisions=0, caught=0) for _ in sides]
    for ep in range(args.episodes):
        n_steps = len(sides[0]["episodes"][ep][0]) - 1
        n_frames = int(n_steps * frames_per_step) + 1
        for frame in range(n_frames + pause_frames):
            t = min(frame / frames_per_step, n_steps)
            step = int(np.floor(t))
            frac = t - step
            canvas = Image.new("RGB", (WIDTH, HEIGHT), BACKGROUND)
            draw = ImageDraw.Draw(canvas)
            if args.headline:
                draw.text((WIDTH // 2, 48), args.headline, font=font_headline, fill=INK, anchor="mm")
            for side, left, total in zip(sides, PANEL_LEFTS, running):
                positions, collisions, sizes, kinds = side["episodes"][ep]
                nxt = min(step + 1, n_steps)
                pos = positions[step] * (1 - frac) + positions[nxt] * frac
                shown_step = min(int(round(t)), n_steps)
                ep_collisions = int(collisions[:shown_step + 1].sum())
                catching = collisions[shown_step] > 0

                panel = Image.new("RGB", (big, big), BOARD)
                pd = ImageDraw.Draw(panel)
                board_lo, board_hi = to_px(np.array([-1.0, 1.0])), to_px(np.array([1.0, -1.0]))
                pd.rectangle([*board_lo, *board_hi], outline=BOARD_EDGE, width=3 * SUPERSAMPLE)
                trail_start = max(0, step - TRAIL_STEPS)
                for i, kind in enumerate(kinds):
                    if kind == "landmark":
                        continue
                    color = PREDATOR if kind == "predator" else PREY
                    trail = [*positions[trail_start:step + 1, i], pos[i]]
                    for k in range(len(trail) - 1):
                        fade = (k + 1) / len(trail)
                        seg_color = tuple(int(b + (c - b) * fade * 0.6)
                                          for c, b in zip(color, BOARD))
                        pd.line([*to_px(trail[k]), *to_px(trail[k + 1])], fill=seg_color,
                                width=4 * SUPERSAMPLE)
                draw_order = sorted(range(len(kinds)), key=lambda i: kinds[i] != "landmark")
                for i in draw_order:
                    kind = kinds[i]
                    cx, cy = to_px(pos[i])
                    r = sizes[i] / (2 * VIEW_RANGE) * big
                    color = {"landmark": LANDMARK, "predator": PREDATOR, "prey": PREY}[kind]
                    pd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)
                    if kind == "prey" and catching:
                        ring = r + 6 * SUPERSAMPLE
                        pd.ellipse([cx - ring, cy - ring, cx + ring, cy + ring], outline=CATCH,
                                   width=4 * SUPERSAMPLE)
                canvas.paste(panel.resize((PANEL, PANEL), Image.Resampling.LANCZOS), (left, PANEL_TOP))
                draw.rectangle([left - 1, PANEL_TOP - 1, left + PANEL, PANEL_TOP + PANEL],
                               outline=BOARD_EDGE, width=2)

                done_eps = ep + (frame >= n_frames)
                shown_total = total["collisions"] + (ep_collisions if frame >= n_frames else 0)
                avg = f"{shown_total / done_eps:.1f}" if done_eps else "–"
                draw.text((left, PANEL_TOP - 104), side["title"], font=font_title, fill=INK)
                draw.text((left, PANEL_TOP - 52),
                          f"kolizje w epizodzie: {ep_collisions}    średnio: {avg} / ep.",
                          font=font_text, fill=CATCH if catching else MUTED)
            draw.text((WIDTH // 2, PANEL_TOP + PANEL + 36),
                      f"epizod {ep + 1}/{args.episodes}   krok {min(int(t), n_steps)}/{n_steps}",
                      font=font_text, fill=MUTED, anchor="mm")
            writer.append_data(np.asarray(canvas))
        for side, total in zip(sides, running):
            total["collisions"] += int(side["episodes"][ep][1].sum())
    writer.close()
    print(f"zapisano {out}")


if __name__ == "__main__":
    main()

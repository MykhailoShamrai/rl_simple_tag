"""Wykresy i tabele etapu 3 (self-play, częściowa obserwowalność) z runs_stage3/ oraz – jako
odniesienie – z treningów etapu 2 w runs/ i ewaluacji krzyżowej results/cross_eval.csv.

    python plot_stage3.py                 # -> results/stage3/*.png, results/stage3/summary.md

Wykresy:
  selfplay_h2h.png         self-play: kolizje / epizod w meczu drużyn z tego samego runu,
                           osobno dla każdego harmonogramu, IPPO vs MAPPO
  selfplay_vs_fixed.png    self-play vs stali przeciwnicy: losowa drużyna i modele etapu 2
                           (miara siły niezależna od partnera z treningu), kolor = harmonogram
  selfplay_diagnostics.png self-play równoczesny: entropia i explained variance obu drużyn
  po_predators.png         drapieżniki vs losowa ofiara: pełna obserwacja vs k = 2 / 1 sąsiadów
  po_selfplay.png          self-play naprzemienny przy pełnej i częściowej obserwacji
  cross_eval.png           macierz ewaluacji krzyżowej (pełna obserwacja), średnia po parach runów
Uwaga: krzywe z eval.csv to 100 epizodów na punkt; ewaluacja krzyżowa – 300 epizodów na parę.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from evaluate import markdown_table  # noqa: E402
from plot_results import INK, LABELS, MUTED, band, baseline, hline, load_runs

SCHEDULES = {"sim": "równoczesny", "alt500k": "naprzemienny 500k", "altwin": "naprzemienny wg wygranych",
             "init": "naprzemienny 500k, start z etapu 2"}
SCHEDULE_COLORS = {"sim": "#2a78d6", "alt500k": "#eb6834", "altwin": "#1f9e6e", "init": "#8b5cc7"}
NEIGHBOR_LABELS = {0: "pełna obserwacja", 2: "k = 2 sąsiadów", 1: "k = 1 sąsiad"}
VS_FIXED = {"pred_vs_random_collisions": "drapieżniki vs losowa ofiara",
            "prey_vs_random_collisions": "ofiara vs losowe drapieżniki",
            "pred_vs_ref_collisions": "drapieżniki vs ofiara z etapu 2",
            "prey_vs_ref_collisions": "ofiara vs drapieżniki z etapu 2"}
FINAL_EVALS = 3        # wynik końcowy runu = średnia z ostatnich punktów eval.csv (100 epizodów każdy)
SMOOTH = 5


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs-dir", default="runs_stage3")
    ap.add_argument("--stage2-dir", default="runs")
    ap.add_argument("--cross", default="results/cross_eval.csv")
    ap.add_argument("--out-dir", default="results/stage3")
    args = ap.parse_args()
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    runs = load_runs(args.runs_dir)
    stage2 = load_runs(args.stage2_dir)
    ev_path = Path("results/trained_eval.csv")
    ev = pd.read_csv(ev_path) if ev_path.exists() else None
    stage2_pred = [r for r in stage2 if r["cfg"]["team"] == "predator" and r["cfg"]["num_adversaries"] == 3
                   and r["cfg"]["prey_speed"] == 1.0]
    for r in runs + stage2_pred:
        cfg = r["cfg"]
        r["po"] = cfg.get("num_agent_neighbors") or 0
        if cfg["team"] != "both":
            r["sched"] = None
        elif cfg.get("init_pred"):
            r["sched"] = "init"
        elif cfg["schedule"] == "simultaneous":
            r["sched"] = "sim"
        else:
            r["sched"] = "alt500k" if cfg["switch_every"] else "altwin"
    selfplay = [r for r in runs if r["sched"] and r["po"] == 0]
    stage2_prey = [r for r in stage2 if r["cfg"]["team"] == "prey"]
    final = lambda rs, key: np.mean([r["eval"][key].tail(FINAL_EVALS).mean() for r in rs]) if rs else None
    random_collisions = baseline(ev, 3, 1.0, "collisions")
    stage2_pred_vs_random = final(stage2_pred, "collisions")
    stage2_prey_vs_own_pred = final(stage2_prey, "collisions")
    print(f"{len(runs)} runów etapu 3, {len(stage2)} runów etapu 2")

    fig, axes = plt.subplots(2, 2, figsize=(11, 7), sharex=True, sharey=True)
    for ax, (sched, title) in zip(axes.flat, SCHEDULES.items()):
        for algo in ("ippo", "mappo"):
            band(ax, [r for r in selfplay if r["sched"] == sched and r["cfg"]["algo"] == algo],
                 "eval", "h2h_collisions", algo, smooth=SMOOTH)
        hline(ax, stage2_prey_vs_own_pred, "etap 2: ofiara vs zamrożone drapieżniki")
        hline(ax, random_collisions, "losowe vs losowe")
        ax.set_title(f"self-play {title}")
        ax.legend(loc="upper left")
    for ax in axes[1]:
        ax.set_xlabel("kroki środowiska [mln]")
    for ax in axes[:, 0]:
        ax.set_ylabel("kolizje / epizod (mecz drużyn z runu)")
    fig.tight_layout()
    fig.savefig(out / "selfplay_h2h.png", dpi=150)
    plt.close(fig)

    fig, axes = plt.subplots(2, 2, figsize=(11, 7), sharex=True)
    references = {"pred_vs_random_collisions": (stage2_pred_vs_random, "etap 2: drapieżniki vs losowa"),
                  "prey_vs_random_collisions": (random_collisions, "losowe vs losowe"),
                  "pred_vs_ref_collisions": (stage2_prey_vs_own_pred, "etap 2: ofiara vs swoje drapieżniki"),
                  "prey_vs_ref_collisions": (stage2_prey_vs_own_pred, "etap 2: ofiara vs swoje drapieżniki")}
    for ax, (key, title) in zip(axes.flat, VS_FIXED.items()):
        for sched, label in SCHEDULES.items():
            band(ax, [r for r in selfplay if r["sched"] == sched], "eval", key, sched, smooth=SMOOTH,
                 color=SCHEDULE_COLORS[sched], label=label)
        hline(ax, *references[key])
        ax.set_title(title)
        ax.set_ylabel("kolizje / epizod")
    axes[0, 0].legend(loc="lower right", fontsize=8)
    for ax in axes[1]:
        ax.set_xlabel("kroki środowiska [mln]  (IPPO i MAPPO razem)")
    fig.tight_layout()
    fig.savefig(out / "selfplay_vs_fixed.png", dpi=150)
    plt.close(fig)

    simultaneous = [r for r in selfplay if r["sched"] == "sim"]
    fig, axes = plt.subplots(2, 2, figsize=(11, 7), sharex=True)
    for row, metric in enumerate(("entropy", "explained_var")):
        for col, team in enumerate(("predator", "prey")):
            for algo in ("ippo", "mappo"):
                band(axes[row, col], [r for r in simultaneous if r["cfg"]["algo"] == algo], "log",
                     f"{team}_{metric}", algo, smooth=20)
            axes[row, col].set_title(f"{'drapieżniki' if team == 'predator' else 'ofiara'}: "
                                     f"{'entropia polityki' if metric == 'entropy' else 'explained variance krytyka'}")
    axes[0, 0].axhline(np.log(5), color=MUTED, ls=":", lw=1)
    axes[0, 0].legend()
    for ax in axes[1]:
        ax.set_xlabel("kroki środowiska [mln]  (self-play równoczesny)")
    fig.tight_layout()
    fig.savefig(out / "selfplay_diagnostics.png", dpi=150)
    plt.close(fig)

    po_pred = {0: stage2_pred} | {k: [r for r in runs if r["cfg"]["team"] == "predator" and r["po"] == k]
                                  for k in (2, 1)}
    fig, axes = plt.subplots(1, 3, figsize=(13, 4), sharey=True)
    for ax, (k, rs) in zip(axes, po_pred.items()):
        for algo in ("ippo", "mappo"):
            band(ax, [r for r in rs if r["cfg"]["algo"] == algo], "eval", "collisions", algo, smooth=3)
        hline(ax, random_collisions, "losowe drapieżniki")
        ax.set_title(f"drapieżniki vs losowa ofiara: {NEIGHBOR_LABELS[k]}")
        ax.set_xlabel("kroki środowiska [mln]")
        ax.legend(loc="center right")
    axes[0].set_ylabel("kolizje / epizod")
    fig.tight_layout()
    fig.savefig(out / "po_predators.png", dpi=150)
    plt.close(fig)

    po_selfplay = {0: [r for r in selfplay if r["sched"] == "alt500k"]} | {
        k: [r for r in runs if r["sched"] == "alt500k" and r["po"] == k] for k in (2, 1)}
    fig, axes = plt.subplots(3, 3, figsize=(13, 10), sharex=True, sharey="row")
    for col, (k, rs) in enumerate(po_selfplay.items()):
        for row, (key, what) in enumerate((("h2h_collisions", "mecz drużyn z runu"),
                                           ("pred_vs_random_collisions", "drapieżniki vs losowa ofiara"),
                                           ("prey_vs_random_collisions", "ofiara vs losowe drapieżniki"))):
            for algo in ("ippo", "mappo"):
                band(axes[row, col], [r for r in rs if r["cfg"]["algo"] == algo], "eval", key, algo,
                     smooth=SMOOTH)
            axes[row, col].set_title(f"{NEIGHBOR_LABELS[k]}: {what}", fontsize=9.5)
        axes[2, col].set_xlabel("kroki środowiska [mln]")
    for row in range(3):
        axes[row, 0].set_ylabel("kolizje / epizod")
    axes[0, 0].legend()
    fig.suptitle("self-play naprzemienny co 500k kroków", color=INK, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out / "po_selfplay.png", dpi=150)
    plt.close(fig)

    lines = ["# Etap 3: self-play i częściowa obserwowalność", "",
             f"Wynik runu = średnia z ostatnich {FINAL_EVALS} ewaluacji okresowych (po 100 epizodów); "
             "w tabeli średnia ± odch. std. po seedach. Wartości: kolizje / epizod "
             "(dla drapieżników im więcej, tym lepiej, dla ofiary – im mniej).", "",
             f"Odniesienia: losowe vs losowe {random_collisions or float('nan'):.2f}, "
             f"drapieżniki etapu 2 vs losowa ofiara {stage2_pred_vs_random or float('nan'):.2f}, "
             f"ofiara etapu 2 vs drapieżniki, z którymi się uczyła {stage2_prey_vs_own_pred or float('nan'):.2f}.", ""]
    rows = []
    for r in runs + stage2_pred:
        tail = r["eval"].tail(FINAL_EVALS).mean(numeric_only=True)
        group = ("self-play " + SCHEDULES[r["sched"]] if r["sched"] else "drapieżniki vs losowa ofiara")
        rows.append(dict(run=r["name"], grupa=group, obserwacja=NEIGHBOR_LABELS[r["po"]], algo=LABELS[r["cfg"]["algo"]],
                         kroki_mln=r["eval"].env_steps.iloc[-1] / 1e6, ukonczony=r["done"], **tail))
    df = pd.DataFrame(rows)
    columns = {"h2h_collisions": "mecz w runie", "h2h_caught": "% złapań w runie",
               **VS_FIXED, "collisions": "vs losowa ofiara",
               "caught": "% złapań"}
    unfinished = df[~df.ukonczony]
    if len(unfinished):
        lines += [f"**Uwaga – nieukończone runy (wliczone z ostatnim checkpointem): "
                  f"{', '.join(unfinished.run)}**", ""]
    for is_selfplay, sub in df.groupby(df.grupa.str.startswith("self-play")):
        present = [c for c in columns if c in sub and sub[c].notna().any()]
        g = sub.groupby(["grupa", "obserwacja", "algo"])
        mu, sd = g[present].mean(), g[present].std()
        for c in present:
            if c.endswith("caught"):
                mu[c], sd[c] = 100 * mu[c], 100 * sd[c]
        table = mu.map(lambda v: f"{v:.2f}") + " ± " + sd.map(lambda v: f"{v:.2f}")
        table = table.where(mu.notna(), "")
        table.columns = [columns[c] for c in present]
        table.insert(0, "seedy", g.size())
        lines += ["## " + ("Self-play" if is_selfplay else "Drapieżniki przy częściowej obserwacji"), "",
                  "| grupa | obserwacja | algo | " + " | ".join(table.columns) + " |",
                  "|" + "---|" * (3 + len(table.columns))]
        lines += ["| " + " | ".join(idx) + " | " + " | ".join(str(v) for v in row) + " |"
                  for idx, row in table.iterrows()]
        lines.append("")

    cross_path = Path(args.cross)
    if cross_path.exists():
        cross = pd.read_csv(cross_path)
        cross = cross[(cross.num_adversaries == 3) & (cross.prey_speed == 1.0) &
                      (cross.num_agent_neighbors.fillna(0) == 0) &
                      ((cross.pred_run != cross.prey_run) | (cross.pred_run == "random"))]
        matrix = cross.pivot_table(index="pred_group", columns="prey_group", values="collisions",
                                   aggfunc="mean")
        order = ["random"] + sorted(g for g in matrix.index if g != "random")
        matrix = matrix.reindex(index=order, columns=order)
        trained = [g for g in order if g != "random"]
        pred_strength = matrix.loc[trained, trained].mean(axis=1).sort_values(ascending=False)
        prey_strength = matrix.loc[trained, trained].mean(axis=0).sort_values()

        fig, ax = plt.subplots(figsize=(1.0 + 0.62 * len(order), 0.9 + 0.5 * len(order)))
        im = ax.imshow(matrix.values, cmap="Oranges")
        ax.set_xticks(range(len(order)), order, rotation=45, ha="right")
        ax.set_yticks(range(len(order)), order)
        ax.grid(False)
        for i in range(len(order)):
            for j in range(len(order)):
                value = matrix.values[i, j]
                if not np.isnan(value):
                    ax.text(j, i, f"{value:.1f}", ha="center", va="center", fontsize=7.5,
                            color="white" if value > np.nanmax(matrix.values) * 0.6 else INK)
        ax.set_xlabel("ofiara (grupa treningu)")
        ax.set_ylabel("drapieżniki (grupa treningu)")
        ax.set_title("Ewaluacja krzyżowa: kolizje / epizod (bez par z tego samego runu)")
        fig.colorbar(im, ax=ax, shrink=0.7)
        fig.tight_layout()
        fig.savefig(out / "cross_eval.png", dpi=150)
        plt.close(fig)

        lines += ["## Ewaluacja krzyżowa (pełna obserwacja)", "",
                  "Siła vs wszystkie wytrenowane grupy przeciwnika (bez losowych): średnie kolizje / epizod.", "",
                  markdown_table(pred_strength.rename("drapieżniki: więcej = lepiej").to_frame()), "",
                  markdown_table(prey_strength.rename("ofiara: mniej = lepiej").to_frame()), ""]
    else:
        print(f"brak {cross_path} – pomijam ewaluację krzyżową")

    (out / "summary.md").write_text("\n".join(lines))
    print(f"zapisano wykresy i summary.md w {out}/")


if __name__ == "__main__":
    main()

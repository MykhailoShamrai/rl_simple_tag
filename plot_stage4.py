"""Wykresy i podsumowanie etapu 4 -> results/stage4/*.png, results/stage4/summary.md.

Źródła: runs_stage4/ (pool, env, mem), runs_stage4_br/ (najlepsza odpowiedź), runs_stage3/
(odniesienia: self-play równoczesny, drapieżniki przy częściowej obserwacji bez pamięci),
results/stage4/ (cross_eval.csv z evaluate.py --cross, pliki z analyze_stage4.py).

    python plot_stage4.py

Wykresy:
  memory_po.png          drapieżniki vs losowa ofiara przy k = 1, 2: bez pamięci vs 4 ostatnie obserwacje
  pool_vs_fixed.png      self-play równoczesny vs z pulą przeciwników: mecze ze stałymi przeciwnikami
  exploitability.png     najlepsza odpowiedź na zamrożone polityki (sim vs pula): krzywe uczenia
  tournament.png         siła grup w ewaluacji krzyżowej (vs wszystkie wytrenowane grupy przeciwnika)
  env_curves.png         self-play w zmienionych środowiskach: mecz drużyn w trakcie treningu
  env_variants.png       zmienione środowiska: mecz między seedami i vs losowy przeciwnik, IPPO vs MAPPO
  zeroshot_speed.png     drapieżniki trenowane przy 1.0× testowane przy innej prędkości ofiary
  strategy_predators.png miary strategii drapieżników (wspólna ofiara: self-play równoczesny IPPO)
  strategy_prey.png      miary strategii ofiary (wspólne drapieżniki: self-play równoczesny IPPO)
  strategy_env.png       miary strategii drapieżników w zmienionych środowiskach
  strategy_heatmaps.png  gdzie są drapieżniki względem uciekającej ofiary (ofiara biegnie w prawo)
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from evaluate import markdown_table  # noqa: E402
from plot_results import COLORS, GRID, INK, LABELS, MUTED, band, hline, load_runs  # noqa: E402
from run_stage4 import ENV_VARIANTS  # noqa: E402

BLUE, ORANGE, GREEN, PURPLE, GRAY = "#2a78d6", "#eb6834", "#1f9e6e", "#8b5cc7", "#8a8984"
SCHEME_COLORS = {"sim": BLUE, "simpool50": ORANGE}
SCHEME_LABELS = {"sim": "self-play równoczesny (etap 3)", "simpool50": "z pulą przeciwników (etap 4)"}
VARIANT_LABELS = {"domyślne": "domyślne\n(3 drap., 1.0×, 2 przeszk.)", "adv2": "2 drapieżniki",
                  "adv4": "4 drapieżniki", "spd1.5": "ofiara 1.5×", "good2": "2 ofiary",
                  "obs0": "bez przeszkód", "obs4": "4 przeszkody"}
VS_FIXED = {"pred_vs_random_collisions": "drapieżniki vs losowa ofiara (więcej = lepiej)",
            "prey_vs_random_collisions": "ofiara vs losowe drapieżniki (mniej = lepiej)",
            "pred_vs_ref_collisions": "drapieżniki vs ofiara z etapu 2 (więcej = lepiej)",
            "prey_vs_ref_collisions": "ofiara vs drapieżniki z etapu 2 (mniej = lepiej)"}
PRED_METRICS = {"max_gap_deg": "największa luka kątowa wokół ofiary [°]\n(360 = wszyscy z jednej strony)",
                "enclosed_frac": "% kroków z ofiarą w trójkącie\n3 bliskich drapieżników (okrążenie)",
                "ahead_frac": "% bliskich drapieżników przed ofiarą\n(przechwytywanie, nie pościg z tyłu)",
                "role_gap": "różnica śr. dystansu: najdalszy –\nnajbliższy drapieżnik (podział ról)",
                "pred_spread": "śr. dystans między drapieżnikami",
                "preds_per_contact": "drapieżników w kontakcie\nna krok z kontaktem"}
PREY_METRICS = {"collisions": "kolizje / epizod (mniej = lepiej)",
                "prey_mean_speed": "śr. prędkość ofiary",
                "prey_edge_frac": "% kroków przy krawędzi (|x| lub |y| > 0.8)",
                "prey_out_frac": "% kroków poza planszą",
                "prey_obstacle_frac": "% kroków przy przeszkodzie (< 0.1)",
                "prey_center_dist": "śr. odległość od środka planszy"}
FINAL_EVALS = 3
SMOOTH = 5


def final(runs, key):
    """Wynik każdego runu: średnia z ostatnich FINAL_EVALS ewaluacji okresowych."""
    return np.array([r["eval"][key].tail(FINAL_EVALS).mean() for r in runs if key in r["eval"]])


def mean_sd(values, scale=1.0):
    values = np.asarray(values, float) * scale
    if not len(values):
        return ""
    return f"{values.mean():.2f} ± {values.std(ddof=1) if len(values) > 1 else 0:.2f} (n={len(values)})"


def grouped_hbars(ax, table, colors, value_fmt="{:.2f}"):
    """Poziome słupki: wiersze table = kategorie (od góry), kolumny = serie (kolory); wartości
    to (średnia, odch. std.) jako krotki."""
    n_series = len(table.columns)
    height = 0.8 / n_series
    y = np.arange(len(table.index))
    for j, column in enumerate(table.columns):
        mu = np.array([v[0] if isinstance(v, tuple) else np.nan for v in table[column]])
        sd = np.array([v[1] if isinstance(v, tuple) else 0 for v in table[column]])
        pos = y + (j - (n_series - 1) / 2) * height
        ax.barh(pos, mu, height=height * 0.9, xerr=sd, color=colors[j], label=column,
                error_kw=dict(ecolor=MUTED, lw=1, capsize=2))
        for p, m, d in zip(pos, mu, sd):
            if not np.isnan(m):
                ax.annotate(value_fmt.format(m), (m + d, p), xytext=(4, 0), textcoords="offset points",
                            va="center", fontsize=7.5, color=MUTED)
    ax.set_yticks(y, table.index)
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stage3-dir", default="runs_stage3")
    ap.add_argument("--runs-dir", default="runs_stage4")
    ap.add_argument("--br-dir", default="runs_stage4_br")
    ap.add_argument("--results-dir", default="results/stage4")
    args = ap.parse_args()
    out = Path(args.results_dir)
    out.mkdir(parents=True, exist_ok=True)

    stage3, stage4, br = load_runs(args.stage3_dir), load_runs(args.runs_dir), load_runs(args.br_dir)
    stage2 = load_runs("runs")
    for r in stage3 + stage4:
        c = r["cfg"]
        r["k"] = c.get("num_agent_neighbors") or 0
        r["fs"] = c.get("frame_stack", 1)
        r["variant"] = next((name for name, env in ENV_VARIANTS.items()
                             if all(c.get(key) == value for key, value in env.items())), "domyślne")
        if c["team"] != "both":
            r["scheme"] = None
        elif c["schedule"] == "simultaneous" and not c.get("init_pred"):
            r["scheme"] = "simpool50" if c.get("opponent_pool") else "sim"
        else:
            r["scheme"] = "other"
    full_obs_pred = [r for r in stage2 if r["cfg"]["team"] == "predator"
                     and r["cfg"]["num_adversaries"] == 3 and r["cfg"]["prey_speed"] == 1.0]
    full_obs_pred_level = final(full_obs_pred, "collisions").mean() if full_obs_pred else None
    lines = ["# Etap 4: ulepszenia agentów, strategie i zmiany środowiska", "",
             f"Wynik runu = średnia z ostatnich {FINAL_EVALS} ewaluacji okresowych (po 100 epizodów); "
             "w tabelach średnia ± odch. std. po runach (n = liczba runów). Wartości: kolizje / epizod.", ""]
    print(f"{len(stage4)} runów etapu 4, {len(br)} runów najlepszej odpowiedzi")

    # ------------------------------------------------------------------ pamięć przy PO
    mem_rows = []
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), sharey=True)
    for ax, k in zip(axes, (1, 2)):
        for algo in ("ippo", "mappo"):
            for fs, runs in ((1, stage3), (4, stage4)):
                rs = [r for r in runs if r["cfg"]["team"] == "predator" and r["k"] == k
                      and r["fs"] == fs and r["cfg"]["algo"] == algo]
                memory = "bez pamięci" if fs == 1 else f"pamięć {fs} obs."
                lines_before = len(ax.lines)
                band(ax, rs, "eval", "collisions", algo, smooth=3,
                     label=f"{LABELS[algo]}, {memory}")
                if fs == 1 and len(ax.lines) > lines_before:
                    ax.lines[-1].set_linestyle("--")
                mem_rows.append({"k": k, "algo": LABELS[algo], "pamięć": memory,
                                 "vs losowa ofiara": mean_sd(final(rs, "collisions")),
                                 "% złapań": mean_sd(final(rs, "caught"), 100)})
        hline(ax, full_obs_pred_level, "pełna obserwacja (etap 2)")
        ax.set_title(f"drapieżniki widzą k = {k} {'najbliższego agenta' if k == 1 else 'najbliższych agentów'}")
        ax.set_xlabel("kroki środowiska [mln]")
        ax.legend(loc="lower right", fontsize=8)
    axes[0].set_ylabel("kolizje / epizod vs losowa ofiara")
    fig.tight_layout()
    fig.savefig(out / "memory_po.png", dpi=150)
    plt.close(fig)
    lines += ["## Pamięć przy częściowej obserwacji (drapieżniki vs losowa ofiara)", "",
              markdown_table(pd.DataFrame(mem_rows).set_index(["k", "algo", "pamięć"])), ""]

    # ------------------------------------------------------------------ pula przeciwników
    schemes = {s: [r for r in stage3 + stage4 if r["scheme"] == s and r["k"] == 0
                   and r["variant"] == "domyślne"] for s in SCHEME_COLORS}
    fig, axes = plt.subplots(2, 2, figsize=(11, 7), sharex=True)
    pool_rows = []
    for ax, (key, title) in zip(axes.flat, VS_FIXED.items()):
        for scheme, rs in schemes.items():
            band(ax, rs, "eval", key, None, smooth=SMOOTH, color=SCHEME_COLORS[scheme],
                 label=SCHEME_LABELS[scheme])
        ax.set_title(title, fontsize=10)
        ax.set_ylabel("kolizje / epizod")
    axes[0, 0].legend(loc="lower right", fontsize=8)
    for ax in axes[1]:
        ax.set_xlabel("kroki środowiska [mln]  (IPPO i MAPPO razem)")
    fig.tight_layout()
    fig.savefig(out / "pool_vs_fixed.png", dpi=150)
    plt.close(fig)
    for scheme, rs in schemes.items():
        for algo in ("ippo", "mappo"):
            sub = [r for r in rs if r["cfg"]["algo"] == algo]
            pool_rows.append({"schemat": SCHEME_LABELS[scheme], "algo": LABELS[algo],
                              **{title.split(" (")[0]: mean_sd(final(sub, key))
                                 for key, title in VS_FIXED.items()}})
    lines += ["## Pula przeciwników vs self-play równoczesny (stali przeciwnicy)", "",
              markdown_table(pd.DataFrame(pool_rows).set_index(["schemat", "algo"])), ""]

    # ------------------------------------------------------------------ najlepsza odpowiedź
    if br:
        for r in br:
            target = Path(r["cfg"]["opponent"]).parent.name
            r["target_scheme"] = "simpool50" if "simpool" in target else "sim"
            r["target_algo"] = "mappo" if "_mappo_" in target else "ippo"
        fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
        br_rows = []
        for ax, team, title in ((axes[0], "predator", "nowe drapieżniki vs zamrożona ofiara\n"
                                 "(więcej = ofiarę łatwiej wykorzystać)"),
                                (axes[1], "prey", "nowa ofiara vs zamrożone drapieżniki\n"
                                 "(mniej = drapieżniki łatwiej wykorzystać)")):
            for scheme in SCHEME_COLORS:
                rs = [r for r in br if r["cfg"]["team"] == team and r["target_scheme"] == scheme]
                band(ax, rs, "eval", "collisions", None, smooth=3, color=SCHEME_COLORS[scheme],
                     label=f"cel: {SCHEME_LABELS[scheme]}")
                for algo in ("ippo", "mappo"):
                    sub = [r for r in rs if r["target_algo"] == algo]
                    br_rows.append({"uczy się": "drapieżniki" if team == "predator" else "ofiara",
                                    "zamrożony cel": f"{SCHEME_LABELS[scheme]}, {LABELS[algo]}",
                                    "po 2 mln kroków": mean_sd(final(sub, "collisions")),
                                    "po 0.5 mln": mean_sd([r["eval"].loc[r["eval"].env_steps <= 500_000,
                                                                         "collisions"].iloc[-1] for r in sub])})
            ax.set_title(title, fontsize=10)
            ax.set_xlabel("kroki treningu najlepszej odpowiedzi [mln]")
            ax.set_ylabel("kolizje / epizod")
            ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(out / "exploitability.png", dpi=150)
        plt.close(fig)
        lines += ["## Podatność na wykorzystanie (najlepsza odpowiedź MAPPO, 2 mln kroków)", "",
                  "Nowa drużyna uczy się przeciw zamrożonej polityce z self-play. Dla zamrożonej ofiary "
                  "mniejszy wynik nowych drapieżników = ofiara trudniejsza do wykorzystania; dla "
                  "zamrożonych drapieżników większy wynik (więcej kolizji mimo uczącej się ofiary) = "
                  "drapieżniki trudniejsze do wykorzystania.", "",
                  markdown_table(pd.DataFrame(br_rows).set_index(["uczy się", "zamrożony cel"])), ""]

    # ------------------------------------------------------------------ turniej
    cross_path = out / "cross_eval.csv"
    if cross_path.exists():
        cross = pd.read_csv(cross_path)
        cross = cross[(cross.num_adversaries == 3) & (cross.prey_speed == 1.0) & (cross.num_good == 1)
                      & (cross.num_obstacles == 2) & (cross.num_agent_neighbors.fillna(0) == 0)
                      & (cross.frame_stack.fillna(1) == 1) & ((cross.pred_run != cross.prey_run) | (cross.pred_run == "random"))]
        matrix = cross.pivot_table(index="pred_group", columns="prey_group", values="collisions",
                                   aggfunc="mean")
        trained = sorted(g for g in matrix.index if g != "random")
        pred_strength = matrix.loc[trained, [g for g in trained if g in matrix.columns]].mean(axis=1)
        prey_strength = matrix.loc[trained, [g for g in trained if g in matrix.columns]].mean(axis=0)
        fig, axes = plt.subplots(1, 2, figsize=(12, 0.9 + 0.34 * len(trained)))
        for ax, strength, title, ascending in (
                (axes[0], pred_strength, "drapieżniki vs wszystkie wytrenowane ofiary\n(więcej = lepiej)", False),
                (axes[1], prey_strength, "ofiara vs wszystkie wytrenowane drapieżniki\n(mniej = lepiej)", True)):
            strength = strength.sort_values(ascending=ascending)
            colors = [ORANGE if "pool" in g else BLUE if g.startswith("sp-sim ") else GRAY
                      for g in strength.index]
            ax.barh(range(len(strength)), strength.values, color=colors, height=0.7)
            ax.set_yticks(range(len(strength)), strength.index)
            ax.invert_yaxis()
            ax.grid(axis="y", visible=False)
            for i, v in enumerate(strength.values):
                ax.annotate(f"{v:.2f}", (v, i), xytext=(4, 0), textcoords="offset points",
                            va="center", fontsize=8, color=MUTED)
            ax.set_title(title, fontsize=10)
            ax.set_xlabel("śr. kolizje / epizod")
        fig.tight_layout()
        fig.savefig(out / "tournament.png", dpi=150)
        plt.close(fig)
        lines += ["## Turniej (ewaluacja krzyżowa, konfiguracja domyślna, pełna obserwacja)", "",
                  "Średnia po wszystkich parach runów z grup przeciwnika (bez losowych i bez par z tego "
                  "samego runu). Pełna macierz: cross_summary.md.", "",
                  markdown_table(pred_strength.sort_values(ascending=False)
                                 .rename("drapieżniki: więcej = lepiej").to_frame()), "",
                  markdown_table(prey_strength.sort_values().rename("ofiara: mniej = lepiej").to_frame()), ""]
    else:
        print(f"brak {cross_path} – pomijam turniej")

    # ------------------------------------------------------------------ zmienione środowiska
    env_runs = {v: [r for r in (stage4 if v != "domyślne" else stage3) if r["scheme"] == "sim"
                    and r["k"] == 0 and r["variant"] == v] for v in VARIANT_LABELS}
    fig, axes = plt.subplots(2, 4, figsize=(15, 7), sharex=True)
    for ax, (variant, rs) in zip(axes.flat, env_runs.items()):
        for algo in ("ippo", "mappo"):
            trimmed = [{**r, "eval": r["eval"][r["eval"].env_steps <= 5_000_000]} for r in rs
                       if r["cfg"]["algo"] == algo]
            band(ax, trimmed, "eval", "h2h_collisions", algo, smooth=SMOOTH)
        ax.set_title(VARIANT_LABELS[variant].replace("\n", " "), fontsize=10)
        ax.legend(loc="upper right", fontsize=7.5)
    axes.flat[-1].axis("off")
    for ax in axes[1]:
        ax.set_xlabel("kroki środowiska [mln]")
    for ax in axes[:, 0]:
        ax.set_ylabel("kolizje / epizod (mecz drużyn z runu)")
    fig.suptitle("Self-play równoczesny w zmienionych środowiskach", color=INK, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out / "env_curves.png", dpi=150)
    plt.close(fig)

    strategy_path = out / "strategy_episodes.csv"
    if not strategy_path.exists():
        print(f"brak {strategy_path} – pomijam analizę strategii")
        (out / "summary.md").write_text("\n".join(lines))
        return
    st = pd.read_csv(strategy_path)
    per_seed = lambda df, keys, metrics: df.groupby(keys + ["seed"])[metrics].mean().groupby(keys)
    env = st[st.kind == "env"]
    env_metrics = ["collisions", "caught"]
    stats = per_seed(env, ["variant", "algo", "opponent"], env_metrics).agg(["mean", "std"])
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), sharey=True)
    for ax, (opponent, key, title, scale) in zip(axes, (
            ("self-play", "collisions", "mecz drapieżników i ofiary z różnych seedów\nkolizje / epizod", 1),
            ("self-play", "caught", "mecz drapieżników i ofiary z różnych seedów\n% epizodów ze złapaniem", 100),
            ("random", "collisions", "drapieżniki vs losowa ofiara\nkolizje / epizod", 1))):
        table = pd.DataFrame(index=[VARIANT_LABELS[v] for v in VARIANT_LABELS])
        for algo in ("ippo", "mappo"):
            table[LABELS[algo]] = [
                (stats.loc[(v, algo, opponent), (key, "mean")] * scale,
                 np.nan_to_num(stats.loc[(v, algo, opponent), (key, "std")]) * scale)
                if (v, algo, opponent) in stats.index else np.nan for v in VARIANT_LABELS]
        grouped_hbars(ax, table, [COLORS["ippo"], COLORS["mappo"]],
                      "{:.0f}" if scale == 100 else "{:.2f}")
        ax.set_title(title, fontsize=10)
    fig.legend(*axes.flat[0].get_legend_handles_labels(), loc="upper center", ncol=2,
               bbox_to_anchor=(0.5, 0.95), fontsize=9)
    fig.suptitle("Zmienione środowiska: self-play równoczesny po 5 mln kroków (3 seedy, 200 epizodów na parę)",
                 color=INK, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.savefig(out / "env_variants.png", dpi=150)
    plt.close(fig)
    env_table = per_seed(env, ["variant", "algo", "opponent"], env_metrics).mean()
    env_table["caught"] *= 100
    lines += ["## Zmienione środowiska (self-play równoczesny, 5 mln kroków)", "",
              "Mecz: drapieżniki z seeda s vs ofiara z seeda (s+1) % 3 tej samej grupy, 200 epizodów; "
              "przy 2 ofiarach kolizje są sumą po ofiarach. Średnia po 3 parach.", "",
              markdown_table(env_table), ""]

    zs_path = out / "zeroshot_speed.csv"
    if zs_path.exists():
        zs = pd.read_csv(zs_path)
        zs["family"] = zs.group.str.replace(r" (IPPO|MAPPO)", "", regex=True)
        families = {"seq": (GREEN, "etap 2 (sekwencyjnie)"), "sp-sim": (BLUE, "self-play równoczesny"),
                    "sp-simpool50": (ORANGE, "self-play z pulą"),
                    "sp-sim (trening 1.5×)": (PURPLE, "self-play, trenowane przy 1.5×")}
        fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), sharex=True)
        for ax, opponent, title in ((axes[0], "random", "vs losowa ofiara"),
                                    (axes[1], "sp-sim IPPO", "vs ofiara z self-play równoczesnego IPPO")):
            for family, (color, label) in families.items():
                sub = zs[(zs.family == family) & (zs.opponent == opponent)]
                if not len(sub):
                    continue
                g = sub.groupby("prey_speed").collisions
                x, mu, sd = g.mean().index.values, g.mean().values, g.std().fillna(0).values
                if len(x) > 1:
                    ax.fill_between(x, mu - sd, mu + sd, color=color, alpha=0.15, lw=0)
                    ax.plot(x, mu, color=color, marker="o", ms=5, label=label)
                else:
                    ax.errorbar(x, mu, yerr=sd, color=color, marker="D", ms=8, ls="none",
                                capsize=3, label=label)
            ax.axvline(1.0, color=GRID, lw=6, zorder=0)
            ax.set_title(title, fontsize=10)
            ax.set_xlabel("prędkość ofiary w teście (× domyślna)")
            ax.set_ylabel("kolizje / epizod")
            ax.legend(fontsize=8)
        fig.suptitle("Drapieżniki trenowane przy ofierze 1.0× w teście z inną prędkością ofiary "
                     "(bez dotrenowania)", color=INK, fontweight="bold")
        fig.tight_layout()
        fig.savefig(out / "zeroshot_speed.png", dpi=150)
        plt.close(fig)
        zs_table = zs.pivot_table(index=["family", "opponent"], columns="prey_speed", values="collisions",
                                  aggfunc="mean")
        lines += ["## Uogólnianie na prędkość ofiary bez dotrenowania (kolizje / epizod)", "",
                  markdown_table(zs_table), ""]

    # ------------------------------------------------------------------ strategie
    pred_order = ["losowe", "seq IPPO", "seq MAPPO", "sp-sim IPPO", "sp-sim MAPPO", "sp-alt500k IPPO",
                  "sp-alt500k MAPPO", "sp-altwin IPPO", "sp-altwin MAPPO", "sp-simpool50 IPPO",
                  "sp-simpool50 MAPPO"]
    for kind, metrics, file, title in (
            ("pred", PRED_METRICS, "strategy_predators.png",
             "Strategie drapieżników (każda grupa vs ta sama ofiara; 3 seedy × 200 epizodów)"),
            ("prey", PREY_METRICS, "strategy_prey.png",
             "Strategie ofiary (każda grupa vs te same drapieżniki; 3 seedy × 200 epizodów)")):
        sub = st[st.kind == kind]
        stats = per_seed(sub, ["group", "opponent"], list(metrics)).agg(["mean", "std"])
        order = [g for g in pred_order if g in sub.group.unique()]
        fig, axes = plt.subplots(2, 3, figsize=(15, 0.9 + 0.75 * len(order)), sharey=True)
        for ax, (metric, label) in zip(axes.flat, metrics.items()):
            scale = 100 if metric.endswith("_frac") else 1
            table = pd.DataFrame(index=order)
            for opponent, column in (("sp-sim IPPO", "vs wyuczony przeciwnik (sp-sim IPPO)"),
                                     ("random", "vs losowy przeciwnik")):
                table[column] = [(stats.loc[(g, opponent), (metric, "mean")] * scale,
                                  np.nan_to_num(stats.loc[(g, opponent), (metric, "std")]) * scale)
                                 if (g, opponent) in stats.index else np.nan for g in order]
            value_fmt = "{:.1f}" if scale == 100 else "{:.0f}" if metric.endswith("deg") else "{:.2f}"
            grouped_hbars(ax, table, [BLUE, GRAY], value_fmt)
            ax.set_title(label, fontsize=9.5)
        fig.legend(*axes.flat[0].get_legend_handles_labels(), loc="upper center", ncol=2,
               bbox_to_anchor=(0.5, 0.95), fontsize=9)
        fig.suptitle(title, color=INK, fontweight="bold")
        fig.tight_layout(rect=(0, 0, 1, 0.92))
        fig.savefig(out / file, dpi=150)
        plt.close(fig)
        table = per_seed(sub[sub.opponent != "random"], ["group"], list(metrics)).mean().reindex(order)
        for metric in metrics:
            if metric.endswith("_frac"):
                table[metric] *= 100
        lines += [f"## {title}", "", "Przeciwnik: self-play równoczesny IPPO (etap 3, inny seed). "
                  "Wartości z `_frac` w %.", "", markdown_table(table), ""]

    env_sp = env[env.opponent == "self-play"]
    stats = per_seed(env_sp, ["variant", "algo"], list(PRED_METRICS)).agg(["mean", "std"])
    fig, axes = plt.subplots(2, 3, figsize=(15, 7.5), sharey=True)
    for ax, (metric, label) in zip(axes.flat, PRED_METRICS.items()):
        scale = 100 if metric.endswith("_frac") else 1
        table = pd.DataFrame(index=[VARIANT_LABELS[v] for v in VARIANT_LABELS])
        for algo in ("ippo", "mappo"):
            table[LABELS[algo]] = [(stats.loc[(v, algo), (metric, "mean")] * scale,
                                    np.nan_to_num(stats.loc[(v, algo), (metric, "std")]) * scale)
                                   if (v, algo) in stats.index else np.nan for v in VARIANT_LABELS]
        grouped_hbars(ax, table, [COLORS["ippo"], COLORS["mappo"]],
                      "{:.1f}" if scale == 100 else "{:.0f}" if metric.endswith("deg") else "{:.2f}")
        ax.set_title(label, fontsize=9.5)
    fig.legend(*axes.flat[0].get_legend_handles_labels(), loc="upper center", ncol=2,
               bbox_to_anchor=(0.5, 0.95), fontsize=9)
    fig.suptitle("Strategie drapieżników w zmienionych środowiskach (mecz z ofiarą z innego seeda)",
                 color=INK, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.savefig(out / "strategy_env.png", dpi=150)
    plt.close(fig)
    table = per_seed(env_sp, ["variant", "algo"], list(PRED_METRICS)).mean()
    for metric in PRED_METRICS:
        if metric.endswith("_frac"):
            table[metric] *= 100
    lines += ["## Strategie drapieżników w zmienionych środowiskach", "",
              markdown_table(table), ""]

    heat_path = out / "strategy_heatmaps.npz"
    if heat_path.exists():
        heat = np.load(heat_path)
        extent = float(heat["range"])
        panels = [("pred|losowe|sp-sim IPPO", "losowe drapieżniki"),
                  ("pred|seq MAPPO|sp-sim IPPO", "etap 2 MAPPO"),
                  ("pred|sp-sim IPPO|sp-sim IPPO", "self-play równoczesny IPPO"),
                  ("pred|sp-simpool50 IPPO|sp-sim IPPO", "self-play z pulą IPPO"),
                  ("env|adv2 MAPPO|self-play", "2 drapieżniki (self-play MAPPO)"),
                  ("env|domyślne MAPPO|self-play", "3 drapieżniki (self-play MAPPO)"),
                  ("env|adv4 MAPPO|self-play", "4 drapieżniki (self-play MAPPO)"),
                  ("env|spd1.5 MAPPO|self-play", "ofiara 1.5× (self-play MAPPO)")]
        panels = [(k, t) for k, t in panels if k in heat.files]
        fig, axes = plt.subplots(2, 4, figsize=(15, 7.6))
        for ax, (key, title) in zip(axes.flat, panels):
            density = heat[key] / heat[key].sum()
            ax.imshow(density.T, origin="lower", extent=[-extent, extent, -extent, extent],
                      cmap="Blues", vmin=0, vmax=np.quantile(density, 0.995))
            ax.annotate("", xy=(0.25, 0), xytext=(0, 0),
                        arrowprops=dict(arrowstyle="-|>", color=ORANGE, lw=2))
            ax.plot(0, 0, "o", color=ORANGE, ms=6)
            ax.add_patch(matplotlib.patches.Circle((0, 0), 0.5, fill=False, ls=":", color=MUTED, lw=1))
            ax.set_title(title, fontsize=9.5)
            ax.grid(False)
            ax.set_xticks([-1, 0, 1])
            ax.set_yticks([-1, 0, 1])
        for ax in axes.flat[len(panels):]:
            ax.axis("off")
        fig.suptitle("Gdzie są drapieżniki względem ofiary (ofiara w środku, biegnie w prawo; "
                     "kropkowany okrąg = 0.5)", color=INK, fontweight="bold")
        fig.tight_layout()
        fig.savefig(out / "strategy_heatmaps.png", dpi=150)
        plt.close(fig)

    (out / "summary.md").write_text("\n".join(lines))
    print(f"zapisano wykresy i summary.md w {out}/")


if __name__ == "__main__":
    main()

"""Generate the figures for the chapters on RQ3 and RQ4.

Run from the repository root:
    python "MTP 2/report/make_figures_rq3_rq4.py"

The report figures (PDF) go to the figures/ folder next to this script, and
the slide versions (PNG, larger text) go to scripts/presentation/images/.
All figures are built from the committed results of the published ORB,
ORB-L and NA-ORB (results/published_orb_*).
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "results"
OUT_REPORT = Path(__file__).resolve().parent / "figures"
OUT_SLIDES = ROOT / "scripts" / "presentation" / "images"

VARIANTS = ["BSZZ", "AGSZZ", "MASZZ", "LSZZ", "RSZZ", "RASZZ"]
TUNING = ["commons-scxml", "opennlp", "commons-math"]
NAME = {"oracle": "Reference", "BSZZ": "B-SZZ", "AGSZZ": "AG-SZZ", "MASZZ": "MA-SZZ",
        "LSZZ": "L-SZZ", "RSZZ": "R-SZZ", "RASZZ": "RA-SZZ"}
PROFILES = ["fp_heavy", "mid", "fn_heavy", "symmetric"]
PROFILE_NAME = {"fp_heavy": "FP-heavy (B-SZZ rates)", "mid": "Intermediate (RA-SZZ rates)",
                "fn_heavy": "FN-heavy (L-SZZ rates)", "symmetric": "Symmetric"}
BLUE, RED, GREY, GREEN, ORANGE = "#2b6ca3", "#b5412f", "#9aa0a6", "#3c8d5a", "#d98b2b"
NAVY = "#5b6b8c"
PROFILE_COLOUR = {"fp_heavy": RED, "mid": ORANGE, "fn_heavy": BLUE, "symmetric": GREY}
MODEL_NAME = {"ORB_default": "ORB", "ORB_tuned": "ORB (tuned)", "ORB_L": "ORB-L", "NAORB_log_only": "ORB-L",
              "NAORB": "ORB-L with damping", "NAORB_S": "NA-ORB", "NAORB_S_control": "Fixed smoothing"}
MODEL_COLOUR = {"ORB_default": GREY, "ORB_tuned": NAVY, "ORB_L": GREEN, "NAORB_log_only": GREEN, "NAORB": ORANGE,
                "NAORB_S": BLUE, "NAORB_S_control": RED}
NS_PROFILE_NAME = {"symmetric": "Random, symmetric", "mid": "Random, RA-SZZ rates",
                   "mid_size": "Size-dependent, RA-SZZ rates"}
NS_PROFILE_COLOUR = {"symmetric": GREY, "mid": ORANGE, "mid_size": RED}

REPORT_STYLE = {
    "font.size": 9, "axes.titlesize": 9.5, "axes.labelsize": 9,
    "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 8,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": 0.3, "grid.linewidth": 0.5,
    "figure.dpi": 150, "savefig.bbox": "tight", "savefig.pad_inches": 0.03,
}
SLIDE_STYLE = {
    "font.size": 10, "axes.titlesize": 10.5, "axes.labelsize": 10,
    "xtick.labelsize": 9, "ytick.labelsize": 9, "legend.fontsize": 9,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": 0.3, "grid.linewidth": 0.5,
    "savefig.bbox": "tight", "savefig.pad_inches": 0.04, "savefig.dpi": 260,
}


def save(fig, name, slide):
    if slide:
        OUT_SLIDES.mkdir(parents=True, exist_ok=True)
        fig.savefig(OUT_SLIDES / f"{name}.png")
    else:
        OUT_REPORT.mkdir(exist_ok=True)
        fig.savefig(OUT_REPORT / f"{name}.pdf")
    plt.close(fig)
    print("wrote", name, "(slide)" if slide else "(report)")


def project_means(df, keys, cols=("mcc_avg",)):
    """Average the seeds of each project first, as in all statistical tests."""
    return df.groupby(["project"] + keys)[list(cols)].mean()


def mean_ci(values, n_boot=10000, seed=1):
    """Mean over projects with a 95% percentile bootstrap interval."""
    v = np.asarray(values, dtype=float)
    rng = np.random.default_rng(seed)
    boots = rng.choice(v, size=(n_boot, len(v)), replace=True).mean(axis=1)
    return v.mean(), np.percentile(boots, 2.5), np.percentile(boots, 97.5)


def load_dose():
    d = pd.read_csv(RES / "published_orb_dose/dose_runs.csv.gz")
    d[["profile", "dose", "arm"]] = d.condition.str.split("|", expand=True)
    d["dose"] = d.dose.astype(float)
    return d


# ------------------------------------------------------------------ RQ3
def fig_repair(slide):
    r = pd.read_csv(RES / "published_orb_repair/repair_runs.csv")
    r = r[r.model == "ORB_default"]
    pm = project_means(r, ["condition"], ("mcc_avg", "gmean_avg"))
    order = ["oracle_imputed", "BSZZ_fp_repaired", "BSZZ_fn_repaired", "BSZZ"]
    labels = ["Reference", "B-SZZ,\nFP removed", "B-SZZ,\nFN restored", "B-SZZ"]
    colours = [GREY, GREEN, ORANGE, RED]
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.8) if not slide else (8.4, 3.0))
    for ax, metric, title in zip(axes, ["mcc_avg", "gmean_avg"], ["(a) MCC", "(b) G-mean"]):
        piv = pm[metric].unstack()
        stats = [mean_ci(piv[c]) for c in order]
        x = np.arange(len(order))
        ax.bar(x, [s[0] for s in stats], color=colours, width=0.62)
        ax.errorbar(x, [s[0] for s in stats],
                    yerr=[[s[0] - s[1] for s in stats], [s[2] - s[0] for s in stats]],
                    fmt="none", ecolor="k", capsize=3, lw=0.9)
        for xi, s in zip(x, stats):
            ax.text(xi, s[2] + (0.003 if metric == "mcc_avg" else 0.01), f"{s[0]:.3f}", ha="center",
                    va="bottom", fontsize=7.5 if not slide else 8.5)
        ax.set_xticks(x, labels, fontsize=7 if not slide else 8)
        ax.set_title(title)
        ax.set_ylim(0, max(s[2] for s in stats) * 1.2)
        ax.grid(axis="x", visible=False)
    axes[0].set_ylabel("Time-averaged value")
    fig.tight_layout()
    save(fig, "fig_repair" if not slide else "repair", slide)


def fig_dose(d, slide):
    arms = [("none", "No delay"), ("uniform", "Fixed 90-day delay"), ("real", "Realistic delay")]
    sub = d[d.model == "ORB_default_instrumented"]
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.7), sharey=True)
    for ax, (arm, title) in zip(axes, arms):
        pm = project_means(sub[sub.arm == arm], ["profile", "dose"]).groupby(["profile", "dose"]).mean().mcc_avg
        for p in PROFILES:
            s = pm.loc[p]
            ax.plot(s.index, s.values, marker="o", ms=3, lw=1.3, color=PROFILE_COLOUR[p], label=PROFILE_NAME[p])
        ax.axhline(0, color="k", lw=0.6)
        ax.set_title(title)
        ax.set_xlabel("Fraction of labels flipped")
    axes[0].set_ylabel("Mean MCC (time-averaged)")
    axes[0].legend(frameon=False, fontsize=7, loc="lower left")
    fig.tight_layout()
    save(fig, "fig_dose", slide)


def fig_weight(d, slide):
    sub = d[(d.model == "ORB_default_instrumented") & (d.arm == "uniform")]
    c = project_means(sub, ["profile", "dose"], ("mean_positive_weight", "n_pos_noisy")) \
        .groupby(["profile", "dose"]).mean()
    if slide:
        fig, ax = plt.subplots(figsize=(4.6, 3.0))
        axes = [None, ax]
    else:
        fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.8))
    for p in PROFILES:
        s = c.loc[p]
        kw = dict(marker="o", ms=3.5, lw=1.3, color=PROFILE_COLOUR[p], label=PROFILE_NAME[p])
        if axes[0] is not None:
            axes[0].plot(s.index, s.mean_positive_weight, **kw)
        axes[1].plot(s.n_pos_noisy, s.mean_positive_weight, **kw)
    ylabel = "Mean training weight\nof defect labels"
    if axes[0] is not None:
        axes[0].set_xlabel("Fraction of labels flipped")
        axes[0].set_ylabel(ylabel)
        axes[0].set_title("(a) Against the noise level")
        axes[1].set_title("(b) Against the number of defect labels")
    else:
        axes[1].set_ylabel(ylabel)
    axes[1].set_xlabel("Defect labels delivered per project")
    axes[1].legend(frameon=False, fontsize=7.5 if not slide else 8.5)
    fig.tight_layout()
    save(fig, "fig_weight" if not slide else "weight", slide)


# ------------------------------------------------------------------ RQ4
def fig_models(slide):
    r = pd.read_csv(RES / "published_orb_nstest/nstest_runs.csv")
    pm = project_means(r, ["condition", "model"], ("mcc_avg", "gmean_avg")).groupby(["condition", "model"]).mean()
    conds = ["oracle"] + VARIANTS
    models = ["ORB_tuned", "ORB_L", "NAORB", "NAORB_S"]
    fig, axes = plt.subplots(2, 1, figsize=(7.0, 4.6) if not slide else (8.4, 4.4), sharex=True)
    x = np.arange(len(conds))
    w = 0.2
    for ax, metric, ylabel in zip(axes, ["mcc_avg", "gmean_avg"], ["MCC", "G-mean"]):
        for i, m in enumerate(models):
            ax.bar(x + (i - 1.5) * w, [pm.loc[(c, m), metric] for c in conds], w,
                   color=MODEL_COLOUR[m], label=MODEL_NAME[m])
        ax.set_ylabel(f"{ylabel} (time-averaged)")
        ax.grid(axis="x", visible=False)
    axes[1].set_ylim(0.3, 0.58)
    axes[1].set_xticks(x, [NAME[c] for c in conds])
    axes[1].set_xlabel("Training labels")
    axes[0].legend(frameon=False, ncol=4, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout()
    save(fig, "fig_models" if not slide else "models", slide)


def fig_paired(slide):
    r = pd.read_csv(RES / "published_orb_nstest/nstest_runs.csv")
    r = r[r.condition.isin(VARIANTS)]
    pm = project_means(r, ["model"], ("mcc_avg", "gmean_avg"))
    fig, axes = plt.subplots(1, 2, figsize=(6.4, 3.1))
    for ax, metric, title in zip(axes, ["mcc_avg", "gmean_avg"], ["(a) MCC", "(b) G-mean"]):
        piv = pm[metric].unstack()
        lo = min(piv.NAORB_S.min(), piv.ORB_tuned.min(), piv.ORB_L.min()) - 0.02
        hi = max(piv.NAORB_S.max(), piv.ORB_tuned.max(), piv.ORB_L.max()) + 0.02
        ax.plot([lo, hi], [lo, hi], color="k", lw=0.7, ls="--")
        ax.scatter(piv.ORB_tuned, piv.NAORB_S, s=22, color=NAVY, zorder=3, label="Against ORB (tuned)")
        ax.scatter(piv.ORB_L, piv.NAORB_S, s=22, marker="^", color=GREEN, zorder=3, label="Against ORB-L")
        ax.set_xlim(lo, hi)
        ax.set_ylim(lo, hi)
        ax.set_xlabel("Other model")
        ax.set_ylabel("NA-ORB")
        ax.set_title(title)
        ax.set_aspect("equal")
    axes[0].legend(frameon=False, loc="upper left", fontsize=7)
    fig.tight_layout()
    save(fig, "fig_paired", slide)


def fig_gain_noise(slide):
    """Gain over ORB-L for each label source against its noise share (18 test projects)."""
    import json
    rates = json.loads((ROOT / "experiments/published_orb/noise_rates.json").read_text())
    r = pd.read_csv(RES / "published_orb_nstest/nstest_runs.csv")
    pm = project_means(r, ["condition", "model"], ("mcc_avg", "gmean_avg"))
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.9) if not slide else (8.4, 3.1))
    for ax, metric, title in zip(axes, ["mcc_avg", "gmean_avg"], ["(a) MCC", "(b) G-mean"]):
        for model, marker, dx in (("NAORB_S", "o", -0.006), ("NAORB_S_control", "s", 0.006)):
            xs, ms, los, his = [], [], [], []
            for c in ["oracle"] + VARIANTS:
                gain = (pm.xs((c, model), level=["condition", "model"])[metric]
                        - pm.xs((c, "ORB_L"), level=["condition", "model"])[metric])
                m, lo, hi = mean_ci(gain.to_numpy())
                xs.append(rates[c]["rp"] + rates[c]["rm"] + dx)
                ms.append(m)
                los.append(m - lo)
                his.append(hi - m)
            ax.errorbar(xs, ms, yerr=[los, his], fmt=marker, ms=4, lw=1, capsize=2,
                        color=MODEL_COLOUR[model], label=MODEL_NAME[model])
        for c in VARIANTS:
            ax.annotate(NAME[c], (rates[c]["rp"] + rates[c]["rm"], ax.get_ylim()[0]), fontsize=6.5,
                        ha="center", va="bottom", rotation=90, color="0.35")
        ax.axhline(0, color="k", lw=0.6)
        ax.set_xlabel("Noise share of the training labels ($r_+ + r_-$)")
        ax.set_title(title)
    axes[0].set_ylabel("Gain over ORB-L")
    axes[0].legend(frameon=False, loc="upper left", fontsize=7 if not slide else 8)
    fig.tight_layout()
    save(fig, "fig_gain_noise" if not slide else "gain_noise", slide)


def fig_ns_dose(slide):
    d = pd.read_csv(RES / "published_orb_nsdose/nsdose_runs.csv")
    d[["profile", "dose", "arm"]] = d.condition.str.split("|", expand=True)
    d["dose"] = d.dose.astype(float)
    pm = project_means(d, ["model", "profile", "dose"]).mcc_avg.groupby(["model", "profile", "dose"]).mean()
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.8) if not slide else (8.4, 3.0))
    for p in NS_PROFILE_NAME:
        a = pm.loc["NAORB_S", p] - pm.loc["ORB_L", p]
        b = pm.loc["ORB_L", p] - pm.loc["ORB_tuned", p]
        axes[0].plot(a.index, a.values, marker="o", ms=3, lw=1.3, color=NS_PROFILE_COLOUR[p], label=NS_PROFILE_NAME[p])
        axes[1].plot(b.index, b.values, marker="o", ms=3, lw=1.3, color=NS_PROFILE_COLOUR[p], label=NS_PROFILE_NAME[p])
    for ax in axes:
        ax.axhline(0, color="k", lw=0.6)
        ax.set_xlabel("Fraction of labels flipped")
    axes[0].set_ylabel("Difference in MCC")
    axes[0].set_title("(a) NA-ORB minus ORB-L")
    axes[1].set_title("(b) ORB-L minus ORB (tuned)")
    axes[0].legend(frameon=False, fontsize=7 if not slide else 8)
    fig.tight_layout()
    save(fig, "fig_ns_dose" if not slide else "ns_dose", slide)


def fig_authors(slide):
    r = pd.read_csv(RES / "published_orb_authors/authors_runs.csv")
    pm = project_means(r, ["model"], ("mcc_avg", "gmean_avg"))
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.9) if not slide else (8.4, 3.0))
    models = ["ORB_default", "ORB_tuned", "NAORB"]
    colour = {"ORB_default": GREY, "ORB_tuned": NAVY, "NAORB": ORANGE}
    for ax, metric, title in zip(axes, ["mcc_avg", "gmean_avg"], ["(a) MCC", "(b) G-mean"]):
        piv = pm[metric].unstack()
        order = piv.NAORB.sort_values().index
        y = np.arange(len(order))
        h = 0.27
        for i, m in enumerate(models):
            ax.barh(y + (i - 1) * h, piv.loc[order, m], h, color=colour[m], label=MODEL_NAME[m])
        ax.set_yticks(y, [p.capitalize() if p != "npm" else "NPM" for p in order], fontsize=7 if not slide else 8)
        ax.set_title(title)
        ax.grid(axis="y", visible=False)
    axes[0].legend(frameon=False, loc="lower right", fontsize=7 if not slide else 8)
    fig.tight_layout()
    save(fig, "fig_authors" if not slide else "authors", slide)


if __name__ == "__main__":
    d = load_dose()
    plt.rcParams.update(REPORT_STYLE)
    fig_repair(False)
    fig_dose(d, False)
    fig_weight(d, False)
    fig_models(False)
    fig_paired(False)
    fig_gain_noise(False)
    fig_ns_dose(False)
    fig_authors(False)
    plt.rcParams.update(SLIDE_STYLE)
    fig_repair(True)
    fig_weight(d, True)
    fig_models(True)
    fig_gain_noise(True)
    fig_ns_dose(True)
    fig_authors(True)

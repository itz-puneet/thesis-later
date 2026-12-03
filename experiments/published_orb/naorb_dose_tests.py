"""Injected-noise contrasts for NA-ORB (ORB-L with damping) on the 18 test projects.

Exploratory analysis of the existing noise-injection run (run 46854098688,
results/published_orb_dose/dose_runs.csv.gz); no model is run again.

Regime: realistic label delay. Unit: project; seeds and the six doses are
averaged within a project. For each of the four noise profiles three
contrasts are tested on time-averaged MCC and G-mean with paired Wilcoxon
tests and Hodges-Lehmann estimates; Holm correction within each contrast
(8 tests). "trend" is the median over projects of the Spearman correlation
between the dose and the difference.

    NAORB - ORB_tuned       the whole model
    damping                 NAORB - NAORB_log_only (ORB-L)
    log                     NAORB_log_only - ORB_tuned

Run from the repository root:
    python experiments/published_orb/naorb_dose_tests.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from codebase.evaluation.metrics import paired_effect  # noqa: E402
from experiments.run_phase2_impact import _holm  # noqa: E402

TUNING = ["commons-scxml", "opennlp", "commons-math"]
PROFILES = ["fp_heavy", "mid", "fn_heavy", "symmetric"]
CONTRASTS = [("NAORB-ORB_tuned", "NAORB", "ORB_tuned"),
             ("damping", "NAORB", "NAORB_log_only"),
             ("log", "NAORB_log_only", "ORB_tuned")]


def main():
    d = pd.read_csv(ROOT / "results/published_orb_dose/dose_runs.csv.gz")
    d[["profile", "dose", "arm"]] = d.condition.str.split("|", expand=True)
    d["dose"] = d.dose.astype(float)
    d = d[(d.arm == "real") & ~d.project.isin(TUNING)].copy()
    d["model"] = d.model.str.replace("_instrumented", "", regex=False)
    pm = d.groupby(["model", "profile", "project", "dose"])[["mcc_avg", "gmean_avg"]].mean()

    rows = []
    for profile in PROFILES:
        for name, a, b in CONTRASTS:
            for metric in ("mcc_avg", "gmean_avg"):
                A, B = pm.loc[(a, profile)][metric], pm.loc[(b, profile)][metric]
                diff = A - B
                x = A.groupby("project").mean()
                y = B.groupby("project").mean().loc[x.index]
                e = paired_effect(x.to_numpy(), y.to_numpy())
                trend = np.median([spearmanr(g.index.get_level_values("dose"), g.values)[0]
                                   for _, g in diff.groupby("project")])
                by_dose = diff.groupby("dose").mean()
                rows.append(dict(profile=profile, contrast=name, metric=metric, n=len(x),
                                 mean=float((x - y).mean()), hl=e["hodges_lehmann"],
                                 lo=e["ci_low"], hi=e["ci_high"], better=int((x > y).sum()),
                                 p=e["p_value"], trend_rho=float(trend),
                                 diff_dose_005=float(by_dose.iloc[0]), diff_dose_030=float(by_dose.iloc[-1])))
    t = pd.DataFrame(rows)
    t["p_holm"] = np.nan
    for name, _, _ in CONTRASTS:
        m = t.contrast == name
        t.loc[m, "p_holm"] = _holm(t.loc[m, "p"].to_numpy())
    out = ROOT / "results/published_orb_dose/naorb_dose_tests.csv"
    t.to_csv(out, index=False)
    print(t.round(3).to_string())
    print("wrote", out.relative_to(ROOT))


if __name__ == "__main__":
    main()

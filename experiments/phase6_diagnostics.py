"""Phase 6 diagnostics: what NA(new) does, and a control for label leakage.

Exploratory, on the 18 reporting projects. Written after the registered tests.

  Permutation control  Training labels are shuffled within a project and the
                       predictions are scored against the reference labels. A
                       learner that receives no future label information should
                       score near zero.
  Behaviour            On each SZZ source: share of commits flagged, precision
                       and recall against the reference, the oversampling rate
                       on positives, and how often rescue fires. A rescued
                       commit is counted as correct if the reference labels it
                       defect-introducing; the comparison is the same share
                       among the clean-labelled arrivals that were not rescued.
  Real-label contrasts NA(damp), OOB and ORB compared on real SZZ labels, with
                       the paired statistics of the other phases and Holm over
                       all the contrasts. Phase 5 made these comparisons only on
                       injected noise.

Outputs (results/phase6/): phase6_permutation.csv, phase6_behaviour.csv,
phase6_real_label_contrasts.csv

Usage:
  python -m experiments.phase6_diagnostics
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BASE_DIR))

from codebase.config import ORB_CONFIG, RANDOM_SEEDS, SZZ_VARIANTS
from codebase.data.loader import load_or_build_dataset, get_all_projects, get_project_dataset
from codebase.evaluation.metrics import paired_effect
from codebase.evaluation.regimes import prequential_latency
from codebase.online.noise_aware_orb import NoiseAwareORB
from codebase.online.orb import ORB
from experiments.run_phase2_impact import _holm
from experiments.run_phase4_na_orb import HELD_OUT_PROJECTS

OUT = BASE_DIR / "results" / "phase6"
NEW = dict(use_damp=True, damp_scope="all", use_rescue=True, lambda_cap=20.0)


class Recorder:
    """Passes calls to a model and keeps what the evaluation loop does not return."""
    accepts_sample_id = True

    def __init__(self, model, y_ref: np.ndarray):
        self.model, self.y_ref = model, y_ref
        self.i = 0
        self.tp = self.flagged = 0
        self.rescued = self.rescued_true = self.not_rescued = self.not_rescued_true = 0

    def predict_one(self, x):
        pred = self.model.predict_one(x)
        self.flagged += pred
        self.tp += pred * int(self.y_ref[self.i])
        self.i += 1
        return pred

    def learn_one(self, x, label, sample_id):
        self.model.learn_one(x, label)
        if label == 0 and hasattr(self.model, "na_trace"):
            if self.model.na_trace[-1]["rescued"]:
                self.rescued += 1
                self.rescued_true += int(self.y_ref[sample_id])
            else:
                self.not_rescued += 1
                self.not_rescued_true += int(self.y_ref[sample_id])


def permutation(df_all, projects) -> pd.DataFrame:
    rows = []
    for project in projects:
        d = get_project_dataset(project, df_all).copy()
        for seed in RANDOM_SEEDS[:5]:
            d["label_perm"] = np.random.default_rng(seed).permutation(d["label_BSZZ"].to_numpy())
            for name, model in [("ORB", ORB(seed=seed, **ORB_CONFIG)),
                                ("NA(new)", NoiseAwareORB(seed=seed, **NEW, **ORB_CONFIG))]:
                r = prequential_latency(model, d, "label_perm", eval_label_col="label_oracle",
                                        latency_mode="uniform")
                rows.append(dict(project=project, seed=seed, model=name, mcc_avg=r["mcc_avg"]))
    return pd.DataFrame(rows)


def behaviour(df_all, projects) -> pd.DataFrame:
    rows = []
    for project in projects:
        print(f">>> {project}", flush=True)
        d = get_project_dataset(project, df_all)
        y_ref = d.sort_values("author_ts").reset_index(drop=True)["label_oracle"].to_numpy(dtype=int)
        for v in SZZ_VARIANTS:
            for seed in RANDOM_SEEDS[:3]:
                for name, model in [("ORB", ORB(seed=seed, **ORB_CONFIG)),
                                    ("NA(new)", NoiseAwareORB(seed=seed, **NEW, **ORB_CONFIG))]:
                    rec = Recorder(model, y_ref)
                    prequential_latency(rec, d, f"label_{v}", eval_label_col="label_oracle",
                                        latency_mode="real", fix_ts_col=f"fix_ts_{v}")
                    trace = getattr(model, "na_trace", None) or model.trace
                    lam = [t["lam"] for t in trace if t.get("y_eff", t["y"]) == 1]
                    rows.append(dict(project=project, variant=v, seed=seed, model=name,
                                     n=rec.i, flagged=rec.flagged, tp=rec.tp, positives=int(y_ref.sum()),
                                     lam_pos_mean=float(np.mean(lam)) if lam else np.nan,
                                     lam_pos_max=float(np.max(lam)) if lam else np.nan,
                                     rescued=rec.rescued, rescued_true=rec.rescued_true,
                                     not_rescued=rec.not_rescued, not_rescued_true=rec.not_rescued_true))
    return pd.DataFrame(rows)


def real_label_contrasts() -> pd.DataFrame:
    res = pd.read_csv(OUT / "phase6_results.csv")
    per = res.groupby(["project", "condition", "model"])["mcc_avg"].mean().unstack()
    views = {"pooled_szz": per.loc[(slice(None), list(SZZ_VARIANTS)), :].groupby("project").mean()}
    views.update({c: per.xs(c, level="condition") for c in [*SZZ_VARIANTS, "oracle"]})
    rows = []
    for a, b in [("NA(damp)", "OOB"), ("OOB", "ORB"), ("NA(damp)", "ORB")]:
        for view, f in views.items():
            e = paired_effect(f[a].to_numpy(), f[b].to_numpy())
            rows.append(dict(view=view, model_a=a, model_b=b, mean_a=float(f[a].mean()),
                             mean_b=float(f[b].mean()), hodges_lehmann=e["hodges_lehmann"],
                             ci_low=e["ci_low"], ci_high=e["ci_high"],
                             n_favouring_a=int((f[a] > f[b]).sum()), p=e["p_value"]))
    out = pd.DataFrame(rows)
    out["p_holm"] = _holm(out["p"].to_numpy())
    return out


if __name__ == "__main__":
    df_all = load_or_build_dataset()
    projects = [p for p in get_all_projects(df_all) if p not in HELD_OUT_PROJECTS]
    assert len(projects) == 18, projects
    permutation(df_all, projects).to_csv(OUT / "phase6_permutation.csv", index=False)
    behaviour(df_all, projects).to_csv(OUT / "phase6_behaviour.csv", index=False)
    real_label_contrasts().to_csv(OUT / "phase6_real_label_contrasts.csv", index=False)

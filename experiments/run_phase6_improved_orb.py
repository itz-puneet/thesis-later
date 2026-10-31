"""Phase 6: an improved noise-aware ORB, tuned on held-out projects and then tested.

REGISTERED BEFORE ANY PHASE 6 RUN ON THE REPORTING PROJECTS. The commit that
introduces this file contains no results. The tuning output is committed next,
and the test run follows it, so the history timestamps the order.

WHY THIS PHASE EXISTS
  Phase 4 found that NA(damp) has the highest mean mcc_avg on real SZZ labels,
  and Phase 3 measured the oversampling rate as the amplifier of wrong labels.
  NA(damp) only damps the boost: a suspicious positive keeps the plain OOB rate,
  and that rate is largest when positives are scarce. Rescue helped most on
  L-SZZ, where damping helped least, and the two were never run together.

THE LIMIT OF THIS DESIGN
  The 18 reporting projects were already seen in Phases 4 and 5, and NA(damp)
  is known to do well on them. No unseen project with reference labels exists.
  Tuning on held-out projects protects against fitting the configuration, but
  the choice of what to try was informed by the earlier results. A positive
  result here is therefore weaker than a test on new projects, and has to be
  reported that way.

CANDIDATES (all use confidence damping)
  damp_scope : boost, all     what the confidence scales
  rescue     : off, on        clean labels the ensemble confidently contradicts
                              are trained as low-weight positives
  lambda_cap : none, 10, 20   upper limit on the oversampling rate
  boost/off/none is the existing NA(damp), so it can be selected. If it is,
  Phase 6 has found nothing better than NA(damp), and C1 is not run.

SELECTION RULE, declared before the sweep runs (held-out projects only)
  1. ND gate first: mean mcc_avg on label_oracle within 0.02 of plain ORB.
  2. Maximise the mean gain over ORB across the six SZZ variants.
  3. A candidate with fewer active components wins if it is within 0.001 of the
     best gain.

REGISTERED TESTS (18 reporting projects, mcc_avg, Holm over the whole family)
  P1      NA(new) > ORB, per-project mean over the six SZZ variants. Primary.
  S1-S6   NA(new) > ORB on each SZZ variant.
  C1      NA(new) > NA(damp), pooled as in P1.
  C2      NA(new) > OOB, pooled as in P1.
  ND      Non-inferiority to ORB on label_oracle, margin 0.02, one-sided.
  All but ND are project-paired Wilcoxon tests with Hodges-Lehmann estimates
  and bootstrap intervals. gmean_avg and terminal mcc are recorded as secondary.

ABLATION (added after the test stage, exploratory)
  Which components produce the gain of NA(new)? This was written after the
  registered tests were seen, so nothing here confirms anything. The 12 models
  cross damping (off, boost, all), rescue (off, on) and the cap (none, 20) on
  the 18 reporting projects. Each component is compared by removing it from
  NA(new) and by adding it alone to ORB, pooled over the six SZZ variants and
  on label_oracle, with Holm over all these comparisons.

Outputs (results/phase6/): phase6_tuning.csv, phase6_tuning_summary.csv,
phase6_frozen_config.json, phase6_results.csv, phase6_tests.csv,
phase6_ablation.csv, phase6_ablation_tests.csv

Usage:
  python -m experiments.run_phase6_improved_orb tune --fast
  python -m experiments.run_phase6_improved_orb tune
  python -m experiments.run_phase6_improved_orb test
  python -m experiments.run_phase6_improved_orb ablation
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BASE_DIR))

from codebase.config import ORB_CONFIG, RANDOM_SEEDS, SZZ_VARIANTS
from codebase.data.loader import load_or_build_dataset, get_all_projects, get_project_dataset
from codebase.evaluation.metrics import paired_effect
from codebase.evaluation.regimes import prequential_latency
from codebase.online.noise_aware_orb import NoiseAwareORB
from codebase.online.orb import OOB, ORB
from experiments.run_phase2_impact import _holm
from experiments.run_phase4_na_orb import HELD_OUT_PROJECTS

OUT = BASE_DIR / "results" / "phase6"
OUT.mkdir(parents=True, exist_ok=True)
FROZEN = OUT / "phase6_frozen_config.json"

ND_MARGIN = 0.02
TIE_MARGIN = 0.001
NEW, DAMP = "NA(new)", "NA(damp)"
GRID = [dict(damp_scope=s, use_rescue=r, lambda_cap=c)
        for s, r, c in itertools.product(("boost", "all"), (False, True), (None, 10.0, 20.0))]


def conditions() -> list[tuple]:
    return ([("oracle", "label_oracle", "fix_ts")]
            + [(v, f"label_{v}", f"fix_ts_{v}") for v in SZZ_VARIANTS])


def na_model(seed: int, cfg: dict) -> NoiseAwareORB:
    return NoiseAwareORB(seed=seed, use_damp=True, **cfg, **ORB_CONFIG)


def baselines(seed: int) -> dict:
    return {"OOB": OOB(n_estimators=ORB_CONFIG.get("n_estimators", 20), seed=seed),
            "ORB": ORB(seed=seed, **ORB_CONFIG)}


def complexity(cfg: dict) -> int:
    return (cfg["damp_scope"] != "boost") + bool(cfg["use_rescue"]) + (cfg["lambda_cap"] is not None)


def cfg_name(cfg: dict) -> str:
    return f"{cfg['damp_scope']}|rescue={cfg['use_rescue']}|cap={cfg['lambda_cap']}"


def run_one(model, frame, label_col, fix_ts_col) -> dict:
    try:
        r = prequential_latency(model, frame, label_col, eval_label_col="label_oracle",
                                latency_mode="real", fix_ts_col=fix_ts_col)
    except ValueError:      # sparse fix_ts (oracle arm on some projects)
        r = prequential_latency(model, frame, label_col, eval_label_col="label_oracle",
                                latency_mode="uniform")
    return {k: r[k] for k in ("mcc_avg", "gmean_avg", "mcc", "gmean")}


def select(res: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Apply the declared selection rule to the tuning runs."""
    base = res[res.config == "ORB"].groupby("condition")["mcc_avg"].mean()
    rows = []
    for cfg in GRID:
        sub = res[res.config == cfg_name(cfg)].groupby("condition")["mcc_avg"].mean()
        if sub.empty:
            continue
        gain = sub - base
        szz = [v for v in SZZ_VARIANTS if v in gain.index]
        rows.append(dict(config=cfg_name(cfg), complexity=complexity(cfg),
                         gain_oracle=float(gain["oracle"]), gain_szz=float(gain[szz].mean()),
                         **{f"gain_{v}": float(gain[v]) for v in szz}))
    summary = pd.DataFrame(rows)
    summary["nd_pass"] = summary.gain_oracle >= -ND_MARGIN
    pool = summary[summary.nd_pass]
    if pool.empty:
        return summary, {}
    near = pool[pool.gain_szz >= pool.gain_szz.max() - TIE_MARGIN]
    best = near.sort_values(["complexity", "gain_szz"], ascending=[True, False]).iloc[0]
    cfg = next(c for c in GRID if cfg_name(c) == best.config)
    return summary, dict(**cfg, config=best.config, held_out_projects=list(HELD_OUT_PROJECTS),
                         n_eligible=int(len(pool)), n_candidates=int(len(summary)))


def tune(fast: bool) -> None:
    df_all = load_or_build_dataset()
    projects = HELD_OUT_PROJECTS[:1] if fast else HELD_OUT_PROJECTS
    seeds = RANDOM_SEEDS[:1] if fast else RANDOM_SEEDS
    rows = []
    for project in projects:
        dfp = get_project_dataset(project, df_all)
        print(f">>> {project} ({len(dfp)} commits)", flush=True)
        for (cond, label_col, ftcol), seed in itertools.product(conditions(), seeds):
            r = run_one(ORB(seed=seed, **ORB_CONFIG), dfp, label_col, ftcol)
            rows.append(dict(project=project, condition=cond, seed=seed, config="ORB", **r))
            for cfg in GRID:
                r = run_one(na_model(seed, cfg), dfp, label_col, ftcol)
                rows.append(dict(project=project, condition=cond, seed=seed,
                                 config=cfg_name(cfg), **r))
        pd.DataFrame(rows).to_csv(OUT / "phase6_tuning.csv", index=False)
    summary, frozen = select(pd.DataFrame(rows))
    summary.to_csv(OUT / "phase6_tuning_summary.csv", index=False)
    print(summary.round(4).to_string(index=False))
    if fast:
        print("--fast: no configuration frozen")
        return
    if not frozen:
        raise SystemExit("no configuration passed the ND gate")
    FROZEN.write_text(json.dumps(frozen, indent=2) + "\n")
    print("frozen:", frozen)


def analyse(res: pd.DataFrame, frozen_is_damp: bool) -> pd.DataFrame:
    """The registered tests. Held-out projects must already be excluded."""
    szz = [v for v in SZZ_VARIANTS if v in set(res.condition)]
    per = res.groupby(["project", "condition", "model"])["mcc_avg"].mean().unstack()
    pooled = per.loc[(slice(None), szz), :].groupby("project").mean()

    def row(tag, frame, a, b):
        e = paired_effect(frame[a].to_numpy(), frame[b].to_numpy())
        return dict(test=tag, model_a=a, model_b=b, n_projects=len(frame),
                    mean_a=float(frame[a].mean()), mean_b=float(frame[b].mean()),
                    hodges_lehmann=e["hodges_lehmann"], ci_low=e["ci_low"], ci_high=e["ci_high"],
                    rank_biserial=e["rank_biserial"], n_favouring_a=int((frame[a] > frame[b]).sum()),
                    p=e["p_value"])

    tests = [row("P1_pooled_vs_ORB", pooled, NEW, "ORB")]
    tests += [row(f"S_{v}_vs_ORB", per.xs(v, level="condition"), NEW, "ORB") for v in szz]
    if not frozen_is_damp:
        tests.append(row("C1_pooled_vs_damp", pooled, NEW, DAMP))
    tests.append(row("C2_pooled_vs_OOB", pooled, NEW, "OOB"))

    oracle = per.xs("oracle", level="condition")
    d = (oracle[NEW] - oracle["ORB"]).to_numpy()
    nd = row("ND_noninferior_oracle", oracle, NEW, "ORB")
    nd["p"] = float(wilcoxon(d + ND_MARGIN, alternative="greater").pvalue)
    tests.append(nd)

    out = pd.DataFrame(tests)
    out["p_holm"] = _holm(out["p"].to_numpy())
    return out


def test(fast: bool) -> None:
    if not FROZEN.exists():
        raise SystemExit("run the tuning stage and commit its frozen configuration first")
    frozen = json.loads(FROZEN.read_text())
    cfg = {k: frozen[k] for k in ("damp_scope", "use_rescue", "lambda_cap")}
    frozen_is_damp = complexity(cfg) == 0
    df_all = load_or_build_dataset()
    projects = [p for p in get_all_projects(df_all) if p not in HELD_OUT_PROJECTS]
    assert len(projects) == 18, projects
    seeds = RANDOM_SEEDS[:1] if fast else RANDOM_SEEDS
    if fast:
        projects = projects[:2]

    rows = []
    for project in projects:
        print(f">>> {project}", flush=True)
        dfp = get_project_dataset(project, df_all)
        for (cond, label_col, ftcol), seed in itertools.product(conditions(), seeds):
            models = baselines(seed)
            models[DAMP] = na_model(seed, dict(damp_scope="boost", use_rescue=False, lambda_cap=None))
            if not frozen_is_damp:
                models[NEW] = na_model(seed, cfg)
            for name, model in models.items():
                rows.append(dict(project=project, seed=seed, condition=cond, model=name,
                                 **run_one(model, dfp, label_col, ftcol)))
        pd.DataFrame(rows).to_csv(OUT / "phase6_results.csv", index=False)

    res = pd.DataFrame(rows)
    if frozen_is_damp:
        res = pd.concat([res, res[res.model == DAMP].assign(model=NEW)], ignore_index=True)
    if fast:
        print("--fast: pipeline check only, no tests computed")
        return
    tests = analyse(res, frozen_is_damp)
    tests.to_csv(OUT / "phase6_tests.csv", index=False)
    print(tests.round(4).to_string(index=False))
    print(res.groupby(["condition", "model"])[["mcc_avg", "gmean_avg"]].mean().round(4).to_string())


def ablation_cfg(damp: str, rescue: bool, cap: float | None) -> dict:
    return dict(use_damp=damp != "off", damp_scope="boost" if damp == "off" else damp,
                use_rescue=rescue, lambda_cap=cap)


def ablation_name(damp: str, rescue: bool, cap: float | None) -> str:
    return f"damp={damp}|rescue={rescue}|cap={cap}"


def analyse_ablation(res: pd.DataFrame) -> pd.DataFrame:
    szz = [v for v in SZZ_VARIANTS if v in set(res.condition)]
    per = res.groupby(["project", "condition", "model"])["mcc_avg"].mean().unstack()
    views = {"szz": per.loc[(slice(None), szz), :].groupby("project").mean(),
             "oracle": per.xs("oracle", level="condition")}
    new = ablation_name("all", True, 20.0)
    orb = ablation_name("off", False, None)
    pairs = [("remove_rescue", new, ablation_name("all", False, 20.0)),
             ("remove_cap", new, ablation_name("all", True, None)),
             ("all_to_boost", new, ablation_name("boost", True, 20.0)),
             ("remove_damping", new, ablation_name("off", True, 20.0)),
             ("add_rescue_to_ORB", ablation_name("off", True, None), orb),
             ("add_cap_to_ORB", ablation_name("off", False, 20.0), orb),
             ("add_boost_damping_to_ORB", ablation_name("boost", False, None), orb),
             ("add_all_damping_to_ORB", ablation_name("all", False, None), orb)]
    rows = []
    for view, frame in views.items():
        for tag, a, b in pairs:
            e = paired_effect(frame[a].to_numpy(), frame[b].to_numpy())
            rows.append(dict(view=view, comparison=tag, model_a=a, model_b=b, n_projects=len(frame),
                             mean_a=float(frame[a].mean()), mean_b=float(frame[b].mean()),
                             hodges_lehmann=e["hodges_lehmann"], ci_low=e["ci_low"], ci_high=e["ci_high"],
                             rank_biserial=e["rank_biserial"],
                             n_favouring_a=int((frame[a] > frame[b]).sum()), p=e["p_value"]))
    out = pd.DataFrame(rows)
    out["p_holm"] = _holm(out["p"].to_numpy())
    return out


def ablation(fast: bool) -> None:
    df_all = load_or_build_dataset()
    projects = [p for p in get_all_projects(df_all) if p not in HELD_OUT_PROJECTS]
    assert len(projects) == 18, projects
    seeds = RANDOM_SEEDS[:1] if fast else RANDOM_SEEDS
    if fast:
        projects = projects[:2]
    grid = list(itertools.product(("off", "boost", "all"), (False, True), (None, 20.0)))
    rows = []
    for project in projects:
        print(f">>> {project}", flush=True)
        dfp = get_project_dataset(project, df_all)
        for (cond, label_col, ftcol), seed in itertools.product(conditions(), seeds):
            for d, r, c in grid:
                model = (ORB(seed=seed, **ORB_CONFIG) if (d, r, c) == ("off", False, None)
                         else NoiseAwareORB(seed=seed, **ablation_cfg(d, r, c), **ORB_CONFIG))
                rows.append(dict(project=project, seed=seed, condition=cond,
                                 model=ablation_name(d, r, c),
                                 **run_one(model, dfp, label_col, ftcol)))
        pd.DataFrame(rows).to_csv(OUT / "phase6_ablation.csv", index=False)
    if fast:
        print("--fast: pipeline check only, no tests computed")
        return
    tests = analyse_ablation(pd.DataFrame(rows))
    tests.to_csv(OUT / "phase6_ablation_tests.csv", index=False)
    print(tests.drop(columns=["model_a", "model_b"]).round(4).to_string(index=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["tune", "test", "ablation"])
    ap.add_argument("--fast", action="store_true")
    a = ap.parse_args()
    {"tune": tune, "test": test, "ablation": ablation}[a.stage](a.fast)

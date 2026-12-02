"""Phase 3 repair experiment with Cabral et al.'s published ORB (V1.1).

Same four label conditions, imputation, seeds, 21 projects and reference scoring
as `run_phase3_noise.repair_experiment`; only the learner changes. The Python
re-implementation is run alongside as a parity anchor: its results must equal
the committed `results/phase3/phase3_repair.csv`, which checks that this runner
builds the same labels and arrival times as Phase 3.

The published learner exposes no oversampling trace through the bridge, so the
mechanism instrumentation of Phase 3 is not repeated here.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import time
import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

from codebase.config import ORB_CONFIG, RANDOM_SEEDS
from codebase.evaluation.metrics import paired_effect
from codebase.noise.injection import impute_fix_ts
from codebase.online.orb import ORB
from experiments.run_phase2_impact import _holm
from experiments.published_orb.compare import (
    ROOT, events, java_classpath, java_predictions, python_predictions, score)

MODELS = ('published_ORB_V1.1', 'adapted_ORB')
CONDITIONS = ('BSZZ', 'BSZZ_fp_repaired', 'BSZZ_fn_repaired', 'oracle')
TOST_MARGIN = 0.02  # as registered for the Phase 3 addendum


def conditions(frame):
    o = frame.label_oracle.to_numpy(dtype=int)
    b = frame.label_BSZZ.to_numpy(dtype=int)
    return {
        'BSZZ': (b, 'fix_ts_BSZZ'),
        'BSZZ_fp_repaired': (np.where((b == 1) & (o == 0), 0, b), 'fix_ts_BSZZ'),
        'BSZZ_fn_repaired': (np.where((b == 0) & (o == 1), 1, b), None),
        'oracle': (o, None),
    }


def run_project(frame, project, cp, seeds):
    rows = []
    truth = frame.label_oracle.to_numpy(dtype=int)
    for seed in seeds:
        for name, (labels, fixcol) in conditions(frame).items():
            d = frame.copy()
            d['label_cond'] = labels
            if fixcol is None:
                d = impute_fix_ts(d, labels, seed, base_col='fix_ts')
                fixcol = 'fix_ts_noisy'
            stream = list(events(d, 'label_cond', fixcol))
            for model in MODELS:
                start = time.monotonic()
                if model == MODELS[0]:
                    pred = java_predictions(d, stream, cp, seed)
                else:
                    pred = python_predictions(ORB(seed=seed, **ORB_CONFIG), d, stream)
                row = dict(project=project, condition=name, seed=seed, model=model,
                           seconds=time.monotonic() - start, **score(truth, pred))
                rows.append(row)
                print('RESULT_JSON ' + json.dumps(row), flush=True)
    return rows


def tost(d):
    p_lower = wilcoxon(d + TOST_MARGIN, alternative='greater').pvalue
    p_upper = wilcoxon(d - TOST_MARGIN, alternative='less').pvalue
    return float(max(p_lower, p_upper))


def analyse(r, out):
    keys = ['project', 'condition', 'seed', 'model']
    if r.duplicated(keys).any():
        raise ValueError('Duplicate runs')
    if r.project.nunique() != 21 or len(r) != 21 * len(CONDITIONS) * len(RANDOM_SEEDS) * len(MODELS):
        raise ValueError('Incomplete repair grid')
    per = r.groupby(['model', 'project', 'condition']).mcc_avg.mean().unstack()

    # Parity: the Python anchor must reproduce the committed Phase 3 repair results.
    p3 = pd.read_csv(ROOT / 'results/phase3/phase3_repair.csv')
    p3 = p3.groupby(['project', 'condition']).mcc_avg.mean().unstack()
    parity = float(np.abs(per.loc['adapted_ORB'].sort_index() - p3.sort_index()).to_numpy().max())
    print(f'PARITY_JSON {json.dumps(dict(max_abs_diff_vs_phase3=parity))}', flush=True)

    rows = []
    for model in MODELS:
        f = per.loc[model]
        for a, b in [('BSZZ_fp_repaired', 'BSZZ'), ('BSZZ_fn_repaired', 'BSZZ'),
                     ('BSZZ_fn_repaired', 'BSZZ_fp_repaired'), ('oracle', 'BSZZ')]:
            e = paired_effect(f[a].to_numpy(), f[b].to_numpy())
            rows.append(dict(model=model, A=a, B=b, n=21, mean_A=f[a].mean(), mean_B=f[b].mean(),
                             n_favouring_A=int((f[a] > f[b]).sum()), **e))
    tests = pd.DataFrame(rows)
    tests['p_holm'] = np.nan
    for model in MODELS:
        m = tests.model == model
        tests.loc[m, 'p_holm'] = _holm(tests.loc[m, 'p_value'].to_numpy())
    eq = pd.DataFrame([dict(model=m, test='TOST_fn_repair_vs_BSZZ', margin=TOST_MARGIN,
                            p_tost=tost((per.loc[m].BSZZ_fn_repaired - per.loc[m].BSZZ).to_numpy()))
                       for m in MODELS])
    summary = r.groupby(['model', 'project', 'condition'])[['mcc_avg', 'gmean_avg', 'mcc', 'gmean']] \
        .mean().groupby(['model', 'condition']).mean().reset_index()
    for name, frame in [('summary', summary), ('tests', tests), ('tost', eq)]:
        frame.to_csv(out / f'{name}.csv', index=False)
    print(summary.round(4).to_string(index=False))
    print(tests[['model', 'A', 'B', 'mean_A', 'mean_B', 'hodges_lehmann', 'ci_low', 'ci_high',
                 'n_favouring_A', 'p_holm']].round(4).to_string(index=False))
    print(eq.round(4).to_string(index=False))
    for tag, frame in [('SUMMARY_JSON', summary), ('TEST_JSON', tests), ('TOST_JSON', eq)]:
        for row in frame.to_dict(orient='records'):
            print(tag + ' ' + json.dumps(row), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--upstream', type=Path)
    ap.add_argument('--build', type=Path)
    ap.add_argument('--project')
    ap.add_argument('--pilot', action='store_true')
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--analyse', action='store_true')
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    if a.analyse:
        rows = []
        for log in a.out.glob('*.log'):
            for line in log.read_text().splitlines():
                if 'RESULT_JSON ' in line:
                    rows.append(json.loads(line.split('RESULT_JSON ', 1)[1]))
        r = pd.DataFrame(rows)
        r.to_csv(a.out / 'all_runs.csv', index=False)
        analyse(r, a.out)
        return
    if not a.upstream or not a.build or not a.project:
        ap.error('--upstream, --build and --project are required')
    cp = java_classpath(a.upstream.resolve(), a.build.resolve())
    data = pd.read_csv(ROOT / 'data/processed/phase2_commits.csv')
    frame = data[data.project == a.project].sort_values('author_ts').reset_index(drop=True)
    if frame.empty:
        raise ValueError('Unknown project')
    seeds = RANDOM_SEEDS[:1] if a.pilot else RANDOM_SEEDS
    rows = run_project(frame, a.project, cp, seeds)
    pd.DataFrame(rows).to_csv(a.out / 'runs.csv', index=False)
    if a.pilot:
        # The pilot checks parity on its single seed against Phase 3's same seed.
        p3 = pd.read_csv(ROOT / 'results/phase3/phase3_repair.csv')
        p3 = p3[(p3.project == a.project) & (p3.seed == seeds[0])].set_index('condition').mcc_avg
        mine = pd.DataFrame(rows).query("model == 'adapted_ORB'").set_index('condition').mcc_avg
        diff = float(np.abs(mine.sort_index() - p3.sort_index()).max())
        print(f'PILOT_PARITY_JSON {json.dumps(dict(max_abs_diff_vs_phase3=diff))}', flush=True)
        if diff > 1e-9:
            raise ValueError('Python anchor does not reproduce Phase 3 on the pilot seed')


if __name__ == '__main__':
    main()

"""Phase 2 tables with the published ORB in place of the re-implementation.

The batch models' runs (LApredict, JITLine) are taken unchanged from
results/phase2/phase2_results.csv. Every ORB row is replaced by the published
learner at the paper's settings (ORB_default) from the rq2 experiment, and the
unchanged Phase 2 analysis (compute_statistical_tests) is run on the combined
table, so that the corrections over all tests stay consistent. The latency
factorial, the arrival-time imputation check and, once available, the
prequential-summary sensitivity are rebuilt in the formats of Phase 2.

Output: results/published_orb_phase2/
"""
from __future__ import annotations
import json
from pathlib import Path
import sys
import numpy as np
import pandas as pd

from codebase.config import SZZ_VARIANTS
from codebase.evaluation.metrics import paired_effect
from experiments.published_orb.compare import ROOT
from experiments.run_phase2_impact import _holm, compute_statistical_tests

OUT = ROOT / 'results/published_orb_phase2'
MODEL = 'ORB_default'


def orb_rows(rq2):
    rows = []
    for r in rq2[rq2.model == MODEL].itertuples(index=False):
        regime, source = r.condition.split('|')
        if source == 'factorial':
            continue
        base = dict(project=r.project, seed=r.seed, model='ORB', train_label=source)
        if regime == 'preq':
            rows.append(dict(base, eval_mode='oracle', regime='prequential_latency', mcc=r.mcc, gmean=r.gmean,
                             mcc_avg=r.mcc_avg, gmean_avg=r.gmean_avg))
            if source != 'oracle':
                rows.append(dict(base, eval_mode='self', regime='prequential_latency', mcc=r.mcc_self,
                                 gmean=r.gmean_self, mcc_avg=r.mcc_avg_self, gmean_avg=r.gmean_avg_self))
        else:
            rows.append(dict(base, eval_mode='oracle', regime='chronological_online', mcc=r.mcc, gmean=r.gmean,
                             mcc_avg=np.nan, gmean_avg=np.nan))
            if source != 'oracle':
                rows.append(dict(base, eval_mode='self', regime='chronological_online', mcc=r.mcc_self,
                                 gmean=r.gmean_self, mcc_avg=np.nan, gmean_avg=np.nan))
    return pd.DataFrame(rows)


def factorial(rq2):
    f = rq2[(rq2.model == MODEL) & rq2.condition.str.endswith('|factorial')].copy()
    f['cell'] = f.condition.str.split('|').str[0]
    wide = f.pivot_table(index=['project', 'seed'], columns='cell', values=['mcc', 'gmean'])
    wide.columns = [f'{cell}_{metric}' for metric, cell in wide.columns]
    wide = wide.reset_index()
    per = wide.groupby('project').mean(numeric_only=True)
    tests = []
    for a, b, name in [('A_frozen_immediate', 'B_adaptive_immediate', 'adaptivity | labels immediate'),
                       ('D_frozen_delayed', 'C_adaptive_delayed', 'adaptivity | labels delayed'),
                       ('B_adaptive_immediate', 'C_adaptive_delayed', 'delay | adaptive learner'),
                       ('A_frozen_immediate', 'D_frozen_delayed', 'delay | frozen learner'),
                       ('A_frozen_immediate', 'C_adaptive_delayed', 'confounded contrast (the old comparison)')]:
        for metric in ('mcc', 'gmean'):
            e = paired_effect(per[f'{a}_{metric}'], per[f'{b}_{metric}'])
            tests.append(dict(metric=metric, comparison=name, condition_A=a, condition_B=b,
                              mean_A=per[f'{a}_{metric}'].mean(), mean_B=per[f'{b}_{metric}'].mean(), **e))
    return wide, pd.DataFrame(tests)


def imputation(rq2, repair):
    """Reference labels with and without imputed arrival times, against B-SZZ (Phase 2 format)."""
    p = rq2[(rq2.model == MODEL) & rq2.condition.isin(['preq|oracle', 'preq|BSZZ'])]
    q = repair[(repair.model == MODEL) & (repair.condition == 'oracle_imputed')]
    cols = ['mcc', 'gmean', 'mcc_avg', 'gmean_avg']
    a = p[p.condition == 'preq|oracle'].groupby('project')[cols].mean().add_prefix('oracle_asis_')
    b = q.groupby('project')[cols].mean().add_prefix('oracle_imp_')
    c = p[p.condition == 'preq|BSZZ'].groupby('project')[cols].mean().add_prefix('bszz_')
    s = pd.concat([a, b, c], axis=1).reset_index()
    tests = []
    for suffix in ('', '_avg'):
        for x, y, name in [('oracle_asis', 'bszz', 'reference as-is vs B-SZZ'),
                           ('oracle_imp', 'bszz', 'reference imputed vs B-SZZ'),
                           ('oracle_asis', 'oracle_imp', 'reference as-is vs imputed')]:
            e = paired_effect(s[f'{x}_mcc{suffix}'], s[f'{y}_mcc{suffix}'])
            tests.append(dict(estimator='time-averaged' if suffix else 'terminal', comparison=name,
                              mean_A=s[f'{x}_mcc{suffix}'].mean(), mean_B=s[f'{y}_mcc{suffix}'].mean(), **e))
    return s, pd.DataFrame(tests)


def sensitivity(sens):
    rows = []
    for d in sens.to_dict(orient='records'):
        for key, value in d.items():
            if key.startswith('mcc_avg_f'):
                f, w = key[len('mcc_avg_f'):].split('_w')
                rows.append(dict(project=d['project'], train_label=d['condition'].split('|')[1], seed=d['seed'],
                                 fading=float(f), warmup=float(w), mcc_avg=value,
                                 gmean_avg=d[f'gmean_avg_f{f}_w{w}'], mcc_terminal=d[f'mcc_terminal_f{f}_w{w}']))
    res = pd.DataFrame(rows)
    per = res.groupby(['fading', 'warmup', 'project', 'train_label']).mcc_avg.mean().reset_index()
    tests = []
    for (f, w), g in per.groupby(['fading', 'warmup']):
        piv = g.pivot(index='project', columns='train_label', values='mcc_avg')
        for v in SZZ_VARIANTS:
            e = paired_effect(piv['oracle'], piv[v])
            tests.append(dict(fading=f, warmup=w, comparison=f'oracle_vs_{v}', mean_oracle=piv['oracle'].mean(),
                              mean_variant=piv[v].mean(), **e))
    tests = pd.DataFrame(tests)
    tests['p_holm_grid'] = _holm(tests.p_value.to_numpy())
    return res, tests


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rq2 = pd.read_csv(ROOT / 'results/published_orb_rq2/rq2_runs.csv')
    old = pd.read_csv(ROOT / 'results/phase2/phase2_results.csv')
    combined = pd.concat([old[old.model != 'ORB'], orb_rows(rq2)], ignore_index=True)
    combined.to_csv(OUT / 'phase2_results.csv', index=False)
    tests = compute_statistical_tests(combined)
    tests.to_csv(OUT / 'statistical_tests.csv', index=False)
    ladder = (combined[combined.eval_mode == 'oracle'].groupby(['model', 'train_label', 'regime'])['mcc']
              .mean().unstack(level='regime').reset_index())
    ladder.to_csv(OUT / 'inflation_ladder.csv', index=False)
    wide, ftests = factorial(rq2)
    wide.to_csv(OUT / 'latency_factorial.csv', index=False)
    ftests.to_csv(OUT / 'latency_factorial_tests.csv', index=False)
    repair = pd.read_csv(ROOT / 'results/published_orb_repair/repair_runs.csv')
    s, itests = imputation(rq2, repair)
    s.to_csv(OUT / 'latency_imputation_summary.csv', index=False)
    itests.to_csv(OUT / 'latency_imputation_tests.csv', index=False)
    sens_file = ROOT / 'results/published_orb_sens/sens_runs.csv'
    if sens_file.exists():
        res, stests = sensitivity(pd.read_csv(sens_file))
        res.to_csv(OUT / 'prequential_sensitivity.csv', index=False)
        stests.to_csv(OUT / 'prequential_sensitivity_tests.csv', index=False)
    print(f'{len(tests)} tests; families:', tests.groupby('comparison_type').size().to_dict())


if __name__ == '__main__':
    main()

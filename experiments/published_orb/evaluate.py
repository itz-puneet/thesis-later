"""Experiments with the published ORB and NAORB, run through the batch driver.

Experiments (projects x label conditions x seeds x models):
  dev     NAORB development: the three tuning projects, the six SZZ label sets
          and the reference labels, 3 seeds, ORB_tuned and the candidates in
          models.json["dev_candidates"].
  test    The registered test: the 18 reporting projects, the six SZZ label
          sets and the reference labels, 10 seeds, ORB_default, ORB_tuned and
          NAORB; NAORB_log_only (the log transform without damping) is run
          alongside as an exploratory ablation and is not in the registered
          tests.
  repair  The Phase 3 repair conditions on all 21 projects, 10 seeds,
          ORB_default, ORB_tuned, NAORB and NAORB_log_only (exploratory).
  authors The ten datasets of Cabral et al.'s paper with the release's SZZ
          labels for training and scoring (no reference labels exist), the
          release's own label timing, 10 seeds, the same four models
          (exploratory, external).

Named settings live in models.json next to this file. Every job first checks
that the batch driver gives the bridge's predictions for ORB_default, and that
NAORB with every part switched off gives ORB_tuned's predictions.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd

from codebase.config import RANDOM_SEEDS, SZZ_VARIANTS
from codebase.noise.injection import impute_fix_ts
from experiments.published_orb.compare import ROOT, events, java_classpath, java_predictions, score
from experiments.published_orb.javarun import event_lines, grid_runs
from experiments.published_orb.repair import conditions as repair_conditions
from experiments.published_orb.authors_data import PAPER, load_arff, release_events

MODELS_FILE = Path(__file__).with_name('models.json')
TUNING = ['commons-scxml', 'opennlp', 'commons-math']
LABELS = ['oracle', *SZZ_VARIANTS]


def projects(experiment):
    data = pd.read_csv(ROOT / 'data/processed/phase2_commits.csv', usecols=['project'])
    every = sorted(data.project.unique())
    if experiment == 'dev':
        return TUNING
    if experiment == 'test':
        return [p for p in every if p not in TUNING]
    if experiment == 'authors':
        return list(PAPER)
    return every


def plan(experiment):
    models = json.loads(MODELS_FILE.read_text())
    if experiment == 'dev':
        named = {'ORB_tuned': models['ORB_tuned'], **models['dev_candidates']}
        return LABELS, RANDOM_SEEDS[:3], named
    if experiment == 'test':
        named = {k: models[k] for k in ('ORB_default', 'ORB_tuned', 'NAORB', 'NAORB_log_only')}
        return LABELS, RANDOM_SEEDS, named
    named = {k: models[k] for k in ('ORB_default', 'ORB_tuned', 'NAORB', 'NAORB_log_only')}
    if experiment == 'authors':
        return ['release_SZZ'], RANDOM_SEEDS, named
    return ['BSZZ', 'BSZZ_fp_repaired', 'BSZZ_fn_repaired', 'oracle_imputed'], RANDOM_SEEDS, named


def streams(frame, condition, seeds):
    """Yield (seeds, stream) pairs; conditions with imputed arrival times need one stream per seed."""
    if condition in LABELS:
        label, fix = ('label_oracle', 'fix_ts') if condition == 'oracle' else (f'label_{condition}', f'fix_ts_{condition}')
        yield seeds, list(events(frame, label, fix))
        return
    labels, fixcol = repair_conditions(frame)['oracle' if condition == 'oracle_imputed' else condition]
    for seed in seeds:
        d = frame.copy()
        d['label_cond'] = labels
        col = fixcol
        if col is None:
            d = impute_fix_ts(d, labels, seed, base_col='fix_ts')
            col = 'fix_ts_noisy'
        yield [seed], list(events(d, 'label_cond', col))


def run(experiment, project, cp, upstream):
    conds, seeds, named = plan(experiment)
    names, configs = list(named), list(named.values())
    if experiment == 'authors':
        frame, _ = load_arff(upstream / 'datasets' / f'{project}.arff')
        stream = list(release_events(frame))
        truth = frame.loc[[i for op, i, _, _ in stream if op == 'P'], 'contains_bug'].to_numpy(dtype=int)
    else:
        data = pd.read_csv(ROOT / 'data/processed/phase2_commits.csv')
        frame = data[data.project == project].sort_values('author_ts').reset_index(drop=True)
        truth = frame.label_oracle.to_numpy(dtype=int)
        stream = list(events(frame, 'label_BSZZ', 'fix_ts_BSZZ'))

    models = json.loads(MODELS_FILE.read_text())
    lines = event_lines(frame, stream)
    check = grid_runs(lines, [models['ORB_default'], models['ORB_tuned'], models['ORB_tuned'] + '|damp=0'],
                      seeds[:1], cp)
    if not np.array_equal(check[(0, seeds[0])][0], java_predictions(frame, stream, cp, seeds[0])):
        raise ValueError('Batch driver differs from the bridge')
    if not np.array_equal(check[(1, seeds[0])][0], check[(2, seeds[0])][0]):
        raise ValueError('NAORB with every part off differs from the published learner')
    print('PARITY_JSON ' + json.dumps(dict(project=project, bridge=True, naorb_off=True)), flush=True)

    for condition in conds:
        pairs = [(seeds, stream)] if experiment == 'authors' else streams(frame, condition, seeds)
        for run_seeds, stream in pairs:
            runs = grid_runs(event_lines(frame, stream), configs, run_seeds, cp)
            for (c, seed), (pred, rescued, weight) in sorted(runs.items()):
                if len(pred) != len(truth):
                    raise ValueError('Prediction count differs')
                s = score(truth, pred)
                s.pop('predictions_b64')
                row = dict(experiment=experiment, project=project, condition=condition, seed=seed,
                           model=names[c], config=configs[c], rescued=rescued,
                           mean_positive_weight=None if np.isnan(weight) else weight,
                           flagged=float(pred.mean()), **s)
                print('RESULT_JSON ' + json.dumps(row), flush=True)


def load(folder, experiment):
    rows = [json.loads(line.split('RESULT_JSON ', 1)[1]) for log in sorted(Path(folder).glob('*.log'))
            for line in log.read_text().splitlines() if 'RESULT_JSON ' in line]
    r = pd.DataFrame(rows)
    r = r[r.experiment == experiment]
    if r.duplicated(['project', 'condition', 'seed', 'model']).any():
        raise ValueError('Duplicate runs')
    conds, seeds, named = plan(experiment)
    expected = len(projects(experiment)) * len(conds) * len(seeds) * len(named)
    if len(r) != expected:
        raise ValueError(f'Incomplete grid: {len(r)} of {expected} runs')
    return r


def select_dev(r):
    """Selection rule for the NAORB candidates, fixed before the dev run.

    Per project: mean over seeds, then over the six SZZ label sets. A candidate
    is eligible if, averaged over the three tuning projects, (1) on the
    reference labels it loses at most 0.02 against ORB_tuned in both MCC and
    G-mean, and (2) on the SZZ labels it gains over ORB_tuned in both. Among
    the eligible, the best mean rank of the two SZZ gains wins; ties go to the
    candidate with fewer parts.
    """
    per = r.groupby(['model', 'project', 'condition'])[['mcc_avg', 'gmean_avg']].mean()
    szz = per[per.index.get_level_values('condition') != 'oracle'].groupby(['model', 'project']).mean() \
        .groupby('model').mean()
    ref = per.xs('oracle', level='condition').groupby('model').mean()
    base_szz, base_ref = szz.loc['ORB_tuned'], ref.loc['ORB_tuned']
    t = pd.DataFrame({
        'szz_mcc_gain': szz.mcc_avg - base_szz.mcc_avg, 'szz_gmean_gain': szz.gmean_avg - base_szz.gmean_avg,
        'ref_mcc_gain': ref.mcc_avg - base_ref.mcc_avg, 'ref_gmean_gain': ref.gmean_avg - base_ref.gmean_avg,
    }).drop(index='ORB_tuned')
    configs = r.drop_duplicates('model').set_index('model').config
    t['parts'] = [sum(1 for p in configs[m].split('|')[3].split(';') if p.split('=')[1] not in ('0', '0.0'))
                  for m in t.index]
    t['eligible'] = ((t.ref_mcc_gain >= -0.02) & (t.ref_gmean_gain >= -0.02)
                     & (t.szz_mcc_gain > 0) & (t.szz_gmean_gain > 0))
    t['mean_rank'] = (t.szz_mcc_gain.rank(ascending=False) + t.szz_gmean_gain.rank(ascending=False)) / 2
    t = t.sort_values(['eligible', 'mean_rank', 'parts'], ascending=[False, True, True])
    return t


MARGIN = 0.02


def analyse_test(r):
    """Registered analysis of the test experiment, fixed before the test run.

    Unit: project (18), seeds averaged within a project; "SZZ" means the mean
    over the six SZZ label sets within a project. All predictions are scored
    against the reference labels.

    Primary family (Holm over 2), the thesis requirement: NAORB is better than
    ORB_tuned on SZZ labels in time-averaged MCC (P1) and in time-averaged
    G-mean (P2); two-sided Wilcoxon signed-rank tests. The requirement is met
    only if both are significant at 0.05 with a positive Hodges-Lehmann
    estimate.
    Secondary family (Holm over 16): NAORB vs ORB_tuned on each SZZ label set
    for both measures (12); NAORB vs ORB_default on SZZ labels for both (2);
    non-inferiority of NAORB to ORB_tuned on the reference labels for both
    (2), one-sided Wilcoxon of the difference plus a 0.02 margin.
    """
    from scipy.stats import wilcoxon
    from codebase.evaluation.metrics import paired_effect
    from experiments.run_phase2_impact import _holm
    per = r.groupby(['model', 'project', 'condition'])[['mcc_avg', 'gmean_avg']].mean()
    szz = per[per.index.get_level_values('condition') != 'oracle'].groupby(['model', 'project']).mean()

    def view(model, condition):
        f = szz if condition == 'SZZ' else per.xs(condition, level='condition')
        return f.loc[model]

    rows = []

    def add(family, test, a, b, condition, metric, kind='superiority'):
        x, y = view(a, condition)[metric], view(b, condition)[metric]
        x, y = x.sort_index(), y.loc[x.index]
        e = paired_effect(x.to_numpy(), y.to_numpy())
        p = e['p_value']
        if kind == 'non_inferiority':
            p = float(wilcoxon(x.to_numpy() - y.to_numpy() + MARGIN, alternative='greater').pvalue)
        rows.append(dict(family=family, test=test, model_a=a, model_b=b, condition=condition, metric=metric,
                         kind=kind, n=len(x), mean_a=float(x.mean()), mean_b=float(y.mean()),
                         projects_better=int((x > y).sum()), hodges_lehmann=e['hodges_lehmann'],
                         ci_low=e['ci_low'], ci_high=e['ci_high'], rank_biserial=e['rank_biserial'], p=p))

    add('primary', 'P1', 'NAORB', 'ORB_tuned', 'SZZ', 'mcc_avg')
    add('primary', 'P2', 'NAORB', 'ORB_tuned', 'SZZ', 'gmean_avg')
    for v in SZZ_VARIANTS:
        for metric in ('mcc_avg', 'gmean_avg'):
            add('secondary', f'S_{v}_{metric}', 'NAORB', 'ORB_tuned', v, metric)
    for metric in ('mcc_avg', 'gmean_avg'):
        add('secondary', f'D_{metric}', 'NAORB', 'ORB_default', 'SZZ', metric)
    for metric in ('mcc_avg', 'gmean_avg'):
        add('secondary', f'N_{metric}', 'NAORB', 'ORB_tuned', 'oracle', metric, kind='non_inferiority')
    t = pd.DataFrame(rows)
    t['p_holm'] = np.nan
    for family in ('primary', 'secondary'):
        m = t.family == family
        t.loc[m, 'p_holm'] = _holm(t.loc[m, 'p'].to_numpy())
    primary = t[t.family == 'primary']
    met = bool(((primary.p_holm < 0.05) & (primary.hodges_lehmann > 0)).all())
    return t, met


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--experiment', choices=['dev', 'test', 'repair', 'authors'], required=True)
    ap.add_argument('--project')
    ap.add_argument('--upstream', type=Path)
    ap.add_argument('--build', type=Path)
    ap.add_argument('--list-projects', action='store_true')
    ap.add_argument('--collect', type=Path, help='folder of job logs; writes all runs to --out')
    ap.add_argument('--out', type=Path)
    a = ap.parse_args()
    if a.list_projects:
        print(json.dumps(projects(a.experiment)))
        return
    if a.collect:
        r = load(a.collect, a.experiment)
        a.out.mkdir(parents=True, exist_ok=True)
        r.to_csv(a.out / f'{a.experiment}_runs.csv', index=False)
        print(r.groupby(['model', 'condition'])[['mcc_avg', 'gmean_avg']].mean().round(4).to_string())
        if a.experiment == 'dev':
            t = select_dev(r)
            t.to_csv(a.out / 'dev_selection.csv')
            print(t.round(4).to_string())
            print('SELECTED_JSON ' + json.dumps(dict(model=t.index[0], eligible=bool(t.iloc[0].eligible))))
        if a.experiment == 'test':
            t, met = analyse_test(r)
            t.to_csv(a.out / 'test_results.csv', index=False)
            print(t.drop(columns=['family', 'kind']).round(4).to_string(index=False))
            print('REQUIREMENT_MET_JSON ' + json.dumps(dict(met=met)))
        return
    if a.project not in projects(a.experiment):
        raise ValueError('Project not in this experiment')
    run(a.experiment, a.project, java_classpath(a.upstream.resolve(), a.build.resolve()), a.upstream.resolve())


if __name__ == '__main__':
    main()

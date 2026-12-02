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
  rq2     The online settings of Phase 2 with the published learner (default
          and tuned settings) on all 21 projects, 10 seeds: prequential with
          verification latency scored against the reference and against the
          training labels, chronological-online, and the four cells of the
          latency factorial on the reference labels.
  sens    Sensitivity of the prequential summary (Phase 2 design): the
          prequential runs of ORB_default on the seven label sources, 21
          projects, 10 seeds, summarised with fading factors 0.90 to 0.999 and
          warm-up exclusions of 0 to 25%.
  dose    The Phase 3 noise injection (4 profiles x 6 doses x 3 delay arms) on
          all 21 projects, 10 seeds, with both published settings run as NAORB
          with every part off (identical predictions, but the mean training
          weight on defect labels is recorded), NAORB and NAORB_log_only.

  nsdev   Development of the noise-handling part on top of ORB_L (the tuned
          published learner with log inputs): the three tuning projects, the
          seven label sources, 3 seeds, the candidates in
          models.json["smooth_dev"] and the controls in
          models.json["smooth_controls"]. Noise placeholders in a setting are
          filled with the label source's rates from noise_rates.json.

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
from codebase.noise.injection import DOSES, impute_fix_ts, make_noisy
from experiments.published_orb.stream import ROOT, events, java_classpath, java_predictions, score
from experiments.published_orb.javarun import event_lines, grid_runs
from experiments.published_orb.authors_data import PAPER, load_arff, release_events
from experiments.published_orb.regimes import events_chronological_online, events_factorial, events_latency
from codebase.evaluation.metrics import PrequentialTracker, mcc, gmean
from codebase.noise.injection import load_bias_profiles
from experiments.published_orb.noise_rates import fill

MODELS_FILE = Path(__file__).with_name('models.json')
TUNING = ['commons-scxml', 'opennlp', 'commons-math']
LABELS = ['oracle', *SZZ_VARIANTS]
SENS_FADING = [0.90, 0.95, 0.99, 0.995, 0.999]
SENS_WARMUP = [0.0, 0.05, 0.10, 0.25]
FACTORIAL = {'A_frozen_immediate': (False, False), 'B_adaptive_immediate': (True, False),
             'C_adaptive_delayed': (True, True), 'D_frozen_delayed': (False, True)}


def repair_conditions(frame):
    """Labels and fix-time column of the four repair conditions (None: impute)."""
    o = frame.label_oracle.to_numpy(dtype=int)
    b = frame.label_BSZZ.to_numpy(dtype=int)
    return {
        'BSZZ': (b, 'fix_ts_BSZZ'),
        'BSZZ_fp_repaired': (np.where((b == 1) & (o == 0), 0, b), 'fix_ts_BSZZ'),
        'BSZZ_fn_repaired': (np.where((b == 0) & (o == 1), 1, b), None),
        'oracle': (o, None),
    }


def projects(experiment):
    data = pd.read_csv(ROOT / 'data/processed/phase2_commits.csv', usecols=['project'])
    every = sorted(data.project.unique())
    if experiment in ('dev', 'nsdev'):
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
    if experiment == 'nsdev':
        named = {'ORB_L': models['ORB_L'], **models['smooth_dev'], **models['smooth_controls']}
        return LABELS, RANDOM_SEEDS[:3], named
    if experiment == 'rq2':
        named = {k: models[k] for k in ('ORB_default', 'ORB_tuned')}
        conds = [f'{regime}|{source}' for regime in ('preq', 'chrono') for source in LABELS] + \
                [f'{cell}|factorial' for cell in FACTORIAL]
        return conds, RANDOM_SEEDS, named
    if experiment == 'sens':
        return [f'preq|{source}' for source in LABELS], RANDOM_SEEDS, {'ORB_default': models['ORB_default']}
    if experiment == 'dose':
        named = {'ORB_default_instrumented': models['ORB_default'] + '|damp=0',
                 'ORB_tuned_instrumented': models['ORB_tuned'] + '|damp=0',
                 'NAORB': models['NAORB'], 'NAORB_log_only': models['NAORB_log_only']}
        conds = [f'{p}|{d}|{arm}' for p in ('symmetric', 'fp_heavy', 'mid', 'fn_heavy')
                 for d in DOSES for arm in ('none', 'uniform', 'real')]
        return conds, RANDOM_SEEDS, named
    named = {k: models[k] for k in ('ORB_default', 'ORB_tuned', 'NAORB', 'NAORB_log_only')}
    if experiment == 'authors':
        return ['release_SZZ'], RANDOM_SEEDS, named
    return ['BSZZ', 'BSZZ_fp_repaired', 'BSZZ_fn_repaired', 'oracle_imputed'], RANDOM_SEEDS, named


def standard_score(truth):
    def scorer(pred):
        s = score(truth, pred)
        s.pop('predictions_b64')
        return dict(flagged=float(pred.mean()), **s)
    return scorer


def plain_score(truth, train, start):
    """Plain MCC and G-mean over the predictions from `start` on (second half)."""
    def scorer(pred):
        tail = pred[-(len(truth) - start):]
        out = dict(mcc=mcc(truth[start:], tail), gmean=gmean(truth[start:], tail), flagged=float(tail.mean()))
        if train is not None:
            out.update(mcc_self=mcc(train[start:], tail), gmean_self=gmean(train[start:], tail))
        return out
    return scorer


def work(experiment, frame, condition, seeds):
    """Yield (seeds, stream, scorer) for one condition; noisy or imputed labels need one stream per seed."""
    ref = frame.label_oracle.to_numpy(dtype=int)
    if experiment in ('dev', 'test', 'nsdev'):
        label, fix = ('label_oracle', 'fix_ts') if condition == 'oracle' else (f'label_{condition}', f'fix_ts_{condition}')
        yield seeds, list(events(frame, label, fix)), standard_score(ref)
        return
    if experiment == 'repair':
        labels, fixcol = repair_conditions(frame)['oracle' if condition == 'oracle_imputed' else condition]
        for seed in seeds:
            d = frame.copy()
            d['label_cond'] = labels
            col = fixcol
            if col is None:
                d = impute_fix_ts(d, labels, seed, base_col='fix_ts')
                col = 'fix_ts_noisy'
            yield [seed], list(events(d, 'label_cond', col)), standard_score(ref)
        return
    if experiment == 'sens':
        source = condition.split('|')[1]
        label, fix = ('label_oracle', 'fix_ts') if source == 'oracle' else (f'label_{source}', f'fix_ts_{source}')

        def scorer(pred):
            out = {}
            for f in SENS_FADING:
                tracker = PrequentialTracker(f)
                for y, p in zip(ref, pred):
                    tracker.update(int(y), int(p))
                hist = tracker.history
                for w in SENS_WARMUP:
                    k = int(len(hist) * w)
                    tail = hist[k:]
                    out[f'mcc_avg_f{f}_w{w}'] = float(np.nanmean([h['mcc'] for h in tail]))
                    out[f'gmean_avg_f{f}_w{w}'] = float(np.nanmean([h['gmean'] for h in tail]))
                    out[f'mcc_terminal_f{f}_w{w}'] = float(tail[-1]['mcc'])
            return out
        yield seeds, list(events(frame, label, fix)), scorer
        return
    if experiment == 'rq2':
        regime, source = condition.split('|')
        label = 'label_oracle' if source in ('oracle', 'factorial') else f'label_{source}'
        fix = 'fix_ts' if source in ('oracle', 'factorial') else f'fix_ts_{source}'
        train = frame[label].to_numpy(dtype=int)
        if regime == 'preq':
            base = standard_score(ref)
            self_score = standard_score(train)

            def scorer(pred):
                out = base(pred)
                own = self_score(pred)
                out.update(mcc_avg_self=own['mcc_avg'], gmean_avg_self=own['gmean_avg'],
                           mcc_self=own['mcc'], gmean_self=own['gmean'])
                return out
            yield seeds, list(events(frame, label, fix)), scorer
        elif regime == 'chrono':
            cut = max(1, min(len(frame) // 2, len(frame) - 1))
            yield seeds, list(events_chronological_online(frame, label)), plain_score(ref, train, cut)
        else:
            adaptive, delayed = FACTORIAL[regime]
            yield seeds, list(events_factorial(frame, label, fix, adaptive, delayed)), \
                plain_score(ref, None, len(frame) // 2)
        return
    # dose: profile|dose|arm
    profile, dose, arm = condition.split('|')
    profiles = load_bias_profiles(str(ROOT / 'phase1_bias.json'))
    for seed in seeds:
        noisy = make_noisy(ref, profile, float(dose), seed, profiles)
        d = frame.copy()
        d['label_noisy'] = noisy
        fixcol = None
        if arm == 'real':
            d = impute_fix_ts(d, noisy, seed)
            fixcol = 'fix_ts_noisy'
        base = standard_score(ref)
        extra = dict(n_pos_true=int(ref.sum()), n_pos_noisy=int(noisy.sum()),
                     n_pos_retained=int(((ref == 1) & (noisy == 1)).sum()))

        def scorer(pred, base=base, extra=extra):
            return {**base(pred), **extra}
        yield [seed], list(events_latency(d, 'label_noisy', fixcol, arm)), scorer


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
        stream = list(events(frame, 'label_BSZZ', 'fix_ts_BSZZ'))

    models = json.loads(MODELS_FILE.read_text())
    lines = event_lines(frame, stream)
    check = grid_runs(lines, [models['ORB_default'], models['ORB_tuned'], models['ORB_tuned'] + '|damp=0'],
                      seeds[:1], cp)
    if not np.array_equal(check[(0, seeds[0])][0], java_predictions(frame, stream, cp, seeds[0])):
        raise ValueError('Batch driver differs from the bridge')
    if not np.array_equal(check[(1, seeds[0])][0], check[(2, seeds[0])][0]):
        raise ValueError('NAORB with every part off differs from the published learner')
    if experiment.startswith('ns'):
        off = grid_runs(lines, [models['ORB_L'], models['ORB_L'] + ';knn=30;smooth=0;nconf=0;post=0'], seeds[:1], cp)
        if not np.array_equal(off[(0, seeds[0])][0], off[(1, seeds[0])][0]):
            raise ValueError('NAORB with the neighbourhood parts off differs from ORB_L')
    print('PARITY_JSON ' + json.dumps(dict(project=project, bridge=True, naorb_off=True)), flush=True)

    for condition in conds:
        if experiment == 'authors':
            pairs = [(seeds, stream, standard_score(truth))]
        else:
            pairs = work(experiment, frame, condition, seeds)
        filled = [fill(c, condition) for c in configs]
        for run_seeds, stream, scorer in pairs:
            n_pred = sum(1 for e in stream if e[0] == 'P')
            runs = grid_runs(event_lines(frame, stream), filled, run_seeds, cp)
            for (c, seed), (pred, rescued, weight) in sorted(runs.items()):
                if len(pred) != n_pred:
                    raise ValueError('Prediction count differs')
                row = dict(experiment=experiment, project=project, condition=condition, seed=seed,
                           model=names[c], config=filled[c], rescued=rescued,
                           mean_positive_weight=None if np.isnan(weight) else weight, **scorer(pred))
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


def select_smooth_dev(r):
    """Selection rule for the noise-handling part, fixed before the nsdev run.

    Unit: project; seeds averaged within a project; "SZZ" is the mean over the
    six SZZ label sets within a project; then the mean over the three tuning
    projects. Gains are measured against ORB_L (the same learner without the
    noise-handling part), so the log transform cannot count as noise handling.

    A candidate is eligible if (1) its SZZ MCC gain is positive, (2) its SZZ
    G-mean gain is at least -0.01 and (3) on the reference labels it changes
    neither measure by more than 0.02. Among the eligible, the best mean rank of
    the two SZZ gains wins; ties go to the smaller neighbourhood, then to the
    candidate with fewer parts. The controls (smooth_controls) are not
    candidates: they apply one fixed smoothing strength to every label source,
    including the reference labels, and show whether the gain is specific to
    noisy labels.
    """
    per = r.groupby(['model', 'project', 'condition'])[['mcc_avg', 'gmean_avg']].mean()
    szz = per[per.index.get_level_values('condition') != 'oracle'].groupby(['model', 'project']).mean() \
        .groupby('model').mean()
    ref = per.xs('oracle', level='condition').groupby('model').mean()
    t = pd.DataFrame({
        'szz_mcc_gain': szz.mcc_avg - szz.loc['ORB_L', 'mcc_avg'],
        'szz_gmean_gain': szz.gmean_avg - szz.loc['ORB_L', 'gmean_avg'],
        'ref_mcc_gain': ref.mcc_avg - ref.loc['ORB_L', 'mcc_avg'],
        'ref_gmean_gain': ref.gmean_avg - ref.loc['ORB_L', 'gmean_avg'],
    }).drop(index='ORB_L')
    configs = r.drop_duplicates('model').set_index('model').config
    t['control'] = t.index.str.startswith('X_')
    t['knn'] = [int(next((p.split('=')[1] for p in configs[m].split('|')[3].split(';') if p.startswith('knn=')), 0))
                for m in t.index]
    t['parts'] = [sum(1 for p in configs[m].split('|')[3].split(';')
                      if p.split('=')[0] in ('damp', 'nconf', 'smooth', 'post') and p.split('=')[1] not in ('0', '0.0'))
                  for m in t.index]
    t['eligible'] = (~t.control & (t.szz_mcc_gain > 0) & (t.szz_gmean_gain >= -0.01)
                     & (t.ref_mcc_gain.abs() <= 0.02) & (t.ref_gmean_gain.abs() <= 0.02))
    t['mean_rank'] = (t.szz_mcc_gain.rank(ascending=False) + t.szz_gmean_gain.rank(ascending=False)) / 2
    return t.sort_values(['eligible', 'mean_rank', 'knn', 'parts'], ascending=[False, True, True, True])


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
    ap.add_argument('--experiment', choices=['dev', 'test', 'repair', 'authors', 'rq2', 'dose', 'sens', 'nsdev'],
                    required=True)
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
        if {'mcc_avg', 'gmean_avg'} <= set(r.columns):
            print(r.groupby(['model', 'condition'])[['mcc_avg', 'gmean_avg']].mean().round(4).to_string())
        if a.experiment == 'dev':
            t = select_dev(r)
            t.to_csv(a.out / 'dev_selection.csv')
            print(t.round(4).to_string())
            print('SELECTED_JSON ' + json.dumps(dict(model=t.index[0], eligible=bool(t.iloc[0].eligible))))
        if a.experiment == 'nsdev':
            t = select_smooth_dev(r)
            t.to_csv(a.out / 'nsdev_selection.csv')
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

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
  nstest  The registered test of the selected noise-handling model NAORB_S: the
          18 reporting projects, the seven label sources, 10 seeds, ORB_tuned,
          ORB_L, NAORB (log transform and damping), NAORB_S and its control
          NAORB_S_control (the same smoothing strength for every source).
  nsdose  Injected noise on the 18 reporting projects: random class-
          conditional flips (symmetric and mid profiles) and size-dependent
          flips with the mid profile's rates (mid_size), 6 doses, real-latency
          arm, 10 seeds, ORB_tuned, ORB_L and NAORB_S.
  nsexplore  Exploratory settings tried while looking for a noise-specific
          gain (models.json["explore"]: tree options, weight limits, boosting
          off, teacher smoothing) with ORB_L and NAORB_S, on the three tuning
          projects, the seven label sources, 2 seeds.
  nssel   The registered test of NA-ORB with online selection: the 18
          reporting projects, the seven label sources, 10 seeds, ORB_tuned,
          ORB_L, NAORB and NAORB_S with their predictions kept. The selecting
          model (NAORB_SEL) uses, at each commit, whichever of NAORB and NAORB_S
          has the lower balanced error on the SZZ labels arrived so far
          (selection.py); it is computed from their prediction sequences.
  nslopo  Leave-one-project-out selection of the noise-handling part: all 21
          projects, the seven label sources, 5 seeds, ORB_tuned, ORB_L, NAORB
          and the candidates in models.json["lopo_candidates"]. The noise rates
          that fill a setting are estimated on the other 20 projects. For each
          project the candidate is selected on the other 20 (analyse_lopo).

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
from experiments.published_orb.noise_rates import fill, rates_without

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
    if experiment in ('dev', 'nsdev', 'nsexplore'):
        return TUNING
    if experiment == 'test':
        return [p for p in every if p not in TUNING]
    if experiment == 'authors':
        return list(PAPER)
    if experiment in ('nstest', 'nsdose', 'nssel'):
        return [p for p in every if p not in TUNING]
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
    if experiment == 'nsexplore':
        named = {'ORB_L': models['ORB_L'], 'NAORB_S': models['NAORB_S'], **models['explore']}
        return LABELS, RANDOM_SEEDS[:2], named
    if experiment == 'nstest':
        named = {k: models[k] for k in ('ORB_tuned', 'ORB_L', 'NAORB', 'NAORB_S', 'NAORB_S_control')}
        return LABELS, RANDOM_SEEDS, named
    if experiment == 'nssel':
        named = {k: models[k] for k in ('ORB_tuned', 'ORB_L', 'NAORB', 'NAORB_S')}
        return LABELS, RANDOM_SEEDS, named
    if experiment == 'nslopo':
        named = {**{k: models[k] for k in ('ORB_tuned', 'ORB_L', 'NAORB')}, **models['lopo_candidates']}
        return LABELS, RANDOM_SEEDS[:5], named
    if experiment == 'nsdose':
        named = {k: models[k] for k in ('ORB_tuned', 'ORB_L', 'NAORB_S')}
        conds = [f'{p}|{d}|real' for p in ('symmetric', 'mid', 'mid_size') for d in DOSES]
        return conds, RANDOM_SEEDS, named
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


def standard_score(truth, keep_predictions=False):
    def scorer(pred):
        s = score(truth, pred)
        if not keep_predictions:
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
    if experiment in ('dev', 'test', 'nsdev', 'nstest', 'nsexplore', 'nssel', 'nslopo'):
        label, fix = ('label_oracle', 'fix_ts') if condition == 'oracle' else (f'label_{condition}', f'fix_ts_{condition}')
        yield seeds, list(events(frame, label, fix)), standard_score(ref, keep_predictions=experiment == 'nssel')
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
    size = (frame.la + frame.ld).to_numpy(dtype=float)
    for seed in seeds:
        noisy = make_noisy(ref, profile, float(dose), seed, profiles, size)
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
        table = rates_without(project) if experiment == 'nslopo' else None
        filled = [fill(c, condition, table) for c in configs]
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


NI_MARGIN_NS = 0.01


def analyse_ns_test(r):
    """Registered analysis of nstest, fixed before the nstest run.

    Unit: project (18); seeds averaged within a project; "SZZ" is the mean over
    the six SZZ label sets within a project. All predictions are scored
    against the reference labels.

    Primary family (Holm over 4):
      P1, P2  NAORB_S is better than ORB_tuned on SZZ labels in MCC and in
              G-mean (two-sided Wilcoxon signed-rank). This is the thesis
              requirement.
      P3      NAORB_S is better than ORB_L on SZZ labels in MCC (two-sided
              Wilcoxon): the gain comes from the noise-handling part, not from
              the log transform.
      P4      NAORB_S is not worse than ORB_L on SZZ labels in G-mean by more
              than 0.01 (one-sided Wilcoxon of the difference plus 0.01).
    The model meets the requirement and the noise claim only if all four are
    significant at 0.05 after Holm, with positive Hodges-Lehmann estimates for
    P1 to P3.
    Noise-specificity family (Holm over 2):
      N1      The control (one smoothing strength for every label source) gains
              more MCC over ORB_L on SZZ labels than on the reference labels
              (one-sided Wilcoxon of the paired difference of gains).
      N2      Within a project, NAORB_S's MCC gain over ORB_L across the six
              SZZ label sets increases with their noise share rp + rm from
              noise_rates.json (Spearman correlation per project; one-sided
              Wilcoxon that the 18 correlations exceed 0).
    Secondary family (Holm over 14): NAORB_S vs ORB_L on each SZZ label set in
    MCC and G-mean (12); NAORB_S vs NAORB (log transform and damping) on SZZ
    labels in MCC and G-mean (2). On the reference labels NAORB_S must give
    ORB_L's predictions exactly (no noise, no smoothing); this is checked.
    """
    from scipy.stats import spearmanr, wilcoxon
    from codebase.evaluation.metrics import paired_effect
    from experiments.run_phase2_impact import _holm
    from experiments.published_orb.noise_rates import load as load_rates
    ref_runs = r[r.condition == 'oracle'].set_index(['project', 'seed'])
    same = (ref_runs[ref_runs.model == 'NAORB_S'].sort_index()[['tp', 'fp', 'tn', 'fn']].to_numpy()
            == ref_runs[ref_runs.model == 'ORB_L'].sort_index()[['tp', 'fp', 'tn', 'fn']].to_numpy()).all()
    per = r.groupby(['model', 'project', 'condition'])[['mcc_avg', 'gmean_avg']].mean()
    szz = per[per.index.get_level_values('condition') != 'oracle'].groupby(['model', 'project']).mean()

    def view(model, condition):
        f = szz if condition == 'SZZ' else per.xs(condition, level='condition')
        return f.loc[model].sort_index()

    rows = []

    def add(family, test, x, y, a, b, condition, metric, kind='superiority', p=None):
        e = paired_effect(x.to_numpy(), y.to_numpy())
        if p is None:
            p = e['p_value']
            if kind == 'non_inferiority':
                p = float(wilcoxon(x.to_numpy() - y.to_numpy() + NI_MARGIN_NS, alternative='greater').pvalue)
            if kind == 'greater':
                p = float(wilcoxon(x.to_numpy() - y.to_numpy(), alternative='greater').pvalue)
        rows.append(dict(family=family, test=test, model_a=a, model_b=b, condition=condition, metric=metric,
                         kind=kind, n=len(x), mean_a=float(x.mean()), mean_b=float(y.mean()),
                         projects_better=int((x > y).sum()), hodges_lehmann=e['hodges_lehmann'],
                         ci_low=e['ci_low'], ci_high=e['ci_high'], rank_biserial=e['rank_biserial'], p=p))

    def pair(family, test, a, b, condition, metric, kind='superiority'):
        x, y = view(a, condition)[metric], view(b, condition)[metric]
        add(family, test, x, y.loc[x.index], a, b, condition, metric, kind)

    pair('primary', 'P1', 'NAORB_S', 'ORB_tuned', 'SZZ', 'mcc_avg')
    pair('primary', 'P2', 'NAORB_S', 'ORB_tuned', 'SZZ', 'gmean_avg')
    pair('primary', 'P3', 'NAORB_S', 'ORB_L', 'SZZ', 'mcc_avg')
    pair('primary', 'P4', 'NAORB_S', 'ORB_L', 'SZZ', 'gmean_avg', kind='non_inferiority')
    gain_szz = view('NAORB_S_control', 'SZZ').mcc_avg - view('ORB_L', 'SZZ').mcc_avg
    gain_ref = view('NAORB_S_control', 'oracle').mcc_avg - view('ORB_L', 'oracle').mcc_avg
    add('noise', 'N1', gain_szz, gain_ref.loc[gain_szz.index], 'control gain on SZZ', 'control gain on reference',
        'SZZ vs oracle', 'mcc_avg', kind='greater')
    share = {v: d['rp'] + d['rm'] for v, d in load_rates().items() if v in SZZ_VARIANTS}
    gains = (per.loc['NAORB_S'].mcc_avg - per.loc['ORB_L'].mcc_avg).unstack('condition')[list(SZZ_VARIANTS)]
    rho = gains.apply(lambda g: spearmanr([share[v] for v in SZZ_VARIANTS], g.to_numpy())[0], axis=1).fillna(0.0)
    add('noise', 'N2', rho, rho * 0, 'Spearman(noise share, gain)', 'zero', 'SZZ variants', 'mcc_avg', kind='greater')
    for v in SZZ_VARIANTS:
        for metric in ('mcc_avg', 'gmean_avg'):
            pair('secondary', f'S_{v}_{metric}', 'NAORB_S', 'ORB_L', v, metric)
    for metric in ('mcc_avg', 'gmean_avg'):
        pair('secondary', f'D_{metric}', 'NAORB_S', 'NAORB', 'SZZ', metric)
    t = pd.DataFrame(rows)
    t['p_holm'] = np.nan
    for family in ('primary', 'noise', 'secondary'):
        m = t.family == family
        t.loc[m, 'p_holm'] = _holm(t.loc[m, 'p'].to_numpy())
    prim = t[t.family == 'primary']
    met = bool((prim.p_holm < 0.05).all() and (prim[prim.test != 'P4'].hodges_lehmann > 0).all())
    return t, met, bool(same)


ALPHA_SEL = 0.025


def selected_runs(r):
    """Add the runs of NAORB_SEL: online choice between NAORB and NAORB_S (selection.py)."""
    from experiments.published_orb.selection import decode, select_online
    data = pd.read_csv(ROOT / 'data/processed/phase2_commits.csv')
    rows = []
    for (project, condition), group in r[r.model.isin(['NAORB', 'NAORB_S'])].groupby(['project', 'condition']):
        frame = data[data.project == project].sort_values('author_ts').reset_index(drop=True)
        label, fix = ('label_oracle', 'fix_ts') if condition == 'oracle' else (f'label_{condition}', f'fix_ts_{condition}')
        stream = list(events(frame, label, fix))
        truth = frame.label_oracle.to_numpy(dtype=int)
        for seed, runs in group.groupby('seed'):
            runs = runs.set_index('model')
            preds = [decode(runs.loc[m, 'predictions_b64'], int(runs.loc[m, 'n_predictions'])) for m in ('NAORB', 'NAORB_S')]
            chosen, used = select_online(stream, preds, default=1)
            s = score(truth, chosen)
            s.pop('predictions_b64')
            rows.append(dict(experiment='nssel', project=project, condition=condition, seed=seed, model='NAORB_SEL',
                             config='select(NAORB, NAORB_S)', flagged=float(chosen.mean()),
                             share_smoothing=float(used.mean()), **s))
    return pd.concat([r.drop(columns=['predictions_b64']), pd.DataFrame(rows)], ignore_index=True)


def analyse_ns_select(r):
    """Registered analysis of nssel, fixed before the nssel run.

    NAORB_SEL is NA-ORB with online selection: at each commit it uses the
    prediction of NAORB (log transform and damping) or NAORB_S (with noise-scaled
    smoothing), whichever has the lower balanced error on the SZZ labels that
    have arrived so far; NAORB_S until 30 labels of each class have arrived and
    on ties. Unit: project (18); seeds averaged within a project; "SZZ" is the
    mean over the six SZZ label sets within a project; scoring against the
    reference labels.

    This is the second registered test of the noise claim on the same 18
    projects, and the selection was designed after the first test had been
    analysed. The primary tests therefore use alpha = 0.025 (Bonferroni over the
    two rounds).
    Primary family (Holm over 4, alpha 0.025):
      P1, P2  NAORB_SEL is better than ORB_tuned on SZZ labels in MCC and G-mean
              (two-sided Wilcoxon signed-rank).
      P3      NAORB_SEL is better than ORB_L on SZZ labels in MCC (two-sided).
      P4      NAORB_SEL is not worse than ORB_L on SZZ labels in G-mean by more
              than 0.01 (one-sided Wilcoxon of the difference plus 0.01).
    Met only if all four are significant at 0.025 after Holm, with positive
    Hodges-Lehmann estimates for P1 to P3.
    Noise-handling family (Holm over 2, alpha 0.05): NAORB_SEL is better than
    NAORB (the same learner without smoothing and selection) on SZZ labels in
    MCC (N1) and G-mean (N2), two-sided.
    Secondary family (Holm over 12): NAORB_SEL vs ORB_L on each SZZ label set in
    MCC and G-mean. On the reference labels NAORB_SEL must give NAORB's
    predictions exactly (both candidates are identical there); this is checked.
    """
    from scipy.stats import wilcoxon
    from codebase.evaluation.metrics import paired_effect
    from experiments.run_phase2_impact import _holm
    ref = r[(r.condition == 'oracle') & r.model.isin(['NAORB', 'NAORB_SEL'])].set_index(['project', 'seed'])
    same = bool((ref[ref.model == 'NAORB'].sort_index()[['tp', 'fp', 'tn', 'fn']].to_numpy()
                 == ref[ref.model == 'NAORB_SEL'].sort_index()[['tp', 'fp', 'tn', 'fn']].to_numpy()).all())
    per = r.groupby(['model', 'project', 'condition'])[['mcc_avg', 'gmean_avg']].mean()
    szz = per[per.index.get_level_values('condition') != 'oracle'].groupby(['model', 'project']).mean()

    def view(model, condition):
        f = szz if condition == 'SZZ' else per.xs(condition, level='condition')
        return f.loc[model].sort_index()

    rows = []

    def pair(family, test, a, b, condition, metric, kind='superiority'):
        x, y = view(a, condition)[metric], view(b, condition)[metric]
        y = y.loc[x.index]
        e = paired_effect(x.to_numpy(), y.to_numpy())
        p = e['p_value']
        if kind == 'non_inferiority':
            p = float(wilcoxon(x.to_numpy() - y.to_numpy() + NI_MARGIN_NS, alternative='greater').pvalue)
        rows.append(dict(family=family, test=test, model_a=a, model_b=b, condition=condition, metric=metric,
                         kind=kind, n=len(x), mean_a=float(x.mean()), mean_b=float(y.mean()),
                         projects_better=int((x > y).sum()), hodges_lehmann=e['hodges_lehmann'],
                         ci_low=e['ci_low'], ci_high=e['ci_high'], rank_biserial=e['rank_biserial'], p=p))

    pair('primary', 'P1', 'NAORB_SEL', 'ORB_tuned', 'SZZ', 'mcc_avg')
    pair('primary', 'P2', 'NAORB_SEL', 'ORB_tuned', 'SZZ', 'gmean_avg')
    pair('primary', 'P3', 'NAORB_SEL', 'ORB_L', 'SZZ', 'mcc_avg')
    pair('primary', 'P4', 'NAORB_SEL', 'ORB_L', 'SZZ', 'gmean_avg', kind='non_inferiority')
    pair('noise', 'N1', 'NAORB_SEL', 'NAORB', 'SZZ', 'mcc_avg')
    pair('noise', 'N2', 'NAORB_SEL', 'NAORB', 'SZZ', 'gmean_avg')
    for v in SZZ_VARIANTS:
        for metric in ('mcc_avg', 'gmean_avg'):
            pair('secondary', f'S_{v}_{metric}', 'NAORB_SEL', 'ORB_L', v, metric)
    t = pd.DataFrame(rows)
    t['p_holm'] = np.nan
    for family in ('primary', 'noise', 'secondary'):
        m = t.family == family
        t.loc[m, 'p_holm'] = _holm(t.loc[m, 'p'].to_numpy())
    prim = t[t.family == 'primary']
    met = bool((prim.p_holm < ALPHA_SEL).all() and (prim[prim.test != 'P4'].hodges_lehmann > 0).all())
    return t, met, same


ALPHA_LOPO = 0.05 / 3


def analyse_lopo(r):
    """Registered analysis of nslopo, fixed before the nslopo run.

    Unit: project; seeds averaged within a project; "SZZ" is the mean over the
    six SZZ label sets within a project; scoring against the reference labels.

    Selection. For each project p of the 21, every candidate in
    models.json["lopo_candidates"] is compared with ORB_L on the other 20
    projects: mean gain on SZZ labels in MCC and in G-mean. A candidate is
    eligible if its MCC gain is positive and its G-mean gain at least -0.01; the
    eligible candidate with the best mean rank of the two gains is selected,
    ties going to the earlier candidate in models.json. If none is eligible,
    NAORB (no smoothing) is used. NA-ORB's result on p is the selected
    candidate's result on p (noise rates for p were also estimated without p).

    This is the third test of the noise claim on the 18 reporting projects, so
    the primary tests use alpha = 0.05/3 (Bonferroni over the three rounds).
    Primary family (Holm over 4, on the 18 reporting projects):
      P1, P2  NA-ORB is better than ORB_tuned on SZZ labels in MCC and G-mean.
      P3      NA-ORB is better than ORB_L on SZZ labels in MCC.
      P4      NA-ORB is not worse than ORB_L in G-mean on SZZ labels by more than
              0.01 (one-sided, difference plus 0.01).
    Met only if all four are significant at 0.05/3 after Holm, with positive
    Hodges-Lehmann estimates for P1 to P3. Two-sided Wilcoxon signed-rank tests
    unless stated.
    Secondary family (Holm over 16): P3 and P4 on all 21 projects; NA-ORB
    against NAORB (the same learner without smoothing) on SZZ labels in MCC and
    G-mean, on the 18 projects; NA-ORB against ORB_L on each SZZ label set in
    MCC and G-mean, on the 18 projects.
    """
    from scipy.stats import wilcoxon
    from codebase.evaluation.metrics import paired_effect
    from experiments.run_phase2_impact import _holm
    candidates = list(json.loads(MODELS_FILE.read_text())['lopo_candidates'])
    per = r.groupby(['model', 'project', 'condition'])[['mcc_avg', 'gmean_avg']].mean()
    szz = per[per.index.get_level_values('condition') != 'oracle'].groupby(['model', 'project']).mean()
    every = sorted(r.project.unique())
    chosen = {}
    for p in every:
        rest = [q for q in every if q != p]
        base = szz.loc['ORB_L'].loc[rest]
        gains = pd.DataFrame({c: (szz.loc[c].loc[rest] - base).mean() for c in candidates}).T
        gains['order'] = range(len(gains))
        ok = gains[(gains.mcc_avg > 0) & (gains.gmean_avg >= -0.01)].copy()
        if ok.empty:
            chosen[p] = 'NAORB'
            continue
        ok['rank'] = (ok.mcc_avg.rank(ascending=False) + ok.gmean_avg.rank(ascending=False)) / 2
        chosen[p] = ok.sort_values(['rank', 'order']).index[0]
    rows = [dict(model='NAORB_LOPO', project=p, condition=c, **per.loc[(chosen[p], p, c)].to_dict())
            for p in every for c in LABELS]
    per = pd.concat([per, pd.DataFrame(rows).set_index(['model', 'project', 'condition'])])
    szz = per[per.index.get_level_values('condition') != 'oracle'].groupby(['model', 'project']).mean()
    reporting = [p for p in every if p not in TUNING]

    def view(model, condition, projects):
        f = szz if condition == 'SZZ' else per.xs(condition, level='condition')
        return f.loc[model].loc[projects].sort_index()

    out = []

    def pair(family, test, a, b, condition, metric, projects, kind='superiority'):
        x, y = view(a, condition, projects)[metric], view(b, condition, projects)[metric]
        e = paired_effect(x.to_numpy(), y.to_numpy())
        p = e['p_value']
        if kind == 'non_inferiority':
            p = float(wilcoxon(x.to_numpy() - y.to_numpy() + NI_MARGIN_NS, alternative='greater').pvalue)
        out.append(dict(family=family, test=test, model_a=a, model_b=b, condition=condition, metric=metric,
                        kind=kind, n=len(x), mean_a=float(x.mean()), mean_b=float(y.mean()),
                        projects_better=int((x > y).sum()), hodges_lehmann=e['hodges_lehmann'],
                        ci_low=e['ci_low'], ci_high=e['ci_high'], rank_biserial=e['rank_biserial'], p=p))

    pair('primary', 'P1', 'NAORB_LOPO', 'ORB_tuned', 'SZZ', 'mcc_avg', reporting)
    pair('primary', 'P2', 'NAORB_LOPO', 'ORB_tuned', 'SZZ', 'gmean_avg', reporting)
    pair('primary', 'P3', 'NAORB_LOPO', 'ORB_L', 'SZZ', 'mcc_avg', reporting)
    pair('primary', 'P4', 'NAORB_LOPO', 'ORB_L', 'SZZ', 'gmean_avg', reporting, kind='non_inferiority')
    pair('secondary', 'P3_all21', 'NAORB_LOPO', 'ORB_L', 'SZZ', 'mcc_avg', every)
    pair('secondary', 'P4_all21', 'NAORB_LOPO', 'ORB_L', 'SZZ', 'gmean_avg', every, kind='non_inferiority')
    pair('secondary', 'D_mcc', 'NAORB_LOPO', 'NAORB', 'SZZ', 'mcc_avg', reporting)
    pair('secondary', 'D_gmean', 'NAORB_LOPO', 'NAORB', 'SZZ', 'gmean_avg', reporting)
    for v in SZZ_VARIANTS:
        for metric in ('mcc_avg', 'gmean_avg'):
            pair('secondary', f'S_{v}_{metric}', 'NAORB_LOPO', 'ORB_L', v, metric, reporting)
    t = pd.DataFrame(out)
    t['p_holm'] = np.nan
    for family in ('primary', 'secondary'):
        m = t.family == family
        t.loc[m, 'p_holm'] = _holm(t.loc[m, 'p'].to_numpy())
    prim = t[t.family == 'primary']
    met = bool((prim.p_holm < ALPHA_LOPO).all() and (prim[prim.test != 'P4'].hodges_lehmann > 0).all())
    return t, met, chosen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--experiment', choices=['dev', 'test', 'repair', 'authors', 'rq2', 'dose', 'sens',
                                             'nsdev', 'nstest', 'nsdose', 'nsexplore', 'nssel', 'nslopo'],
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
        if a.experiment == 'nssel':
            r = selected_runs(r)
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
        if a.experiment == 'nslopo':
            t, met, chosen = analyse_lopo(r)
            t.to_csv(a.out / 'nslopo_results.csv', index=False)
            pd.Series(chosen, name='selected').to_csv(a.out / 'nslopo_selected.csv')
            print(t.drop(columns=['kind']).round(4).to_string(index=False))
            print('SELECTED ' + json.dumps(chosen))
            print('REQUIREMENT_MET_JSON ' + json.dumps(dict(met=met)))
        if a.experiment == 'nssel':
            t, met, same = analyse_ns_select(r)
            t.to_csv(a.out / 'nssel_results.csv', index=False)
            print(t.drop(columns=['kind']).round(4).to_string(index=False))
            print('REQUIREMENT_MET_JSON ' + json.dumps(dict(met=met, reference_identical=same)))
        if a.experiment == 'nstest':
            t, met, same = analyse_ns_test(r)
            t.to_csv(a.out / 'nstest_results.csv', index=False)
            print(t.drop(columns=['kind']).round(4).to_string(index=False))
            print('REQUIREMENT_MET_JSON ' + json.dumps(dict(met=met, reference_identical=same)))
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

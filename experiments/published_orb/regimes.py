"""Event streams for the evaluation regimes of Phases 2 and 3.

Each builder turns a project frame into the ('P' predict / 'T' train) event
sequence that the corresponding function in codebase/evaluation/regimes.py or
experiments/run_latency_factorial.py would produce, so that the published
learner can be run through the bridge or the batch driver under the same
regimes. `check()` replays the Python re-implementation through every builder
and compares with the committed results.
"""
from __future__ import annotations
import heapq
import numpy as np

from codebase.config import VERIFICATION_WAIT_DAYS
from experiments.published_orb.compare import events as events_real

W = VERIFICATION_WAIT_DAYS * 86400.0


def events_latency(frame, label, fixcol, mode):
    """prequential_latency: 'real' (tentative clean at t+W, positive at the fix),
    'uniform' (every label at t+W) or 'none' (every label right after scoring)."""
    if mode == 'real':
        yield from events_real(frame, label, fixcol)
        return
    y = frame[label].to_numpy(dtype=int)
    t = frame.author_ts.to_numpy(dtype=float)
    pending, tie = [], 0
    for i in range(len(frame)):
        while pending and pending[0][0] <= t[i]:
            ts, _, j, lab = heapq.heappop(pending)
            yield 'T', j, ts, lab
        yield 'P', i, t[i], None
        tie += 1
        heapq.heappush(pending, (t[i] if mode == 'none' else t[i] + W, tie, i, int(y[i])))


def events_chronological_online(frame, label):
    """chronological_online: learn the first half with immediate labels, then
    predict the second half with learning switched off."""
    y = frame[label].to_numpy(dtype=int)
    t = frame.author_ts.to_numpy(dtype=float)
    cut = max(1, min(len(frame) // 2, len(frame) - 1))
    for i in range(cut):
        yield 'T', i, t[i], int(y[i])
    for i in range(cut, len(frame)):
        yield 'P', i, t[i], None


def events_factorial(frame, label, fixcol, adaptive, delayed):
    """One cell of run_latency_factorial.run_cell: predict every commit, learn
    only while adaptive or before the midpoint, labels immediate or delayed."""
    y = frame[label].to_numpy(dtype=int)
    t = frame.author_ts.to_numpy(dtype=float)
    fx = frame[fixcol].to_numpy(dtype=float)
    cut = len(frame) // 2
    pending, tie = [], 0
    for i in range(len(frame)):
        learning = adaptive or i < cut
        if delayed and learning:
            while pending and pending[0][0] <= t[i]:
                ts, _, j, lab = heapq.heappop(pending)
                yield 'T', j, ts, lab
        yield 'P', i, t[i], None
        if not learning:
            continue
        if not delayed:
            yield 'T', i, t[i], int(y[i])
        elif y[i] == 1 and np.isfinite(fx[i]):
            if fx[i] <= t[i] + W:
                tie += 1
                heapq.heappush(pending, (fx[i], tie, i, 1))
            else:
                tie += 1
                heapq.heappush(pending, (t[i] + W, tie, i, 0))
                tie += 1
                heapq.heappush(pending, (fx[i], tie, i, 1))
        else:
            tie += 1
            heapq.heappush(pending, (t[i] + W, tie, i, 0))


def check(project='commons-scxml'):
    """Replay the re-implementation through each builder and compare with the
    committed Phase 2 and Phase 3 results for one project and seed."""
    import pandas as pd
    from codebase.config import ORB_CONFIG, RANDOM_SEEDS
    from codebase.evaluation.metrics import mcc, gmean
    from codebase.noise.injection import impute_fix_ts, load_bias_profiles
    from codebase.online.orb import ORB
    from experiments.published_orb.compare import ROOT, python_predictions, score
    from experiments.run_phase3_noise import make_noisy

    data = pd.read_csv(ROOT / 'data/processed/phase2_commits.csv')
    f = data[data.project == project].sort_values('author_ts').reset_index(drop=True)
    seed = RANDOM_SEEDS[0]
    ref = f.label_oracle.to_numpy(dtype=int)
    out = {}

    def run(stream):
        return python_predictions(ORB(seed=seed, **ORB_CONFIG), f, list(stream))

    # Phase 3 dose-response arms (uniform and real) and the no-latency arm.
    profiles = load_bias_profiles(str(ROOT / 'phase1_bias.json'))
    noisy = make_noisy(ref, 'fp_heavy', 0.1, seed, profiles)
    f['label_noisy'] = noisy
    d3 = pd.read_csv(ROOT / 'results/phase3/phase3_dose_response.csv')
    d0 = pd.read_csv(ROOT / 'results/phase3/phase3_dose_nolatency.csv')
    for mode, table in [('uniform', d3), ('none', d0)]:
        got = score(ref, run(events_latency(f, 'label_noisy', None, mode)))['mcc_avg']
        want = table[(table.project == project) & (table.seed == seed) & (table.profile == 'fp_heavy')
                     & (table.dose == 0.1) & (table.latency == mode)].mcc_avg.iloc[0]
        out[f'dose_{mode}'] = abs(got - want)
    g = impute_fix_ts(f, noisy, seed)
    got = score(ref, python_predictions(ORB(seed=seed, **ORB_CONFIG), g,
                                        list(events_latency(g, 'label_noisy', 'fix_ts_noisy', 'real'))))['mcc_avg']
    want = d3[(d3.project == project) & (d3.seed == seed) & (d3.profile == 'fp_heavy')
              & (d3.dose == 0.1) & (d3.latency == 'real')].mcc_avg.iloc[0]
    out['dose_real'] = abs(got - want)

    # Phase 2 chronological_online, scored on the second half.
    p2 = pd.read_csv(ROOT / 'results/phase2/phase2_results.csv')
    cut = max(1, min(len(f) // 2, len(f) - 1))
    pred = run(events_chronological_online(f, 'label_BSZZ'))
    row = p2[(p2.project == project) & (p2.seed == seed) & (p2.model == 'ORB') & (p2.train_label == 'BSZZ')
             & (p2.regime == 'chronological_online') & (p2.eval_mode == 'oracle')]
    out['chronological_online'] = abs(mcc(ref[cut:], pred) - row.mcc.iloc[0])

    # The latency factorial, every cell.
    lf = pd.read_csv(ROOT / 'results/phase2/latency_factorial.csv')
    lf = lf[(lf.project == project) & (lf.seed == seed)].iloc[0]
    half = len(f) // 2
    for name, adaptive, delayed in [('A_frozen_immediate', False, False), ('B_adaptive_immediate', True, False),
                                    ('C_adaptive_delayed', True, True), ('D_frozen_delayed', False, True)]:
        pred = run(events_factorial(f, 'label_oracle', 'fix_ts', adaptive, delayed))
        out[name] = abs(mcc(ref[half:], pred[half:]) - lf[f'{name}_mcc']) + \
            abs(gmean(ref[half:], pred[half:]) - lf[f'{name}_gmean'])
    return out


if __name__ == '__main__':
    print(check())

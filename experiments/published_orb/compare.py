"""Compare the frozen Phase 6 model with Cabral et al.'s V1.1 Java learner.

This is an external comparison after Phase 6, not a new independent confirmation.
The Java learner is unchanged; an adapter supplies exactly the training arrivals
used by the Python learners. Results are conditional on this common arrival
protocol and the release's recommended fixed settings, not a paper reproduction.
No parameters are selected using the 18 reporting projects.
"""
from __future__ import annotations
import argparse
import base64
import hashlib
import heapq
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from codebase.config import KAMEI_FEATURES, ORB_CONFIG, RANDOM_SEEDS, SZZ_VARIANTS
from codebase.evaluation.metrics import PrequentialTracker, paired_effect
from codebase.online.orb import ORB
from codebase.online.noise_aware_orb import NoiseAwareORB
from experiments.run_phase2_impact import _holm

ARCHIVE_SHA = 'b5222663e8ab7ecb17bc238f06b5702cf82b55c3d719168db6dcb2e10ace9ef0'
BINARY_SHA = {
    'WFL_OO_ORB_Oza': 'cd072c711abb5e3fac87eb473d23c51adb991d8fac577e70cea3f4e1efbec3b6',
    'OO_ORB_Oza': 'cc53d0a03e2359a2373c4796b5e7907e9133910324082065548787da05210a16',
}
HOLD = {'commons-scxml', 'opennlp', 'commons-math'}
MODELS = ['published_ORB_V1.1', 'adapted_ORB', 'NA(new)']


def events(frame, label, fixcol):
    """Same 90-day heap schedule and tie ordering as prequential_latency(real)."""
    pending, tie = [], 0
    for i, row in frame.iterrows():
        now = row.author_ts
        while pending and pending[0][0] <= now:
            ts, _, j, lab = heapq.heappop(pending)
            yield 'T', j, ts, lab
        yield 'P', i, now, None
        fix = row[fixcol]
        if row[label] == 1 and np.isfinite(fix):
            arrivals = [(fix, 1)] if fix <= now + 90 * 86400 else [(now + 90 * 86400, 0), (fix, 1)]
        else:
            arrivals = [(now + 90 * 86400, 0)]
        for ts, lab in arrivals:
            tie += 1
            heapq.heappush(pending, (ts, tie, i, lab))


def score(labels, predictions):
    tracker = PrequentialTracker(0.99)
    recall_defect, recall_clean = [], []
    for y, p in zip(labels, predictions):
        tracker.update(int(y), int(p))
        recall_defect.append(tracker.tp / max(tracker.tp + tracker.fn, 1e-9))
        recall_clean.append(tracker.tn / max(tracker.tn + tracker.fp, 1e-9))
    actual = np.asarray(labels, dtype=int)
    pred = np.asarray(predictions, dtype=int)
    tp = int(((actual == 1) & (pred == 1)).sum())
    fn = int(((actual == 1) & (pred == 0)).sum())
    tn = int(((actual == 0) & (pred == 0)).sum())
    fp = int(((actual == 0) & (pred == 1)).sum())
    return dict(tp=tp, fn=fn, tn=tn, fp=fp,
                recall_defect_total=tp/max(tp+fn,1), recall_clean_total=tn/max(tn+fp,1),
                mcc_avg=float(np.mean([h['mcc'] for h in tracker.history])),
                gmean_avg=float(np.mean([h['gmean'] for h in tracker.history])),
                recall_defect_avg=float(np.mean(recall_defect)),
                recall_clean_avg=float(np.mean(recall_clean)),
                recall_defect=float(recall_defect[-1]), recall_clean=float(recall_clean[-1]),
                mcc=tracker.mcc(), gmean=tracker.gmean(),
                predictions_b64=base64.b64encode(np.packbits(predictions).tobytes()).decode(),
                n_predictions=len(predictions))


def java_classpath(upstream, build):
    for name, expected in BINARY_SHA.items():
        p = upstream / f'bin/moa/classifiers/spdisc/meta/{name}.class'
        if hashlib.sha256(p.read_bytes()).hexdigest() != expected:
            raise ValueError(f'Upstream binary differs: {p}')
    return os.pathsep.join([str(build), str(upstream / 'bin'), str(upstream / 'lib/*')])


def java_predictions(frame, stream, cp, seed):
    x = frame[KAMEI_FEATURES].to_numpy(dtype=float)
    lines = []
    for op, i, ts, lab in stream:
        fields = [op, str(i), repr(float(ts)), 'NaN' if lab is None else str(lab)]
        lines.append(','.join(fields + [repr(v) for v in x[i].tolist()]))
    p = subprocess.run(['java', '-Xmx2g', '-cp', cp, 'PublishedORBBridge', str(seed)],
                       input='\n'.join(lines) + '\n', text=True, capture_output=True, timeout=600)
    if p.returncode:
        raise RuntimeError(p.stderr[-6000:])
    rows = [s.split(',') for s in p.stdout.splitlines()]
    expected = [i for op, i, _, _ in stream if op == 'P']
    if [int(s[0]) for s in rows] != expected:
        raise ValueError('Missing, duplicate or out-of-order Java predictions')
    return np.array([int(s[1]) for s in rows])


def python_predictions(model, frame, stream):
    x = frame[KAMEI_FEATURES].to_numpy(dtype=float)
    predictions = []
    for op, i, _, lab in stream:
        if op == 'T':
            model.learn_one(x[i], lab)
        else:
            predictions.append(model.predict_one(x[i]))
    return np.array(predictions)


def analyse(results):
    if results.project.nunique() != 18:
        raise ValueError('Only the full 18-project comparison gets inference')
    keys = ['project', 'condition', 'seed']
    if results.duplicated(keys + ['model']).any():
        raise ValueError('Duplicate results')
    if not np.isfinite(results[['mcc_avg', 'gmean_avg', 'mcc', 'gmean']].to_numpy()).all():
        raise ValueError('Non-finite result')
    counts = results.groupby(keys).model.agg(set)
    if len(counts) != 18 * 7 * len(RANDOM_SEEDS):
        raise ValueError('Incomplete project/source/seed grid')
    if not all(s == set(MODELS) for s in counts):
        raise ValueError('Incomplete model grid')
    if not all(set(g.seed) == set(RANDOM_SEEDS) for _, g in results.groupby(['project', 'condition', 'model'])):
        raise ValueError('Incomplete seed grid')
    per = results.groupby(['project', 'condition', 'model']).mcc_avg.mean().unstack()
    if set(per.index.get_level_values('condition')) != {'oracle', *SZZ_VARIANTS}:
        raise ValueError('Incomplete condition grid')
    views = {'pooled_szz': per.loc[(slice(None), SZZ_VARIANTS), :].groupby('project').mean()}
    views.update({c: per.xs(c, level='condition') for c in ['oracle', *SZZ_VARIANTS]})
    rows = []
    for view, f in views.items():
        for a in ['NA(new)', 'adapted_ORB']:
            b = MODELS[0]
            e = paired_effect(f[a].to_numpy(), f[b].to_numpy())
            rows.append(dict(view=view, model_a=a, model_b=b, n=18,
                             mean_a=f[a].mean(), mean_b=f[b].mean(),
                             projects_better=int((f[a] > f[b]).sum()), **e))
    out = pd.DataFrame(rows)
    out['p_holm'] = _holm(out.p_value.to_numpy())
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--upstream', type=Path)
    ap.add_argument('--build', type=Path)
    ap.add_argument('--project')
    ap.add_argument('--pilot', action='store_true')
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--analyse', action='store_true')
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if args.analyse:
        files = list(args.out.glob('*/runs.csv'))
        if files:
            data = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
        else:
            rows = []
            for log in args.out.glob('*.log'):
                for line in log.read_text().splitlines():
                    if 'RESULT_JSON ' in line:
                        rows.append(json.loads(line.split('RESULT_JSON ', 1)[1]))
            if not rows:
                raise ValueError('No result files or logged results')
            data = pd.DataFrame(rows)
        if data.duplicated(['project', 'condition', 'seed', 'model']).any():
            raise ValueError('Duplicate runs')
        data.to_csv(args.out / 'all_runs.csv', index=False)
        tests = analyse(data)
        tests.to_csv(args.out / 'tests.csv', index=False)
        print('Paired comparison results:')
        print(tests[['view', 'model_a', 'mean_a', 'mean_b', 'hodges_lehmann',
                     'ci_low', 'ci_high', 'projects_better', 'p_holm']].to_string(index=False))
        for row in tests.to_dict(orient='records'):
            print('TEST_JSON ' + json.dumps(row), flush=True)
        return
    if not args.upstream or not args.build or not args.project:
        ap.error('--upstream, --build and --project are required')
    cp = java_classpath(args.upstream.resolve(), args.build.resolve())
    path = ROOT / 'data/processed/phase2_commits.csv'
    data = pd.read_csv(path)
    frame = data[data.project == args.project].sort_values('author_ts').reset_index(drop=True)
    if frame.empty or (not args.pilot and args.project in HOLD):
        raise ValueError('Unknown project or tuning project in reporting stage')
    if not np.isfinite(frame[KAMEI_FEATURES + ['author_ts']].to_numpy(dtype=float)).all():
        raise ValueError('Non-finite features/timestamps')
    cfgfile = ROOT / 'results/phase6/phase6_frozen_config.json'
    frozen = json.loads(cfgfile.read_text())
    cfg = {k: frozen[k] for k in ['damp_scope', 'use_rescue', 'lambda_cap']}
    conds = [('oracle', 'label_oracle', 'fix_ts')] + [(v, f'label_{v}', f'fix_ts_{v}') for v in SZZ_VARIANTS]
    seeds = RANDOM_SEEDS[:1] if args.pilot else RANDOM_SEEDS
    rows = []
    for condition, label, fixcol in conds:
        stream = list(events(frame, label, fixcol))
        for seed in seeds:
            models = {MODELS[0]: None, 'adapted_ORB': ORB(seed=seed, **ORB_CONFIG),
                      'NA(new)': NoiseAwareORB(seed=seed, use_damp=True, **cfg, **ORB_CONFIG)}
            for name, model in models.items():
                start = time.monotonic()
                pred = (java_predictions(frame, stream, cp, seed) if model is None
                        else python_predictions(model, frame, stream))
                if len(pred) != len(frame) or not np.isin(pred, [0, 1]).all():
                    raise ValueError('Invalid predictions')
                rows.append(dict(project=args.project, condition=condition, seed=seed, model=name,
                                 n_commits=len(frame), seconds=time.monotonic() - start,
                                 **score(frame.label_oracle.to_numpy(), pred)))
                print('RESULT_JSON ' + json.dumps(rows[-1]), flush=True)
            pd.DataFrame(rows).to_csv(args.out / 'runs.csv', index=False)
            print(args.project, condition, seed, 'complete', flush=True)
    meta = dict(upstream_doi='10.5281/zenodo.2594681', archive_sha256=ARCHIVE_SHA,
                binaries=BINARY_SHA, recommended_params='100;0.4;10;12;1.5;3',
                ensemble_size=20, theta=0.99, wait_days=90, fading=0.99,
                pilot=args.pilot, seeds=list(seeds), frozen_config=frozen,
                dataset_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                frozen_sha256=hashlib.sha256(cfgfile.read_bytes()).hexdigest(),
                interpretation='Unmodified V1.1 learner with thesis delivery adapter; retrospective comparison')
    (args.out / 'provenance.json').write_text(json.dumps(meta, indent=2) + '\n')
    print('PROVENANCE_JSON ' + json.dumps(meta), flush=True)


if __name__ == '__main__':
    main()

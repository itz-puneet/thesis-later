"""Event streams, the Java bridge and prequential scoring for the published ORB.

`events` turns a project into the sequence of predictions ('P') and label
arrivals ('T') under 90-day verification latency. `java_predictions` runs
Cabral et al.'s V1.1 learner on such a stream through PublishedORBBridge, and
`score` summarises the predictions with the fading-factor prequential measures.
"""
from __future__ import annotations
import base64
import hashlib
import heapq
import os
from pathlib import Path
import subprocess
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from codebase.config import KAMEI_FEATURES
from codebase.evaluation.metrics import PrequentialTracker

ARCHIVE_SHA = 'b5222663e8ab7ecb17bc238f06b5702cf82b55c3d719168db6dcb2e10ace9ef0'
BINARY_SHA = {
    'WFL_OO_ORB_Oza': 'cd072c711abb5e3fac87eb473d23c51adb991d8fac577e70cea3f4e1efbec3b6',
    'OO_ORB_Oza': 'cc53d0a03e2359a2373c4796b5e7907e9133910324082065548787da05210a16',
}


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


def replay(model, frame, stream):
    """Feed a stream to any learner with learn_one/predict_one; return its predictions."""
    x = frame[KAMEI_FEATURES].to_numpy(dtype=float)
    predictions = []
    for op, i, _, lab in stream:
        if op == 'T':
            model.learn_one(x[i], lab)
        else:
            predictions.append(model.predict_one(x[i]))
    return np.array(predictions)

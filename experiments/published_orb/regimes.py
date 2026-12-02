"""Event streams for the online evaluation settings of RQ2 and RQ3.

Each builder turns a project frame into the ('P' predict / 'T' train) event
sequence of one setting, so that the published learner can be run through the
bridge or the batch driver under it. The prequential and chronological-online
builders follow codebase/evaluation/regimes.py; check.py verifies this.
"""
from __future__ import annotations
import heapq
import numpy as np

from codebase.config import VERIFICATION_WAIT_DAYS
from experiments.published_orb.stream import events as events_real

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
    """One cell of the latency factorial: predict every commit, learn only while
    adaptive or before the midpoint, labels immediate or delayed."""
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


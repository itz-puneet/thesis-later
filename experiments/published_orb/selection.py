"""Online choice between learners by their balanced error on the arriving (noisy) labels.

Under class-conditional label noise, the balanced error rate of any classifier on
the noisy labels is an increasing affine function of its balanced error on the
true labels (Menon et al., ICML 2015). Comparing learners by their balanced error
on the labels that have arrived so far therefore ranks them as their balanced
error on the true labels would, without access to the true labels.

`select_online` replays an event stream ('P' predictions and 'T' label arrivals,
as built by stream.events) for several learners that were run on the same
stream. Each learner learns from every label regardless of the choice, so the
choice can be computed from their prediction sequences. At each prediction the
learner with the lowest balanced error so far is used; until `warm` labels of
each class have arrived, and on ties, the preferred learner `default` is used.
When a label arrives, it is compared with the prediction each learner made for
that commit; a commit whose clean label is later replaced by a defect label is
counted once for each arrival.
"""
from __future__ import annotations
import base64
import numpy as np

WARM = 30


def decode(b64, n):
    """Predictions stored by stream.score as packed bits in base64."""
    return np.unpackbits(np.frombuffer(base64.b64decode(b64), dtype=np.uint8))[:n].astype(int)


def select_online(stream, predictions, default=-1, warm=WARM):
    """Return the chosen predictions and, for each prediction, the index of the learner used.

    stream: list of (op, commit, time, label); predictions: list of arrays, one per
    learner, with one entry per 'P' event in stream order.
    """
    order = [i for op, i, _, _ in stream if op == 'P']
    position = {i: k for k, i in enumerate(order)}
    preds = [np.asarray(p, dtype=int) for p in predictions]
    n = len(preds)
    default = default % n
    counts = np.zeros((n, 4))  # true pos, false neg, true neg, false pos against the arriving labels
    arrived = [0, 0]
    chosen, used = [], []
    for op, i, _, label in stream:
        k = position[i]
        if op == 'T':
            for j in range(n):
                p = int(preds[j][k])
                if label == 1:
                    counts[j, 0] += p
                    counts[j, 1] += 1 - p
                else:
                    counts[j, 2] += 1 - p
                    counts[j, 3] += p
            arrived[int(label)] += 1
            continue
        choice = default
        if min(arrived) >= warm:
            ber = 0.5 * (counts[:, 1] / np.maximum(counts[:, 0] + counts[:, 1], 1)
                         + counts[:, 3] / np.maximum(counts[:, 2] + counts[:, 3], 1))
            best = ber.min()
            if ber[default] > best:
                choice = int(np.flatnonzero(ber == best)[0])
        chosen.append(int(preds[choice][k]))
        used.append(choice)
    return np.array(chosen), np.array(used)

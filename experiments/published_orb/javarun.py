"""Run the published learner (or NAORB) for many settings over one event stream."""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import subprocess
import tempfile
import numpy as np

from codebase.config import KAMEI_FEATURES


def event_lines(frame, stream):
    x = frame[KAMEI_FEATURES].to_numpy(dtype=float)
    return '\n'.join(','.join([op, str(i), repr(float(ts)), 'NaN' if lab is None else str(lab)]
                              + [repr(v) for v in x[i].tolist()]) for op, i, ts, lab in stream) + '\n'


def grid_runs(lines, configs, seeds, cp, workers=None):
    """Run every config with every seed in parallel JVMs.

    Returns {(config_index, seed): (predictions, rescued, mean_positive_weight)}.
    """
    workers = workers or min(4, os.cpu_count() or 1, len(configs))
    chunks = [idx for idx in (list(range(len(configs)))[w::workers] for w in range(workers)) if idx]
    with tempfile.TemporaryDirectory(prefix='orb-grid-') as folder:
        def one(w_idx):
            w, idx = w_idx
            path = Path(folder) / f'configs{w}.txt'
            path.write_text(''.join(configs[i] + '\n' for i in idx))
            p = subprocess.run(['java', '-Xmx3g', '-cp', cp, 'PublishedORBGrid', str(path),
                                ','.join(map(str, seeds))], input=lines, text=True,
                               capture_output=True, timeout=6 * 3600)
            if p.returncode:
                raise RuntimeError(p.stderr[-6000:])
            rows = {}
            for row in p.stdout.split():
                c, seed, bits, rescued, weight = row.split(',')
                rows[(idx[int(c)], int(seed))] = (np.frombuffer(bits.encode(), dtype=np.uint8) - 48,
                                                  int(rescued), float(weight))
            return rows
        out = {}
        with ThreadPoolExecutor(len(chunks)) as pool:
            for rows in pool.map(one, enumerate(chunks)):
                out.update(rows)
    if len(out) != len(configs) * len(seeds):
        raise ValueError('Missing grid runs')
    return out

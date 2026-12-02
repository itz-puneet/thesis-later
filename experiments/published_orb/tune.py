"""Tune Cabral et al.'s published ORB (V1.1) the way its authors did.

The paper chose ORB's settings by a grid search (Section VI, RQ4 setup). This
runner repeats that grid on the three tuning projects only, so that the
published learner is compared with new models at settings fitted to this data
and not at the settings chosen for the paper's datasets.

Stage grid1: the paper's grid for ORB's own parameters, 3^6 = 729 settings,
    window {50,100,200}, th {0.3,0.4,0.5}, l0 {5,10,15}, l1 {6,12,18},
    m {1.5,2,e}, noise threshold n {3,5,7}; 20 trees, decay 0.99 (the paper's
    chosen shared values).
Stage grid2: the paper's grid for the shared parameters, ensemble size
    {10,20,30,40} x decay {0.9,0.99,0.999}, with the grid1 winner.
The waiting time stays at the thesis's 90 days in both stages.

Training labels: the six SZZ label sets (the noisy-label setting the thesis is
about), delivered with the thesis's 90-day schedule; scoring against the
reference labels; seeds RANDOM_SEEDS[:3]; tuning projects commons-scxml,
opennlp, commons-math.

Selection rule, fixed before any run: average each setting's seed-averaged
time-averaged MCC and G-mean over the 3 projects x 6 label sets; rank all
settings on each of the two measures; choose the best mean rank; break ties by
the higher G-mean, then the higher MCC.
"""
from __future__ import annotations
import argparse
import itertools
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile
import numpy as np
import pandas as pd

from codebase.config import KAMEI_FEATURES, RANDOM_SEEDS, SZZ_VARIANTS
from experiments.published_orb.compare import ROOT, events, java_classpath, java_predictions, score

TUNING = ('commons-scxml', 'opennlp', 'commons-math')
SEEDS = RANDOM_SEEDS[:3]
DEFAULT = '100;0.4;10;12;1.5;3|20|0.99'
OUT = ROOT / 'results/published_orb_tuning'


def fmt(v):
    return repr(float(v)) if isinstance(v, float) else str(v)


def grid1():
    return ['|'.join([';'.join(fmt(v) for v in p), '20', '0.99']) for p in itertools.product(
        [50, 100, 200], [0.3, 0.4, 0.5], [5, 10, 15], [6, 12, 18], [1.5, 2.0, math.e], [3, 5, 7])]


def grid2(best_orb_params):
    return [f'{best_orb_params}|{s}|{t}' for s in (10, 20, 30, 40) for t in (0.9, 0.99, 0.999)]


def event_lines(frame, stream):
    x = frame[KAMEI_FEATURES].to_numpy(dtype=float)
    return '\n'.join(','.join([op, str(i), repr(float(ts)), 'NaN' if lab is None else str(lab)]
                              + [repr(v) for v in x[i].tolist()]) for op, i, ts, lab in stream) + '\n'


def grid_predictions(lines, configs, seeds, cp, workers=min(4, os.cpu_count() or 1)):
    """Run the configs in `workers` parallel JVMs; return {(config_index, seed): predictions}."""
    chunks = [list(range(len(configs)))[w::workers] for w in range(workers)]
    procs = []
    with tempfile.TemporaryDirectory(prefix='orb-grid-') as folder:
        for w, idx in enumerate(chunks):
            if not idx:
                continue
            path = Path(folder) / f'configs{w}.txt'
            path.write_text(''.join(configs[i] + '\n' for i in idx))
            p = subprocess.Popen(['java', '-Xmx3g', '-cp', cp, 'PublishedORBGrid', str(path),
                                  ','.join(map(str, seeds))], stdin=subprocess.PIPE,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            procs.append((idx, p))
        out = {}
        for idx, p in procs:
            stdout, stderr = p.communicate(lines, timeout=6 * 3600)
            if p.returncode:
                raise RuntimeError(stderr[-6000:])
            for row in stdout.split():
                c, seed, bits = row.split(',')
                out[(idx[int(c)], int(seed))] = np.frombuffer(bits.encode(), dtype=np.uint8) - 48
    if len(out) != len(configs) * len(seeds):
        raise ValueError('Missing grid runs')
    return out


def run(project, source, stage, cp, best=None):
    configs = grid1() if stage == 'grid1' else grid2(best)
    data = pd.read_csv(ROOT / 'data/processed/phase2_commits.csv')
    frame = data[data.project == project].sort_values('author_ts').reset_index(drop=True)
    truth = frame.label_oracle.to_numpy(dtype=int)
    for source in [source]:
        stream = list(events(frame, f'label_{source}', f'fix_ts_{source}'))
        lines = event_lines(frame, stream)
        # The batch driver must give the bridge's predictions for the default settings.
        check = grid_predictions(lines, [DEFAULT], SEEDS[:1], cp, workers=1)[(0, SEEDS[0])]
        if not np.array_equal(check, java_predictions(frame, stream, cp, SEEDS[0])):
            raise ValueError('Batch driver differs from the bridge')
        preds = grid_predictions(lines, configs, SEEDS, cp)
        for (c, seed), pred in sorted(preds.items()):
            if len(pred) != len(truth):
                raise ValueError('Prediction count differs')
            s = score(truth, pred)
            row = dict(stage=stage, project=project, source=source, config=configs[c], seed=seed,
                       **{k: s[k] for k in ('mcc_avg', 'gmean_avg', 'mcc', 'gmean')})
            print('RESULT_JSON ' + json.dumps(row), flush=True)


def select(r):
    """The selection rule of the module docstring."""
    per = r.groupby(['config', 'project', 'source'])[['mcc_avg', 'gmean_avg']].mean()
    cells = per.groupby('config').size()
    if cells.nunique() != 1 or cells.iloc[0] != len(TUNING) * len(SZZ_VARIANTS):
        raise ValueError('Incomplete tuning grid')
    s = per.groupby('config').mean()
    s['rank_mcc'] = s.mcc_avg.rank(ascending=False)
    s['rank_gmean'] = s.gmean_avg.rank(ascending=False)
    s['mean_rank'] = (s.rank_mcc + s.rank_gmean) / 2
    return s.sort_values(['mean_rank', 'gmean_avg', 'mcc_avg'], ascending=[True, False, False])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--upstream', type=Path)
    ap.add_argument('--build', type=Path)
    ap.add_argument('--project', choices=TUNING)
    ap.add_argument('--source', choices=SZZ_VARIANTS)
    ap.add_argument('--stage', choices=['grid1', 'grid2'], required=True)
    ap.add_argument('--analyse', type=Path, help='folder of job logs to analyse')
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if a.analyse:
        rows = [json.loads(line.split('RESULT_JSON ', 1)[1]) for log in sorted(a.analyse.glob('*.log'))
                for line in log.read_text().splitlines() if 'RESULT_JSON ' in line]
        r = pd.DataFrame(rows)
        r = r[r.stage == a.stage]
        if r.duplicated(['config', 'project', 'source', 'seed']).any():
            raise ValueError('Duplicate runs')
        r.to_csv(OUT / f'{a.stage}_runs.csv', index=False)
        ranked = select(r)
        ranked.to_csv(OUT / f'{a.stage}_ranking.csv')
        best = ranked.index[0]
        default = ranked.loc[DEFAULT] if DEFAULT in ranked.index else None
        result = dict(stage=a.stage, selected=best, n_settings=len(ranked),
                      selected_mcc_avg=float(ranked.iloc[0].mcc_avg), selected_gmean_avg=float(ranked.iloc[0].gmean_avg),
                      default=DEFAULT, default_mcc_avg=None if default is None else float(default.mcc_avg),
                      default_gmean_avg=None if default is None else float(default.gmean_avg),
                      default_mean_rank=None if default is None else float(default.mean_rank),
                      tuning_projects=list(TUNING), seeds=list(SEEDS), sources=list(SZZ_VARIANTS))
        (OUT / f'{a.stage}_selection.json').write_text(json.dumps(result, indent=1) + '\n')
        print(ranked.head(15).round(4).to_string())
        print('SELECTION_JSON ' + json.dumps(result), flush=True)
        return
    if not (a.upstream and a.build and a.project and a.source):
        ap.error('--upstream, --build, --project and --source are required')
    cp = java_classpath(a.upstream.resolve(), a.build.resolve())
    best = None
    if a.stage == 'grid2':
        best = json.loads((OUT / 'grid1_selection.json').read_text())['selected'].split('|')[0]
    run(a.project, a.source, a.stage, cp, best)


if __name__ == '__main__':
    main()

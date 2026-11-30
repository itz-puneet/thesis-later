"""Small synthetic checks; no thesis project is evaluated here."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from experiments.published_orb.compare import events, java_predictions, java_classpath, python_predictions, score
from codebase.config import KAMEI_FEATURES, ORB_CONFIG
from codebase.online.orb import ORB
from codebase.evaluation.regimes import prequential_latency


def main(upstream, build):
    day = 86400
    d = pd.DataFrame([{**dict.fromkeys(KAMEI_FEATURES, 0.0),
                       'author_ts': float(1000000000 + t * day),
                       'label': y, 'label_oracle': i % 2,
                       'fix_ts': float(1000000000 + ft * day) if ft is not None else np.nan}
                      for i, (t, y, ft) in enumerate([(0,1,5),(1,1,100),(2,1,None),
                                                    (3,0,None),(5,0,None),(93,0,None),
                                                    (101,0,None),(200,0,None)])])
    d['la'] = np.arange(len(d), dtype=float)
    d['fix'] = (np.arange(len(d)) % 2).astype(float)
    stream = list(events(d, 'label', 'fix_ts'))
    arrivals = [(i, int((ts-1000000000)/day), y) for op,i,ts,y in stream if op=='T']
    assert (0,5,1) in arrivals
    assert (1,91,0) in arrivals and (1,100,1) in arrivals
    assert (2,92,0) in arrivals and not any(i==2 and y==1 for i,_,y in arrivals)
    assert [i for op,i,_,_ in stream if op=='P'] == list(range(len(d)))
    old = prequential_latency(ORB(seed=7, **ORB_CONFIG), d, 'label', eval_label_col='label_oracle', fix_ts_col='fix_ts')
    pred = python_predictions(ORB(seed=7, **ORB_CONFIG), d, stream)
    for k,v in score(d.label_oracle, pred).items():
        assert np.isclose(v,old[k]), (k,v,old[k])
    cp = java_classpath(Path(upstream).resolve(), Path(build).resolve())
    a = java_predictions(d,stream,cp,7)
    b = java_predictions(d,stream,cp,7)
    assert np.array_equal(a,b)
    changed = d.copy(); changed['label_oracle'] = 1-d.label_oracle
    assert np.array_equal(a,java_predictions(changed,stream,cp,7)), 'Reference labels must not reach Java'
    print('PASS: early/late/missing fixes, event order, Python parity, Java determinism, reference isolation')


if __name__ == '__main__':
    main(*sys.argv[1:])

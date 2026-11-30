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
    measured = score(d.label_oracle, pred)
    for k in ('mcc_avg', 'gmean_avg', 'mcc', 'gmean'):
        assert np.isclose(measured[k],old[k]), (k,measured[k],old[k])
    assert score([1,0,1,0],[1,0,0,1])['recall_defect_avg'] > 0
    assert score([1,0],[1,0])['recall_defect'] == 1.0
    assert score([1,0],[1,0])['recall_clean'] == 1.0
    cp = java_classpath(Path(upstream).resolve(), Path(build).resolve())
    a = java_predictions(d,stream,cp,7)
    b = java_predictions(d,stream,cp,7)
    assert np.array_equal(a,b)
    changed = d.copy(); changed['label_oracle'] = 1-d.label_oracle
    assert np.array_equal(a,java_predictions(changed,stream,cp,7)), 'Reference labels must not reach Java'
    from experiments.published_orb.authors_data import release_events
    author = d.iloc[:7].copy()
    author['author_ts'] = 1000000000 + np.array([0,1,2,3,94,100,101])*day
    author['commit_type'] = [0,2,3,1,0,3,0]
    author_stream = list(release_events(author))
    assert [i for op,i,_,_ in author_stream if op=='P'] == [0,1,3,4,6]
    assert ('T',2,float(1000000000+2*day),1) in author_stream
    assert not any(op=='P' and i in (2,5) for op,i,_,_ in author_stream)
    arrival = [(i,int((ts-1000000000)/day),lab) for op,i,ts,lab in author_stream if op=='T']
    assert (0,90,0) in arrival and (3,93,0) in arrival
    native = java_predictions(author,author_stream,cp,7)
    assert len(native)==5
    assert np.array_equal(native,java_predictions(author,author_stream,cp,7))
    print('PASS: timing, Python parity, Java determinism, reference isolation, recall, author notification rows')


if __name__ == '__main__':
    main(*sys.argv[1:])

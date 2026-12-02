"""The authors' V1.1 ARFF files and their native label timing.

Rows 0/1/2 are scored commits. Type-3 rows deliver a defect label and are not
scored. The original file order, fix notifications and 90-day clean-label delay
are retained. Labels are the release's SZZ labels, not an independent
reference. Used by evaluate.py (experiment `authors`) and native_paper.py.
"""
from __future__ import annotations
import csv
import heapq
import numpy as np
import pandas as pd
from codebase.config import KAMEI_FEATURES

PAPER = ('fabric', 'jgroups', 'camel', 'tomcat', 'brackets', 'neutron',
         'spring-integration', 'broadleaf', 'nova', 'npm')
ALL = (*PAPER, 'matplotlib', 'sentry', 'wagtail', 'zulip')


def load_arff(path):
    lines = path.read_text().splitlines()
    names, start = [], None
    for i,line in enumerate(lines):
        if line.lower().startswith('@attribute'):
            names.append(line.split()[1].strip("'\""))
        if line.strip().lower() == '@data':
            start = i+1; break
    if start is None or len(names) != 17:
        raise ValueError('Unexpected release ARFF header')
    content = [(i+1,l) for i,l in enumerate(lines[start:],start) if l.strip() and not l.lstrip().startswith('%')]
    records, excluded = [], []
    for lineno,line in content:
        fields = next(csv.reader([line],skipinitialspace=True))
        if len(fields) != 17:
            if lineno != content[-1][0]:
                raise ValueError(f'Malformed interior record at {lineno}')
            excluded.append(dict(line=lineno,reason='Incomplete final record',n_fields=len(fields)))
            continue
        records.append(dict(zip(names,[v.strip() for v in fields])))
    d=pd.DataFrame(records).rename(columns={'entrophy':'entropy','author_date_unix_timestamp':'author_ts'})
    for name in ('fix','contains_bug'):
        if not d[name].isin(['False','True']).all():
            raise ValueError(f'Invalid Boolean {name}')
        d[name]=d[name].map({'False':0,'True':1})
    for name in [*KAMEI_FEATURES,'author_ts','commit_type']:
        d[name]=pd.to_numeric(d[name],errors='raise')
    if not np.isfinite(d[[*KAMEI_FEATURES,'author_ts']].to_numpy(dtype=float)).all():
        raise ValueError('Non-finite release data')
    if not d.commit_type.isin([0,1,2,3]).all() or not d.author_ts.is_monotonic_increasing:
        raise ValueError('Unexpected commit types or non-chronological file')
    if not (d.contains_bug.eq(d.commit_type.ne(0).astype(int))).all():
        raise ValueError('Release label disagrees with event type')
    return d, excluded


def release_events(frame):
    """Match native WFL timing: clean queue drains only before a prediction."""
    pending, tie = [], 0
    for i,row in frame.iterrows():
        now=float(row.author_ts); typ=int(row.commit_type)
        if typ == 3:
            yield 'T',i,now,1
            continue
        while pending and pending[0][0] <= now:
            ts,_,j=heapq.heappop(pending)
            yield 'T',j,ts,0
        yield 'P',i,now,None
        if typ in (0,1):
            tie+=1
            heapq.heappush(pending,(now+90*86400,tie,i))


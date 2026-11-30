"""Frozen models on the authors' V1.1 ARFF files; no additional tuning.

Rows 0/1/2 are scored commits. Type-3 rows deliver a defect label and are not
scored. The original file order, fix notifications and 90-day clean-label delay
are retained. Primary cohort: the 10 paper projects; all 14 release projects are
a secondary cohort. Labels are the release's SZZ labels, not an independent
reference. Earlier adapted-ORB experiments already used this release, so these
are additional benchmarks rather than wholly unseen projects.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import heapq
import json
from pathlib import Path
import time
import numpy as np
import pandas as pd
from codebase.config import KAMEI_FEATURES, ORB_CONFIG, RANDOM_SEEDS
from codebase.evaluation.metrics import paired_effect
from codebase.online.orb import ORB
from codebase.online.noise_aware_orb import NoiseAwareORB
from experiments.run_phase2_impact import _holm
from experiments.published_orb.compare import ROOT, MODELS, ARCHIVE_SHA, BINARY_SHA, java_classpath, java_predictions, python_predictions, score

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


def analyse(res):
    keys=['project','seed','model']
    if res.duplicated(keys).any() or set(res.project)!=set(ALL):
        raise ValueError('Incomplete or duplicate release projects')
    if not all(set(g.model)==set(MODELS) for _,g in res.groupby(['project','seed'])):
        raise ValueError('Incomplete model grid')
    if not all(set(g.seed)==set(RANDOM_SEEDS) for _,g in res.groupby(['project','model'])):
        raise ValueError('Incomplete seeds')
    p=res.groupby(['project','model']).mcc_avg.mean().unstack()
    rows=[]
    for cohort,projects in [('paper10',PAPER),('release14',ALL)]:
        f=p.loc[list(projects)]
        for a in ['NA(new)','adapted_ORB']:
            b=MODELS[0];e=paired_effect(f[a].to_numpy(),f[b].to_numpy())
            rows.append(dict(cohort=cohort,model_a=a,model_b=b,n=len(f),
                             mean_a=f[a].mean(),mean_b=f[b].mean(),
                             projects_better=int((f[a]>f[b]).sum()),**e))
    t=pd.DataFrame(rows);t['p_holm']=_holm(t.p_value.to_numpy());return t


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--upstream',type=Path);ap.add_argument('--build',type=Path)
    ap.add_argument('--project',choices=ALL);ap.add_argument('--pilot',action='store_true')
    ap.add_argument('--out',type=Path,required=True);ap.add_argument('--analyse',action='store_true')
    a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    if a.analyse:
        rows=[]
        for log in a.out.glob('*.log'):
            for line in log.read_text().splitlines():
                if 'RESULT_JSON ' in line:rows.append(json.loads(line.split('RESULT_JSON ',1)[1]))
        r=pd.DataFrame(rows);t=analyse(r)
        r.to_csv(a.out/'all_runs.csv',index=False);t.to_csv(a.out/'tests.csv',index=False)
        print(t[['cohort','model_a','mean_a','mean_b','hodges_lehmann','ci_low','ci_high','projects_better','p_holm']].to_string(index=False))
        for row in t.to_dict(orient='records'):print('TEST_JSON '+json.dumps(row),flush=True)
        return
    if not a.upstream or not a.build or not a.project:ap.error('Missing runtime paths/project')
    cp=java_classpath(a.upstream.resolve(),a.build.resolve())
    path=a.upstream/'datasets'/f'{a.project}.arff'
    d,excluded=load_arff(path);stream=list(release_events(d))
    scored=[i for op,i,_,_ in stream if op=='P'];truth=d.loc[scored,'contains_bug'].to_numpy()
    assert len(scored)==int(d.commit_type.ne(3).sum())
    cfg=json.loads((ROOT/'results/phase6/phase6_frozen_config.json').read_text())
    cfg={k:cfg[k] for k in ('damp_scope','use_rescue','lambda_cap')}
    rows=[]
    for seed in (RANDOM_SEEDS[:1] if a.pilot else RANDOM_SEEDS):
        models={MODELS[0]:None,'adapted_ORB':ORB(seed=seed,**ORB_CONFIG),
                'NA(new)':NoiseAwareORB(seed=seed,use_damp=True,**cfg,**ORB_CONFIG)}
        for name,model in models.items():
            start=time.monotonic()
            pred=java_predictions(d,stream,cp,seed) if model is None else python_predictions(model,d,stream)
            assert len(pred)==len(truth)
            row=dict(project=a.project,condition='release_SZZ',seed=seed,model=name,
                     n_commits=len(scored),n_fix_events=int(d.commit_type.eq(3).sum()),
                     seconds=time.monotonic()-start,**score(truth,pred))
            rows.append(row);print('RESULT_JSON '+json.dumps(row),flush=True)
            pd.DataFrame(rows).to_csv(a.out/'runs.csv',index=False)
    meta=dict(dataset='authors_V1.1',upstream_doi='10.5281/zenodo.2594681',
              archive_sha256=ARCHIVE_SHA,binaries=BINARY_SHA,
              recommended_params='100;0.4;10;12;1.5;3',ensemble_size=20,theta=0.99,
              fading=0.99,seeds=list(RANDOM_SEEDS[:1] if a.pilot else RANDOM_SEEDS),
              paper_cohort=a.project in PAPER,file=str(path.name),arff_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
              n_valid_rows=len(d),n_scored_commits=len(scored),excluded_records=excluded,
              protocol='Native commit types; fixed 90-day clean delay; type 3 training only',
              independent_reference=False,pilot=a.pilot,frozen_config=cfg)
    (a.out/'provenance.json').write_text(json.dumps(meta,indent=2)+'\n')
    print('PROVENANCE_JSON '+json.dumps(meta),flush=True)


if __name__=='__main__':main()

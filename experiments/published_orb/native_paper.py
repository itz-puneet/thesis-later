"""Paper validation using the archived task, learners and class-wise evaluator.

The PDF's bold selected settings are used directly, with 30 deterministic seeds.
V1.0 hard-codes the selected boost parameters; V1.1 exposes them as options.
No learner is retuned. Original per-project Table II values are reported beside
the new means; closeness is assessed per project, not just by an overall mean.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import numpy as np
import pandas as pd
from codebase.config import ORB_CONFIG
from codebase.evaluation.metrics import paired_effect
from codebase.online.orb import ORB
from codebase.online.noise_aware_orb import NoiseAwareORB
from experiments.run_phase2_impact import _holm
from experiments.published_orb.authors_data import PAPER, load_arff, release_events
from experiments.published_orb.compare import ROOT, ARCHIVE_SHA, BINARY_SHA, python_predictions, score

ORIGINAL_ARCHIVE_SHA = 'c7187bfcc1cec72f118e32f69cca6fdba4bae39c56035398cf660e22f8ab472f'
TASK_BINARIES = {
    'tasks/EvaluatePrequentialWFL': '747a36bc543d85040a8a43bc6a3bba587285625c45da5e42108366f773bfb129',
    'evaluation/FadingFactorEachClassPerformanceEvaluator': '25ec8ff33eef69ced954beb07cdac24b45e55e0426588605e039f2d443def123',
    'evaluation/EachClassPerformanceEvaluator': '7c853680a88eeb8ad6e4d7cea6e8161b384b95d95b8291686d19c3b5ba3b4a4e',
}
ORIGINAL_BINARIES = {
    'WFL_OO_ORB_Oza': 'e6eda58967e416655c73578721a2d2c0a262b256f0a66c35d417350f9b518478',
    'OO_ORB_Oza': '4c4c2f66187435f63f4ef339ce3ae32445bee31f2a696d281cced6be590acebc',
}
MODELS = ('paper_ORB_v1.0', 'native_ORB_V1.1', 'adapted_ORB', 'NA(new)')
SEEDS = tuple(range(30))
# Table II: project mean and execution standard deviation, converted from percent.
PUBLISHED = dict(zip(PAPER, [(.6093,.0087),(.5776,.0096),(.6363,.0050),
                           (.6018,.0080),(.6366,.0048),(.7992,.0046),
                           (.5220,.0083),(.6197,.0076),(.7568,.0096),(.5426,.0091)]))
PAPER_METRICS = ['paper_gmean_avg', 'paper_recall_defect_avg', 'paper_recall_clean_avg']


def native_classpath(upstream, build, original=False):
    expected = dict(TASK_BINARIES)
    expected.update({'classifiers/spdisc/meta/'+k: v for k,v in
                     (ORIGINAL_BINARIES if original else BINARY_SHA).items()})
    for name,digest in expected.items():
        if hashlib.sha256((upstream/'bin/moa'/f'{name}.class').read_bytes()).hexdigest() != digest:
            raise ValueError(f'Unexpected native executable: {name}')
    return os.pathsep.join([str(build.resolve()),str(upstream.resolve()/'bin'),str(upstream.resolve()/'lib/*')])


def run_java(cp, args, content=None):
    p=subprocess.run(['java','-Xmx2g','-Duser.timezone=UTC','-cp',cp,'NativePaperTask',*args],
                     input=content,text=True,capture_output=True,timeout=600)
    if p.returncode: raise RuntimeError(p.stderr[-6000:]+p.stdout[-1000:])
    return p.stdout


def archived_score(truth, pred, cp):
    if len(truth)!=len(pred): raise ValueError('Prediction length mismatch')
    content=''.join(f'{int(y)},{int(p)}\n' for y,p in zip(truth,pred))
    measured=json.loads(run_java(cp,['score'],content))
    if measured.pop('n')!=len(truth): raise ValueError('Incomplete archived scoring')
    return measured


def native_predictions(arff, truth, cp, seed, version, profile=False, dense=False):
    with tempfile.TemporaryDirectory(prefix='native-orb-') as folder:
        metrics,predictions=Path(folder)/'metrics.csv',Path(folder)/'predictions.csv'
        args=[str(arff.resolve()),str(seed),str(metrics),str(predictions),version]
        if profile: args.append('profile')
        elif dense: args.append('dense')
        output=run_java(cp,args)
        if 'NATIVE_TASK_DONE' not in output: raise ValueError('Native task did not finish')
        values=np.loadtxt(predictions,delimiter=',',dtype=int,ndmin=2)
        if values.shape!=(len(truth),2) or not np.array_equal(values[:,1],truth):
            raise ValueError('Native prediction order, count or scoring truth differs')
        pred=values[:,0]
        if not np.isin(pred,[0,1]).all(): raise ValueError('Invalid native prediction')
        rescored=archived_score(truth,pred,cp)
        if metrics.stat().st_size:
            trajectory=pd.read_csv(metrics)
            r0=trajectory['recall (true positive) for class 0 (percent)'].to_numpy()/100
            r1=trajectory['recall (true positive) for class 1 (percent)'].to_numpy()/100
            if dense or profile:
                if len(trajectory)!=len(truth): raise ValueError('Incomplete native metric trajectory')
                measured=dict(paper_gmean_avg=float(np.sqrt(r0*r1).mean()),
                              paper_recall_clean_avg=float(r0.mean()),paper_recall_defect_avg=float(r1.mean()))
            else:
                if len(trajectory)!=1: raise ValueError('Unexpected sparse native output')
                measured=dict(paper_gmean=float(np.sqrt(r0[-1]*r1[-1])),
                              paper_recall_clean=float(r0[-1]),paper_recall_defect=float(r1[-1]))
            for k,value in measured.items():
                if not np.isclose(value,rescored[k],atol=1e-12,rtol=0):
                    raise ValueError(f'Archived task versus saved-prediction scoring differs: {k}')
        elif dense or profile:
            raise ValueError('Missing dense native trajectory')
    return pred,rescored


def clean_arff(source, target, excluded):
    omitted={record['line'] for record in excluded}
    target.write_text(''.join(line+'\n' for i,line in enumerate(source.read_text().splitlines(),1) if i not in omitted))


def analyse(r, out):
    if r.duplicated(['project','seed','model']).any() or set(r.project)!=set(PAPER):
        raise ValueError('Duplicate or incomplete paper projects')
    if len(r)!=len(PAPER)*len(SEEDS)*len(MODELS): raise ValueError('Incomplete native grid')
    if not all(set(g.model)==set(MODELS) for _,g in r.groupby(['project','seed'])):
        raise ValueError('Incomplete model grid')
    if not all(set(g.seed)==set(SEEDS) for _,g in r.groupby(['project','model'])):
        raise ValueError('Incomplete seeds')
    metrics=['mcc_avg','gmean_avg',*PAPER_METRICS]
    if not np.isfinite(r[metrics].to_numpy()).all(): raise ValueError('Non-finite metric')
    per=r.groupby(['project','model'])[metrics].mean().reset_index()
    summary=per.groupby('model')[metrics].mean().reset_index()
    tests=[]
    for metric in ['paper_gmean_avg','mcc_avg']:
        paired=per.pivot(index='project',columns='model',values=metric)
        for a in ['NA(new)','adapted_ORB']:
            for b in MODELS[:2]:
                tests.append(dict(metric=metric,model_a=a,model_b=b,n=10,
                                  mean_a=paired[a].mean(),mean_b=paired[b].mean(),
                                  projects_better=int((paired[a]>paired[b]).sum()),
                                  **paired_effect(paired[a].to_numpy(),paired[b].to_numpy())))
    tests=pd.DataFrame(tests);tests['p_holm']=_holm(tests.p_value.to_numpy())
    replication=[]
    for (project,model),g in r[r.model.isin(MODELS[:2])].groupby(['project','model']):
        mean,std=g.paper_gmean_avg.mean(),g.paper_gmean_avg.std(ddof=1)
        paper,paper_std=PUBLISHED[project]
        replication.append(dict(project=project,model=model,rerun_gmean=mean,rerun_std=std,
                                paper_gmean=paper,paper_std=paper_std,delta=mean-paper,
                                combined_monte_carlo_se=float(np.sqrt((std**2+paper_std**2)/30))))
    replication=pd.DataFrame(replication)
    for filename,frame in [('summary',summary),('per_project',per),('tests',tests),('replication',replication)]:
        frame.to_csv(out/f'{filename}.csv',index=False)
    print(summary.round(6).to_string(index=False))
    print(replication.round(6).to_string(index=False))
    for tag,frame in [('SUMMARY_JSON',summary),('REPLICATION_JSON',replication),('TEST_JSON',tests)]:
        for row in frame.to_dict(orient='records'): print(tag+' '+json.dumps(row),flush=True)


def check(upstream, original, build, profile_check=False):
    cp0=native_classpath(original,build,True);cp1=native_classpath(upstream,build)
    truth=np.array([1,0,0,1]);pred=np.array([1,0,0,0])
    measured=archived_score(truth,pred,cp0)
    expected=(0+1+1+np.sqrt(.99/1.99))/4
    assert np.isclose(measured['paper_gmean_avg'],expected)
    assert not np.isclose(measured['paper_gmean_avg'],score(truth,pred)['gmean_avg'])
    with tempfile.TemporaryDirectory(prefix='native-orb-check-') as folder:
        path=Path(folder)/'tiny.arff'
        header=(upstream/'datasets/neutron.arff').read_text().split('@data',1)[0]+'@data\n'
        days=[0,1,2,3,94,100,101];types=[0,2,3,1,0,3,0]
        rows=[]
        for i,(day,typ) in enumerate(zip(days,types)):
            fields=['False']+['0']*13+['True' if typ else 'False',str(1000000000+day*86400),str(typ)]
            fields[5]=str(i);rows.append(','.join(fields))
        path.write_text(header+'\n'.join(rows)+'\n')
        truth=np.array([0,1,1,0,0])
        for cp,version in [(cp0,'v1.0'),(cp1,'V1.1')]:
            a,_=native_predictions(path,truth,cp,7,version)
            b,_=native_predictions(path,truth,cp,7,version,dense=True)
            assert np.array_equal(a,b), 'Output sampling must not affect predictions'
            repeated,_=native_predictions(path,truth,cp,7,version)
            assert np.array_equal(a,repeated), 'Native seed must be repeatable'
            if profile_check:
                profiled,_=native_predictions(path,truth,cp,7,version,profile=True)
                assert np.array_equal(a,profiled), 'RAM accounting must not affect predictions'
    print('PASS: archived class-wise scoring, native task metric parity, notification exclusion, both releases, deterministic seeds')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--upstream',type=Path);ap.add_argument('--original',type=Path)
    ap.add_argument('--build',type=Path);ap.add_argument('--project',choices=PAPER)
    ap.add_argument('--out',type=Path,required=True);ap.add_argument('--pilot',action='store_true')
    ap.add_argument('--analyse',action='store_true');ap.add_argument('--check',action='store_true')
    ap.add_argument('--profile-check',action='store_true')
    a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    if a.analyse:
        rows=[]
        for log in a.out.glob('*.log'):
            for line in log.read_text().splitlines():
                if 'RESULT_JSON ' in line: rows.append(json.loads(line.split('RESULT_JSON ',1)[1]))
        r=pd.DataFrame(rows);r.to_csv(a.out/'all_runs.csv',index=False);analyse(r,a.out);return
    if not all([a.upstream,a.original,a.build]): ap.error('Native archive and build paths required')
    if a.check: check(a.upstream,a.original,a.build,a.profile_check);return
    if not a.project: ap.error('Project required')
    cp0=native_classpath(a.original,a.build,True);cp1=native_classpath(a.upstream,a.build)
    original_neutron=hashlib.sha256((a.original/'datasets/neutron.arff').read_bytes()).hexdigest()
    if original_neutron!=hashlib.sha256((a.upstream/'datasets/neutron.arff').read_bytes()).hexdigest():
        raise ValueError('Original and later Neutron datasets disagree')
    source=a.upstream/'datasets'/f'{a.project}.arff';d,excluded=load_arff(source)
    stream=list(release_events(d));truth=d.loc[d.commit_type.ne(3),'contains_bug'].to_numpy()
    frozen=json.loads((ROOT/'results/phase6/phase6_frozen_config.json').read_text())
    cfg={k:frozen[k] for k in ('damp_scope','use_rescue','lambda_cap')}
    rows=[];seeds=SEEDS[:1] if a.pilot else SEEDS
    with tempfile.TemporaryDirectory(prefix='native-orb-data-') as folder:
        arff=Path(folder)/f'{a.project}.arff';clean_arff(source,arff,excluded)
        for seed in seeds:
            for model in MODELS:
                start=time.monotonic()
                if model in MODELS[:2]:
                    pred,paper=native_predictions(arff,truth,cp0 if model==MODELS[0] else cp1,
                                                  seed,'v1.0' if model==MODELS[0] else 'V1.1')
                else:
                    learner=ORB(seed=seed,**ORB_CONFIG) if model=='adapted_ORB' else NoiseAwareORB(seed=seed,use_damp=True,**cfg,**ORB_CONFIG)
                    pred=python_predictions(learner,d,stream);paper=archived_score(truth,pred,cp0)
                row=dict(project=a.project,model=model,seed=seed,n_commits=len(truth),
                         n_fix_events=int(d.commit_type.eq(3).sum()),seconds=time.monotonic()-start,
                         **score(truth,pred),**paper)
                rows.append(row);print('RESULT_JSON '+json.dumps(row),flush=True)
                pd.DataFrame(rows).to_csv(a.out/'runs.csv',index=False)
    meta=dict(project=a.project,original_doi='10.5281/zenodo.2555695',later_doi='10.5281/zenodo.2594681',
              original_archive_sha256=ORIGINAL_ARCHIVE_SHA,later_archive_sha256=ARCHIVE_SHA,
              original_binaries=ORIGINAL_BINARIES,later_binaries=BINARY_SHA,task_binaries=TASK_BINARIES,
              original_neutron_sha256=original_neutron,data_source='V1.1 complete project collection; shared Neutron hash matches v1.0',
              arff_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),excluded_records=excluded,
              paper_selected_settings='20 trees; class decay .99; 90 days; 100;.4;10;12;1.5;3',
              evaluator='Archived FadingFactorEachClassPerformanceEvaluator .99, measured every scored commit',
              native_task='Archived EvaluatePrequentialWFL; UTC; requested seed set after preparation, then public reset',
              resource_accounting='Outer learner measureByteSize returns zero; native task RAM-hours unused; tree memory management unchanged',
              output_sampling='Only final diagnostic CSV sample; all per-commit predictions rescored by archived evaluator; dense sampling parity checked',
              seeds=list(seeds),frozen_config=cfg,independent_reference=False,pilot=a.pilot,
              primary='paper_gmean_avg',secondary='mcc_avg from common thesis fading matrix',
              multiplicity='Holm across 8 contrasts: 2 Python models x 2 native releases x 2 metrics',
              caveat='Paper random seeds unavailable; excluded incomplete final records; full first-5000 grid search not rerun because selected settings are printed')
    (a.out/'provenance.json').write_text(json.dumps(meta,indent=2)+'\n')
    print('PROVENANCE_JSON '+json.dumps(meta),flush=True)


if __name__=='__main__': main()

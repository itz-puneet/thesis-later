"""Diagnostics of how SZZ label noise reaches an online learner (tuning projects only).

Two questions motivated the noise-handling part of NAORB:

1. Can the wrong labels be recognised commit by commit? For each SZZ variant
   and each tuning project, logistic models fitted on the other two tuning
   projects predict the reference label of the commits that carry a given
   SZZ label, from the log-transformed change metrics (all, or the three size
   metrics), and from properties of the labelling itself (number of SZZ
   variants that agree, number of commits blamed by the same fix, time to
   the fix). The AUC shows how well wrong labels can be told apart.

2. Is the damage a matter of the labels themselves or of how an online
   learner uses them? Commits of the first half of a project are used to fit
   a batch logistic model, which then ranks the second half. The same model
   is also learned online from the 90-day event stream with stochastic
   gradient steps, with and without averaging of the parameters over all
   steps (long memory). The AUC of the second half is reported for every
   label source.

    python -m experiments.published_orb.noise_diagnostics   # writes results/published_orb_nsdev/diagnostics_*.csv
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

from codebase.config import KAMEI_FEATURES, SZZ_VARIANTS
from experiments.published_orb.stream import ROOT, events
from experiments.published_orb.noise_rates import TUNING

OUT = ROOT / 'results/published_orb_nsdev'
SIZE = ['la', 'ld', 'nf']


def signed_log(x):
    return np.sign(x) * np.log1p(np.abs(x))


def recognisability(data):
    t = data[data.project.isin(TUNING)].copy()
    t['agree'] = t[[f'label_{v}' for v in SZZ_VARIANTS]].sum(axis=1)
    x = signed_log(t[KAMEI_FEATURES].astype(float))
    rows = []
    for v in SZZ_VARIANTS:
        lab = f'label_{v}'
        blamed = t[t[lab] == 1].groupby(['project', f'fix_ts_{v}'])['commit_id'].transform('size')
        latency = (t[f'fix_ts_{v}'] - t.author_ts) / 86400
        for held in TUNING:
            train, test = t.project != held, t.project == held
            for given in (1, 0):
                mtr, mte = train & (t[lab] == given), test & (t[lab] == given)
                y = t.label_oracle[mte]
                if y.nunique() < 2 or t.label_oracle[mtr].nunique() < 2:
                    continue
                row = dict(variant=v, held_out=held, szz_label=given, n=int(mte.sum()), defects=int(y.sum()))
                for name, cols in (('metrics', KAMEI_FEATURES), ('size', SIZE)):
                    model = LogisticRegression(max_iter=3000).fit(x.loc[mtr, cols], t.label_oracle[mtr])
                    row[f'auc_{name}'] = roc_auc_score(y, model.predict_proba(x.loc[mte, cols])[:, 1])
                row['auc_agreement'] = roc_auc_score(y, t.agree[mte])
                if given == 1:
                    row['auc_fewer_blamed'] = roc_auc_score(y, -blamed.loc[y.index])
                    row['auc_later_fix'] = roc_auc_score(y, latency[mte])
                rows.append(row)
    return pd.DataFrame(rows)


class OnlineLogistic:
    """Class-balanced logistic regression learned by stochastic gradient steps.

    Inputs are the signed-log change metrics, standardised with running means
    and variances. With `average`, predictions use the mean of the parameters
    over all steps so far.
    """

    def __init__(self, rate=0.05, average=False):
        n = len(KAMEI_FEATURES)
        self.w, self.w_avg, self.steps = np.zeros(n + 1), np.zeros(n + 1), 0
        self.mean, self.m2, self.seen = np.zeros(n), np.ones(n), 0
        self.count = np.array([1.0, 1.0])
        self.rate, self.average, self.scores = rate, average, []

    def _z(self, xl):
        sd = np.sqrt(self.m2 / max(self.seen, 1)) + 1e-6
        return np.append((xl - self.mean) / sd, 1.0)

    def learn_one(self, x, y):
        xl = signed_log(x)
        self.seen += 1
        d = xl - self.mean
        self.mean += d / self.seen
        self.m2 += d * (xl - self.mean)
        self.count *= 0.999
        self.count[int(y)] += 1
        weight = self.count.sum() / (2 * self.count[int(y)])
        z = self._z(xl)
        p = 1 / (1 + np.exp(-z @ self.w))
        self.w -= self.rate * (weight * (p - y) * z + 1e-3 * self.w)
        self.steps += 1
        self.w_avg += (self.w - self.w_avg) / self.steps

    def predict_one(self, x):
        w = self.w_avg if self.average else self.w
        p = 1 / (1 + np.exp(-self._z(signed_log(x)) @ w))
        self.scores.append(p)
        return int(p >= 0.5)


def plain_defect_model(data):
    t = data[data.project.isin(TUNING)]
    x = signed_log(t[KAMEI_FEATURES].astype(float))
    rows = []
    for held in TUNING:
        train, test = t.project != held, t.project == held
        model = LogisticRegression(max_iter=3000).fit(x[train], t.label_oracle[train])
        rows.append(dict(held_out=held, auc=roc_auc_score(t.label_oracle[test], model.predict_proba(x[test])[:, 1])))
    return pd.DataFrame(rows)


def batch_and_online(data):
    rows = []
    for project in TUNING:
        f = data[data.project == project].sort_values('author_ts').reset_index(drop=True)
        x = f[KAMEI_FEATURES].to_numpy(dtype=float)
        xl = signed_log(f[KAMEI_FEATURES].astype(float))
        truth = f.label_oracle.to_numpy()
        half = len(f) // 2
        for source in ('oracle', *SZZ_VARIANTS):
            label, fix = ('label_oracle', 'fix_ts') if source == 'oracle' else (f'label_{source}', f'fix_ts_{source}')
            row = dict(project=project, source=source)
            batch = LogisticRegression(max_iter=3000, class_weight='balanced').fit(xl.iloc[:half], f[label][:half])
            row['batch'] = roc_auc_score(truth[half:], batch.predict_proba(xl.iloc[half:])[:, 1])
            stream = list(events(f, label, fix))
            for name, average in (('online', False), ('online_averaged', True)):
                model = OnlineLogistic(average=average)
                for op, i, _, lab in stream:
                    if op == 'T':
                        model.learn_one(x[i], lab)
                    else:
                        model.predict_one(x[i])
                row[name] = roc_auc_score(truth[half:], np.array(model.scores)[half:])
            rows.append(row)
    return pd.DataFrame(rows)


def main():
    data = pd.read_csv(ROOT / 'data/processed/phase2_commits.csv')
    OUT.mkdir(parents=True, exist_ok=True)
    rec = recognisability(data)
    rec.to_csv(OUT / 'diagnostics_recognisability.csv', index=False)
    print('Recognising wrong labels (AUC, mean over variants and held-out projects):')
    print(rec.groupby('szz_label')[[c for c in rec.columns if c.startswith('auc_')]].mean().round(3).to_string())
    plain = plain_defect_model(data)
    plain.to_csv(OUT / 'diagnostics_plain_model.csv', index=False)
    print(f'Plain defect model on all commits (reference labels): AUC {plain.auc.mean():.3f}')
    bo = batch_and_online(data)
    bo.to_csv(OUT / 'diagnostics_batch_online.csv', index=False)
    bo['labels'] = np.where(bo.source == 'oracle', 'reference', 'SZZ')
    print('\nAUC of the second half of each tuning project:')
    print(bo.groupby('labels')[['batch', 'online', 'online_averaged']].mean().round(3).to_string())


if __name__ == '__main__':
    main()

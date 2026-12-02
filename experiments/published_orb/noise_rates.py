"""Class-conditional noise rates of each label source, estimated on the tuning projects.

The smoothing part of NAORB needs to know how noisy a label source is. The
rates are estimated only on the three tuning projects, where the reference
labels may be used for development; the 18 test projects are never used.

  rp = P(label = 0 | reference defect)   (missed defects)
  rm = P(label = 1 | reference clean)    (false alarms)
  signal share c = 1 - rp - rm

For the injected-noise experiment the rates of each profile and dose are
measured the same way, by applying the injection to the tuning projects'
reference labels with the experiment's seeds.

    python -m experiments.published_orb.noise_rates   # writes noise_rates.json
"""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd

from codebase.config import RANDOM_SEEDS, SZZ_VARIANTS
from codebase.noise.injection import DOSES, load_bias_profiles, make_noisy
from experiments.published_orb.stream import ROOT

TUNING = ('commons-scxml', 'opennlp', 'commons-math')
PROFILES = ('symmetric', 'fp_heavy', 'mid', 'fn_heavy', 'mid_size')
OUT = Path(__file__).with_name('noise_rates.json')


def rates(reference, labels):
    reference, labels = np.asarray(reference, dtype=int), np.asarray(labels, dtype=int)
    rp = float(((labels == 0) & (reference == 1)).sum() / max((reference == 1).sum(), 1))
    rm = float(((labels == 1) & (reference == 0)).sum() / max((reference == 0).sum(), 1))
    return dict(rp=rp, rm=rm, signal=1 - rp - rm)


def estimate():
    data = pd.read_csv(ROOT / 'data/processed/phase2_commits.csv')
    tuning = data[data.project.isin(TUNING)]
    out = {'oracle': dict(rp=0.0, rm=0.0, signal=1.0)}
    for v in SZZ_VARIANTS:
        out[v] = rates(tuning.label_oracle, tuning[f'label_{v}'])
    profiles = load_bias_profiles(str(ROOT / 'phase1_bias.json'))
    for profile in PROFILES:
        for dose in DOSES:
            parts = []
            for project in TUNING:
                rows = tuning[tuning.project == project].sort_values('author_ts')
                ref = rows.label_oracle.to_numpy(dtype=int)
                size = (rows.la + rows.ld).to_numpy(dtype=float)
                for seed in RANDOM_SEEDS:
                    parts.append((ref, make_noisy(ref, profile, dose, seed, profiles, size)))
            ref = np.concatenate([a for a, _ in parts])
            noisy = np.concatenate([b for _, b in parts])
            out[f'{profile}|{dose}'] = rates(ref, noisy)
    return out


def load():
    return json.loads(OUT.read_text())


_WITHOUT = {}


def rates_without(project):
    """Rates of the reference and the six SZZ label sources on all projects except `project`
    (used by the leave-one-project-out experiment)."""
    if project not in _WITHOUT:
        data = pd.read_csv(ROOT / 'data/processed/phase2_commits.csv')
        rest = data[data.project != project]
        table = {'oracle': dict(rp=0.0, rm=0.0, signal=1.0)}
        for v in SZZ_VARIANTS:
            table[v] = rates(rest.label_oracle, rest[f'label_{v}'])
        _WITHOUT[project] = table
    return _WITHOUT[project]


def source_of(condition):
    """Label source of an experiment condition: 'oracle', an SZZ variant or 'profile|dose'."""
    parts = condition.split('|')
    if len(parts) == 3:          # dose experiment: profile|dose|arm
        return f'{parts[0]}|{float(parts[1])}'
    return 'oracle' if condition in ('oracle', 'oracle_imputed') else condition


def fill(config, condition, table=None):
    """Replace the noise placeholders of a model setting with the label source's values."""
    if '{' not in config:
        return config
    r = (table or load())[source_of(condition)]
    noise = r['rp'] + r['rm']
    a = min(max(noise, 0.0), 1.0)
    return (config.replace('{rp}', f"{r['rp']:.4f}").replace('{rm}', f"{r['rm']:.4f}")
            .replace('{alpha_lin}', f'{a:.4f}').replace('{alpha_sq}', f'{a ** 2:.4f}')
            .replace('{alpha_half}', f'{a / 2:.4f}').replace('{alpha_quarter}', f'{a / 4:.4f}'))


if __name__ == '__main__':
    table = estimate()
    OUT.write_text(json.dumps(table, indent=1) + '\n')
    for k, v in table.items():
        if '|' not in k:
            print(f"{k:8s} rp {v['rp']:.3f}  rm {v['rm']:.3f}  signal {v['signal']:.3f}")

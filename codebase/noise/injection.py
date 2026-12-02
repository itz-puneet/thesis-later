"""Label-noise injection for the RQ3 experiments.

Injects synthetic label noise into oracle labels under two model families:

  symmetric(dose)              -- uniform flips (control condition)
  asymmetric(dose, rho0, rho1) -- class-conditional flips whose FP:FN ratio
                                  matches a measured SZZ bias profile, scaled
                                  so total expected flip mass == dose
  size_dependent(dose, size, rho0, rho1)
                               -- the same class-conditional rates on average,
                                  but false alarms concentrated in large
                                  commits and missed defects in small ones,
                                  as with real SZZ labels

Profiles come from phase1_bias.json (measured on the SAME label universe as
Phase 2 after the NaN fix). Recommended three-profile sweep:
  FP-heavy : BSZZ  (rho0=0.263, rho1=0.359)
  mid      : RASZZ (rho0=0.181, rho1=0.562)
  FN-heavy : LSZZ  (rho0=0.067, rho1=0.733)

Also provides impute_fix_ts(): under latency_mode="real", injected FP flips on
never-linked commits would silently self-filter (their labels never arrive).
For the real-latency arm, impute fix_ts for noisy-positive commits from the
project's empirical latency distribution (seed-controlled).
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd


def load_bias_profiles(path: str = "phase1_bias.json") -> dict[str, tuple[float, float]]:
    with open(path) as f:
        bias = json.load(f)
    return {v: (d["fp_rate"], d["fn_rate"]) for v, d in bias.items()}


def symmetric_noise(y: np.ndarray, dose: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    y = np.asarray(y, dtype=int).copy()
    flip = rng.random(len(y)) < dose
    y[flip] = 1 - y[flip]
    return y


def asymmetric_noise(y: np.ndarray, dose: float,
                     rho0: float, rho1: float, seed: int) -> np.ndarray:
    """Class-conditional flips at rates (s*rho0, s*rho1); s chosen so the
    expected flipped fraction equals `dose`."""
    rng = np.random.default_rng(seed)
    y = np.asarray(y, dtype=int).copy()
    p1 = float((y == 1).mean())
    base = rho0 * (1.0 - p1) + rho1 * p1
    s = dose / max(base, 1e-9)
    r0, r1 = min(s * rho0, 1.0), min(s * rho1, 1.0)
    u = rng.random(len(y))
    flip = ((y == 0) & (u < r0)) | ((y == 1) & (u < r1))
    y[flip] = 1 - y[flip]
    return y


# Doses and bias profiles of the noise-injection experiment (RQ3).
DOSES = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30]
PROFILE_SOURCES = {"fp_heavy": "BSZZ", "mid": "RASZZ", "fn_heavy": "LSZZ"}


def size_dependent_noise(y: np.ndarray, dose: float, size: np.ndarray,
                         rho0: float, rho1: float, seed: int) -> np.ndarray:
    """Class-conditional flips with the FP:FN ratio (rho0, rho1), where a clean
    commit's flip probability grows with its size percentile u (factor
    u / mean u of the clean commits) and a defect's falls with it (factor
    (1 - u) / mean (1 - u) of the defects). The factors average 1 within each
    class, so apart from clipping at 1 the class-level rates and the expected
    flipped fraction are those of asymmetric_noise; only the allocation across
    commits differs."""
    rng = np.random.default_rng(seed)
    y = np.asarray(y, dtype=int).copy()
    u = (pd.Series(np.asarray(size, dtype=float)).rank(method="average").to_numpy() - 0.5) / len(y)
    p1 = float((y == 1).mean())
    base = rho0 * (1.0 - p1) + rho1 * p1
    s = dose / max(base, 1e-9)
    f0 = u / max(u[y == 0].mean(), 1e-9) if (y == 0).any() else u
    f1 = (1 - u) / max((1 - u)[y == 1].mean(), 1e-9) if (y == 1).any() else 1 - u
    r0 = np.clip(s * rho0 * f0, 0, 1)
    r1 = np.clip(s * rho1 * f1, 0, 1)
    v = rng.random(len(y))
    flip = ((y == 0) & (v < r0)) | ((y == 1) & (v < r1))
    y[flip] = 1 - y[flip]
    return y


def make_noisy(y: np.ndarray, profile: str, dose: float, seed: int,
               profiles: dict, size: np.ndarray | None = None) -> np.ndarray:
    """Flip `dose` of the labels: uniformly ("symmetric"), with the FP:FN
    ratio of the SZZ variant named in PROFILE_SOURCES, or with that ratio and
    size-dependent allocation ("<profile>_size", needs `size`)."""
    if profile == "symmetric":
        return symmetric_noise(y, dose, seed)
    if profile.endswith("_size"):
        rho0, rho1 = profiles[PROFILE_SOURCES[profile[:-5]]]
        return size_dependent_noise(y, dose, size, rho0, rho1, seed)
    rho0, rho1 = profiles[PROFILE_SOURCES[profile]]
    return asymmetric_noise(y, dose, rho0, rho1, seed)


def empirical_latency_pool(df: pd.DataFrame,
                           fix_ts_col: str = "fix_ts") -> np.ndarray:
    """Observed (fix_ts - author_ts) latencies, in seconds, for linked commits."""
    lat = (df[fix_ts_col] - df["author_ts"]).dropna()
    lat = lat[lat > 0].to_numpy()
    if len(lat) == 0:
        # conservative fallback: 30..720 days uniform
        return np.arange(30, 721, 30) * 86400.0
    return lat


def impute_fix_ts(df: pd.DataFrame, noisy_labels: np.ndarray,
                  seed: int, out_col: str = "fix_ts_noisy",
                  base_col: str = "fix_ts") -> pd.DataFrame:
    """fix_ts for a synthetic label column, for latency_mode='real' runs.

    - noisy-positive AND already linked      -> keep real fix_ts
    - noisy-positive AND unlinked (e.g. an injected FP flip)
                                             -> author_ts + latency sampled from
                                                the empirical pool (per seed)
    - noisy-negative                          -> NaN (fix_ts unused for y=0)
    """
    rng = np.random.default_rng(seed)
    d = df.copy()
    pool = empirical_latency_pool(d, base_col)
    base = d[base_col].to_numpy(dtype=float) if base_col in d else np.full(len(d), np.nan)
    out = np.full(len(d), np.nan)
    pos = np.asarray(noisy_labels, dtype=int) == 1
    linked = pos & np.isfinite(base)
    out[linked] = base[linked]
    need = pos & ~np.isfinite(base)
    out[need] = d["author_ts"].to_numpy(dtype=float)[need] + rng.choice(pool, size=int(need.sum()))
    d[out_col] = out
    return d

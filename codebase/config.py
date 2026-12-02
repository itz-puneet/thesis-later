"""Global configuration for the SZZ-noise / JIT-SDP thesis experiments."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
RESULTS_DIR = ROOT / "results"
PHASE1_RESULTS_DIR = RESULTS_DIR / "phase1"
PHASE2_RESULTS_DIR = RESULTS_DIR / "phase2"
NOTEBOOKS_DIR = ROOT / "notebooks"

for d in (DATA_DIR, RAW_DATA_DIR, PROCESSED_DATA_DIR, RESULTS_DIR, PHASE1_RESULTS_DIR, PHASE2_RESULTS_DIR):
    d.mkdir(parents=True, exist_ok=True)

# 10 Random seeds for statistical stability
RANDOM_SEEDS = [7, 13, 21, 42, 77, 101, 123, 202, 314, 999]

# Kamei et al. (2013) 14 change-level features
KAMEI_FEATURES = [
    "ns", "nd", "nf", "entropy",          # diffusion
    "la", "ld", "lt",                     # size
    "fix",                                # purpose
    "ndev", "age", "nuc",                 # history
    "exp", "rexp", "sexp",                # experience
]

# SZZ Variants evaluated in Phase 1 and 2
SZZ_VARIANTS = ["BSZZ", "AGSZZ", "MASZZ", "LSZZ", "RSZZ", "RASZZ"]

# Phase 3: noise doses (fraction of labels perturbed)
NOISE_LEVELS = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30]

# Online evaluation parameters
VERIFICATION_WAIT_DAYS = 90     # waiting window W (Cabral et al., 2019)
PREQUENTIAL_FADING = 0.99       # fading factor for prequential metrics

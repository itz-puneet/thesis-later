# Thesis: SZZ Label Noise in Just-In-Time Defect Prediction

This repository contains the experimental pipeline and empirical artifacts for the thesis investigating the downstream impact of SZZ heuristic label noise in Just-In-Time Software Defect Prediction (JIT-SDP).

## How the work is organised

The thesis work runs in four stages. Each stage has a report and slides under `MTP n/`. The `MTP 2/` report and slides present the results of all four research questions; their figures for RQ3 and RQ4 come from `MTP 2/report/make_figures_rq3_rq4.py`. The online learner in every experiment is ORB as published by Cabral et al. (archived release, run unchanged); see `docs/published_orb_vs_reimplementation.md` and `docs/published_orb_results.md`. The code and the full thesis use phase numbers.

| Stage | Folder | Question | Phases | Thesis chapter | Experiments | Results |
|---|---|---|---|---|---|---|
| First | `MTP 1/` | Survey, objectives, dataset, proposed methodology | | 1 to 3 | | |
| Second | `MTP 2/` | RQ1: label quality. RQ2: impact on models | 1, 2 | 4, 5 | `evaluate_confusion_matrix.py`, `run_phase1_oracle.py`, `run_phase2_impact.py`; online learner: `published_orb/evaluate.py --experiment rq2`, `phase2_tables.py` | `results/phase1/`, `phase1_raw/`, `phase2/` (batch models), `published_orb_rq2/`, `published_orb_phase2/` |
| Third | `MTP 3/` | RQ3: mechanism of the noise effect | 3 | 6 | `published_orb/evaluate.py --experiment repair` and `dose` | `results/published_orb_repair/`, `published_orb_dose/` |
| Fourth | `MTP 4/` | RQ4: noise-aware online learner (NA-ORB) | 4 to 6 | 7 | `published_orb/tune.py`, `published_orb/evaluate.py --experiment dev`, `test`, `authors`, `nsdev`, `nstest`, `nsdose`, `nsexplore`; `published_orb/NAORB.java`, `noise_rates.py`, `noise_diagnostics.py` | `results/published_orb_tuning/`, `published_orb_dev/`, `published_orb_test/`, `published_orb_authors/`, `published_orb_nsdev/`, `published_orb_nstest/`, `published_orb_nsdose/`, `published_orb_nsexplore/` |

| To find | Look in |
|---|---|
| Stage reports and slides | `MTP n/report/`, `MTP n/presentation/` |
| The full thesis | `MTP 2/report/main.tex` is the source. `scripts/report_to_chapters.py` turns it into `chapters/`, `scripts/md_to_tex.sh` into `tex/` (for `thesis_main.tex`), and `scripts/build_thesis.sh` into `Thesis_Draft.pdf`. Edit the report, not the generated files |
| Slide generator and diagrams | `scripts/presentation/` |
| Models and evaluation | `codebase/` |
| Experiments and how they run on CI | `experiments/`, `.github/workflows/` |
| Result tables and figures | `results/`, `reports/figures/` |
| Plans, audits and reviews from earlier in the work | `docs/` |

---

## Environment Setup

To set up the environment on any machine:

### 1. Clone the Repository
```bash
git clone git@github.com:itz-puneet/thesis-later.git
cd thesis-later
```

### 2. Set Up Virtual Environment
Ensure you have Python 3 (>= 3.10) installed:
```bash
python3 -m venv venv
```

### 3. Activate Virtual Environment
- **Linux / macOS**:
  ```bash
  source venv/bin/activate
  ```
- **Windows**:
  ```cmd
  venv\Scripts\activate
  ```

### 4. Install Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

---

## Experiment Execution Commands

Below are all the commands required to run each stage of the thesis pipeline.

### Step 0: Published ORB and its reproduction (Cabral et al., 2019)
The online learner is the authors' archived Java release of ORB (Zenodo V1.1,
DOI 10.5281/zenodo.2594681), run through the adapter in `experiments/published_orb/`.
The **Published ORB paper reproduction** workflow (`.github/workflows/published_orb_comparison.yml`)
downloads the pinned releases, runs the authors' own task and evaluator on their ten
datasets and compares the G-mean with Table II of the paper. The adapter and its checks
are described in `experiments/published_orb/README.md`.
Notes on the release and the reproduction: `docs/published_orb_vs_reimplementation.md`.

---

### Step 1: Phase 1 — SZZ Label Extraction & Quality Evaluation

#### (A) Fast Evaluation on Pre-computed Labels (Instant, ~2 seconds)
Evaluates all 6 SZZ variants (BSZZ, AGSZZ, MASZZ, LSZZ, RSZZ, RASZZ) against the human oracle ground truth with NaN handling and full universe left-joins:
```bash
python -m experiments.evaluate_confusion_matrix
```
*Outputs:*
- `phase1_bias.json` *(noise parameters $\rho_0, \rho_1$ for Phase 3)*
- `results/phase1/phase1_quality_corrected.csv`
- `results/phase1/phase1_quality_per_project.csv`
- `results/phase1/phase1_intervariant_kappa.csv`

#### (B) Full PySZZ Pipeline Re-run (Extract from Git Repositories)
Runs the full PySZZ $v2$ pipeline across the 21 cloned repositories, outputting both raw fix-to-inducing JSON mappings and binary label CSVs:
```bash
# Run on all 21 projects and all 6 variants:
python -m experiments.run_phase1_oracle

# Test on a single project:
python -m experiments.run_phase1_oracle --projects giraph

# Specify specific variants:
python -m experiments.run_phase1_oracle --variants bszz agszz rszz --overwrite
```
*Outputs: `results/phase1_raw/*.json` and `results/phase1/*_labels.csv`*

---

### Step 1b: One-Time Extraction of Small Committed Inputs

Heavy experiments run on GitHub Actions, where the 101 MB JIT-Fine zip and the 830 MB
of cloned repositories are unavailable. Both are replaced by two small committed files,
regenerated only if Phase 1 is re-run from scratch:

```bash
# Stable Kamei features / author_ts / label_oracle -> data/processed/phase2_features.csv (4.2 MB)
# Memory-safe (streams the inner zip); cap it on a small machine:
systemd-run --user --scope -p MemoryMax=2G -p MemorySwapMax=0 \
    venv/bin/python scripts/extract_base_features.py

# Author dates of the 5,453 Defects4J fix commits -> data/raw/fix_commit_dates.csv (0.4 MB)
python scripts/extract_fix_dates.py
```

Only `extract_fix_dates.py` needs the cloned repos; only `extract_base_features.py`
needs the zip. After both are committed, every later rebuild runs from small inputs.

---

### Step 2: Verification Latency Construction (`fix_ts`)

#### Option A: Real Verification Latency (Recommended when raw mappings exist)
Reconstructs exact commit-level defect arrival timestamps ($fix\_ts$) from Defects4J fix dates:
```bash
python scripts/build_fix_ts.py --mode real
```

#### Option B: Fixed-Delay Online Evaluation Fallback ($W = 90$ days)
Sets uniform 90-day waiting delay across all commits:
```bash
python scripts/build_fix_ts.py --mode uniform
```
*Updates: `data/processed/phase2_commits.csv` with `fix_ts` columns.*

---

### Step 3: Phase 2 — Downstream Impact Evaluation

Evaluates the two batch models (`LApredict`, threshold-tuned `JITLine`) across 7 label sources (oracle + 6 SZZ variants) and 2 evaluation regimes (naive $k$-fold, chronological 50/50). The online learner, the published ORB, runs separately (see the steps for the online learner below); `experiments/published_orb/phase2_tables.py` combines both into `results/published_orb_phase2/`.

#### Quick Smoke Test (Fast mode: 3 seeds, 50 trees, 5 folds)
```bash
python -m experiments.run_phase2_impact --fast
```

#### Full Experiment (All 21 projects, 10 seeds, auto-detect CPU cores)
```bash
python -m experiments.run_phase2_impact --n_jobs 8
```

*Outputs (`results/phase2/`):* `phase2_results.csv`, `phase2_summary.csv`,
`statistical_tests.csv`, `inflation_ladder.csv`. The committed files still hold the rows
of an earlier online learner; the thesis uses the batch rows from them and the online rows
from `results/published_orb_rq2/`, combined in `results/published_orb_phase2/`.

---

### Step 3b: Label-Consistency Gate (run after every rebuild)

Asserts that the noise rates published in `phase1_bias.json` describe exactly the labels
in `data/processed/phase2_commits.csv`. Phase 2 once trained on a label vintage one commit
older than Phase 1 reported, because the dataset cache was never invalidated; this check
makes that unreachable and runs in CI before any compute is spent.

```bash
python -m experiments.check_label_consistency
```

Rebuild order matters — `build_unified_dataset()` cannot reconstruct `fix_ts`:

```bash
python -m experiments.evaluate_confusion_matrix
python -c "from codebase.data.loader import build_unified_dataset; build_unified_dataset()"
python scripts/build_fix_ts.py --mode real
python -m experiments.check_label_consistency
```

`load_or_build_dataset()` refuses to serve a cache older than the Phase 1 label files,
so forgetting this sequence raises rather than silently producing stale results.

---

### Step 3c: Running the Heavy Pipeline on GitHub Actions

The full chain (Phase 1 evaluation → rebuild → `fix_ts` → gate → Phase 2 batch grid)
runs on a runner via the **Phase 2 Pipeline** workflow
(`.github/workflows/phase2_experiment.yml`), triggered from the Actions tab:

| Input | Values | Notes |
|---|---|---|
| `stage` | `smoke` / `full` | `smoke` = 3 seeds / 50 trees / 5 folds (~25 min); `full` = 10 seeds (~2 h) |
| `latency_mode` | `real` / `uniform` | `real` requires the committed `fix_commit_dates.csv` |
| `push_results` | true / false | Commits results back to `master`; `full` stage only |

Run `smoke` first — it exercises the entire chain including the gate, so a mistake costs
minutes rather than hours. Results are uploaded as artifacts on every run,
including failures.

The figures of the reports come from `MTP 2/report/make_figures.py` and
`make_figures_rq3_rq4.py`, which read the committed result tables.

---

### Steps for the online learner (RQ2 online settings, RQ3, RQ4)
These run on GitHub Actions, behind the label-consistency gate, with the published ORB:

1. **Published ORB tuning** (`published_orb_tuning.yml`), `grid1` then `grid2`: the
   authors' parameter grid on the three tuning projects (`experiments/published_orb/tune.py`).
   Result: `results/published_orb_tuning/`.
2. **Published ORB experiments** (`published_orb_experiments.yml`), one experiment per run
   (`experiments/published_orb/evaluate.py`):
   - `rq2`: the online settings of Phase 2 → `results/published_orb_rq2/`, tables in
     `results/published_orb_phase2/` (`phase2_tables.py`);
   - `repair`, `dose`: the RQ3 repair and noise-injection experiments;
   - `dev`, `test`: development and registered test of NA-ORB
     (log transform and confidence-scaled oversampling, `NAORB` in the code), the model of the MTP 2 report;
   - `naorb_dose_tests.py`: NA-ORB and its two parts under the injected noise of `dose`;
   - `nsdev`: development of the noise-handling part on the tuning projects, against
     ORB with log inputs (`ORB_L`); the noise rates come from `noise_rates.py`;
   - `nstest`: the registered test of NA-ORB with noise-scaled label smoothing (`NAORB_S`)
     on the 18 test projects;
   - `nsdose`: random and size-dependent injected noise; `nsexplore`: exploratory
     settings on the tuning projects;
   - `authors`: NA-ORB and ORB on the authors' datasets;
   - `sens`: sensitivity of the prequential summary.

   `noise_diagnostics.py` (local, a few seconds) gives the analysis of how the noise
   reaches an online learner. Code names and thesis names of the models are listed in
   `experiments/published_orb/README.md`.

The job logs of a run (`gh api repos/<owner>/<repo>/actions/jobs/<job id>/logs`) are
collected into result tables with `python -m experiments.published_orb.evaluate
--experiment <name> --collect <folder of logs> --out <results folder>`. The summary of
all results is `docs/published_orb_results.md`.

---

## Project Structure & Documentation

**Results and analysis:**
- `docs/Phase1_Phase2_Master_Results.md`: every Phase 1 and Phase 2 number, with the eight figures.
- `docs/Phase2_Audit_Findings_and_Remediation_Plan.md`: pipeline audit, what was fixed and how, what remains open.
- `docs/Phase3_Phase4_Plan.md`: execution plan for Phases 3 and 4, with exit criteria per step. It predates the results.
- `docs/phase3_review/`: the review of Phase 3, written for the earlier online learner.

**Planning and reference:**
- `docs/02_Thesis_Outline.md`: early outline of the thesis. `chapters/` is the current structure.
- `codebase/`:
  - `config.py`: Global constants, paths, and hyperparameters.
  - `data/loader.py`: Unified dataset loading and schema formatting.
  - `models/baselines.py`: `LApredict` and SMOTE/threshold-tuned `JITLine`.
  - `noise/injection.py`: symmetric and asymmetric label-noise injection for RQ3, `fix_ts` imputation.
  - `evaluation/regimes.py`: Naive $k$-fold, chronological split, and prequential streaming latency.
  - `evaluation/metrics.py`: MCC, G-mean, Prequential Tracker, Wilcoxon & Cliff's $\delta$.
- `experiments/`: Experiment execution scripts (`evaluate_confusion_matrix.py`, `run_phase1_oracle.py`, `run_phase2_impact.py`, `run_robustness_checks.py`, `check_label_consistency.py`); `experiments/published_orb/`: the published ORB, NA-ORB and every online-learning experiment.
- `scripts/`: Utility scripts (`build_fix_ts.py`, `extract_base_features.py`, `extract_fix_dates.py`), the thesis-draft build (`report_to_chapters.py`, `md_to_tex.sh`, `build_thesis.sh`) and the slide generator (`presentation/`).
- `results/`: result tables. `phase1/`, `phase1_raw/` and `phase2/` (batch models) feed RQ1 and RQ2; every online-learning result is in `published_orb_*/`. `appendix/` holds the robustness checks (`experiments/run_robustness_checks.py`: project table, small-project check, false-positive predictability). `phase3/` to `phase6/` and `replication/` hold results of the earlier online learner and are not used in the thesis.
# Results with the published ORB and NAORB

Summary of the experiments of 2 and 3 December 2026, which replace every
online-learner result of the thesis with Cabral et al.'s published ORB (archived V1.1
binaries) and the models NAORB and NAORB_S built on it. How the published learner differs from the earlier
re-implementation, and the reproduction of the paper's Table II, are in
`published_orb_vs_reimplementation.md`. All runs were on GitHub Actions; every job
first checked that the batch driver reproduces the bridge and that NAORB with every
part off reproduces the published learner. Unless stated otherwise the measures are
the time-averaged MCC and G-mean of the thesis's fading confusion matrix (0.99),
scored against the reference labels; tests are project-paired Wilcoxon tests with
Hodges-Lehmann estimates (HL), 95% bootstrap intervals and Holm correction.

## Models

| Name | Settings |
|---|---|
| ORB_default | Published learner with the paper's chosen settings: window 100, th 0.4, l0 10, l1 12, m 1.5, noise threshold 3, 20 trees, decay 0.99 |
| ORB_tuned | Published learner tuned with the paper's own grid on the three tuning projects (`experiments/published_orb/tune.py`, runs 46844019445 and 46847852192): window 50, th 0.3, otherwise the paper's values; 40 trees, decay 0.99 |
| NAORB | `NAORB.java`: ORB_tuned with log-transformed change metrics and confidence-scaled oversampling of the training weight (CSO, window 200; the `damp=1` part of `NAORB.java`, called damping in earlier notes) |
| NAORB_log_only | ORB_tuned with log-transformed metrics only (ablation) |

NAORB was chosen in three development rounds on the tuning projects only, by a rule
fixed in `evaluate.py` (`select_dev`). Round 1 (run 46848888590): no combination of
CSO, rescue and a weight cap improved both measures. Round 2 (run 46849985140):
the log transform did, and log plus CSO was best. Round 3 (run 46850895009):
variants of CSO were within a few thousandths; the rule chose a 200-example
window. Rescue and the cap did not help on the published learner.

## Registered test (RQ4)

Run 46851670311; 18 reporting projects, six SZZ label sets and the reference labels,
10 seeds. Configuration and analysis committed before the run (`62c1fc5`,
`4cfbe86`). Results: `results/published_orb_test/`.

| Test | NAORB | ORB_tuned | HL [95% CI] | Projects | Holm |
|---|---|---|---|---|---|
| P1: MCC, six SZZ sets | 0.087 | 0.028 | +0.057 [+0.040, +0.077] | 17/18 | < 0.001 |
| P2: G-mean, six SZZ sets | 0.479 | 0.419 | +0.059 [+0.037, +0.083] | 16/18 | < 0.001 |

Both primary tests pass, so the thesis requirement is met. All 16 secondary tests
pass after correction: each SZZ label set on both measures (HL +0.043 to +0.073 MCC,
+0.042 to +0.078 G-mean), NAORB against ORB_default (+0.070 MCC, +0.071 G-mean), and
on the reference labels NAORB is better rather than only non-inferior (0.125 against
0.080 MCC, 0.458 against 0.411 G-mean).

Exploratory ablation on the same runs:

| Contrast | SZZ labels | Reference labels |
|---|---|---|
| Log transform (NAORB_log_only - ORB_tuned), MCC | +0.046, 18/18 | |
| CSO (NAORB - NAORB_log_only), MCC | +0.007 [+0.003, +0.012], 13/18, p = 0.009 | +0.003, p = 0.15 |
| CSO, G-mean | +0.005, 14/18, p = 0.10 | +0.001, p = 0.11 |

Most of the gain comes from the log transform and also appears on clean labels.
CSO adds a smaller gain that is about twice as large on SZZ labels as on clean
ones. The loss caused by SZZ labels (reference minus SZZ, MCC) falls from 0.052 for
ORB_tuned to 0.037 for NAORB.

## External check on the authors' datasets (RQ4, exploratory)

Run 46853521138; the ten datasets of the paper with the release's SZZ labels for both
training and scoring (no reference labels exist), the release's label timing, 10
seeds. Results: `results/published_orb_authors/`.

| Contrast | NAORB | Other | HL | Projects | Holm (6) |
|---|---|---|---|---|---|
| MCC vs ORB_default | 0.322 | 0.245 | +0.074 | 10/10 | 0.012 |
| G-mean vs ORB_default | 0.647 | 0.599 | +0.047 | 9/10 | 0.016 |
| MCC vs ORB_tuned | 0.322 | 0.246 | +0.075 | 10/10 | 0.012 |
| G-mean vs ORB_tuned | 0.647 | 0.601 | +0.046 | 9/10 | 0.016 |
| CSO, MCC | 0.322 | 0.316 | +0.008 | 9/10 | 0.17 |

NAORB also beats the published learner at the settings its authors chose for these
datasets.

## Online part of RQ2

Run 46854082409; all 21 projects, 10 seeds. Results: `results/published_orb_rq2/`.
Figures below are for ORB_default; ORB_tuned gives the same picture.

Label source, prequential with verification latency (losses are HL estimates;
Holm over the 56 tests of `rq2_tests.csv`):

| Training labels | MCC | Loss vs reference | Projects | Holm |
|---|---|---|---|---|
| Reference | 0.069 | | | |
| B-SZZ | 0.066 | -0.003 | 8/21 | 1.00 |
| AG-SZZ | 0.000 | 0.062 | 17/21 | 0.012 |
| MA-SZZ | 0.007 | 0.054 | 18/21 | 0.018 |
| L-SZZ | 0.030 | 0.026 | 15/21 | 0.50 |
| R-SZZ | -0.005 | 0.059 | 18/21 | 0.001 |
| RA-SZZ | 0.003 | 0.059 | 17/21 | 0.021 |

In G-mean, B-SZZ labels give a higher value than the reference labels (0.473 against
0.406, Holm 0.046); no other variant differs significantly.

- Scoring against the training labels raises MCC by 0.02 to 0.04 for every variant
  (for B-SZZ 0.100 against 0.066), significant after correction only for R-SZZ.
- Chronological-online (learn the first half, then predict frozen) does not work
  for the published learner: it flags 83% to 99% of the commits as defective and its
  MCC is about zero. Its boost is driven by recent predictions, and there are none
  while the first half is learned.
- Latency factorial on the reference labels (second half, plain MCC): adaptivity
  +0.011 MCC and latency +0.010 MCC, neither significant; in G-mean +0.082 and +0.039,
  not significant after correction. Inconclusive, as before.

## RQ3 with the published ORB

Repair experiment (run 46853503927; 21 projects, 10 seeds, the four repair conditions;
`results/published_orb_repair/`, Holm over the 24 tests):

| Model | B-SZZ | False positives removed | False negatives restored | Reference (imputed) |
|---|---|---|---|---|
| ORB_default, MCC | 0.066 | 0.071 (HL -0.001, 8/21, 1.00) | 0.067 (+0.000, 11/21, 1.00) | 0.058 |
| ORB_default, G-mean | 0.473 | 0.406 (HL -0.062, 3/21, 0.023) | 0.482 (+0.006, 0.87) | 0.432 |
| ORB_tuned, MCC | 0.069 | 0.079 (+0.002, 12/21, 1.00) | 0.072 (-0.001, 1.00) | 0.066 |
| ORB_tuned, G-mean | 0.476 | 0.406 (-0.072, 2/21, 0.020) | 0.487 (+0.006, 1.00) | 0.429 |
| NAORB, MCC | 0.111 | 0.128 (+0.004, 11/21, 1.00) | 0.112 (+0.001, 1.00) | 0.120 |
| NAORB, G-mean | 0.522 | 0.457 (-0.070, 4/21, 0.047) | 0.528 (+0.003, 1.00) | 0.484 |

With the published learner, removing B-SZZ's false positives does not raise MCC and
lowers G-mean: the extra positive labels, even wrong ones, keep the defect recall up.
Restoring missed defects changes nothing, as with the re-implementation.

Noise injection (run 46854098688; 21 projects, 4 profiles x 6 doses x 3 delay arms,
10 seeds, 60,480 runs; `results/published_orb_dose/`). Loss of MCC per 10% of flipped
labels, fitted over doses where genuine defect labels remain:

| Profile | ORB_default none / fixed 90 d / realistic | NAORB none / fixed 90 d / realistic |
|---|---|---|
| FN-heavy (L-SZZ rates) | -0.076 / -0.050 / -0.044 | -0.096 / -0.070 / -0.062 |
| Intermediate (RA-SZZ) | -0.039 / -0.024 / -0.022 | -0.054 / -0.042 / -0.034 |
| FP-heavy (B-SZZ) | -0.018 / -0.009 / -0.010 | -0.028 / -0.024 / -0.020 |
| Symmetric | -0.014 / -0.006 / -0.007 | -0.023 / -0.020 / -0.019 |

- For the published learner false-negative-heavy noise is by far the most costly per
  flipped label; false-positive-heavy and symmetric noise cost little MCC and almost
  no G-mean.
- Verification latency again flattens every slope.
- Mechanism: the mean training weight on defect labels falls strictly as more of
  them arrive (Spearman -0.997 for ORB_default, -0.998 for ORB_tuned, fixed-delay
  arm). The learner compensates for scarce positive labels and cannot tell whether
  they are correct, as found for the re-implementation.
- NAORB stays ahead of ORB_tuned in every profile (about +0.03 MCC and G-mean over
  the doses, 15 to 17 of 18 test projects, all p < 0.001), but its lead shrinks as
  the dose grows (for example from +0.047 to +0.008 MCC under FN-heavy noise).
- CSO adds +0.004 to +0.005 MCC under the FP-heavy, symmetric and intermediate
  profiles (p 0.008 to 0.034, uncorrected) and nothing under FN-heavy noise: it acts
  on wrong positive labels, not on missing ones, and does not grow with the dose.

## What changes in the thesis

- RQ1 and the batch-model part of RQ2 are unaffected.
- RQ2 online: SZZ labels still cost the published learner MCC for four of six
  variants (0.054 to 0.062), but not for B-SZZ or significantly for L-SZZ; the
  chronological-online setting cannot be used with this learner.
- RQ3: the scarcity-compensation mechanism holds, but for the published learner the
  costly error is missing defect labels (per flipped label) and removing B-SZZ's
  false positives does not help; the earlier claim that false positives cause the
  loss held only for the re-implementation.
- RQ4: the first version (NAORB) meets the requirement in its registered test and on
  the authors' datasets, but its gain is mostly general (the log transform). The
  final model NAORB_S (section below) adds noise-scaled label smoothing; it meets the
  requirement against ORB_tuned, raises G-mean over ORB_L, and its MCC gain over
  ORB_L on real SZZ labels is not significant. The test projects had been used in
  earlier work.

## Noise-handling part: NAORB_S (3 December 2026)

The baseline for every noise-handling part is ORB_L (ORB_tuned with log inputs, the
same as NAORB_log_only), so that the log transform is not counted as noise handling.
Noise rates of each label source (missed defects rp, false alarms rm) were estimated
on the tuning projects only (`noise_rates.py`, `noise_rates.json`).

**Diagnostics** (`noise_diagnostics.py`, tuning projects). Wrong SZZ defect labels
cannot be told apart from correct ones: AUC 0.557 from all metrics, 0.597 from size,
0.510 from variant agreement, 0.504 from commits blamed per fix, 0.548 from fix
latency. Among SZZ clean labels the hidden defects are found with AUC 0.73, the same
as a plain defect model (0.740). A logistic model ranks the second half of a project
as well with SZZ labels as with reference labels in batch (0.743 vs 0.728), but online
it loses (0.614 vs 0.700); averaging its parameters removes most of the loss (0.709 vs
0.728). The noise acts mainly through variance.

**Development** (`nsdev`, run 46958879839, rule `select_smooth_dev` committed in
51c3e56 before the run). Gains over ORB_L on SZZ labels (MCC / G-mean): smoothing
k = 30 with CSO +0.053 / +0.085 (selected), smoothing k = 30 +0.048 / +0.078,
other smoothing variants +0.031 to +0.046 MCC, CSO +0.005 / +0.006; neighbour
confidence (online CLNI) and posterior relabelling not eligible. Controls with a fixed
strength 0.72 gain +0.014 to +0.018 MCC on the reference labels.

**Registered test** (`nstest`, run 46960133324, analysis `analyse_ns_test` committed
in 568b680 before selection; model registered in ead5b3b). Results:
`results/published_orb_nstest/`.

| Test | NAORB_S | Other | HL [95% CI] | Projects | Holm |
|---|---|---|---|---|---|
| P1: MCC vs ORB_tuned | 0.095 | 0.028 | +0.063 [+0.041, +0.088] | 17/18 | < 0.001 |
| P2: G-mean vs ORB_tuned | 0.508 | 0.419 | +0.083 [+0.061, +0.108] | 18/18 | < 0.001 |
| P3: MCC vs ORB_L | 0.095 | 0.080 | +0.009 [-0.002, +0.019] | 13/18 | 0.18 |
| P4: G-mean vs ORB_L (margin 0.01) | 0.508 | 0.473 | +0.026 [+0.013, +0.041] | 16/18 | < 0.001 |
| N1: control gains more on SZZ than reference | +0.017 | +0.010 | | 10/18 | 0.45 |
| N2: gain rises with variant noise share | rho 0.17 | | | | 0.20 |

The thesis requirement is met; the noise claim in MCC (P3) and the two specificity
tests are not. The registered check "reference predictions identical" compared NAORB_S
with ORB_L by mistake; NAORB_S keeps CSO, and its reference-label predictions are
identical to NAORB's (checked for every project and seed). The development gain came
mostly from the two small tuning projects (scxml +0.080, opennlp +0.069, math +0.008).

**Injected noise** (`nsdose`, run 46960142105, exploratory, `nsdose_tests.csv`).
NAORB_S - ORB_L over all doses: symmetric +0.018 MCC / +0.026 G-mean (16/18), RA-SZZ
rates +0.019 / +0.029 (15-16/18), size-dependent +0.007 (p 0.06) / +0.012. The gain is
present at every dose and does not grow with it. The log-transform gain shrinks with
random noise (per-project trend -0.69, p 0.004). Size-dependent noise barely lowers
ORB_L (0.113 -> 0.109 MCC).

**Exploratory settings** (`nsexplore`, run 46966156795, 2 seeds, tuning projects).
Tree options, weight limits, no boosting, window 500, decay 0.999: SZZ MCC -0.022 to
+0.006 over ORB_L. Gini splits +0.002 on SZZ labels, +0.035 on reference labels.
Smoothing towards an averaged online logistic regression +0.001 (flags 48% of
commits), towards its mean with the neighbours +0.015; NAORB_S +0.054 in the same run.

## Further rounds on the noise claim (3 December 2026)

Both registered before their runs; reported in full whatever the outcome.

**Online selection** (`nssel`, run 46973930781, analysis committed in 2fef0a6,
alpha 0.025 as the second test of the noise claim). NAORB_SEL uses, at each commit,
NAORB or NAORB_S, whichever has the lower balanced error on the SZZ labels arrived so
far (`selection.py`). vs ORB_tuned: MCC 0.090 vs 0.028 (18/18), G-mean 0.495 vs 0.419
(17/18), pass. vs ORB_L: MCC HL +0.007 [-0.001, +0.016], 13/18, p 0.11, **fail**;
G-mean +0.018, pass. The noisy-label comparison tracked the MCC benefit of smoothing
only weakly (Spearman 0.16 between the share of smoothing chosen and its benefit).

**Leave-one-project-out selection** (`nslopo`, run 46976134084, analysis committed in
d07dd14, alpha 0.05/3 as the third test). For each of the 21 projects the smoothing
candidate and the noise rates were chosen on the other 20; the rule chose smoothing on
both sides at full strength in every fold. On the 18 reporting projects: vs ORB_tuned
pass; vs ORB_L MCC HL +0.009 [-0.004, +0.019], 10/18, p 0.32, **fail**; G-mean +0.026,
pass. On all 21 projects MCC HL +0.012, p 0.09.

**Exploratory findings.** Across the 108 project x variant cells of nstest, the
smoothing gain follows the damage the noise does to ORB_L (reference minus SZZ MCC):
Spearman 0.54 with independent seeds for gain and damage; quartiles of damage give
gains of -0.013, +0.002, +0.018, +0.060. Over 21 projects (nslopo, 5 seeds) every
smoothing candidate raises G-mean (+0.025 to +0.046) but MCC only by HL +0.004 to
+0.012, while also raising the share of flagged commits (+0.02 to +0.11); CSO
alone gives HL +0.006 MCC (15/21, p 0.026). Tried on the tuning projects and not
better: one-sided smoothing (clean labels only ranks best but flags 40%), splitting
the example's own weight between the labels, flag-rate anchoring to the unsmoothed
learner, lower thresholds th 0.2 and 0.15, and blending with an averaged online
logistic regression.

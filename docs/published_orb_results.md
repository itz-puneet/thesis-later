# Results with the published ORB and NAORB

Summary of the experiments of 2 December 2026, which replace every online-learner
result of the thesis with Cabral et al.'s published ORB (archived V1.1 binaries) and
the new model NAORB built on it. How the published learner differs from the earlier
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
| NAORB | `NAORB.java`: ORB_tuned with log-transformed change metrics and confidence damping of the training weight (window 200) |
| NAORB_log_only | ORB_tuned with log-transformed metrics only (ablation) |

NAORB was chosen in three development rounds on the tuning projects only, by a rule
fixed in `evaluate.py` (`select_dev`). Round 1 (run 46848888590): no combination of
damping, rescue and a weight cap improved both measures. Round 2 (run 46849985140):
the log transform did, and log plus damping was best. Round 3 (run 46850895009):
variants of damping were within a few thousandths; the rule chose a 200-example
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
| Damping (NAORB - NAORB_log_only), MCC | +0.007 [+0.003, +0.012], 13/18, p = 0.009 | +0.003, p = 0.15 |
| Damping, G-mean | +0.005, 14/18, p = 0.10 | +0.001, p = 0.11 |

Most of the gain comes from the log transform and also appears on clean labels.
Damping adds a smaller gain that is about twice as large on SZZ labels as on clean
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
| Damping, MCC | 0.322 | 0.316 | +0.008 | 9/10 | 0.17 |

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
- Damping adds +0.004 to +0.005 MCC under the FP-heavy, symmetric and intermediate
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
- RQ4: NAORB meets the requirement in the registered test and on the authors'
  datasets. Its gain is mostly general (the log transform); damping is the
  noise-related part and is small. The test projects had been used in earlier work.

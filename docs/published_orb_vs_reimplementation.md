# Published ORB and the re-implementation used so far

The online learner called "ORB" in the thesis so far is `codebase/online/orb.py`, a
re-implementation written for this work. This note records how it differs from the
learner that Cabral et al. published, so that the thesis can switch to the published
learner and describe the difference correctly.

Sources:

- Paper: G. G. Cabral, L. L. Minku, E. Shihab and S. Mujahid, "Class Imbalance
  Evolution and Verification Latency in Just-in-Time Software Defect Prediction",
  ICSE 2019. Author copy: https://minkull.github.io/publications/CabralICSE2019.pdf.
  Section IV-B, Algorithm 1, Equations 1 to 3, Section VI and Table II.
- Release used by the paper: v1.0, DOI 10.5281/zenodo.2555695. Later bug-fix release:
  V1.1, DOI 10.5281/zenodo.2594681. The learner class is
  `moa.classifiers.spdisc.meta.WFL_OO_ORB_Oza`. Both releases are called unchanged by
  `experiments/published_orb/`.

## The published algorithm (paper, Algorithm 1)

For each training example $(x, y)$:

1. Predict $x$ with the ensemble and compute $ma$, the mean of the predictions over
   the most recent $ws$ examples (a window).
2. Update the class proportions $\rho_0, \rho_1$ with Equation 1 (decay
   $\theta_0 = 0.99$).
3. For each of the $n$ Hoeffding trees: $\lambda = \rho_0/\rho_1$ for a defect-inducing
   example when $\rho_1 < \rho_0$ (and $\rho_1/\rho_0$ for a clean example in the
   opposite case), otherwise $\lambda = 1$. Draw $k \sim \text{Poisson}(\lambda)$ and set
   $k = k \cdot OBF$.
4. Safety mechanism: a defect-inducing example whose input features are exactly
   the same as those of more than $o$ previous clean examples is not learned.
5. Update the tree with $k$ copies of the example.

The boosting factors (Equations 2 and 3) use a fixed threshold $th$:

- clean examples: $OBF_0 = \dfrac{m^{ma} - m^{th}}{m - m^{th}}\, l_0 + 1$ if $ma > th$,
  otherwise 1 (largest value $l_0 + 1$);
- defect-inducing examples: $OBF_1 = \dfrac{m^{th - ma} - 1}{m^{th} - 1}\, l_1 + 1$ if
  $ma \le th$, otherwise 1 (largest value $l_1 + 1$).

Selected settings, printed in the paper and used by the release: 20 trees,
$\theta_0 = 0.99$, waiting time 90 days, $ws = 100$, $th = 0.4$, $l_0 = 10$,
$l_1 = 12$, $m = 1.5$, $o = 3$ (the release's parameter string `100;0.4;10;12;1.5;3`).
They were chosen by a grid search on the first 5,000 changes of each dataset, with
$ws \in \{50, 100, 200\}$, $th \in \{0.3, 0.4, 0.5\}$, $l_0 \in \{5, 10, 15\}$,
$l_1 \in \{6, 12, 18\}$, $m \in \{1.5, 2, e\}$ and $o \in \{3, 5, 7\}$ (called $n$ in the
paper's text).

## Differences

| Aspect | Published ORB | Re-implementation (`orb.py`) |
|---|---|---|
| Members | 20 Hoeffding trees | 20 logistic regressions, SGD (learning rate 0.15, L2 $10^{-4}$) |
| Inputs | Raw change metrics, FIX as a nominal attribute | $\mathrm{sign}(x)\log(1+\lvert x\rvert)$, then running standardisation |
| Recent-prediction signal | Mean of the last 100 predictions | Exponential average $ma \leftarrow 0.4\,ma + 0.6\,\hat{y}$, so the paper's $th = 0.4$ is used as a decay |
| Threshold that decides which class is boosted | Fixed $th = 0.4$ | The observed defect rate $r_1$ |
| Boost of defect-inducing examples | $OBF_1$ with $l_1 = 12$, largest value 13 | Different formula with $l_0 = 10$ and $m$, largest value 11 |
| Boost of clean examples | $OBF_0$ with $l_0 = 10$, largest value 11 | Different formula with $l_1 = 12$ and exponent $n = 3$, largest value 13 |
| Sixth parameter (3) | Safety mechanism threshold $o$ | Used as the exponent of the clean-class boost |
| How the boost is applied | $k \sim \text{Poisson}(\lambda)$, then $k \cdot OBF$ | $k \sim \text{Poisson}(\lambda \cdot b)$ |
| Safety mechanism for noisy defect labels | Yes (exact feature match with more than 3 clean examples) | None |
| Class proportions, $\lambda$ of OOB | Equation 1, $\lambda = \rho_0/\rho_1$ | Same |
| Label waiting | Release's own 90-day waiting queue | The thesis evaluator's 90-day policy; when the published learner is driven by `PublishedORBBridge`, its queue is bypassed so a label is not delayed twice |

Two of these matter directly for the thesis:

- The published ORB already has a defence against noisy defect labels (the safety
  mechanism). The re-implementation has none. Any statement in RQ3 or RQ4 about how
  "ORB" treats wrong positive labels has to be checked again on the published learner.
- The boost rules differ: which class is boosted, when, and by how much. The
  $\lambda_{OOB}$ part is the same in both, so the RQ3 finding that $\lambda_{OOB}$ rises
  as fewer positive labels arrive carries over by construction. The size of the
  total amplification does not.

## What the release's code does beyond the paper

Read from `OO_ORB_Oza` and `WFL_OO_ORB_Oza` in the V1.1 archive, and checked against
the compiled classes with `javap`, because the results come from the binaries:

- Defect-labelled examples are not learned on arrival. They wait in a buffer
  (`poolInitialDefectiveInstances`), and each time a clean example is learned, the
  oldest buffered defect example is learned after it. Defect examples are therefore
  learned one at a time, in step with the clean stream.
- The boost is applied to the Poisson draw: $k = \text{Poisson}(\lambda)$, then
  $k \cdot OBF$ truncated to an integer, and the tree learns the example once with
  weight $k$. The exponents in $OBF_0$ and $OBF_1$ are multiplied by 10 in the code.
- The moving average of predictions counts a tie between the two class votes as a
  defect prediction.
- The archived source contains a recovery step (revert to an older model when more
  than 80% of recent predictions are defects) that the compiled V1.1 classes do not
  have. The binaries, which the paper reproduction above used, are the reference.
- The safety mechanism compares a defect example with every clean example learned so
  far, on the 14 change metrics.

## Licence

The release's `License.txt` puts the code under Creative Commons
Attribution-ShareAlike 3.0 (copyright Leandro L. Minku); the Zenodo pages say only
"Other (Open)". The thesis uses the archived binaries unchanged and adds NAORB as its
own subclass (`experiments/published_orb/NAORB.java`), which credits the authors and
the DOI and is distributed under the same licence, as ShareAlike requires.

## Check against the paper's Table II

Table II reports, for each dataset, the class recalls $R_0$ and $R_1$, $|R_0 - R_1|$
and the G-mean over 30 executions, computed prequentially with fading factors, in
percent with the standard deviation in brackets. The ORB values encoded in
`experiments/published_orb/native_paper.py` (`PUBLISHED`) agree with the paper for
all ten datasets:

| Dataset | G-mean of ORB (%) | SD |
|---|---|---|
| Fabric8 | 60.93 | 0.87 |
| JGroups | 57.76 | 0.96 |
| Camel | 63.63 | 0.50 |
| Tomcat | 60.18 | 0.80 |
| Brackets | 63.66 | 0.48 |
| Neutron | 79.92 | 0.46 |
| Spring-integration | 52.20 | 0.83 |
| Broadleaf | 61.97 | 0.76 |
| Nova | 75.68 | 0.96 |
| NPM | 54.26 | 0.91 |
| Average | 63.02 | 8.70 |

Bold values in the paper's parameter lists (the "chosen values") were checked in the
PDF's fonts: 20 trees, $\theta_0 = 0.99$, $\omega = 90$, $ws = 100$, $th = 0.4$,
$l_0 = 10$, $l_1 = 12$, $m = 1.5$, $o = 3$. These are exactly the settings used below.

## Reproduction of Table II

GitHub Actions run 46832071336 (commit 1d015b4) ran the authors' own task
(`EvaluatePrequentialWFL`) and evaluator (`FadingFactorEachClassPerformanceEvaluator`,
0.99) on the release datasets, with the chosen settings and 30 seeds per project,
for both v1.0 and V1.1. The two releases gave identical predictions. The results
are saved locally in `results/published_orb/run_46832071336/`, which git ignores
like the other run folders; the job logs on GitHub keep every run.

| Dataset | Rerun G-mean (SD) | Paper G-mean (SD) | Difference |
|---|---|---|---|
| Fabric8 | 0.593 (0.006) | 0.609 (0.009) | $-0.017$ |
| JGroups | 0.560 (0.006) | 0.578 (0.010) | $-0.018$ |
| Camel | 0.639 (0.012) | 0.636 (0.005) | $+0.002$ |
| Tomcat | 0.590 (0.008) | 0.602 (0.008) | $-0.012$ |
| Brackets | 0.629 (0.002) | 0.637 (0.005) | $-0.007$ |
| Neutron | 0.781 (0.007) | 0.799 (0.005) | $-0.018$ |
| Spring-integration | 0.462 (0.005) | 0.522 (0.008) | $-0.060$ |
| Broadleaf | 0.601 (0.008) | 0.620 (0.008) | $-0.018$ |
| Nova | 0.727 (0.003) | 0.757 (0.010) | $-0.030$ |
| NPM | 0.524 (0.015) | 0.543 (0.009) | $-0.019$ |
| Mean | 0.611 | 0.630 | $-0.019$ |

The rerun is lower than the paper on nine of ten datasets, and with 30 runs each
these gaps are far larger than the run-to-run variation (only Camel agrees). The
ordering of the datasets is almost the same (Spearman 0.99). The gap is not
explained by the settings (the bold values match), the code version (v1.0 and V1.1
agree), the data version (Neutron's data is byte-identical to the paper's v1.0
release and is still 0.018 lower), the random seeds, or the choice between the
time-averaged and the final G-mean (the time average is much closer: mean absolute
difference 0.020 against 0.062). How the paper averaged across time steps, and which
data the other nine datasets had at the time, are not stated; only the authors can
settle this.

## Repair experiment with the published ORB

GitHub Actions run 46837807613 (commit 9bd771e) repeated the Phase 3 repair
experiment with the archived V1.1 learner: 21 projects, 10 seeds, the same four label
conditions and imputed arrival times, scored against the reference labels. The
re-implementation, run alongside, reproduced `results/phase3/phase3_repair.csv`
exactly (largest difference 8e-17). Results: `results/published_orb/run_46837807613/`.

| Condition (time-averaged MCC) | Published ORB | Re-implementation |
|---|---|---|
| B-SZZ | 0.066 | 0.058 |
| B-SZZ, false positives removed | 0.071 | 0.096 |
| B-SZZ, false negatives restored | 0.067 | 0.058 |
| Reference labels | 0.058 | 0.084 |

| Comparison | Published ORB | Re-implementation |
|---|---|---|
| False positives removed vs B-SZZ | $-0.001$ [$-0.016$, $+0.019$], 8/21, Holm 1.00 | $+0.040$ [$+0.022$, $+0.052$], 17/21, Holm 0.001 |
| False negatives restored vs B-SZZ | $+0.000$ [$-0.005$, $+0.005$], 11/21; TOST $p = 0.0002$ | $-0.001$, 8/21; TOST $p = 0.0008$ |
| Reference vs B-SZZ | $-0.011$ [$-0.026$, $+0.009$], 6/21, Holm 1.00 | $+0.027$ [$+0.008$, $+0.046$], 16/21, Holm 0.020 |

With the published ORB, neither repair changes the performance and the reference
labels are no better than the B-SZZ labels. The Phase 3 conclusion that SZZ's false
positives cost the learner holds for the re-implementation only.

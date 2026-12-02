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

## Licence

Both Zenodo records list the licence as "Other (Open)", with no further description.
The release is built on the MOA framework. Plan: use the archived binaries unchanged,
add NA-ORB as our own subclass, do not redistribute upstream classes, and credit the
authors and the DOI wherever the code or results are shown.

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

One-seed pilot of the native validation (GitHub Actions run 46402273226, commit
2838be8): on NPM, both archived releases gave a G-mean of 0.5348 against the paper's
0.5426 (SD 0.0091), and the two releases gave identical predictions. The full
30-seed run on all ten datasets is still to be done.

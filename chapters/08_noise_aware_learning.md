# Chapter 8: Noise-Aware Online Learning {#ch:nalearner}

Chapter 7 showed that ORB compensates for scarce defect labels without regard to their correctness, and that for this learner the loss of genuine defect labels costs more than the presence of wrong ones. This chapter answers RQ4: can an online learner be modified so that it loses less performance when it is trained on SZZ labels, without access to clean labels and without losing performance when the labels are clean? The goal set for the thesis is a model that performs better than ORB on noisy labels in both MCC and G-mean.

The model developed here, NA-ORB, adds two parts to the published learner: log-transformed change metrics and a damping of the training weight of labels that the model supports less than usual (Section 8.3). The chapter describes how ORB was tuned to the data, how the parts were selected, and the registered test of NA-ORB against ORB (Section 8.4). It then separates the contributions of the two parts, so that a general improvement of the learner is not counted as a treatment of the noise (Section 8.5), and examines the model under injected noise, on the datasets of ORB's authors, and how the noise reaches an online learner.

## 8.1 Experimental Protocol {#sec:na-protocol}

**Tuning and test projects.** A model has settings that must be chosen, and choosing them on the projects on which it is then evaluated makes the result optimistic. Three projects, commons-scxml, opennlp and commons-math, were therefore set aside. All settings and every choice between candidate parts were made on them only. The results in this chapter are reported on the other 18 projects unless stated otherwise.

**Hypotheses fixed in advance.** Before the test was run, the configuration of the model, the hypotheses, the criterion for success and the correction for multiple comparisons were committed to the project repository, whose history records this order. Analyses decided after the results were seen are called *exploratory*.

**Criteria for success.** The model must be significantly better than ORB on the six SZZ label sets in both the time-averaged MCC and the time-averaged G-mean. Since a user does not know in advance how noisy the labels are, the model must also not be worse on the reference labels. Whether its gain comes from the way it treats the noise is examined separately, by comparing it with the same learner without the part that responds to the labels.

**Evaluation.** All models are evaluated as in the online setting of Chapter 6: prequential evaluation on the commit stream with verification latency ($W = 90$ days), scoring against the reference labels, ten seeds, and paired tests over the projects (Section 5.9). Table 8.1 lists the models.

::: {#tab:na-models}
| Model | Description |
|:-------------|:------------------------------------------|
| ORB | The published learner with its authors' settings (Section 5.4) |
| ORB (tuned) | The published learner with settings selected by its authors' grid search on the tuning projects (Section 8.2) |
| ORB-L | ORB (tuned) with log-transformed change metrics (Section 8.3); used to separate the two parts of NA-ORB |
| NA-ORB | ORB-L with confidence damping of the training weights; the model proposed in this report (Section 8.3) |

: Table 8.1: Models compared in this chapter.
:::

## 8.2 Tuning of ORB {#sec:na-tuning}

The authors of ORB chose its settings by a grid search on the first 5,000 commits of each of their datasets (Section 5.4). Those settings were selected for projects in which about 20% of the commits are defect-inducing, whereas in JIT-Defects4J the share is 8.5%. To compare the new model with ORB at its best rather than at settings chosen for other data, the same grid search was repeated on the three tuning projects. In the first stage, the 729 combinations of the authors' grid were evaluated: window $ws \in \{50, 100, 200\}$, threshold $th \in \{0.3, 0.4, 0.5\}$, $l_0 \in \{5, 10, 15\}$, $l_1 \in \{6, 12, 18\}$, $m \in \{1.5, 2, e\}$ and noise threshold $o \in \{3, 5, 7\}$, with 20 trees and decay 0.99. In the second stage, the ensemble size $\{10, 20, 30, 40\}$ and the decay $\{0.9, 0.99, 0.999\}$ were varied with the best combination of the first stage. The learner was trained on the six SZZ label sets and scored against the reference labels, with three seeds. The setting with the best mean rank over the time-averaged MCC and G-mean was selected, a rule fixed before the search.

The selected setting is $ws = 50$ and $th = 0.3$, with the authors' values for the other parameters, 40 trees and decay 0.99. The noise threshold made no difference, because no defect-labelled commit in these projects has exactly the same change metrics as three earlier clean commits, so the safety mechanism never acts. On the tuning projects, the tuning raised the mean MCC on SZZ labels from 0.021 to 0.044 and the G-mean from 0.385 to 0.399.

## 8.3 NA-ORB: Log Transform and Damping {#sec:na-first}

The model is a subclass of the published learner. It reimplements only the training step, following the compiled code of the release, and adds optional parts. With every part switched off it gives exactly the predictions of the published learner, which was checked on every stream of every experiment. The release is licensed under Creative Commons Attribution-ShareAlike 3.0, which permits this adaptation with attribution. NA-ORB uses two parts.

**Log transform of the change metrics.** The published learner receives the change metrics without transformation. Most of them are counts and sizes with very skewed distributions; the largest value of LA, for example, is about 390 times its median. The Hoeffding trees of ORB summarise each numeric metric by a mean and a variance per class and consider only ten candidate split points, spaced evenly between the smallest and the largest value observed. On the raw scale, 94% of the commits lie below the first candidate split of LA, so a tree can separate only the very largest commits from the rest. NA-ORB gives the learner $\mathrm{sign}(x)\log(1+|x|)$ of the thirteen numeric metrics instead (FIX is a binary attribute and stays unchanged), after which 10% of the commits lie below the first candidate. The same transform of all metrics except FIX is standard in JIT-SDP since Kamei et al. \[3\], but the published ORB does not use it. The part is not specific to noise.

**Confidence damping.** For a training example $(x, y)$, let $p_1$ be the probability of the defect class given by the ensemble just before the example is learned, and let $p_y = p_1$ if $y = 1$ and $p_y = 1 - p_1$ if $y = 0$. For each class, the values $p_y$ of the last $W$ examples with that label are kept, and their mean is denoted by $\bar{m}_y$. The *confidence* of the label is $$
c = \max\bigl(0.05,\ \min(1,\ p_y / \bar{m}_y)\bigr). \qquad(8.1)
$$ It compares how strongly the model supports this label with the recent average for the same class; until 30 examples of a class have been seen, $c = 1$. A ratio to the class average is used instead of a fixed threshold because the defect class is rare, so the model gives low probabilities to almost all commits, including the defect-inducing ones. Damping replaces the training weight $k \ge 1$ of ORB by $$
w = 1 + (k - 1)\, c, \qquad(8.2)
$$ so that a label with full confidence is learned as in ORB and a doubtful label about once instead of many times. No label is removed, in line with the first requirement of Chapter 7. It is an online counterpart of confident learning \[42\], which also compares the predicted probability of the given label with a per-class average. Algorithm 2 gives the training step of NA-ORB.

**Algorithm 2: Training step of NA-ORB for a labelled commit $(x, y)$. $x$ holds the log-transformed change metrics; $c$ is the confidence of Equation 8.1; $\lambda$ and $OBF$ are computed as in Equations 5.5 and 5.6.**

| $c \gets$ confidence of $y$ given by the ensemble (Equation 8.1) ▷ *damping*
| update the class proportions with $y$; compute $OBF$ from the recent predictions
| **for** each tree $h_j$ of the ensemble **do**
|     $k \gets \lfloor k_0 \cdot OBF \rfloor$ with $k_0 \sim \mathrm{Poisson}(\lambda(y))$ ▷ *as in ORB*
|     **if** $k \ge 1$ **then**
|         train $h_j$ on $(x, y)$ with weight $1 + (k - 1)\,c$
|     **end if**
| **end for**

**Development.** The parts were selected in three rounds on the tuning projects with a rule fixed in advance (Table 8.2). A candidate was eligible if it improved both measures on the SZZ labels and lost at most 0.02 in either measure on the reference labels; among the eligible candidates, the best mean rank of the two gains on SZZ labels won. Two further parts were tried: a *rescue* that trains a clean-labelled commit with a high predicted defect probability as a defect example with half weight, and a *limit* on the training weight. Neither was eligible: the limit lowered the G-mean, because it reduces the weight of the defect labels and with it the recall of the defect class, and the rescue lowered both measures. The log transform gave a large gain in both measures, and the log transform with damping ($W = 200$) was selected.

::: {#tab:na-dev}
+:------+:-------------------------------------+:--------:+:--------:+:--------:+:--------:+
|       |                                      | SZZ labels          | Reference labels    |
+-------+--------------------------------------+----------+----------+----------+----------+
| Round | Candidate                            | MCC      | G-mean   | MCC      | G-mean   |
+-------+--------------------------------------+----------+----------+----------+----------+
| 1     | Damping                              | $-0.007$ | $-0.006$ | $+0.001$ | $+0.003$ |
+-------+--------------------------------------+----------+----------+----------+----------+
|       | Rescue                               | $-0.015$ | $-0.018$ | $+0.009$ | $+0.007$ |
+-------+--------------------------------------+----------+----------+----------+----------+
|       | Limit 20                             | $+0.009$ | $-0.035$ | $+0.002$ | $-0.055$ |
+-------+--------------------------------------+----------+----------+----------+----------+
|       | Damping and limit 20                 | $+0.010$ | $-0.029$ | $+0.005$ | $-0.045$ |
+-------+--------------------------------------+----------+----------+----------+----------+
| 2     | Log transform                        | $+0.040$ | $+0.041$ | $+0.038$ | $+0.051$ |
+-------+--------------------------------------+----------+----------+----------+----------+
|       | Log transform and damping            | $+0.043$ | $+0.046$ | $+0.038$ | $+0.049$ |
+-------+--------------------------------------+----------+----------+----------+----------+
|       | Log transform, damping and limit 20  | $+0.046$ | $-0.005$ | $+0.047$ | $+0.034$ |
+-------+--------------------------------------+----------+----------+----------+----------+
|       | Log transform and rescue             | $+0.035$ | $+0.019$ | $+0.042$ | $+0.050$ |
+-------+--------------------------------------+----------+----------+----------+----------+
| 3     | Log transform and damping, $W = 200$ | $+0.044$ | $+0.046$ | $+0.038$ | $+0.050$ |
+-------+--------------------------------------+----------+----------+----------+----------+

: Table 8.2: Development of NA-ORB on the tuning projects: gain over ORB (tuned) on the SZZ labels (mean of the six sets) and on the reference labels.
:::

## 8.4 Registered Results {#sec:na-test}

The test used the 18 test projects, the six SZZ label sets and the reference labels, and ten seeds, with ORB, ORB (tuned), ORB-L and NA-ORB. Two primary hypotheses were corrected together with the method of Holm: NA-ORB is better than ORB (tuned) on the SZZ labels in MCC (P1) and in G-mean (P2). For each project the values are averaged over the six SZZ label sets. Sixteen secondary tests, also corrected together, compare NA-ORB with ORB (tuned) on each SZZ label set, with ORB at its authors' settings, and on the reference labels, where NA-ORB must not be worse by more than 0.02. Table 8.3 gives the results.

::: {#tab:na-tests}
+----------------------------------+------------+------------+------------+------------------------+------------+------------------+
| Test                             | NA-ORB     | Other      | Difference | 95% CI                 | Projects   | $p$ (Holm)       |
+:=================================+:===========+:==========:+:==========:+:======================:+:==========:+:================:+
| *Primary, against ORB (tuned) on the six SZZ label sets*                                                                         |
+----------------------------------+------------+------------+------------+------------------------+------------+------------------+
| P1: MCC                          | 0.087      | 0.028      | $+0.057$   | \[$+0.040$, $+0.077$\] | 17/18      | $<$<!-- -->0.001 |
+----------------------------------+------------+------------+------------+------------------------+------------+------------------+
| P2: G-mean                       | 0.479      | 0.419      | $+0.059$   | \[$+0.037$, $+0.083$\] | 16/18      | $<$<!-- -->0.001 |
+----------------------------------+------------+------------+------------+------------------------+------------+------------------+
| *Secondary, against ORB (tuned), MCC*                                                                                            |
+----------------------------------+------------+------------+------------+------------------------+------------+------------------+
| B-SZZ                            | 0.107      | 0.066      | $+0.043$   | \[$+0.022$, $+0.057$\] | 16/18      | 0.002            |
+----------------------------------+------------+------------+------------+------------------------+------------+------------------+
| AG-SZZ                           | 0.075      | 0.019      | $+0.053$   | \[$+0.029$, $+0.079$\] | 17/18      | 0.001            |
+----------------------------------+------------+------------+------------+------------------------+------------+------------------+
| MA-SZZ                           | 0.082      | 0.019      | $+0.056$   | \[$+0.035$, $+0.088$\] | 17/18      | $<$<!-- -->0.001 |
+----------------------------------+------------+------------+------------+------------------------+------------+------------------+
| L-SZZ                            | 0.102      | 0.042      | $+0.054$   | \[$+0.034$, $+0.082$\] | 17/18      | $<$<!-- -->0.001 |
+----------------------------------+------------+------------+------------+------------------------+------------+------------------+
| R-SZZ                            | 0.069      | 0.005      | $+0.061$   | \[$+0.032$, $+0.094$\] | 16/18      | 0.002            |
+----------------------------------+------------+------------+------------+------------------------+------------+------------------+
| RA-SZZ                           | 0.089      | 0.016      | $+0.073$   | \[$+0.050$, $+0.092$\] | 16/18      | $<$<!-- -->0.001 |
+----------------------------------+------------+------------+------------+------------------------+------------+------------------+
| *Secondary, against ORB (tuned), G-mean*                                                                                         |
+----------------------------------+------------+------------+------------+------------------------+------------+------------------+
| B-SZZ                            | 0.520      | 0.475      | $+0.042$   | \[$+0.024$, $+0.065$\] | 16/18      | 0.002            |
+----------------------------------+------------+------------+------------+------------------------+------------+------------------+
| AG-SZZ                           | 0.466      | 0.412      | $+0.054$   | \[$+0.023$, $+0.084$\] | 13/18      | 0.003            |
+----------------------------------+------------+------------+------------+------------------------+------------+------------------+
| MA-SZZ                           | 0.479      | 0.420      | $+0.053$   | \[$+0.032$, $+0.083$\] | 16/18      | 0.001            |
+----------------------------------+------------+------------+------------+------------------------+------------+------------------+
| L-SZZ                            | 0.476      | 0.411      | $+0.064$   | \[$+0.036$, $+0.095$\] | 15/18      | 0.002            |
+----------------------------------+------------+------------+------------+------------------------+------------+------------------+
| R-SZZ                            | 0.452      | 0.389      | $+0.065$   | \[$+0.031$, $+0.093$\] | 13/18      | 0.002            |
+----------------------------------+------------+------------+------------+------------------------+------------+------------------+
| RA-SZZ                           | 0.478      | 0.408      | $+0.078$   | \[$+0.039$, $+0.101$\] | 15/18      | 0.002            |
+----------------------------------+------------+------------+------------+------------------------+------------+------------------+
| *Secondary, other comparisons*                                                                                                   |
+----------------------------------+------------+------------+------------+------------------------+------------+------------------+
| MCC vs ORB, SZZ                  | 0.087      | 0.016      | $+0.070$   | \[$+0.048$, $+0.091$\] | 17/18      | $<$<!-- -->0.001 |
+----------------------------------+------------+------------+------------+------------------------+------------+------------------+
| G-mean vs ORB, SZZ               | 0.479      | 0.405      | $+0.071$   | \[$+0.045$, $+0.102$\] | 16/18      | 0.001            |
+----------------------------------+------------+------------+------------+------------------------+------------+------------------+
| MCC vs ORB (tuned), reference    | 0.125      | 0.080      | $+0.043$   | \[$+0.019$, $+0.067$\] | 15/18      | $<$<!-- -->0.001 |
+----------------------------------+------------+------------+------------+------------------------+------------+------------------+
| G-mean vs ORB (tuned), reference | 0.458      | 0.411      | $+0.045$   | \[$+0.016$, $+0.075$\] | 15/18      | 0.002            |
+----------------------------------+------------+------------+------------+------------------------+------------+------------------+

: Table 8.3: Registered tests of NA-ORB (18 test projects, ten seeds, time-averaged values). "Difference" is the Hodges--Lehmann estimate; "Projects" is the number of projects in which NA-ORB is better.
:::

Both primary tests pass. NA-ORB is better than the tuned ORB on SZZ labels in MCC (0.087 against 0.028, 17 of 18 projects) and in G-mean (0.479 against 0.419, 16 of 18 projects), so the requirement of the thesis is met. All sixteen secondary tests pass after correction: NA-ORB is better for each of the six SZZ variants in both measures, better than ORB at its authors' settings, and on the reference labels it is better rather than only not worse (0.125 against 0.080 MCC).

Figure 8.1 shows the models for each source of labels and Figure 8.2 the individual projects.

![Figure 8.1: Mean MCC and G-mean of ORB (tuned), ORB-L and NA-ORB for each source of training labels (18 test projects). All models are scored against the reference labels.](fig_models.png){#fig:na-models}

![Figure 8.2: MCC (a) and G-mean (b) of NA-ORB against ORB (tuned) and ORB-L for each of the 18 test projects, averaged over the six SZZ label sets. Points above the dashed line are projects in which NA-ORB is better.](fig_paired.png){#fig:na-paired}

## 8.5 Contribution of the Two Parts {#sec:na-parts}

ORB-L, run alongside in the same test, separates the two parts (Table 8.4).

::: {#tab:na-ablation}
| Part | Labels | Measure | Difference \[95% CI\] | Projects | $p$ |
|:-------------------|:------------|:-----------:|:----------------------:|:-----------:|:----------------:|
| Log transform | SZZ | MCC | $+0.046$ \[$+0.035$, $+0.068$\] | 18/18 | $<$<!-- -->0.001 |
| (ORB-L vs ORB (tuned)) | SZZ | G-mean | $+0.053$ \[$+0.033$, $+0.074$\] | 17/18 | $<$<!-- -->0.001 |
| Damping | SZZ | MCC | $+0.007$ \[$+0.003$, $+0.012$\] | 13/18 | 0.009 |
| (NA-ORB vs ORB-L) | SZZ | G-mean | $+0.005$ \[$-0.001$, $+0.011$\] | 14/18 | 0.10 |
|  | Reference | MCC | $+0.003$ \[$-0.001$, $+0.007$\] | 13/18 | 0.15 |
|  | Reference | G-mean | $+0.001$ \[$-0.001$, $+0.009$\] | 14/18 | 0.11 |

: Table 8.4: Contribution of the log transform and of damping (exploratory, 18 test projects; $p$ before correction).
:::

Most of the gain comes from the log transform, which helps on the reference labels as much as on the SZZ labels. Under injected noise its contribution also shrinks as the noise grows (Section 8.6). The log transform therefore improves how ORB represents the change metrics, not how it deals with wrong labels. Damping, the part that responds to the labels, adds 0.007 MCC on SZZ labels (13 of 18 projects), about twice its gain on the reference labels (0.003, not significant); its gain in G-mean is small and not significant.

Table 8.5 shows what the models predict on the SZZ label sets of the test projects; the proportion of defect-introducing commits is 8.5%.

::: {#tab:na-behaviour}
| Model       | Flagged | Precision | Recall | Recall of clean | Cost of noise |
|:-------------|:-----------:|:------------:|:----------:|:---------------:|:--------------:|
| ORB (tuned) |  33.7%  |   0.097   | 0.381  |      0.667      |     0.052     |
| ORB-L       |  32.4%  |   0.122   | 0.462  |      0.689      |     0.042     |
| NA-ORB      |  31.7%  |   0.129   | 0.475  |      0.698      |     0.037     |

: Table 8.5: Predictions of the models on SZZ labels (pooled over commits, six label sets and ten seeds, 18 test projects; recall and precision with respect to the reference labels), and the cost of the noise: MCC on the reference labels minus MCC on the SZZ labels (mean over projects).
:::

With the log transform the learner flags slightly fewer commits and finds more of the defect-introducing ones (recall 0.462 against 0.381), with a higher precision. Damping continues in the same direction: it flags fewer commits and raises both the precision and the recall of the two classes a little. The cost of the noise, the loss of MCC when SZZ labels replace the reference labels, falls from 0.052 for the tuned ORB to 0.042 with the log transform and to 0.037 for NA-ORB; the step from ORB-L to NA-ORB is not significant (exploratory, $p = 0.32$). The model remains a weak predictor in absolute terms: it flags about one commit in three, and about one flagged commit in eight is defect-introducing according to the reference.

## 8.6 Behaviour under Injected Noise {#sec:na-dose}

The noise-injection experiment of Chapter 7 (Section 7.1) was run with ORB (tuned), ORB-L and NA-ORB as well. Table 8.6 gives the results for the 18 test projects in the realistic delay regime, averaged over the six doses (exploratory; Holm within each comparison over its eight tests, four profiles and two measures).

::: {#tab:na-dose}
+--------------+--------------+---------------------------------+--------------+------------------+-----------------+
| Profile      | Measure      | Difference \[95% CI\]           | Projects     | $p$ (Holm)       | Trend with dose |
+:=============+:=============+:===============================:+:============:+:================:+:===============:+
| *NA-ORB against ORB (tuned) (the whole model)*                                                                    |
+--------------+--------------+---------------------------------+--------------+------------------+-----------------+
| FP-heavy     | MCC          | $+0.039$ \[$+0.028$, $+0.052$\] | 16/18        | $<$<!-- -->0.001 | $-0.57$         |
+--------------+--------------+---------------------------------+--------------+------------------+-----------------+
| Intermediate | MCC          | $+0.038$ \[$+0.026$, $+0.048$\] | 17/18        | $<$<!-- -->0.001 | $-0.77$         |
+--------------+--------------+---------------------------------+--------------+------------------+-----------------+
| FN-heavy     | MCC          | $+0.029$ \[$+0.021$, $+0.041$\] | 18/18        | $<$<!-- -->0.001 | $-0.54$         |
+--------------+--------------+---------------------------------+--------------+------------------+-----------------+
| Symmetric    | MCC          | $+0.040$ \[$+0.026$, $+0.053$\] | 16/18        | $<$<!-- -->0.001 | $-0.66$         |
+--------------+--------------+---------------------------------+--------------+------------------+-----------------+
| *ORB-L against ORB (tuned) (the log transform)*                                                                   |
+--------------+--------------+---------------------------------+--------------+------------------+-----------------+
| FP-heavy     | MCC          | $+0.028$ \[$+0.020$, $+0.038$\] | 17/18        | $<$<!-- -->0.001 | $-0.66$         |
+--------------+--------------+---------------------------------+--------------+------------------+-----------------+
| Intermediate | MCC          | $+0.029$ \[$+0.021$, $+0.040$\] | 18/18        | $<$<!-- -->0.001 | $-0.66$         |
+--------------+--------------+---------------------------------+--------------+------------------+-----------------+
| FN-heavy     | MCC          | $+0.028$ \[$+0.020$, $+0.037$\] | 18/18        | $<$<!-- -->0.001 | $-0.57$         |
+--------------+--------------+---------------------------------+--------------+------------------+-----------------+
| Symmetric    | MCC          | $+0.028$ \[$+0.018$, $+0.037$\] | 16/18        | $<$<!-- -->0.001 | $-0.69$         |
+--------------+--------------+---------------------------------+--------------+------------------+-----------------+
| *NA-ORB against ORB-L (damping)*                                                                                  |
+--------------+--------------+---------------------------------+--------------+------------------+-----------------+
| FP-heavy     | MCC          | $+0.009$ \[$+0.003$, $+0.017$\] | 14/18        | 0.046            | $+0.14$         |
+--------------+--------------+---------------------------------+--------------+------------------+-----------------+
|              | G-mean       | $+0.006$ \[$+0.001$, $+0.011$\] | 13/18        | 0.12             | $+0.03$         |
+--------------+--------------+---------------------------------+--------------+------------------+-----------------+
| Intermediate | MCC          | $+0.007$ \[$+0.002$, $+0.012$\] | 14/18        | 0.08             | $-0.20$         |
+--------------+--------------+---------------------------------+--------------+------------------+-----------------+
|              | G-mean       | $+0.004$ \[$+0.000$, $+0.009$\] | 12/18        | 0.20             | $-0.37$         |
+--------------+--------------+---------------------------------+--------------+------------------+-----------------+
| FN-heavy     | MCC          | $+0.002$ \[$-0.001$, $+0.005$\] | 12/18        | 0.49             | $-0.40$         |
+--------------+--------------+---------------------------------+--------------+------------------+-----------------+
|              | G-mean       | $+0.002$ \[$-0.002$, $+0.005$\] | 9/18         | 0.49             | $-0.29$         |
+--------------+--------------+---------------------------------+--------------+------------------+-----------------+
| Symmetric    | MCC          | $+0.011$ \[$+0.005$, $+0.019$\] | 14/18        | 0.032            | $+0.09$         |
+--------------+--------------+---------------------------------+--------------+------------------+-----------------+
|              | G-mean       | $+0.008$ \[$+0.001$, $+0.014$\] | 14/18        | 0.12             | $-0.06$         |
+--------------+--------------+---------------------------------+--------------+------------------+-----------------+

: Table 8.6: Injected noise, 18 test projects, realistic delay: differences averaged over the six doses (Hodges--Lehmann estimate), and the median per-project Spearman correlation of the difference with the dose.
:::

NA-ORB stays ahead of the tuned ORB under every profile, by 0.029 to 0.040 MCC, but its lead shrinks as the dose grows (for example from 0.055 MCC at a dose of 0.05 to 0.019 at 0.30 under FN-heavy noise). The shrinking lead is that of the log transform, whose gain falls with the dose under every profile; this confirms that it is not a treatment of the noise.

Damping behaves differently. It adds 0.007 to 0.011 MCC under the FP-heavy, intermediate and symmetric profiles, significant after correction for the FP-heavy and symmetric profiles, and nothing under FN-heavy noise. Its gain does not shrink with the dose. Damping lowers the weight of labels that the model does not support, which helps against wrong defect labels, but it cannot supply the defect labels that are missing. For this learner the missing defect labels are the costly error (Chapter 7), so damping acts on the cheaper of the two errors, which explains why its gain on the real SZZ labels is small.

## 8.7 External Check on the Datasets of ORB's Authors {#sec:na-published}

As a check on other projects, NA-ORB was run without any change on the ten datasets of the paper that introduced ORB \[12\], with the label timing of those datasets and ten seeds. These datasets have no independent reference labels, so the models are trained and scored with their SZZ labels, and the check measures agreement with SZZ rather than with the true defects. The settings of ORB used here were chosen by its authors for these datasets. Table 8.7 and Figure 8.3 give the results (exploratory; Holm over six comparisons).

::: {#tab:na-authors}
| Comparison          | Measure | NA-ORB | Other | Difference | Projects | $p$ (Holm) |
|:-----------------|:-----------:|:----------:|:---------:|:-------------:|:-----------:|:-------------:|
| Against ORB         |   MCC   | 0.322  | 0.245 |  $+0.074$  |  10/10   |   0.012    |
|                     | G-mean  | 0.647  | 0.599 |  $+0.047$  |   9/10   |   0.016    |
| Against ORB (tuned) |   MCC   | 0.322  | 0.246 |  $+0.075$  |  10/10   |   0.012    |
|                     | G-mean  | 0.647  | 0.601 |  $+0.046$  |   9/10   |   0.016    |
| Against ORB-L       |   MCC   | 0.322  | 0.316 |  $+0.008$  |   9/10   |    0.17    |

: Table 8.7: NA-ORB on the ten datasets of Cabral et al. (time-averaged values, scored against the datasets' SZZ labels).
:::

![Figure 8.3: MCC (a) and G-mean (b) of ORB, ORB (tuned) and NA-ORB on the ten datasets of Cabral et al., scored against their SZZ labels.](fig_authors.png){#fig:na-authors}

NA-ORB is better than ORB at its authors' own settings on every dataset in MCC and on nine of ten in G-mean. The data, the projects and the source of the labels differ from JIT-Defects4J, so this supports the generality of the gain of the log transform, although it cannot show whether the model is closer to the true defects there. Damping adds about the same amount as on JIT-Defects4J (0.008 MCC, in nine of ten datasets), which is not significant with ten datasets.

## 8.8 How the Noise Reaches the Learner {#sec:na-diagnosis}

Since damping, the part of NA-ORB that responds to the labels, gains little on the real SZZ labels, two further analyses examined how the noise reaches the learner. Both are exploratory and use only the three tuning projects.

**Can the wrong labels be recognised?** Most methods for noisy labels try to find the examples whose labels are wrong and then remove, down-weight or correct them \[27, 41, 42\]. Damping is such a method. This works only if the wrong labels differ from the correct ones in something that can be observed. For each SZZ variant and each tuning project, logistic models were fitted on the other two tuning projects to predict the reference label of the commits that carry a given SZZ label, and their AUC was measured on the held-out project. Table 8.8 gives the means over the six variants and the three held-out projects.

::: {#tab:na-recognise}
+----------------------------------------------------+------------------+-----------------+
| Information used                                   | SZZ defect label | SZZ clean label |
+:===================================================+:================:+:===============:+
| All change metrics (log-transformed)               | 0.557            | 0.727           |
+----------------------------------------------------+------------------+-----------------+
| Size metrics (LA, LD, NF)                          | 0.597            | 0.737           |
+----------------------------------------------------+------------------+-----------------+
| Number of SZZ variants that agree                  | 0.510            | 0.621           |
+----------------------------------------------------+------------------+-----------------+
| Number of commits blamed by the same fix           | 0.504            | --              |
+----------------------------------------------------+------------------+-----------------+
| Time until the fix                                 | 0.548            | --              |
+----------------------------------------------------+------------------+-----------------+
| Plain defect model on all commits (for comparison) | 0.740                              |
+----------------------------------------------------+------------------------------------+

: Table 8.8: How well the reference label of a commit can be predicted from what is known about it, separately for commits with an SZZ defect label and with an SZZ clean label (AUC, tuning projects, model fitted on the other two projects).
:::

Among the commits that SZZ labels as defect-inducing, about four in five are clean according to the reference labels, but the wrong labels can hardly be told apart from the correct ones: the best AUC is 0.597, and the properties of the labelling itself, such as the number of variants that agree or the number of commits a fix blames, give about 0.5. Among the commits that SZZ labels as clean, the missed defects can be found with an AUC of about 0.73, but a plain defect model trained on all commits reaches 0.740, so this is ordinary defect prediction and not a sign of the noise. Methods that work by finding the wrong labels therefore have little to work with in this data, which is consistent with the small gain of damping.

**Batch and online learning on the same labels.** A logistic regression was fitted on the commits of the first half of each tuning project and used to rank the second half. The same model was also learned online from the event stream with the 90-day latency, by stochastic gradient steps, once with the current parameters and once with the average of the parameters over all steps so far \[55\]. Averaging makes the online model depend on all labels seen so far instead of mainly on the recent ones. Table 8.9 gives the AUC on the second halves.

::: {#tab:na-batch}
| Training labels | Batch | Online | Online, averaged |
|:---------------|:---------:|:----------:|:----------------:|
| SZZ             | 0.743 | 0.614  |      0.709       |
| Reference       | 0.728 | 0.700  |      0.728       |

: Table 8.9: AUC on the second half of each tuning project for a logistic regression trained on the SZZ labels (mean of six sets) and on the reference labels.
:::

Trained in batch on the first half, the model ranks the second half as well with SZZ labels as with reference labels, so the information needed for ranking is still present in the SZZ labels. Learned online, the model loses 0.086 AUC with SZZ labels. When its parameters are averaged, most of this loss disappears (0.709 against 0.728): averaging adds 0.095 AUC with SZZ labels but only 0.028 with reference labels. The damage that the noise does to an online learner is therefore mainly a matter of variance: each label carries little information about the true class, and an online learner that relies on a limited number of recent labels does not average enough of them for the errors to cancel.

These two findings set the direction for the next stage. Since the wrong labels cannot be recognised, a part that treats the noise should not depend on finding them. Since the damage comes from too little averaging, it should combine the information of many labels, and more strongly the noisier the labels are.

## 8.9 Discussion and Answer to RQ4

RQ4 asked whether an online learner can be modified so that it loses less performance when it is trained on SZZ labels, without access to clean labels and without losing performance when the labels are clean.

On the projects studied, the answer is yes for the performance on noisy labels, and only in part for the claim that the gain comes from handling the noise. NA-ORB is better than the tuned published ORB on the SZZ labels in both MCC and G-mean (in 17 and 16 of the 18 projects), for each of the six variants, at the authors' settings of ORB, and on the authors' own datasets, and it is better on clean labels as well. Damping, the part that responds to the labels, adds a small gain in MCC on SZZ labels (0.007) that is about twice as large as on clean labels, and under injected noise that consists mainly of wrong defect labels or of symmetric flips it helps at every dose.

Several points must be stated.

- *Most of the gain over ORB is not specific to noise.* The log transform of the change metrics gives the largest part of the improvement and helps on clean labels as much as on SZZ labels; under injected noise its gain shrinks as the noise grows.

- *Damping acts on the cheaper error.* It lowers the weight of wrong defect labels but cannot supply missing ones, which are the costly error for this learner; under FN-heavy noise it adds nothing.

- *The wrong SZZ labels cannot be recognised individually.* They look like correct ones in every property examined (AUC at most 0.60), which limits any method that tries to find and down-weight them. The noise harms an online learner mainly through variance.

- *The development projects were few.* Three projects are a weak basis for selecting a model.

- *The test projects were not new.* The 18 test projects had also been used in earlier parts of this thesis. The settings were selected only on the tuning projects, but no further projects with reference labels are available.

- *The model is still weak in absolute terms*, with a mean MCC of 0.087 on SZZ labels.

The development also gives results of its own. The rescue of clean-labelled commits and a limit on the training weight did not help on the published learner; removing or down-weighting defect labels with a fixed limit lowers the recall of the defect class; and label quality still matters under NA-ORB, which reaches 0.125 MCC with the reference labels against at most 0.107 with any SZZ variant. A part of the model whose gain comes clearly from the treatment of the noise is the subject of the next stage (Section 9.3).

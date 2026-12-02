# Chapter 8: Noise-Aware Online Learning {#ch:nalearner}

Chapter 7 showed that ORB compensates for scarce defect labels without regard to their correctness, and that for this learner the loss of genuine defect labels costs more than the presence of wrong ones. This chapter answers RQ4: can an online learner be modified so that it loses less performance when it is trained on SZZ labels, without access to clean labels and without losing performance when the labels are clean? The goal set for the thesis is a model that performs better than ORB on noisy labels in both MCC and G-mean.

The baseline is the published ORB, both with the settings of its authors and with settings tuned to this data by the authors' own grid search (Section 8.2). The proposed model, NA-ORB, is built on the published learner and changes only how it uses the labels and the change metrics (Section 8.3). Its parts were selected on three projects (Section 8.4) and then tested on the other eighteen in a test whose hypotheses were fixed in advance (Section 8.5).

## 8.1 Experimental Protocol {#sec:na-protocol}

**Tuning and test projects.** A model has settings that must be chosen, and choosing them on the projects on which it is then evaluated makes the result optimistic. Three projects, commons-scxml, opennlp and commons-math, were therefore set aside. The settings of ORB and of NA-ORB were selected on them only, and all results in this chapter are reported on the other 18 projects unless stated otherwise.

**Hypotheses fixed in advance.** Before the test was run, the configuration of NA-ORB, the hypotheses, the criterion for success and the correction for multiple comparisons were committed to the project repository, whose history records this order. Analyses decided after the results were seen are called *exploratory*.

**Criterion for success.** NA-ORB is considered better than ORB on noisy labels only if it is significantly better on the six SZZ label sets in both the time-averaged MCC and the time-averaged G-mean. Since a user does not know in advance how noisy the labels are, it must also not be worse on the reference labels.

**Evaluation.** All models are evaluated as in the online setting of Chapter 6: prequential evaluation on the commit stream with verification latency ($W = 90$ days), scoring against the reference labels, ten seeds, and paired tests over the projects (Section 5.9). Table 8.1 lists the models.

::: {#tab:na-models}
| Model | Description |
|:-------------------|:------------------------------------------|
| ORB | The published learner with its authors' settings (Section 5.4) |
| ORB (tuned) | The published learner with settings selected by its authors' grid search on the tuning projects (Section 8.2) |
| NA-ORB | ORB (tuned) with log-transformed change metrics and confidence damping of the training weights (Section 8.3) |
| NA-ORB without damping | NA-ORB with the log transform only, used to separate the contributions of the two parts |

: Table 8.1: Models compared in this chapter.
:::

## 8.2 Tuning of ORB {#sec:na-tuning}

The authors of ORB chose its settings by a grid search on the first 5,000 commits of each of their datasets (Section 5.4). Those settings were selected for projects in which about 20% of the commits are defect-inducing, whereas in JIT-Defects4J the share is 8.5%. To compare NA-ORB with ORB at its best rather than at settings chosen for other data, the same grid search was repeated on the three tuning projects. In the first stage, the 729 combinations of the authors' grid were evaluated: window $ws \in \{50, 100, 200\}$, threshold $th \in \{0.3, 0.4, 0.5\}$, $l_0 \in \{5, 10, 15\}$, $l_1 \in \{6, 12, 18\}$, $m \in \{1.5, 2, e\}$ and noise threshold $o \in \{3, 5, 7\}$, with 20 trees and decay 0.99. In the second stage, the ensemble size $\{10, 20, 30, 40\}$ and the decay $\{0.9, 0.99, 0.999\}$ were varied with the best combination of the first stage. The learner was trained on the six SZZ label sets and scored against the reference labels, with three seeds. The setting with the best mean rank over the time-averaged MCC and G-mean was selected, a rule fixed before the search.

The selected setting is $ws = 50$ and $th = 0.3$, with the authors' values for the other parameters, 40 trees and decay 0.99. The noise threshold made no difference, because no defect-labelled commit in these projects has exactly the same change metrics as three earlier clean commits, so the safety mechanism never acts. On the tuning projects, the tuning raised the mean MCC on SZZ labels from 0.021 to 0.044 and the G-mean from 0.385 to 0.399.

## 8.3 Design of NA-ORB {#sec:na-design}

NA-ORB is a subclass of the published learner. It reimplements only the training step, following the compiled code of the release, and adds optional parts. With every part switched off it gives exactly the predictions of the published learner, which was checked on every stream of every experiment. The release is licensed under Creative Commons Attribution-ShareAlike 3.0, which permits this adaptation with attribution. Four parts were considered.

**Confidence damping.** For a training example $(x, y)$, let $p_1$ be the probability of the defect class given by the ensemble just before the example is learned, and let $p_y = p_1$ if $y = 1$ and $p_y = 1 - p_1$ if $y = 0$. For each class, the values $p_y$ of the last $W$ examples with that label are kept, and their mean is denoted by $\bar{m}_y$. The *confidence* of the label is $$
c = \max\bigl(0.05,\ \min(1,\ p_y / \bar{m}_y)\bigr). \qquad(8.1)
$$ It compares how strongly the model supports this label with the recent average for the same class; until 30 examples of a class have been seen, $c = 1$. A ratio to the class average is used instead of a fixed threshold because the defect class is rare, so the model gives low probabilities to almost all commits, including the defect-inducing ones. Damping replaces the training weight $k \ge 1$ of ORB by $$
w = 1 + (k - 1)\, c, \qquad(8.2)
$$ so that a label with full confidence is learned as in ORB and a doubtful label about once instead of many times. No label is removed, in line with the first requirement of Chapter 7.

**Rescue.** A clean-labelled example that the model predicts as defective with a probability of at least $\min(1.25\,\bar{m}_1, 0.95)$ is learned as a defect example with half weight. This part targets missing defect labels.

**Weight limit.** The training weight is limited to $w \le 20$ (or 10). ORB gives scarce defect labels weights of 30 and more (Table 7.6), and a limit reduces the influence of a single label.

**Log transform of the change metrics.** The published learner receives the change metrics without transformation. Most of them are counts and sizes with very skewed distributions, which is unfavourable for the naive Bayes predictors in the leaves of Hoeffding trees and for their split estimates, and in the JIT-SDP literature they are usually log-transformed before learning \[3\]. NA-ORB can give the learner $\mathrm{sign}(x)\log(1+|x|)$ of the thirteen numeric metrics instead of the raw values (FIX is a binary attribute and stays unchanged). This part is not specific to noise; it was included because the first requirement of Chapter 7 asks for better use of the labels the learner receives.

## 8.4 Development on the Tuning Projects {#sec:na-dev}

The parts were selected in three rounds on the tuning projects, with the six SZZ label sets and the reference labels and three seeds. The rule, fixed in the code before the first round, was the following. A candidate is eligible if, averaged over the three projects, it loses at most 0.02 against ORB (tuned) on the reference labels in both MCC and G-mean, and gains on the SZZ labels in both. Among the eligible candidates, the best mean rank of the two gains on SZZ labels wins, and a tie goes to the candidate with fewer parts. Table 8.2 summarises the rounds.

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

: Table 8.2: Development rounds on the tuning projects: gain over ORB (tuned) on the SZZ labels (mean of the six sets) and on the reference labels.
:::

In the first round, all eleven combinations of damping, rescue and the limit were tried and none was eligible: the limit raised the MCC but lowered the G-mean, because it reduces the weight of the defect labels and with it the recall of the defect class, and damping and rescue lowered both measures. In the second round, the log transform was added. It gave a large gain in both measures, and log transform with damping was the best eligible candidate; the limit again lowered the G-mean. In the third round, variants of damping (windows of 200 and 1,000 examples, a minimum confidence of 0.2, damping of defect labels only) and a more cautious rescue were compared; they differed by less than 0.002, and the rule selected a window of $W = 200$. NA-ORB is therefore ORB (tuned) with log-transformed metrics and confidence damping with $W = 200$. Algorithm 2 gives its training step.

**Algorithm 2: Training step of NA-ORB for a labelled commit $(x, y)$. $x$ holds the log-transformed change metrics; $W_0$ and $W_1$ hold the last 200 values $p_y$ of each class and $\bar{m}_0$, $\bar{m}_1$ are their means; $\lambda_{\mathrm{OOB}}$ and $OBF$ are computed as in Equations 5.5 and 5.6.**

| $p_1 \gets$ probability of the defect class given by the ensemble for $x$
| $p_y \gets p_1$ if $y = 1$, otherwise $1 - p_1$
| $c \gets 1$ if $|W_y| < 30$, otherwise $c \gets \max\bigl(0.05,\ \min(1,\ p_y/\bar{m}_y)\bigr)$ ▷ *confidence*
| append $p_y$ to $W_y$
| update the class proportions $\rho_0, \rho_1$; compute $OBF$ from the recent predictions
| **for** each tree $h_j$ of the ensemble **do**
|     $k \gets \lfloor k_0 \cdot OBF \rfloor$ with $k_0 \sim \mathrm{Poisson}(\lambda_{\mathrm{OOB}}(y))$ ▷ *as in ORB*
|     **if** $k \ge 1$ **then**
|         train $h_j$ on $(x, y)$ with weight $1 + (k - 1)\,c$ ▷ *damping*
|     **end if**
| **end for**

As in ORB, defect-labelled commits are first placed in the learner's buffer and learned in step with the clean examples. Prediction is unchanged. The additional cost is one prediction of the ensemble per training example and the update of two windows of 200 values.

## 8.5 Registered Results {#sec:na-test}

The test used the 18 test projects, the six SZZ label sets and the reference labels, and ten seeds. The two primary hypotheses compare NA-ORB with ORB (tuned) on the six SZZ label sets together, in time-averaged MCC (P1) and in time-averaged G-mean (P2); for each project the values are averaged over the six label sets, and the two tests are corrected together with the method of Holm. Sixteen secondary tests, corrected together, compare the two models on each SZZ label set in both measures, compare NA-ORB with ORB at its authors' settings, and test non-inferiority on the reference labels with a margin of 0.02. Table 8.3 gives the results, and Figures 8.1 and 8.2 show them.

::: {#tab:na-tests}
+------------------------------------+------------+------------+------------+------------------------+------------+------------------+
| Test                               | NA-ORB     | Other      | Difference | 95% CI                 | Projects   | $p$ (Holm)       |
+:===================================+:===========+:==========:+:==========:+:======================:+:==========:+:================:+
| *Primary, against ORB (tuned) on the six SZZ label sets*                                                                           |
+------------------------------------+------------+------------+------------+------------------------+------------+------------------+
| P1: MCC                            | 0.087      | 0.028      | $+0.057$   | \[$+0.040$, $+0.077$\] | 17/18      | $<$<!-- -->0.001 |
+------------------------------------+------------+------------+------------+------------------------+------------+------------------+
| P2: G-mean                         | 0.479      | 0.419      | $+0.059$   | \[$+0.037$, $+0.083$\] | 16/18      | $<$<!-- -->0.001 |
+------------------------------------+------------+------------+------------+------------------------+------------+------------------+
| *Secondary, against ORB (tuned), MCC*                                                                                              |
+------------------------------------+------------+------------+------------+------------------------+------------+------------------+
| B-SZZ                              | 0.107      | 0.066      | $+0.043$   | \[$+0.022$, $+0.057$\] | 16/18      | 0.002            |
+------------------------------------+------------+------------+------------+------------------------+------------+------------------+
| AG-SZZ                             | 0.075      | 0.019      | $+0.053$   | \[$+0.029$, $+0.079$\] | 17/18      | 0.001            |
+------------------------------------+------------+------------+------------+------------------------+------------+------------------+
| MA-SZZ                             | 0.082      | 0.019      | $+0.056$   | \[$+0.035$, $+0.088$\] | 17/18      | $<$<!-- -->0.001 |
+------------------------------------+------------+------------+------------+------------------------+------------+------------------+
| L-SZZ                              | 0.102      | 0.042      | $+0.054$   | \[$+0.034$, $+0.082$\] | 17/18      | $<$<!-- -->0.001 |
+------------------------------------+------------+------------+------------+------------------------+------------+------------------+
| R-SZZ                              | 0.069      | 0.005      | $+0.061$   | \[$+0.032$, $+0.094$\] | 16/18      | 0.002            |
+------------------------------------+------------+------------+------------+------------------------+------------+------------------+
| RA-SZZ                             | 0.089      | 0.016      | $+0.073$   | \[$+0.050$, $+0.092$\] | 16/18      | $<$<!-- -->0.001 |
+------------------------------------+------------+------------+------------+------------------------+------------+------------------+
| *Secondary, against ORB (tuned), G-mean*                                                                                           |
+------------------------------------+------------+------------+------------+------------------------+------------+------------------+
| B-SZZ                              | 0.520      | 0.475      | $+0.042$   | \[$+0.024$, $+0.065$\] | 16/18      | 0.002            |
+------------------------------------+------------+------------+------------+------------------------+------------+------------------+
| AG-SZZ                             | 0.466      | 0.412      | $+0.054$   | \[$+0.023$, $+0.084$\] | 13/18      | 0.003            |
+------------------------------------+------------+------------+------------+------------------------+------------+------------------+
| MA-SZZ                             | 0.479      | 0.420      | $+0.053$   | \[$+0.032$, $+0.083$\] | 16/18      | 0.001            |
+------------------------------------+------------+------------+------------+------------------------+------------+------------------+
| L-SZZ                              | 0.476      | 0.411      | $+0.064$   | \[$+0.036$, $+0.095$\] | 15/18      | 0.002            |
+------------------------------------+------------+------------+------------+------------------------+------------+------------------+
| R-SZZ                              | 0.452      | 0.389      | $+0.065$   | \[$+0.031$, $+0.093$\] | 13/18      | 0.002            |
+------------------------------------+------------+------------+------------+------------------------+------------+------------------+
| RA-SZZ                             | 0.478      | 0.408      | $+0.078$   | \[$+0.039$, $+0.101$\] | 15/18      | 0.002            |
+------------------------------------+------------+------------+------------+------------------------+------------+------------------+
| *Secondary, other comparisons*                                                                                                     |
+------------------------------------+------------+------------+------------+------------------------+------------+------------------+
| ORB, SZZ labels, MCC               | 0.087      | 0.016      | $+0.070$   | \[$+0.048$, $+0.091$\] | 17/18      | $<$<!-- -->0.001 |
+------------------------------------+------------+------------+------------+------------------------+------------+------------------+
| ORB, SZZ labels, G-mean            | 0.479      | 0.405      | $+0.071$   | \[$+0.045$, $+0.102$\] | 16/18      | 0.001            |
+------------------------------------+------------+------------+------------+------------------------+------------+------------------+
| Reference, non-inferiority, MCC    | 0.125      | 0.080      | $+0.043$   | \[$+0.019$, $+0.067$\] | 15/18      | $<$<!-- -->0.001 |
+------------------------------------+------------+------------+------------+------------------------+------------+------------------+
| Reference, non-inferiority, G-mean | 0.458      | 0.411      | $+0.045$   | \[$+0.016$, $+0.075$\] | 15/18      | 0.002            |
+------------------------------------+------------+------------+------------+------------------------+------------+------------------+

: Table 8.3: Registered tests of NA-ORB (18 test projects, ten seeds, time-averaged values). "Projects" is the number of projects in which NA-ORB is better.
:::

Both primary tests pass: NA-ORB is better than the tuned ORB on SZZ labels in MCC (0.087 against 0.028, 17 of 18 projects) and in G-mean (0.479 against 0.419, 16 of 18 projects), so the criterion for success is met. All secondary tests pass as well. NA-ORB is better on every SZZ label set, better than ORB at its authors' settings, and on the reference labels it is not only non-inferior but better (0.125 against 0.080 MCC).

![Figure 8.1: Mean MCC and G-mean of ORB, ORB (tuned), NA-ORB without damping and NA-ORB for each source of training labels (18 test projects). All models are scored against the reference labels.](fig_models.png){#fig:na-models}

![Figure 8.2: MCC (a) and G-mean (b) of NA-ORB against ORB (tuned) for each of the 18 test projects, averaged over the six SZZ label sets. Points above the dashed line are projects in which NA-ORB is better.](fig_paired.png){#fig:na-paired}

## 8.6 Contribution of the Two Parts {#sec:na-ablation}

NA-ORB without damping was run on the same projects and seeds, which separates the two parts (exploratory). Table 8.4 gives the paired estimates.

::: {#tab:na-ablation}
| Part | Labels | Measure | Difference \[95% CI\] | Projects | $p$ |
|:--------------|:------------|:-----------:|:----------------------:|:-----------:|:----------------:|
| Log transform | SZZ | MCC | $+0.046$ \[$+0.035$, $+0.068$\] | 18/18 | $<$<!-- -->0.001 |
|  | SZZ | G-mean | $+0.053$ \[$+0.033$, $+0.074$\] | 17/18 | $<$<!-- -->0.001 |
| Damping | SZZ | MCC | $+0.007$ \[$+0.003$, $+0.012$\] | 13/18 | 0.009 |
|  | SZZ | G-mean | $+0.005$ \[$-0.001$, $+0.011$\] | 14/18 | 0.10 |
|  | Reference | MCC | $+0.003$ \[$-0.001$, $+0.007$\] | 13/18 | 0.15 |
|  | Reference | G-mean | $+0.001$ \[$-0.001$, $+0.009$\] | 14/18 | 0.11 |

: Table 8.4: Contribution of the log transform and of damping (exploratory, 18 test projects; $p$ before correction).
:::

Most of the gain comes from the log transform, which helps on the reference labels as much as on the SZZ labels. Damping adds a smaller gain that is significant on the SZZ labels in MCC and about twice as large there as on the reference labels. Together, the two parts reduce the cost of the label noise: the difference between the reference labels and the SZZ labels falls from 0.052 MCC for ORB (tuned) to 0.037 for NA-ORB.

## 8.7 Behaviour of the Model

Table 8.5 shows what the models predict on the SZZ label sets of the test projects. The proportion of defect-introducing commits is 8.5%.

::: {#tab:na-behaviour}
| Model       | Commits flagged | Precision | Recall | Recall of clean commits |
|:-------------|:---------------:|:------------:|:----------:|:-------------------:|
| ORB         |      36.1%      |   0.092   | 0.387  |          0.641          |
| ORB (tuned) |      33.7%      |   0.097   | 0.381  |          0.667          |
| NA-ORB      |      31.7%      |   0.129   | 0.475  |          0.698          |

: Table 8.5: Predictions of the models on SZZ labels (pooled over commits, six label sets and ten seeds, 18 test projects; recall and precision with respect to the reference labels).
:::

NA-ORB flags fewer commits and finds more defects: its recall of the defect class is higher and so is its recall of the clean class. Damping lowers the mean training weight of the defect labels from 22.7 to 19.1. The model remains a weak predictor in absolute terms: it flags about one commit in three, and about one flagged commit in eight is defect-introducing according to the reference. In the individual projects the share of flagged commits lies between 18% and 45%.

## 8.8 Behaviour under Injected Noise {#sec:na-dose}

The noise injection experiment of Chapter 7 was also run with NA-ORB, NA-ORB without damping and ORB (tuned) (exploratory; 18 test projects, fixed delay). Figure 8.3 shows the differences. NA-ORB is better than ORB (tuned) under every profile, on average over the doses by 0.027 to 0.033 MCC and 0.025 to 0.035 G-mean (15 to 17 of 18 projects, $p < 0.001$). Its lead shrinks as the dose grows, for example from 0.047 to 0.008 MCC under FN-heavy noise, because the log transform helps most when the labels carry information. Damping adds 0.004 to 0.005 MCC under the FP-heavy ($p = 0.021$), symmetric ($p = 0.008$) and intermediate ($p = 0.034$) profiles and nothing under the FN-heavy profile ($p = 0.50$). It therefore acts on wrong defect labels, not on missing ones, and its effect does not grow with the dose.

![Figure 8.3: Injected noise, fixed delay, 18 test projects: (a) MCC of NA-ORB minus that of ORB (tuned); (b) MCC of NA-ORB minus that of NA-ORB without damping.](fig_noise_advantage.png){#fig:na-dose}

## 8.9 External Check on the Datasets of ORB's Authors {#sec:na-published}

As a check on other projects, the models were run without any change on the ten datasets of the paper that introduced ORB \[12\], with the label timing of those datasets and ten seeds. These datasets have no independent reference labels, so the models are trained and scored with their SZZ labels, and the check measures agreement with SZZ rather than with the true defects. The settings of ORB used here were chosen by its authors for these datasets. Table 8.6 and Figure 8.4 give the results (exploratory; Holm over six comparisons).

::: {#tab:na-authors}
| Comparison | Measure | NA-ORB | Other | Difference | Projects | $p$ (Holm) |
|:----------------------|:-----------:|:----------:|:---------:|:-------------:|:-----------:|:-------------:|
| Against ORB | MCC | 0.322 | 0.245 | $+0.074$ | 10/10 | 0.012 |
|  | G-mean | 0.647 | 0.599 | $+0.047$ | 9/10 | 0.016 |
| Against ORB (tuned) | MCC | 0.322 | 0.246 | $+0.075$ | 10/10 | 0.012 |
|  | G-mean | 0.647 | 0.601 | $+0.046$ | 9/10 | 0.016 |
| Against NA-ORB without damping | MCC | 0.322 | 0.316 | $+0.008$ | 9/10 | 0.17 |

: Table 8.6: NA-ORB on the ten datasets of Cabral et al. (time-averaged values, scored against the datasets' SZZ labels).
:::

![Figure 8.4: MCC (a) and G-mean (b) of ORB, ORB (tuned) and NA-ORB on the ten datasets of Cabral et al., scored against their SZZ labels.](fig_authors.png){#fig:na-authors}

NA-ORB is better than ORB at its authors' own settings on every dataset in MCC and on nine of ten in G-mean. The data, the projects and the source of the labels differ from JIT-Defects4J, so this supports the generality of the gain, although it cannot show whether NA-ORB is closer to the true defects there.

## 8.10 Discussion and Answer to RQ4

RQ4 asked whether an online learner can be modified so that it loses less performance when it is trained on SZZ labels, without access to clean labels and without losing performance when the labels are clean.

On the projects studied, the answer is yes. NA-ORB improves on the published ORB, both at its authors' settings and tuned to this data, for all six SZZ variants and in both MCC and G-mean, and it is also better on clean labels. It is better than ORB on the authors' own datasets as well, and it reduces the cost of the label noise from 0.052 to 0.037 MCC.

Several limits must be stated.

- *Most of the gain is not specific to noise.* The log transform of the change metrics gives most of the improvement and helps on clean labels as much as on SZZ labels. Damping, the part that responds to the labels, adds a smaller gain (about 0.007 MCC on SZZ labels), and only against wrong defect labels: under injected noise it helps when the noise contains false positives and not when it consists mainly of missing labels.

- *The lead shrinks as the noise grows.* Under heavy injected noise NA-ORB is only slightly better than ORB.

- *The test projects were not new.* The 18 test projects had been used in earlier work of this thesis. The settings of NA-ORB were selected only on the three tuning projects, but no further projects with reference labels are available, so the result is weaker evidence than a test on unseen projects would be. The check on the authors' datasets uses other projects, but only SZZ labels.

- *The model is still weak in absolute terms*, with a mean MCC of 0.087 on SZZ labels.

The development also gives results of its own. Removing or down-weighting defect labels with a fixed limit lowers the recall of the defect class, and training confidently predicted clean commits as defects did not help this learner. Label quality still matters under NA-ORB: the reference labels give 0.125, against at most 0.107 for any SZZ variant.

# Chapter 7: Mechanism of the Noise Effect {#ch:mechanism}

Chapter 6 showed that ORB trained on the labels of four SZZ variants performs much worse than ORB trained on the reference labels, by 0.054 to 0.062 MCC, whereas the loss with L-SZZ is smaller and with B-SZZ there is none. The comparison of label sources cannot show why, because two SZZ variants differ at the same time in the number of false positives, in the number of false negatives and in the arrival times of their labels. This chapter answers RQ3: through which mechanism does label noise reduce the performance of an online learner, and which of the two types of error is responsible?

Two experiments are used. In the *repair experiment*, the real B-SZZ labels are corrected with the help of the reference labels, one type of error at a time, while everything else is kept fixed. In the *noise injection experiment*, the reference labels are flipped at controlled levels, with the two types of error mixed in the proportions measured for the SZZ variants. In both experiments the training weight that ORB gives to each defect label is recorded. ORB is used with the settings of its authors; results for the tuned settings of Chapter 8 are mentioned where they differ.

## 7.1 Design of the Experiments {#sec:mech-design}

### 7.1.1 Repair of the B-SZZ labels

B-SZZ was chosen for the repair because it contains many errors of both types: 6,565 false positives and 837 false negatives (Section 6.1). From its labels, the conditions of Table 7.1 were constructed. ORB is trained on each of them under identical conditions: the same commit stream, the same random seeds and the same prequential evaluation with verification latency (Section 5.6). All predictions are scored against the reference labels. Since only the training labels differ between the conditions, a difference in performance can be attributed to the repair.

::: {#tab:repair-conditions}
| Condition | Construction |
|:--------------------|:--------------------------------------|
| B-SZZ | The B-SZZ labels without change |
| False positives removed | B-SZZ labels in which every false positive is set to clean (6,565 labels changed) |
| False negatives restored | B-SZZ labels in which every false negative is set to defect-introducing (837 labels changed) |
| Reference | The reference labels |

: Table 7.1: Label conditions of the repair experiment.
:::

The repair uses the reference labels to find the wrong labels, so it is not a method that could be applied in practice. It shows how much performance would be recovered if the errors of one type were known. A restored false negative is a commit that B-SZZ did not link to any bug-fixing commit, so the date at which its label would arrive is not known. Its arrival time is drawn at random from the observed distribution of verification latencies. The same is done for the reference labels without a known arrival time, so that the reference condition is treated in the same way.

### 7.1.2 Injection of noise into the reference labels

The second experiment starts from the reference labels and flips a controlled fraction of them. This fraction, called the *dose*, is the expected fraction of all commits whose label is flipped, and it is varied from 5% to 30% in steps of 5%. Four noise profiles determine how the flips are divided between the two classes (Table 7.2). Three of them keep the ratio between the false-alarm rate $\rho_0$ and the miss rate $\rho_1$ that was measured for one of the SZZ variants, and the fourth flips both classes at the same rate. In each profile the two rates are scaled together so that the expected fraction of flipped labels equals the dose.

::: {#tab:profiles}
| Profile      | Taken from    | $\rho_0$ | $\rho_1$ |
|:--------------|:--------------|:-----------:|:-----------:|
| FP-heavy     | B-SZZ         |  0.263   |  0.359   |
| Intermediate | RA-SZZ        |  0.181   |  0.562   |
| FN-heavy     | L-SZZ         |  0.067   |  0.733   |
| Symmetric    | (equal rates) |    --    |    --    |

: Table 7.2: Noise profiles of the injection experiment. The rates are those measured in Section 6.1; only their ratio is kept.
:::

Every condition is run under three regimes of label delay. In the regime *without delay*, the label of each commit is given to the learner directly after the commit has been predicted. In the regime with a *fixed delay*, every label is given 90 days after the commit. In the *realistic* regime, the labels arrive as described in Section 5.6. The first regime is the control for the effect of verification latency. With 21 projects, ten seeds, four profiles, six doses and three regimes, the experiment consists of 15,120 runs for each learner.

### 7.1.3 Recording of the learner's state

To record the training weight $k$ that ORB gives to each defect label (Section 5.4), the published learner is run through a subclass that only counts these weights and changes nothing else. On every stream it was checked that the subclass gives exactly the predictions of the published learner. For each run the number of defect labels the learner receives and the number of them that are defect-inducing according to the reference are also recorded.

### 7.1.4 Statistical analysis

The tests follow Section 5.9: the seeds are averaged within each project, the conditions are compared with the Wilcoxon signed-rank test over the 21 projects, and the Hodges--Lehmann estimate, its bootstrap confidence interval and the rank-biserial correlation are reported. The $p$-values of the repair experiment are corrected with the method of Holm over all its 24 comparisons (three repairs, two measures and the four learners of this chapter and the next). The time-averaged MCC is the primary measure, and the time-averaged G-mean is also tested here, because the two measures react differently to the repairs.

A non-significant difference does not show that two conditions are equal. To test whether restoring the false negatives has *no* effect, the two one-sided tests (TOST) procedure \[52\] is used. It tests whether the difference lies within a margin around zero; the margin is $\pm 0.02$ MCC. For the injection experiment, the loss per 10% of flipped labels is estimated by a straight line fitted to the mean value over the doses. The line is fitted only over the doses at which the stream still contains genuine defect labels, for the reason explained in Section 7.2.2.

## 7.2 Results

### 7.2.1 Repair of the B-SZZ labels {#sec:mech-repair}

Table 7.3 and Figure 7.1 give the result. None of the repairs raises the MCC. Removing the false positives of B-SZZ gives a mean of 0.071 against 0.066, but the paired estimate is $-0.001$ and the repaired labels are better in only 8 of 21 projects; a few projects gain much, most do not. In G-mean the removal is clearly harmful: it falls from 0.473 to 0.406, in 18 of 21 projects. Restoring the false negatives changes neither measure, and the TOST procedure shows that its effect on MCC is equivalent to zero within the margin ($p = 0.0002$). The reference labels are not better than the B-SZZ labels either.

::: {#tab:repair}
+:-------------------------+:-----:+:----------------:+:----:+:-----:+:----------------:+:-----:+
|                          | MCC                             | G-mean                           |
+--------------------------+-------+------------------+------+-------+------------------+-------+
| Condition                | Mean  | HL (projects)    | $p$  | Mean  | HL (projects)    | $p$   |
+--------------------------+-------+------------------+------+-------+------------------+-------+
| B-SZZ (unchanged)        | 0.066 | --               | --   | 0.473 | --               | --    |
+--------------------------+-------+------------------+------+-------+------------------+-------+
| False positives removed  | 0.071 | $-0.001$ (8/21)  | 1.00 | 0.406 | $-0.062$ (3/21)  | 0.023 |
+--------------------------+-------+------------------+------+-------+------------------+-------+
| False negatives restored | 0.067 | $+0.000$ (11/21) | 1.00 | 0.482 | $+0.006$ (14/21) | 0.87  |
+--------------------------+-------+------------------+------+-------+------------------+-------+
| Reference labels         | 0.058 | $-0.011$ (6/21)  | 1.00 | 0.432 | $-0.035$ (5/21)  | 0.87  |
+--------------------------+-------+------------------+------+-------+------------------+-------+

: Table 7.3: Result of the repair experiment for ORB (21 projects, time-averaged values, scored against the reference labels). Differences are relative to the unchanged B-SZZ labels; $p$-values are corrected over all 24 comparisons of the experiment.
:::

![Figure 7.1: Mean MCC (a) and G-mean (b) of ORB trained on the reference labels, on the B-SZZ labels after each repair, and on the unchanged B-SZZ labels. Error bars: 95% bootstrap intervals of the mean over the 21 projects.](fig_repair.png){#fig:repair}

The same pattern holds for ORB with the tuned settings and for the model of Chapter 8: removing the false positives lowers the G-mean by 0.070 to 0.072 without a significant change in MCC, and restoring the false negatives has no effect. For this learner, the false positives of B-SZZ are therefore not what costs performance. Removing them makes the defect labels rarer, and the learner then predicts the defect class less often and finds fewer of the defects.

### 7.2.2 Injected noise {#sec:mech-dose}

Figure 7.2 shows the MCC of ORB as the dose increases, for the four profiles and the three delay regimes, and Table 7.4 gives the loss per 10% of flipped labels. The FN-heavy profile reduces the MCC fastest, four to eight times as fast as the FP-heavy and the symmetric profile. In G-mean the difference is even larger: with a delay, FP-heavy and symmetric noise leave the G-mean practically unchanged (slopes between $-0.002$ and $+0.001$), whereas FN-heavy noise lowers it by 0.034 to 0.035 per 10%.

![Figure 7.2: Mean MCC of ORB (21 projects) when the reference labels are flipped at increasing doses, for the four noise profiles and the three regimes of label delay.](fig_dose.png){#fig:dose}

::: {#tab:slopes}
| Profile      | No delay | Fixed 90-day delay | Realistic delay |
|:--------------|:-----------:|:-----------------:|:---------------:|
| FN-heavy     | $-0.076$ |      $-0.050$      |    $-0.044$     |
| Intermediate | $-0.039$ |      $-0.024$      |    $-0.022$     |
| FP-heavy     | $-0.018$ |      $-0.009$      |    $-0.010$     |
| Symmetric    | $-0.014$ |      $-0.006$      |    $-0.007$     |

: Table 7.4: Loss of MCC per 10% of flipped labels for ORB, fitted over the doses at which genuine defect labels remain (21 projects).
:::

The dose is a fraction of *all* commits. Since only 8.5% of the commits are defect-introducing, a profile that flips mainly defect labels removes a large share of them already at a small dose. Table 7.5 shows the fraction of genuine defect labels that remains in the stream. Under the FN-heavy profile, 44% remain at a dose of 0.10 and none at a dose of 0.30. At that dose the stream still contains about 204 positive labels per project, but every one of them is a flipped clean commit. For this reason the slopes are fitted only over the doses at which genuine defect labels remain.

::: {#tab:survival}
| Profile      | 0.05  | 0.10  | 0.15  | 0.20  | 0.25  | 0.30  |
|:--------------|:---------:|:---------:|:---------:|:---------:|:---------:|:---------:|
| FN-heavy     | 0.720 | 0.440 | 0.183 | 0.056 | 0.010 | 0.000 |
| Intermediate | 0.873 | 0.748 | 0.614 | 0.488 | 0.365 | 0.233 |
| FP-heavy     | 0.938 | 0.868 | 0.804 | 0.739 | 0.669 | 0.601 |
| Symmetric    | 0.953 | 0.902 | 0.850 | 0.801 | 0.753 | 0.699 |

: Table 7.5: Fraction of the genuine defect labels that remains in the stream at each dose.
:::

Taken together with the repair experiment, the injection shows that for this learner the loss of genuine defect labels is the costly error, whereas wrong defect labels cost little. When few genuine defect labels remain, the learner cannot learn the defect class, however its weights are set. When wrong defect labels are added, the genuine ones are still present, and the extra labels make the learner predict the defect class more often, which keeps the recall of that class up.

### 7.2.3 Effect of verification latency

The comparison of the delay regimes in Table 7.4 shows that verification latency reduces the sensitivity of the learner to label quality. Without delay, the slopes are one and a half to two and a half times as steep as with a delay, for every profile. At the lowest dose, the mean MCC is 0.080 without delay, 0.054 with the fixed delay and 0.042 with the realistic delay. Verification latency therefore both lowers the performance and flattens its response to the quality of the labels. In a realistic setting, better labels gain less than they would in a setting without delay, which is a further reason why studies of label noise with batch evaluation may overstate what cleaning the labels can achieve. The experiment of Section 6.2.4 could not establish an effect of label delay, because the labels and the delay changed at the same time; with the labels controlled, the effect is visible.

### 7.2.4 Training weight of the defect labels

Figure 7.3 shows the mean training weight that ORB gives to a defect label, under the fixed delay. Plotted against the dose, the four profiles give different curves. Plotted against the number of defect labels that the learner actually receives, all 24 profile and dose combinations lie on one curve, and the weight falls as the number of defect labels rises (Spearman $\rho = -1.00$ over the 24 combinations). Table 7.6 gives four examples. The same holds for the tuned settings ($\rho = -1.00$).

![Figure 7.3: Mean training weight of ORB for defect labels, against the dose (a) and against the number of defect labels delivered per project (b), with the fixed 90-day delay.](fig_weight.png){#fig:weight}

::: {#tab:weight}
| Profile and dose | Defect labels | Of which genuine | Mean weight |
|:----------------|:--------------:|:----------------:|:-------------:|
| FN-heavy, 0.05   |      113      |        80        |    28.7     |
| Symmetric, 0.05  |      164      |       106        |    17.3     |
| FN-heavy, 0.30   |      204      |        0         |    12.1     |
| Symmetric, 0.30  |      436      |        78        |     4.5     |

: Table 7.6: Defect labels received by ORB and the mean training weight it gives them (mean per project, fixed delay).
:::

This follows from Equations 5.5 and 5.6: the fewer defect labels arrive, the larger $\rho_0/\rho_1$ and, since the model then predicts the defect class rarely, the larger the boosting factor. ORB compensates for the scarcity of defect labels, and it cannot know whether they are correct. The compensation does not create information, however. When most genuine defect labels are missing, the few that remain receive very large weights but are too few for the trees to learn the defect class, which is why FN-heavy noise is the most harmful. Wrong defect labels, on the other hand, are learned with smaller weights when defect labels are plentiful, and their main effect is that the learner predicts the defect class more often.

## 7.3 Discussion and Answer to RQ3

RQ3 asked through which mechanism label noise reduces the performance of an online learner, and which type of error is responsible.

ORB weights each defect label according to how many such labels it receives and how often it predicts the defect class, not according to whether the label is correct. It therefore compensates for missing defect labels, but the compensation cannot replace the information of the genuine labels that are lost. For this learner, the loss of genuine defect labels is the costly error: per flipped label, noise that consists mainly of false negatives reduces the MCC four to six times as fast as noise that consists mainly of false positives. Wrong defect labels cost little; removing the 6,565 false positives of B-SZZ does not raise the MCC and lowers the G-mean, because the extra labels keep the recall of the defect class up. Restoring B-SZZ's 837 false negatives has no effect, since B-SZZ already provides more defect labels than any other source. Verification latency lowers the performance and also reduces the sensitivity of the learner to the quality of its labels.

The comparison of real label sources in Chapter 6 fits this picture only partly. B-SZZ, which loses least of its defect labels, costs nothing, but L-SZZ, which loses most of them, costs less than AG-SZZ, MA-SZZ, R-SZZ and RA-SZZ. The real variants differ in several properties at the same time, and their errors depend on the commit, so a single property does not explain all of them.

These conclusions have limits. All repairs use the reference labels, so they show what would be gained if the errors were known, not what a method can achieve. The mechanism is specific to learners whose training weights depend on the class proportions and on their recent predictions, as in OOB and ORB. The restored false negatives and some reference labels need imputed arrival times.

The results lead to three requirements for a learner that is less affected by SZZ noise, which are used in Chapter 8.

1.  It should not remove defect labels: discarding doubtful positive labels lowers the recall of the defect class, and removing even all false positives does not raise the MCC.

2.  It should make better use of the defect labels it receives, since their scarcity, not their errors, limits this learner.

3.  It must not reduce the performance on clean labels, since a user does not know in advance how noisy the labels are.

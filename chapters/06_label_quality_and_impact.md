# Chapter 6: Label Quality and Its Impact on the Models {#ch:results}

This chapter presents the results of the label quality analysis and the impact analysis. Section 6.1 gives the results of the label quality analysis and answers RQ1. Section 6.2 gives the results of the impact analysis and answers RQ2. Section 6.3 summarises the findings.

## 6.1 Quality of the SZZ Labels {#sec:res-quality}

### 6.1.1 Overall quality

Table 6.1 shows, for each variant, the number of commits it flags as defect-introducing and the outcome of the comparison with the reference labels. Table 6.2 gives the measures computed from these counts. All numbers refer to the same 27,319 commits, of which 2,332 are defect-introducing and 24,987 are clean according to the reference.

::: {#tab:counts}
| Variant | Flagged | \% of commits |    TP |    FP |    FN |     TN |
|:-----------|-----------:|--------------:|---------:|---------:|---------:|----------:|
| B-SZZ   |   8,060 |          29.5 | 1,495 | 6,565 |   837 | 18,422 |
| AG-SZZ  |   5,876 |          21.5 | 1,090 | 4,786 | 1,242 | 20,201 |
| MA-SZZ  |   6,154 |          22.5 | 1,124 | 5,030 | 1,208 | 19,957 |
| L-SZZ   |   2,287 |           8.4 |   622 | 1,665 | 1,710 | 23,322 |
| R-SZZ   |   3,015 |          11.0 |   699 | 2,316 | 1,633 | 22,671 |
| RA-SZZ  |   5,553 |          20.3 | 1,022 | 4,531 | 1,310 | 20,456 |

: Table 6.1: Number of commits flagged by each SZZ variant and comparison with the reference labels.
:::

::: {#tab:quality}
| Variant | Precision |  Recall   |   $F_1$   |    MCC    | $\kappa$  | $\rho_0$  | $\rho_1$  |
|:-----------|:------------:|:------------:|:------------:|:------------:|:------------:|:------------:|:------------:|
| B-SZZ   |   0.185   | **0.641** | **0.288** | **0.232** |   0.179   |   0.263   | **0.359** |
| AG-SZZ  |   0.186   |   0.467   |   0.266   |   0.188   |   0.163   |   0.192   |   0.533   |
| MA-SZZ  |   0.183   |   0.482   |   0.265   |   0.188   |   0.161   |   0.201   |   0.518   |
| L-SZZ   | **0.272** |   0.267   |   0.269   |   0.202   | **0.202** | **0.067** |   0.733   |
| R-SZZ   |   0.232   |   0.300   |   0.262   |   0.185   |   0.183   |   0.093   |   0.700   |
| RA-SZZ  |   0.184   |   0.438   |   0.259   |   0.178   |   0.158   |   0.181   |   0.562   |

: Table 6.2: Quality of the SZZ labels with respect to the reference labels. The best value in each column is shown in bold.
:::

The following observations can be made from these tables and from Figure 6.1.

**The precision of all variants is low.** The precision lies between 0.183 and 0.272. This means that between 72.8% and 81.7% of the commits that a variant labels as defect-introducing are clean according to the reference. B-SZZ flags 8,060 commits, which is 29.5% of all commits, whereas only 8.54% of the commits are defect-introducing according to the reference. The refined variants flag fewer commits, but their precision is not higher than that of B-SZZ, with the exception of L-SZZ and R-SZZ, which keep only one candidate per bug-fixing commit.

**The recall decreases with every refinement.** B-SZZ finds 64.1% of the reference defect-introducing commits. AG-SZZ and MA-SZZ find about 47% to 48%, RA-SZZ 43.8%, R-SZZ 30.0% and L-SZZ only 26.7%. The two variants with the highest precision are thus the ones that miss the most defects.

**The two types of error are not balanced, and the balance differs between the variants.** Figure 6.1(b) plots the false-alarm rate $\rho_0$ against the miss rate $\rho_1$. The variants lie along a line from the upper left to the lower right. B-SZZ has the highest false-alarm rate (0.263) and the lowest miss rate (0.359). L-SZZ and R-SZZ have low false-alarm rates (0.067 and 0.093) and very high miss rates (0.733 and 0.700). AG-SZZ, MA-SZZ and RA-SZZ lie in between. In no case are the two rates equal, so the noise of SZZ cannot be described as symmetric. The noise also cannot be described by a single pair of rates for SZZ in general, because the pair depends strongly on the variant.

**No variant is better than the others on all measures.** B-SZZ has the highest recall, $F_1$ and MCC. L-SZZ has the highest precision and $\kappa$. The $F_1$ values of the six variants are almost the same (0.259 to 0.288), although the variants behave very differently. A comparison of SZZ variants on a single summary measure can therefore be misleading.

![Figure 6.1: (a) Precision and recall of the SZZ variants with respect to the reference labels. (b) False-alarm rate and miss rate of the variants.](fig_szz_quality.png){#fig:szz-quality}

Figure 6.2 shows the same results as numbers of commits. Because the clean class is much larger than the defect-introducing class, the number of false positives exceeds the number of false negatives for five of the six variants, even for those whose miss rate is much higher than their false-alarm rate. For B-SZZ there are 6,565 false positives and 837 false negatives, a ratio of about eight to one. Only for L-SZZ are the two numbers approximately equal (1,665 and 1,710). When the effect of the two types of error on a learner is studied, it will therefore be necessary to distinguish between the effect of a single wrong label of each type and the effect of their different numbers.

![Figure 6.2: Number of correctly flagged, wrongly flagged and missed commits for each variant.](fig_szz_volume.png){#fig:szz-volume}

### 6.1.2 Variation across projects

Table 6.3 gives the minimum, median and maximum of precision and recall over the 21 projects, and Figure 6.3 shows the distributions. The quality of the labels varies widely between projects. The recall of B-SZZ is 0.220 in opennlp and 0.919 in commons-beanutils. Its precision is 0.056 in commons-collections and 0.386 in ant-ivy. For AG-SZZ the recall ranges from 0.074 to 0.819. The values for the whole dataset in Table 6.2 are thus not representative of an individual project. This is one of the reasons why the statistical comparisons in the impact analysis are made per project.

::: {#tab:perproject}
+:--------+:-----:+:------:+:-----:+:-----:+:------:+:-----:+
|         | Precision              | Recall                 |
+---------+-------+--------+-------+-------+--------+-------+
| Variant | Min.  | Median | Max.  | Min.  | Median | Max.  |
+---------+-------+--------+-------+-------+--------+-------+
| B-SZZ   | 0.056 | 0.199  | 0.386 | 0.220 | 0.700  | 0.919 |
+---------+-------+--------+-------+-------+--------+-------+
| AG-SZZ  | 0.053 | 0.222  | 0.325 | 0.074 | 0.389  | 0.819 |
+---------+-------+--------+-------+-------+--------+-------+
| MA-SZZ  | 0.053 | 0.188  | 0.325 | 0.098 | 0.417  | 0.819 |
+---------+-------+--------+-------+-------+--------+-------+
| L-SZZ   | 0.072 | 0.271  | 0.491 | 0.080 | 0.245  | 0.432 |
+---------+-------+--------+-------+-------+--------+-------+
| R-SZZ   | 0.058 | 0.213  | 0.450 | 0.061 | 0.250  | 0.552 |
+---------+-------+--------+-------+-------+--------+-------+
| RA-SZZ  | 0.042 | 0.213  | 0.328 | 0.110 | 0.361  | 0.789 |
+---------+-------+--------+-------+-------+--------+-------+

: Table 6.3: Minimum, median and maximum of precision and recall over the 21 projects.
:::

![Figure 6.3: Distribution of precision and recall of each variant over the 21 projects.](fig_szz_perproject.png){#fig:szz-perproject}

### 6.1.3 Agreement between the variants

Figure 6.4 shows Cohen's $\kappa$ for every pair of label sets. The first row and column give the agreement of each variant with the reference labels, and the remaining cells give the agreement between variants.

![Figure 6.4: Cohen’s <span class="math inline"><em>κ</em></span> between the reference labels and the labels of the six SZZ variants.](fig_kappa.png){#fig:kappa}

The agreement of the variants with the reference is between 0.158 and 0.202, which is slight agreement in the terms of Landis and Koch \[37\]. The agreement among the variants is much higher. AG-SZZ, MA-SZZ and RA-SZZ agree with each other at 0.86 to 0.93, which is almost perfect agreement. B-SZZ agrees with these three at 0.63 to 0.70. L-SZZ and R-SZZ agree with each other at 0.64 and with the others at 0.33 to 0.60. Two groups can be recognised: the variants that filter lines (AG-SZZ, MA-SZZ, RA-SZZ) and the variants that select a single candidate (L-SZZ, R-SZZ).

Even the lowest agreement between two variants (0.33) is higher than the highest agreement of any variant with the reference (0.20). The variants are therefore much more similar to each other than to the reference. This is plausible, since all of them start from the same bug-fixing commits and use the same blame mechanism, so they are affected by tangled changes in the same way.

This has a practical implication. When two SZZ variants or implementations produce similar labels, this is sometimes taken as an indication that the labels are reliable. The present result shows that this conclusion is not justified. The variants agree to a large extent on commits that are wrongly flagged. In total, 8,821 commits are flagged by at least one variant and 1,534 by all six. Of the 2,332 reference defect-introducing commits, 1,581 (67.8%) are flagged by at least one variant, only 450 (19.3%) are flagged by all six, and 751 (32.2%) are not flagged by any variant.

### 6.1.4 Sources of the false negatives {#sec:fn-sources}

The high miss rates of the refined variants raise the question of where the missed commits are lost. As explained in Section 4.4, every reference defect-introducing commit can be reached by blame, so the losses cannot be explained by defects that leave no traceable line. Table 6.4 divides the false negatives of each refined variant into those that B-SZZ also misses and those that B-SZZ finds.

::: {#tab:fn}
|         |                 |             |                |                     |
|:-----------|---------------:|-------------:|---------------:|-----------------:|
| Variant | False negatives | Also missed | Found by B-SZZ | Share of B-SZZ true |
|         |                 |    by B-SZZ |    but removed |   positives removed |
| AG-SZZ  |           1,242 |   765 (62%) |      477 (38%) |               31.9% |
| MA-SZZ  |           1,208 |   763 (63%) |      445 (37%) |               29.8% |
| RA-SZZ  |           1,310 |   765 (58%) |      545 (42%) |               36.5% |
| R-SZZ   |           1,633 |   808 (49%) |      825 (51%) |               55.2% |
| L-SZZ   |           1,710 |   807 (47%) |      903 (53%) |               60.4% |

: Table 6.4: False negatives of the refined variants, divided according to whether B-SZZ also misses the commit. The last column gives the share of the 1,495 true positives of B-SZZ that the variant no longer flags.
:::

Two sources of roughly similar size can be seen.

The first source is common to all variants. B-SZZ itself misses 837 reference defect-introducing commits, and between 763 and 808 of them are also missed by each refined variant. These commits are not reached although B-SZZ traces every changed line of the bug-fixing commits. Since both procedures use blame, the difference must lie in the starting points of the tracing, that is, in the set of bug-fixing commits and in the lines from which the tracing starts. In this work the bug-fixing commits were taken from the FIX metric of the dataset, while the reference labels were derived from the validated bug-fixing commits of LLTC4J, and the two sets need not be identical. This part of the miss rate can therefore not be attributed to the SZZ variants alone.

The second source is the filtering of the variants. Between 445 and 903 of the commits that B-SZZ labels correctly are removed again by the refined variants. AG-SZZ, MA-SZZ and RA-SZZ remove about 30% to 37% of the true positives of B-SZZ. R-SZZ and L-SZZ remove more than half of them (55.2% and 60.4%). For these two variants the filtering accounts for the larger part of the false negatives.

The refinements achieve what they were designed for: the false-alarm rate falls from 0.263 for B-SZZ to 0.067 for L-SZZ. However, this is obtained at the cost of removing a large number of correct labels. From B-SZZ to L-SZZ the number of false positives falls from 6,565 to 1,665, a reduction of 75%, but the number of true positives also falls, from 1,495 to 622, a reduction of 58%. Because wrong and correct labels are removed at similar rates, the precision improves only from 0.185 to 0.272.

It was also observed that the refined variants are not strict subsets of B-SZZ. Between 4.7% (R-SZZ) and 11.9% (RA-SZZ) of the commits they flag are not flagged by B-SZZ. The reason is that these variants use different blame options, for example the detection of moved lines, and can therefore arrive at different commits.

### 6.1.5 Discussion and answer to RQ1

RQ1 asked how much the SZZ variants disagree with one another and with the reference labels, and what type of error each variant makes.

With respect to the reference labels, all variants show a large amount of disagreement. At least 72.8% of the commits flagged by any variant are clean according to the reference, and at least 35.9% of the reference defect-introducing commits are missed. The agreement with the reference in terms of $\kappa$ is at most 0.202. With respect to one another, the variants agree much more strongly, with $\kappa$ up to 0.933.

The type of error depends on the design of the variant. B-SZZ, which traces all changed lines, mainly produces false positives. L-SZZ and R-SZZ, which keep a single candidate, mainly miss defect-introducing commits. The variants that filter lines lie between these two. The successive refinements of SZZ have reduced the false positives but have increased the false negatives, so the errors have been moved from one type to the other more than they have been reduced.

The precision values measured here (0.18 to 0.27) are much lower than those reported by Rosa et al. \[25\] for the same implementation (about 0.39 to 0.66). The two results do not contradict each other, because they answer different questions. Rosa et al. consider bug-fixing commits for which an introducing commit is known and ask whether SZZ finds it. Here, all commits of a project are considered, most of which are clean, and it is asked whether the label of each commit is correct. A bug-fixing commit for which no validated fix line leads to an introducing commit still produces candidates in SZZ, and these candidates count as false positives in the present analysis but are outside the scope of the other one. In addition, as noted in Section 4.4, the reference labels used here are themselves derived with blame, and part of the disagreement comes from different starting points of the tracing. The numbers should be read as the disagreement between SZZ and labels derived from validated fix lines, and not as an absolute error rate of SZZ.

Two conclusions are important for the rest of the thesis. First, the label noise that a JIT-SDP model is exposed to is class-conditional and depends on the variant, so experiments with artificial symmetric noise would not represent it. Second, the measured pairs $(\rho_0,\rho_1)$ provide a realistic range of noise levels, which are used in Chapter 7 to design the noise experiments.

## 6.2 Impact on the Prediction Models {#sec:res-impact}

### 6.2.1 Overall results

Table 6.5 gives the mean MCC of the two batch models for all label sources, both evaluation settings and both ways of scoring. Table 6.6 gives the corresponding results for ORB. Each value is the mean over the 21 projects and ten seeds. The G-mean values are given in Table 6.7.

::: {#tab:mcc-batch}
+:----------+:----------------+:--------:+:--------:+:----------:+:----------:+
|           |                 | Random $k$-fold     | Chronological split     |
+-----------+-----------------+----------+----------+------------+------------+
| Model     | Training labels | Ref.     | Self     | Ref.       | Self       |
+-----------+-----------------+----------+----------+------------+------------+
| JITLine   | Reference       | 0.243    | --       | 0.102      | --         |
+-----------+-----------------+----------+----------+------------+------------+
|           | B-SZZ           | 0.175    | 0.413    | 0.132      | 0.223      |
+-----------+-----------------+----------+----------+------------+------------+
|           | AG-SZZ          | 0.116    | 0.304    | 0.090      | 0.135      |
+-----------+-----------------+----------+----------+------------+------------+
|           | MA-SZZ          | 0.127    | 0.330    | 0.079      | 0.140      |
+-----------+-----------------+----------+----------+------------+------------+
|           | L-SZZ           | 0.139    | 0.243    | 0.080      | 0.148      |
+-----------+-----------------+----------+----------+------------+------------+
|           | R-SZZ           | 0.113    | 0.180    | 0.063      | 0.092      |
+-----------+-----------------+----------+----------+------------+------------+
|           | RA-SZZ          | 0.116    | 0.307    | 0.086      | 0.140      |
+-----------+-----------------+----------+----------+------------+------------+
| LApredict | Reference       | 0.206    | --       | 0.173      | --         |
+-----------+-----------------+----------+----------+------------+------------+
|           | B-SZZ           | 0.194    | 0.351    | 0.163      | 0.292      |
+-----------+-----------------+----------+----------+------------+------------+
|           | AG-SZZ          | 0.200    | 0.247    | 0.168      | 0.197      |
+-----------+-----------------+----------+----------+------------+------------+
|           | MA-SZZ          | 0.199    | 0.263    | 0.166      | 0.200      |
+-----------+-----------------+----------+----------+------------+------------+
|           | L-SZZ           | 0.208    | 0.268    | 0.171      | 0.217      |
+-----------+-----------------+----------+----------+------------+------------+
|           | R-SZZ           | 0.202    | 0.178    | 0.173      | 0.167      |
+-----------+-----------------+----------+----------+------------+------------+
|           | RA-SZZ          | 0.200    | 0.260    | 0.168      | 0.214      |
+-----------+-----------------+----------+----------+------------+------------+

: Table 6.5: Mean MCC of the batch models. "Ref." denotes scoring against the reference labels and "Self" denotes scoring against the training labels. For models trained on the reference labels both are the same.
:::

::: {#tab:mcc-orb}
+:----------------+:----------------:+:----------------:+:----------------:+:----------------:+
|                 | Chronological-online                | Prequential with latency            |
+-----------------+------------------+------------------+------------------+------------------+
| Training labels | Ref.             | Self             | Time-averaged    | Terminal         |
+-----------------+------------------+------------------+------------------+------------------+
| Reference       | $-$<!-- -->0.003 | --               | 0.069            | 0.060            |
+-----------------+------------------+------------------+------------------+------------------+
| B-SZZ           | $-$<!-- -->0.005 | $-$<!-- -->0.006 | 0.066            | 0.053            |
+-----------------+------------------+------------------+------------------+------------------+
| AG-SZZ          | $-$<!-- -->0.020 | 0.011            | 0.000            | $-$<!-- -->0.013 |
+-----------------+------------------+------------------+------------------+------------------+
| MA-SZZ          | $-$<!-- -->0.018 | 0.012            | 0.007            | 0.001            |
+-----------------+------------------+------------------+------------------+------------------+
| L-SZZ           | $-$<!-- -->0.004 | 0.018            | 0.030            | 0.014            |
+-----------------+------------------+------------------+------------------+------------------+
| R-SZZ           | $-$<!-- -->0.011 | 0.000            | $-$<!-- -->0.005 | 0.006            |
+-----------------+------------------+------------------+------------------+------------------+
| RA-SZZ          | $-$<!-- -->0.020 | 0.009            | 0.003            | $-$<!-- -->0.003 |
+-----------------+------------------+------------------+------------------+------------------+

: Table 6.6: Mean MCC of ORB. For the prequential setting the time-averaged and the terminal value are given, both scored against the reference labels.
:::

::: {#tab:gmean}
+:----------------+:--------:+:-------:+:--------:+:-------:+:--------------:+:-----------:+
|                 | JITLine            | LApredict          | ORB                          |
+-----------------+----------+---------+----------+---------+----------------+-------------+
| Training labels | $k$-fold | Chrono. | $k$-fold | Chrono. | Chrono.-online | Prequential |
+-----------------+----------+---------+----------+---------+----------------+-------------+
| Reference       | 0.698    | 0.519   | 0.677    | 0.639   | 0.142          | 0.406       |
+-----------------+----------+---------+----------+---------+----------------+-------------+
| B-SZZ           | 0.648    | 0.574   | 0.667    | 0.654   | 0.042          | 0.473       |
+-----------------+----------+---------+----------+---------+----------------+-------------+
| AG-SZZ          | 0.595    | 0.534   | 0.674    | 0.655   | 0.117          | 0.387       |
+-----------------+----------+---------+----------+---------+----------------+-------------+
| MA-SZZ          | 0.604    | 0.512   | 0.673    | 0.654   | 0.102          | 0.403       |
+-----------------+----------+---------+----------+---------+----------------+-------------+
| L-SZZ           | 0.603    | 0.517   | 0.672    | 0.629   | 0.223          | 0.390       |
+-----------------+----------+---------+----------+---------+----------------+-------------+
| R-SZZ           | 0.591    | 0.502   | 0.675    | 0.654   | 0.139          | 0.365       |
+-----------------+----------+---------+----------+---------+----------------+-------------+
| RA-SZZ          | 0.591    | 0.528   | 0.673    | 0.650   | 0.108          | 0.394       |
+-----------------+----------+---------+----------+---------+----------------+-------------+

: Table 6.7: Mean G-mean of the three models, scored against the reference labels. For ORB in the prequential setting the time-averaged value is given.
:::

Some general observations can be made before the individual effects are examined.

The values are low in absolute terms. When the models are trained on the reference labels and scored against them, the MCC is between 0.10 and 0.24 for the batch models and below 0.07 for ORB. Predicting defect-introducing commits from the fourteen change metrics is evidently a difficult task on these projects.

The highest value in Table 6.5 is 0.413. It is obtained by JITLine trained on B-SZZ labels, evaluated with random cross-validation and scored against its own training labels. This is the configuration that corresponds most closely to common practice in the literature.

The ranking of the two batch models depends on the evaluation setting. With random cross-validation and reference labels, JITLine (0.243) is better than LApredict (0.206). With the chronological split it is the other way round: LApredict reaches 0.173 and JITLine only 0.102. The model with one feature is thus the best of the three models in the chronological setting. A paired comparison confirms that it is significantly better than ORB in the chronological-online setting (Hodges--Lehmann estimate $+0.172$, 95% CI $[+0.135, +0.211]$, corrected $p < 0.001$). JITLine is also better than ORB in that setting ($+0.099$, corrected $p = 0.001$), for the reason explained below.

LApredict is hardly affected by the label source. Its reference-scored MCC in the chronological setting varies only between 0.163 and 0.173 over the seven label sources. JITLine and ORB vary much more.

The G-mean values in Table 6.7 lead to the same main conclusions as the MCC values. For the models trained on the reference labels, the G-mean of JITLine falls from 0.698 under random cross-validation to 0.519 under the chronological split, whereas that of LApredict falls only from 0.677 to 0.639. LApredict again has the highest values in the chronological setting and changes little with the label source (0.629 to 0.655). In the prequential setting, ORB has its highest G-mean with B-SZZ labels (0.473, against 0.406 with the reference labels). B-SZZ gives the learner many more defect labels than the reference, which raises the share of commits it predicts as defect-inducing and with it the recall of the defect class. This is examined in Section 6.2.4.

ORB obtains very low values in the chronological-online setting with every label source (MCC between $-0.020$ and $-0.003$). In this setting the learner is trained on the first half of the stream without making predictions and is then frozen. Its boosting factor depends on its recent predictions (Equation 5.6); without predictions during training, the defect class is boosted throughout, and the frozen model predicts between 83% and 99% of the commits of the second half as defect-inducing. The G-mean is zero in 14% to 57% of these runs, because one class is not recognised at all. The setting is therefore not suitable for this learner, and it is reported only for completeness. Since the G-mean becomes zero in such cases and does not take the precision of the predictions into account, MCC is used for the statistical comparisons in the following sections, and the G-mean values are reported for completeness without statistical tests.

### 6.2.2 Effect of the evaluation setting

The first effect to be examined is the difference between random $k$-fold cross-validation and the chronological split. Table 6.8 gives the results of the paired comparison for both batch models and all label sources, scored against the reference labels.

::: {#tab:regime}
| Model | Labels | $k$-fold | Chrono. | HL | 95% CI | $r$ | Projects | $p$ (family) | $p$ (global) |
|:------------|:------------|:-----------:|:-----------:|:----------:|:---------------------:|:----------:|:-----------:|:----------------:|:----------------:|
| JITLine | Reference | 0.243 | 0.102 | +0.137 | \[+0.105, +0.172\] | +1.000 | 21/21 | $<$<!-- -->0.001 | $<$<!-- -->0.001 |
|  | B-SZZ | 0.175 | 0.132 | +0.055 | \[+0.019, +0.087\] | +0.558 | 18/21 | 0.215 | 0.835 |
|  | AG-SZZ | 0.116 | 0.090 | +0.035 | \[$-$<!-- -->0.009, +0.064\] | +0.377 | 15/21 | 0.402 | 1.000 |
|  | MA-SZZ | 0.127 | 0.079 | +0.050 | \[+0.013, +0.093\] | +0.576 | 17/21 | 0.214 | 0.721 |
|  | L-SZZ | 0.139 | 0.080 | +0.067 | \[+0.022, +0.090\] | +0.792 | 18/21 | 0.009 | 0.039 |
|  | R-SZZ | 0.113 | 0.063 | +0.051 | \[+0.026, +0.076\] | +0.706 | 18/21 | 0.039 | 0.161 |
|  | RA-SZZ | 0.116 | 0.086 | +0.042 | \[$-$<!-- -->0.005, +0.078\] | +0.420 | 15/21 | 0.402 | 1.000 |
| LApredict | Reference | 0.206 | 0.173 | +0.034 | \[+0.001, +0.065\] | +0.489 | 13/21 | 0.402 | 1.000 |
|  | B-SZZ | 0.194 | 0.163 | +0.036 | \[$-$<!-- -->0.001, +0.067\] | +0.463 | 13/21 | 0.402 | 1.000 |
|  | AG-SZZ | 0.200 | 0.168 | +0.036 | \[$-$<!-- -->0.002, +0.069\] | +0.429 | 14/21 | 0.402 | 1.000 |
|  | MA-SZZ | 0.199 | 0.166 | +0.037 | \[+0.001, +0.069\] | +0.489 | 15/21 | 0.402 | 1.000 |
|  | L-SZZ | 0.208 | 0.171 | +0.041 | \[+0.010, +0.068\] | +0.576 | 15/21 | 0.214 | 0.721 |
|  | R-SZZ | 0.202 | 0.173 | +0.036 | \[$-$<!-- -->0.004, +0.064\] | +0.403 | 15/21 | 0.402 | 1.000 |
|  | RA-SZZ | 0.200 | 0.168 | +0.036 | \[+0.000, +0.070\] | +0.463 | 15/21 | 0.402 | 1.000 |

: Table 6.8: Random $k$-fold cross-validation compared with the chronological split (MCC scored against the reference labels). HL is the Hodges--Lehmann estimate of the difference, $r$ the rank-biserial correlation, and "Projects" the number of projects in which the $k$-fold value is higher. The last two columns give the Holm-corrected $p$-values within the family and over all tests.
:::

In all fourteen comparisons the MCC obtained with random cross-validation is higher than the MCC obtained with the chronological split. The size of the difference depends strongly on the model.

For JITLine trained on the reference labels the difference is 0.137 (95% CI $[+0.105, +0.172]$). The rank-biserial correlation is $+1.000$, which means that the cross-validation result is higher in every one of the 21 projects. This comparison remains significant after the correction over all 74 tests. The MCC measured with cross-validation (0.243) is more than twice the MCC measured with the chronological split (0.102). For JITLine trained on the SZZ labels the difference is smaller (0.035 to 0.067) and is significant after the global correction only for L-SZZ.

For LApredict the difference is between 0.034 and 0.041 for all label sources, and none of the comparisons is significant after correction.

Figure 6.5 shows the values for the individual projects for the models trained on the reference labels. For JITLine every line goes down. For LApredict the lines are much flatter, and in several projects the chronological value is even higher.

![Figure 6.5: MCC of each project under random <span class="math inline"><em>k</em></span>-fold cross-validation and under the chronological split, for models trained on the reference labels. The thick line shows the mean.](fig_leakage.png){#fig:leakage}

The explanation is that in random cross-validation the model is trained on commits that lie close in time to the test commits, both before and after them. Commits that are close in time tend to be similar, because they concern the same parts of the code and are made by the same developers. A random forest can make use of this similarity. A logistic regression with a single feature has almost no capacity to do so. The overestimation caused by random cross-validation therefore increases with the capacity of the model. A consequence is that a comparison of a simple and a complex model under random cross-validation favours the complex model. In the present data the order of the two models is reversed when the evaluation respects time.

### 6.2.3 Effect of scoring against the training labels

The second effect is the difference between scoring a model against its own training labels and scoring it against the reference labels. Table 6.9 gives the comparison for the two batch models in both evaluation settings, and Figure 6.6 shows the mean differences.

::: {#tab:selfscore}
+-----------+---------+---------+---------+------------------+------------------------------+------------------+----------+------------------+------------------+
| Model     | Labels  | Self    | Ref.    | HL               | 95% CI                       | $r$              | Projects | $p$ (family)     | $p$ (global)     |
+:==========+:========+:=======:+:=======:+:================:+:============================:+:================:+:========:+:================:+:================:+
| *Random $k$-fold cross-validation*                                                                                                                            |
+-----------+---------+---------+---------+------------------+------------------------------+------------------+----------+------------------+------------------+
| JITLine   | B-SZZ   | 0.413   | 0.175   | +0.230           | \[+0.189, +0.278\]           | +0.991           | 20/21    | $<$<!-- -->0.001 | $<$<!-- -->0.001 |
+-----------+---------+---------+---------+------------------+------------------------------+------------------+----------+------------------+------------------+
|           | AG-SZZ  | 0.304   | 0.116   | +0.180           | \[+0.120, +0.246\]           | +1.000           | 21/21    | $<$<!-- -->0.001 | $<$<!-- -->0.001 |
+-----------+---------+---------+---------+------------------+------------------------------+------------------+----------+------------------+------------------+
|           | MA-SZZ  | 0.330   | 0.127   | +0.198           | \[+0.139, +0.265\]           | +1.000           | 21/21    | $<$<!-- -->0.001 | $<$<!-- -->0.001 |
+-----------+---------+---------+---------+------------------+------------------------------+------------------+----------+------------------+------------------+
|           | L-SZZ   | 0.243   | 0.139   | +0.108           | \[+0.070, +0.139\]           | +0.939           | 18/21    | $<$<!-- -->0.001 | 0.001            |
+-----------+---------+---------+---------+------------------+------------------------------+------------------+----------+------------------+------------------+
|           | R-SZZ   | 0.180   | 0.113   | +0.065           | \[+0.030, +0.100\]           | +0.758           | 17/21    | 0.037            | 0.073            |
+-----------+---------+---------+---------+------------------+------------------------------+------------------+----------+------------------+------------------+
|           | RA-SZZ  | 0.307   | 0.116   | +0.186           | \[+0.122, +0.252\]           | +1.000           | 21/21    | $<$<!-- -->0.001 | $<$<!-- -->0.001 |
+-----------+---------+---------+---------+------------------+------------------------------+------------------+----------+------------------+------------------+
| LApredict | B-SZZ   | 0.351   | 0.194   | +0.155           | \[+0.121, +0.203\]           | +0.957           | 20/21    | $<$<!-- -->0.001 | $<$<!-- -->0.001 |
+-----------+---------+---------+---------+------------------+------------------------------+------------------+----------+------------------+------------------+
|           | AG-SZZ  | 0.247   | 0.200   | +0.051           | \[$-$<!-- -->0.012, +0.110\] | +0.351           | 12/21    | 0.943            | 1.000            |
+-----------+---------+---------+---------+------------------+------------------------------+------------------+----------+------------------+------------------+
|           | MA-SZZ  | 0.263   | 0.199   | +0.069           | \[+0.006, +0.119\]           | +0.498           | 13/21    | 0.644            | 1.000            |
+-----------+---------+---------+---------+------------------+------------------------------+------------------+----------+------------------+------------------+
|           | L-SZZ   | 0.268   | 0.208   | +0.062           | \[+0.008, +0.116\]           | +0.541           | 14/21    | 0.522            | 0.899            |
+-----------+---------+---------+---------+------------------+------------------------------+------------------+----------+------------------+------------------+
|           | R-SZZ   | 0.178   | 0.202   | $-$<!-- -->0.024 | \[$-$<!-- -->0.066, +0.026\] | $-$<!-- -->0.221 | 9/21     | 0.971            | 1.000            |
+-----------+---------+---------+---------+------------------+------------------------------+------------------+----------+------------------+------------------+
|           | RA-SZZ  | 0.260   | 0.200   | +0.060           | \[+0.007, +0.117\]           | +0.481           | 15/21    | 0.711            | 1.000            |
+-----------+---------+---------+---------+------------------+------------------------------+------------------+----------+------------------+------------------+
| *Chronological split*                                                                                                                                         |
+-----------+---------+---------+---------+------------------+------------------------------+------------------+----------+------------------+------------------+
| JITLine   | B-SZZ   | 0.223   | 0.132   | +0.098           | \[+0.051, +0.141\]           | +0.758           | 17/21    | 0.037            | 0.073            |
+-----------+---------+---------+---------+------------------+------------------------------+------------------+----------+------------------+------------------+
|           | AG-SZZ  | 0.135   | 0.090   | +0.041           | \[$-$<!-- -->0.004, +0.088\] | +0.420           | 13/21    | 0.766            | 1.000            |
+-----------+---------+---------+---------+------------------+------------------------------+------------------+----------+------------------+------------------+
|           | MA-SZZ  | 0.140   | 0.079   | +0.054           | \[+0.011, +0.097\]           | +0.628           | 15/21    | 0.233            | 0.415            |
+-----------+---------+---------+---------+------------------+------------------------------+------------------+----------+------------------+------------------+
|           | L-SZZ   | 0.148   | 0.080   | +0.086           | \[+0.045, +0.113\]           | +0.628           | 18/21    | 0.233            | 0.415            |
+-----------+---------+---------+---------+------------------+------------------------------+------------------+----------+------------------+------------------+
|           | R-SZZ   | 0.092   | 0.063   | +0.034           | \[$-$<!-- -->0.005, +0.073\] | +0.403           | 15/21    | 0.777            | 1.000            |
+-----------+---------+---------+---------+------------------+------------------------------+------------------+----------+------------------+------------------+
|           | RA-SZZ  | 0.140   | 0.086   | +0.052           | \[+0.007, +0.100\]           | +0.524           | 14/21    | 0.561            | 1.000            |
+-----------+---------+---------+---------+------------------+------------------------------+------------------+----------+------------------+------------------+
| LApredict | B-SZZ   | 0.292   | 0.163   | +0.137           | \[+0.104, +0.181\]           | +0.905           | 20/21    | 0.002            | 0.003            |
+-----------+---------+---------+---------+------------------+------------------------------+------------------+----------+------------------+------------------+
|           | AG-SZZ  | 0.197   | 0.168   | +0.036           | \[$-$<!-- -->0.032, +0.101\] | +0.255           | 14/21    | 0.971            | 1.000            |
+-----------+---------+---------+---------+------------------+------------------------------+------------------+----------+------------------+------------------+
|           | MA-SZZ  | 0.200   | 0.166   | +0.035           | \[$-$<!-- -->0.012, +0.098\] | +0.299           | 13/21    | 0.971            | 1.000            |
+-----------+---------+---------+---------+------------------+------------------------------+------------------+----------+------------------+------------------+
|           | L-SZZ   | 0.217   | 0.171   | +0.064           | \[$-$<!-- -->0.016, +0.110\] | +0.446           | 16/21    | 0.760            | 1.000            |
+-----------+---------+---------+---------+------------------+------------------------------+------------------+----------+------------------+------------------+
|           | R-SZZ   | 0.167   | 0.173   | +0.006           | \[$-$<!-- -->0.056, +0.040\] | +0.082           | 11/21    | 0.971            | 1.000            |
+-----------+---------+---------+---------+------------------+------------------------------+------------------+----------+------------------+------------------+
|           | RA-SZZ  | 0.214   | 0.168   | +0.065           | \[$-$<!-- -->0.007, +0.117\] | +0.446           | 17/21    | 0.760            | 1.000            |
+-----------+---------+---------+---------+------------------+------------------------------+------------------+----------+------------------+------------------+

: Table 6.9: Self-scored MCC compared with reference-scored MCC for the batch models. "Projects" is the number of projects in which the self-scored value is higher. The other columns are as in Table 6.8.
:::

![Figure 6.6: Difference between the self-scored and the reference-scored MCC for each SZZ variant and both batch models.](fig_self_scoring.png){#fig:selfscore}

The largest difference in the whole study is found for JITLine trained on B-SZZ labels under random cross-validation. The self-scored MCC is 0.413 and the reference-scored MCC is 0.175. The Hodges--Lehmann estimate of the difference is 0.230 (95% CI $[+0.189, +0.278]$), and the self-scored value is higher in 20 of the 21 projects. A reader who sees only the self-scored value would conclude that the model is more than twice as good as it is with respect to the reference.

Under random cross-validation the difference is significant for JITLine with five of the six variants after the global correction, and for AG-SZZ, MA-SZZ and RA-SZZ it is positive in all 21 projects. For LApredict it is significant only with B-SZZ. With R-SZZ the difference for LApredict is even slightly negative.

Under the chronological split the differences are smaller. For JITLine with B-SZZ the estimate is 0.098, which is significant within its family but not after the global correction ($p = 0.073$). For LApredict with B-SZZ it is 0.137 and significant. For ORB in the prequential setting, scoring against the training labels raises the time-averaged MCC by 0.018 to 0.037, depending on the variant (for B-SZZ 0.100 against 0.066), and the self-scored value is higher in 13 to 18 of the 21 projects. After the global correction the difference is significant only for R-SZZ ($+0.029$, $p = 0.048$); with the terminal summary it is significant for L-SZZ ($+0.076$, $p = 0.030$) and RA-SZZ ($+0.046$, $p = 0.048$). In the chronological-online setting, where ORB predicts most commits as defect-inducing, the two ways of scoring give almost the same values.

Two patterns can be seen in these results. The difference is largest for B-SZZ, the variant with the highest false-alarm rate, and smallest for R-SZZ and L-SZZ, which have low false-alarm rates. And for the refined variants it is much larger for the random forest than for the logistic regression. Both patterns are consistent with the following explanation. The false positives of SZZ are not distributed at random over the commits. They are commits whose lines were later touched by a bug-fixing commit, which is more likely for large changes and for frequently modified files. A model can learn to recognise such commits. When it is scored against the SZZ labels, it is rewarded for this, although these commits are clean according to the reference. A model with high capacity can learn these regularities better than a model with a single feature. The case of B-SZZ with LApredict fits this as well, since the single feature of LApredict is the size of the change.

This explanation was tested directly with the analysis described in Section 5.10. A random forest was trained to distinguish the false positives of B-SZZ from its true positives, using only the commits flagged by B-SZZ. The mean AUC over the projects is 0.599. With randomly permuted training labels it is 0.514. The difference is significant (Hodges--Lehmann estimate $+0.088$, 95% CI $[+0.041, +0.131]$, higher in 17 of 21 projects, $p = 0.002$). The false positives of B-SZZ can therefore be distinguished from its true positives better than by chance, which confirms that the errors of SZZ have a structure that a model can learn. The AUC of 0.60 is modest, however, so this structure is not strong, and it probably does not account for the whole difference between the two ways of scoring.

### 6.2.4 Effect of the label source in the online setting {#sec:label-source}

The third effect is the one for which the study was designed: the loss in performance when a model is trained on SZZ labels instead of the reference labels, measured in the most realistic setting. Table 6.10 compares ORB trained on the reference labels with ORB trained on each SZZ variant in the prequential setting with verification latency. All models are scored against the reference labels.

::: {#tab:source}
+-----------------+------------------+------------------+------------------------------+------------------+--------------+------------------+--------------+
| Training labels | MCC              | HL               | 95% CI                       | $r$              | Projects     | $p$ (family)     | $p$ (global) |
+:================+:================:+:================:+:============================:+:================:+:============:+:================:+:============:+
| *Time-averaged MCC (reference-trained model: 0.069)*                                                                                                     |
+-----------------+------------------+------------------+------------------------------+------------------+--------------+------------------+--------------+
| B-SZZ           | 0.066            | $-$<!-- -->0.003 | \[$-$<!-- -->0.017, +0.019\] | $-$<!-- -->0.091 | 8/21         | 0.734            | 1.000        |
+-----------------+------------------+------------------+------------------------------+------------------+--------------+------------------+--------------+
| AG-SZZ          | 0.000            | +0.062           | \[+0.031, +0.088\]           | +0.844           | 17/21        | 0.001            | 0.015        |
+-----------------+------------------+------------------+------------------------------+------------------+--------------+------------------+--------------+
| MA-SZZ          | 0.007            | +0.054           | \[+0.028, +0.080\]           | +0.827           | 18/21        | 0.001            | 0.021        |
+-----------------+------------------+------------------+------------------------------+------------------+--------------+------------------+--------------+
| L-SZZ           | 0.030            | +0.026           | \[+0.007, +0.056\]           | +0.602           | 15/21        | 0.028            | 0.524        |
+-----------------+------------------+------------------+------------------------------+------------------+--------------+------------------+--------------+
| R-SZZ           | $-$<!-- -->0.005 | +0.059           | \[+0.037, +0.091\]           | +0.939           | 18/21        | $<$<!-- -->0.001 | 0.001        |
+-----------------+------------------+------------------+------------------------------+------------------+--------------+------------------+--------------+
| RA-SZZ          | 0.003            | +0.059           | \[+0.030, +0.093\]           | +0.818           | 17/21        | 0.001            | 0.025        |
+-----------------+------------------+------------------+------------------------------+------------------+--------------+------------------+--------------+
| *Terminal MCC (reference-trained model: 0.060)*                                                                                                          |
+-----------------+------------------+------------------+------------------------------+------------------+--------------+------------------+--------------+
| B-SZZ           | 0.053            | +0.004           | \[$-$<!-- -->0.023, +0.036\] | +0.082           | 10/21        | 0.759            | 1.000        |
+-----------------+------------------+------------------+------------------------------+------------------+--------------+------------------+--------------+
| AG-SZZ          | $-$<!-- -->0.013 | +0.055           | \[+0.012, +0.120\]           | +0.671           | 14/21        | 0.028            | 0.244        |
+-----------------+------------------+------------------+------------------------------+------------------+--------------+------------------+--------------+
| MA-SZZ          | 0.001            | +0.052           | \[+0.007, +0.106\]           | +0.541           | 15/21        | 0.058            | 0.900        |
+-----------------+------------------+------------------+------------------------------+------------------+--------------+------------------+--------------+
| L-SZZ           | 0.014            | +0.023           | \[+0.012, +0.071\]           | +0.758           | 17/21        | 0.008            | 0.074        |
+-----------------+------------------+------------------+------------------------------+------------------+--------------+------------------+--------------+
| R-SZZ           | 0.006            | +0.040           | \[+0.012, +0.089\]           | +0.593           | 16/21        | 0.047            | 0.568        |
+-----------------+------------------+------------------+------------------------------+------------------+--------------+------------------+--------------+
| RA-SZZ          | $-$<!-- -->0.003 | +0.044           | \[+0.015, +0.109\]           | +0.671           | 15/21        | 0.028            | 0.244        |
+-----------------+------------------+------------------+------------------------------+------------------+--------------+------------------+--------------+

: Table 6.10: ORB trained on the reference labels compared with ORB trained on each SZZ variant, in the prequential setting with verification latency. HL is the estimate of the difference (reference minus variant). "Projects" is the number of projects in which the reference-trained model is better.
:::

With the time-averaged MCC, which is the primary summary, the model trained on the reference labels reaches 0.069. It is better than the models trained on AG-SZZ, MA-SZZ, R-SZZ and RA-SZZ, by 0.054 to 0.062, in 17 or 18 of the 21 projects, and these four comparisons remain significant after the correction over all tests. These four variants leave the learner almost no performance: their MCC lies between $-0.005$ and 0.007. The loss with L-SZZ is smaller (0.026) and significant within its family only. With B-SZZ labels there is no loss at all: the MCC is 0.066 against 0.069, and the reference-trained model is better in only 8 of the 21 projects. Figure 6.7 shows the means and the estimated differences.

![Figure 6.7: ORB in the prequential setting with verification latency. (a) Mean MCC for each source of training labels with both summaries. (b) Hodges–Lehmann estimate and 95% confidence interval of the difference between the reference-trained model and each SZZ-trained model (time-averaged MCC).](fig_label_source.png){#fig:source}

The result for B-SZZ deserves particular attention. B-SZZ has the most false positives of all variants (6,565, Section 6.1), yet ORB trained on its labels performs as well as ORB trained on the reference labels. In G-mean it is even better (0.473 against 0.406; the reference-trained model is better in only 4 of 21 projects). B-SZZ also has the highest recall and gives the learner about three and a half times as many defect labels as the reference. The variants that lose most, on the other hand, have both a lower recall and many false positives. This suggests that for this learner the number of defect labels it receives matters more than their correctness. The comparison cannot establish this, because the variants differ in several respects at the same time; the question is taken up in Chapter 7.

**Results with the terminal MCC.** With the terminal MCC the reference-trained model is better than five of the variants on average, four comparisons are significant within the family, and none remains significant after the global correction. The comparison with B-SZZ shows no difference with either summary. Figure 6.8 shows why the terminal value is less suitable for such comparisons. Its spread over the projects is about one and a half times that of the time-averaged value (standard deviation 0.084 against 0.057), because it is computed from the last hundred commits of each project only.

![Figure 6.8: Comparison of the two summaries of the prequential MCC. (a) Distribution of the project-level values over all label sources. (b) Terminal and time-averaged value of each project for models trained on the reference labels and on B-SZZ labels.](fig_estimators.png){#fig:estimators}

**Check on the availability of arrival times.** For the reference labels an arrival time is available for only 67.8% of the defect-introducing commits, whereas all commits flagged by B-SZZ have one (Table 4.4). To check whether this difference affects the comparison, the missing arrival times were imputed from the observed latency distribution. With imputed arrival times the time-averaged MCC of the reference-trained model is 0.058 instead of 0.069 ($p = 0.009$ for the difference), slightly below that of the B-SZZ-trained model (0.066; difference $-0.011$, not significant, $p = 0.36$). The reduction is expected: more than half of the imputed labels arrive after the waiting period, so the corresponding commits are first presented to the learner as clean. The conclusion that B-SZZ labels cost this learner nothing holds with and without imputation.

### 6.2.5 Combined view of the three effects

Figure 6.9 puts the three effects together. It shows the MCC of six configurations, starting from the one that is closest to common practice and ending with the most realistic one.

![Figure 6.9: MCC under increasingly realistic conditions. Each bar is labelled with the model, the training labels and the evaluation setting. All bars except the first are scored against the reference labels.](fig_ladder.png){#fig:ladder}

JITLine trained on B-SZZ labels, evaluated with random cross-validation and scored against its own labels has an MCC of 0.413. When the same predictions are scored against the reference labels, the value is 0.175. When the model is trained on the reference labels and evaluated with the chronological split, it is 0.102. ORB trained on the reference labels reaches $-0.003$ in the chronological-online setting, for the reason given above, and 0.069 in the prequential setting with verification latency.

The value that would be reported under common practice is thus about six times the value obtained under realistic conditions with the best available labels. Of the three effects, the scoring against the training labels (0.230) and the random cross-validation (0.137) are several times larger than the loss caused by training on SZZ labels in the online setting (up to 0.062, and none for B-SZZ).

The figure should be read as a description and not as a decomposition. The bars differ in more than one respect. In particular, the step from the batch model to the online model changes the learner, the delivery of the labels and the part of the stream on which the model is tested. This step is examined next.

### 6.2.6 Label delay and model adaptation

In Table 6.6 ORB with reference labels reaches $-0.003$ in the chronological-online setting and 0.060 (terminal) or 0.069 (time-averaged) in the prequential setting. These numbers cannot show the effect of verification latency, because the two settings differ in three respects: in the prequential setting the labels are delayed, the model keeps learning, and the performance is measured over the whole stream with fading instead of over the second half. In addition, the chronological-online setting makes no predictions during training, which disturbs the boosting of ORB.

To separate these factors, the experiment with four combinations described in Section 5.10 was carried out. Table 6.11 gives the mean MCC of the four cells and the paired comparisons, and Figure 6.10 shows the cell means.

::: {#tab:factorial}
|                  | Labels immediate | Labels delayed |
|:----------------|:----------------:|:---------------:|
| Frozen learner   |      0.084       |     0.057      |
| Adaptive learner |      0.096       |     0.088      |

: Table 6.11: ORB with reference labels in the four combinations of learner (frozen or adaptive) and label delivery (immediate or delayed). MCC on the second half of the stream.
:::

| Comparison | HL | 95% CI | $r$ | $p$ |
|:--------------------------|:----------:|:---------------------:|:----------:|:---------:|
| Adaptive minus frozen, labels immediate | +0.011 | \[$-$<!-- -->0.016, +0.035\] | +0.212 | 0.412 |
| Adaptive minus frozen, labels delayed | +0.017 | \[$-$<!-- -->0.010, +0.070\] | +0.281 | 0.272 |
| Immediate minus delayed, adaptive learner | +0.010 | \[$-$<!-- -->0.013, +0.032\] | +0.212 | 0.412 |
| Immediate minus delayed, frozen learner | +0.004 | \[$-$<!-- -->0.025, +0.085\] | +0.065 | 0.812 |
| Interaction | +0.008 | \[$-$<!-- -->0.033, +0.066\] | +0.065 | 0.812 |

![Figure 6.10: Mean MCC of the four combinations of learner and label delivery. The bars show one standard error over the projects.](fig_factorial.png){#fig:factorial}

The directions of the effects are as expected. An adaptive learner is better than a frozen one, and delayed labels reduce the performance (0.096 against 0.088 for the adaptive and 0.084 against 0.057 for the frozen learner). However, none of the comparisons is statistically significant. All confidence intervals include zero, including that of the interaction. With 21 projects, differences of this size, around 0.01 to 0.03 MCC, cannot be established reliably. In G-mean the advantage of the adaptive learner is larger ($+0.082$ with immediate and $+0.153$ with delayed labels, $p = 0.007$ and $p = 0.001$ before correction), which indicates that a learner that keeps learning recognises the defect class better over time.

The result is therefore reported as inconclusive. It does not show that verification latency has no effect. It shows that the effect, if it exists, is too small to be detected with this design. The experiment also shows that a design in which several things change at the same time, as in the comparison of two label sources or two settings, is not suitable for isolating the effect of latency. The experiments of Chapter 7 therefore keep the learner and the stream fixed and change only the labels in a controlled way.

### 6.2.7 A case in which B-SZZ labels give a better batch model

One result in Table 6.5 is contrary to expectation. In the chronological setting, JITLine trained on B-SZZ labels has a higher reference-scored MCC (0.132) than JITLine trained on the reference labels (0.102). Training on the noisier labels gives the better model. Figure 6.11 shows the difference for each project.

![Figure 6.11: Difference between the MCC of JITLine trained on B-SZZ labels and JITLine trained on the reference labels, for each project (chronological split, scored against the reference labels).](fig_anomaly.png){#fig:anomaly}

The model trained on B-SZZ labels is better in 15 of the 21 projects. The differences are stable over the seeds. In 15 projects the mean difference is more than two standard errors away from zero, and about 95% of the variance of the differences between projects is not due to the seeds. The effect was also present, with a similar size, when other procedures for selecting the decision threshold of the random forest were tried. It is therefore not a random fluctuation and not a consequence of the threshold selection.

An obvious hypothesis is that B-SZZ helps because it provides more positive training examples. The reference labels contain few positive examples in some projects, and a random forest may learn more from a larger, although noisier, positive class. To examine this, the difference was correlated with several characteristics of the projects (Table 6.12).

::: {#tab:anomaly}
| Project characteristic                           |  Spearman $\rho$ |  $p$ |
|:----------------------------|----------------:|--------:|
| Defect-introducing commits in the training half  | $-$<!-- -->0.249 | 0.28 |
| Defect-introducing commits in total              | $-$<!-- -->0.157 | 0.50 |
| Number of commits                                | $-$<!-- -->0.130 | 0.57 |
| Share of reference labels with an arrival time   | $-$<!-- -->0.086 | 0.71 |
| Precision of B-SZZ                               | $-$<!-- -->0.082 | 0.72 |
| Recall of B-SZZ                                  | $-$<!-- -->0.013 | 0.96 |
| Percentage of commits flagged by B-SZZ           |           +0.021 | 0.93 |
| Reference defect rate                            | $-$<!-- -->0.005 | 0.98 |
| B-SZZ flag rate divided by reference defect rate |           +0.042 | 0.86 |

: Table 6.12: Spearman correlation between project characteristics and the difference shown in Figure 6.11.
:::

None of the characteristics is significantly correlated with the difference. The correlation with the number of defect-introducing commits in the training half has the sign that the hypothesis predicts but is weak. There is also a project that contradicts the hypothesis. In opennlp the difference is the largest of all projects ($+0.156$), but B-SZZ flags fewer commits there (6.9%) than the reference labels (8.4%), so it cannot help by providing more positive examples.

A related observation was made for ORB in the prequential setting, where the B-SZZ labels are as good as the reference labels (Table 6.10). The observation is reported here because it is stable and may be of interest for further study. Its cause has not been established for the batch model, and no explanation is claimed.

### 6.2.8 Robustness checks {#sec:robustness}

**Fading factor and warm-up period.** The comparison of the label sources in the prequential setting was repeated for five fading factors and four lengths of an excluded warm-up period, giving 20 settings for each of the six variants. Figure 6.12 shows the estimated differences. For AG-SZZ, MA-SZZ, R-SZZ and RA-SZZ the reference-trained model is better in all 20 settings, with an estimated loss of 0.047 to 0.078, and the comparison remains significant after a Holm correction over the 120 comparisons in 11 to 19 of the 20 settings. For L-SZZ the estimate is positive in all settings (0.020 to 0.042) but not significant after this correction. For B-SZZ it lies between $-0.013$ and $+0.009$, so there is no loss under any setting. The MCC of the reference-trained model lies between 0.064 and 0.084. The conclusions of Section 6.2.4 do therefore not depend on the choice of the fading factor or on whether the beginning of the stream is included. These 120 comparisons are a check of one result under different settings and should not be counted as separate findings.

![Figure 6.12: Estimated difference between the reference-trained and the SZZ-trained model for different fading factors. The lines show the mean over the four warm-up settings and the shaded bands show their range.](fig_sensitivity.png){#fig:sensitivity}

**Exclusion of small projects.** All means in this chapter give the same weight to every project, although the projects differ greatly in size. Eight projects have fewer than 25 defect-introducing commits in the second half of their history. Table 6.13 repeats the main comparisons without these projects. The estimates change by at most 0.008, and the conclusions are the same. One result is weaker without the small projects: the difference between self-scored and reference-scored MCC for JITLine with B-SZZ in the chronological setting decreases from 0.098 to 0.075 and is no longer significant.

::: {#tab:floor}
| Comparison | All 21 projects | 13 projects |
|:----------------------------------|:---------------------------:|:---------------------------:|
| Random $k$-fold against chronological split (JITLine, reference labels) | +0.137 \[+0.105, +0.172\] | +0.136 \[+0.095, +0.171\] |
| Self-scored against reference-scored (JITLine, B-SZZ, $k$-fold) | +0.230 \[+0.189, +0.278\] | +0.232 \[+0.156, +0.322\] |
| Self-scored against reference-scored (JITLine, B-SZZ, chronological) | +0.098 \[+0.051, +0.141\] | +0.075 \[+0.002, +0.135\] |
| Reference against B-SZZ training labels (ORB, prequential) | $-$<!-- -->0.003 \[$-$<!-- -->0.017, +0.019\] | $-$<!-- -->0.006 \[$-$<!-- -->0.024, +0.021\] |
| Reference against R-SZZ training labels (ORB, prequential) | +0.059 \[+0.037, +0.091\] | +0.067 \[+0.036, +0.151\] |

: Table 6.13: Main comparisons for all projects and for the 13 projects with at least 25 defect-introducing commits in the second half of their history.
:::

### 6.2.9 Discussion and answer to RQ2

RQ2 asked how the choice of the label source affects the measured performance of JIT-SDP models under different evaluation settings.

The label source has a clear effect for most variants when the models are evaluated realistically. ORB trained on the labels of AG-SZZ, MA-SZZ, R-SZZ or RA-SZZ performs worse, with respect to the reference labels, than ORB trained on the reference labels, by 0.054 to 0.062 MCC. Since the reference-trained model itself reaches only 0.069, these variants leave the learner almost nothing of the performance that can be achieved. The loss with L-SZZ is smaller (0.026) and not significant after the global correction, and with B-SZZ, the variant with the most false positives, there is no loss at all.

The evaluation procedure has a larger effect on the measured performance than the label source. Random cross-validation increases the MCC of the random forest model by 0.137, and scoring against the training labels increases it by up to 0.230. Both effects are larger for the model with higher capacity. Under these two conditions the differences between label sources and between models can be hidden or even reversed. For example, under random cross-validation JITLine appears better than LApredict, and under the chronological split LApredict is clearly better.

The two issues are connected. Scoring against the training labels is done in practice because no other labels are available, and this is so because the labels are produced by a heuristic. The weakness of the labels thus leads to a weakness of the evaluation. A reference label set that is kept apart from training, as used in this work, makes the size of this effect visible.

Some limits of these conclusions should be stated. The absolute performance of all models is low, so the results say little about how useful JIT-SDP would be with better labels. The results do not show which property of the SZZ labels causes the loss in the online setting. And the experiment on label delay and model adaptation remained inconclusive. The second and the third point are taken up in the next two chapters.

## 6.3 Summary of Findings {#sec:res-summary}

Table 6.14 summarises the main findings for RQ1 and RQ2 together with the evidence for each.

::: {#tab:findings}
|  | Finding | Evidence |
|-------:|:----------------------------------------------|:----------------------------------------|
| 1 | The labels of all six SZZ variants differ strongly from the reference labels. | Precision 0.183 to 0.272; recall 0.267 to 0.641; $\kappa$ with the reference 0.158 to 0.202 |
| 2 | The noise is class-conditional and depends on the variant. | $\rho_0$ from 0.067 to 0.263; $\rho_1$ from 0.359 to 0.733 |
| 3 | The variants agree with each other far more than with the reference. | $\kappa$ between variants 0.33 to 0.93 |
| 4 | A large part of the false negatives of the refined variants is caused by their own filtering. | \% to 60% of the true positives of B-SZZ are removed |
| 5 | Random cross-validation overestimates the performance, more so for the complex model. | JITLine $+0.137$ MCC in 21 of 21 projects; LApredict $+0.034$, not significant |
| 6 | Scoring against the training labels overestimates the performance further. | Up to $+0.230$ MCC for JITLine with B-SZZ; the errors of B-SZZ are learnable (AUC 0.60 against 0.51) |
| 7 | In the online setting with verification latency, training on SZZ labels reduces the performance for most variants, but not for B-SZZ. | Loss of 0.054 to 0.062 MCC for four variants, significant after global correction; no loss with B-SZZ |
| 8 | The effect of label delay could not be separated reliably with 21 projects. | All comparisons of the four-cell experiment not significant |

: Table 6.14: Summary of the main findings.
:::

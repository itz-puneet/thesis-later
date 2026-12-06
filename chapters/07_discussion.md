# Chapter 7: Discussion {#ch:discussion}

This chapter answers the research questions on the basis of the results of Chapter 6, relates them to earlier work and states their limits (Sections 7.1 to 7.4). Section 7.5 discusses the threats to the validity of the results.

## 7.1 Answer to RQ1 {#sec:disc-rq1}

RQ1 asked how much the SZZ variants disagree with one another and with the reference labels, and what type of error each variant makes.

With respect to the reference labels, all variants show a large amount of disagreement. At least 72.8% of the commits flagged by any variant are clean according to the reference, and at least 35.9% of the reference defect-introducing commits are missed. The agreement with the reference in terms of $\kappa$ is at most 0.202. With respect to one another, the variants agree much more strongly, with $\kappa$ up to 0.933.

The type of error depends on the design of the variant. B-SZZ, which traces all changed lines, mainly produces false positives. L-SZZ and R-SZZ, which keep a single candidate, mainly miss defect-introducing commits. The variants that filter lines lie between these two. The successive refinements of SZZ have reduced the false positives but have increased the false negatives, so the errors have been moved from one type to the other more than they have been reduced.

The precision values measured here (0.18 to 0.27) are much lower than those reported by Rosa et al. \[25\] for the same implementation (about 0.39 to 0.66). The two results do not contradict each other, because they answer different questions. Rosa et al. consider bug-fixing commits for which an introducing commit is known and ask whether SZZ finds it. Here, all commits of a project are considered, most of which are clean, and it is asked whether the label of each commit is correct. A bug-fixing commit for which no validated fix line leads to an introducing commit still produces candidates in SZZ, and these candidates count as false positives in the present analysis but are outside the scope of the other one. In addition, as noted in Section 4.4, the reference labels used here are themselves derived with blame, and part of the disagreement comes from different starting points of the tracing. The numbers should be read as the disagreement between SZZ and labels derived from validated fix lines, and not as an absolute error rate of SZZ.

Two conclusions are important for the rest of the thesis. First, the label noise that a JIT-SDP model is exposed to is class-conditional and depends on the variant, so experiments with artificial symmetric noise would not represent it. Second, the measured pairs $(\rho_0,\rho_1)$ provide a realistic range of noise levels, which are used in the noise injection experiment (Section 5.11).

## 7.2 Answer to RQ2 {#sec:disc-rq2}

RQ2 asked how the choice of the label source affects the measured performance of JIT-SDP models under different evaluation settings.

The label source has a clear effect for most variants when the models are evaluated realistically. ORB trained on the labels of AG-SZZ, MA-SZZ, R-SZZ or RA-SZZ performs worse, with respect to the reference labels, than ORB trained on the reference labels, by 0.054 to 0.062 MCC. Since the reference-trained model itself reaches only 0.069, these variants leave the learner almost nothing of the performance that can be achieved. The loss with L-SZZ is smaller (0.026) and not significant after the global correction, and with B-SZZ, the variant with the most false positives, there is no loss at all.

The evaluation procedure has a larger effect on the measured performance than the label source. Random cross-validation increases the MCC of the random forest model by 0.137, and scoring against the training labels increases it by up to 0.230. Both effects are larger for the model with higher capacity. Under these two conditions the differences between label sources and between models can be hidden or even reversed. For example, under random cross-validation JITLine appears better than LApredict, and under the chronological split LApredict is clearly better.

The two issues are connected. Scoring against the training labels is done in practice because no other labels are available, and this is so because the labels are produced by a heuristic. The weakness of the labels thus leads to a weakness of the evaluation. A reference label set that is kept apart from training, as used in this work, makes the size of this effect visible.

Some limits of these conclusions should be stated. The absolute performance of all models is low, so the results say little about how useful JIT-SDP would be with better labels. The results do not show which property of the SZZ labels causes the loss in the online setting. And the experiment on label delay and model adaptation remained inconclusive. The second and the third point are taken up in the studies for RQ3 and RQ4.

## 7.3 Answer to RQ3 {#sec:disc-rq3}

RQ3 asked through which mechanism label noise reduces the performance of an online learner, and which type of error is responsible.

ORB weights each defect label according to how many such labels it receives and how often it predicts the defect class, not according to whether the label is correct. It therefore compensates for missing defect labels, but the compensation cannot replace the information of the genuine labels that are lost. For this learner, the loss of genuine defect labels is the costly error: per flipped label, noise that consists mainly of false negatives reduces the MCC four to six times as fast as noise that consists mainly of false positives. Wrong defect labels cost little; removing the 6,565 false positives of B-SZZ does not raise the MCC and lowers the G-mean, because the extra labels keep the recall of the defect class up. Restoring B-SZZ's 837 false negatives has no effect, since B-SZZ already provides more defect labels than any other source. Verification latency lowers the performance and also reduces the sensitivity of the learner to the quality of its labels.

The comparison of real label sources in Section 6.2.4 fits this picture only partly. B-SZZ, which loses least of its defect labels, costs nothing, but L-SZZ, which loses most of them, costs less than AG-SZZ, MA-SZZ, R-SZZ and RA-SZZ. The real variants differ in several properties at the same time, and their errors depend on the commit, so a single property does not explain all of them.

These conclusions have limits. All repairs use the reference labels, so they show what would be gained if the errors were known, not what a method can achieve. The mechanism is specific to learners whose training weights depend on the class proportions and on their recent predictions, as in OOB and ORB. The restored false negatives and some reference labels need imputed arrival times.

These results led to the three requirements on which the design of NA-ORB is based (Section 5.12).

## 7.4 Answer to RQ4 {#sec:disc-rq4}

RQ4 asked whether an online learner can be modified so that it loses less performance when it is trained on SZZ labels, without access to clean labels and without losing performance when the labels are clean.

On the projects studied, the answer is yes for the performance on noisy labels, and only in part for the claim that the gain comes from handling the noise. NA-ORB is better than the tuned published ORB on the SZZ labels in both MCC and G-mean (in 17 and 16 of the 18 projects), for each of the six variants, at the authors' settings of ORB, and on the authors' own datasets, and it is better on clean labels as well. Confidence-scaled oversampling (CSO), the part that responds to the labels, adds a small gain in MCC on SZZ labels (0.007) that is about twice as large as on clean labels, and under injected noise that consists mainly of wrong defect labels or of symmetric flips it helps at every dose.

Several points must be stated.

- *Most of the gain over ORB is not specific to noise.* The log transform of the change metrics gives the largest part of the improvement and helps on clean labels as much as on SZZ labels; under injected noise its gain shrinks as the noise grows.

- *CSO acts on the cheaper error.* It lowers the weight of wrong defect labels but cannot supply missing ones, which are the costly error for this learner; under FN-heavy noise it adds nothing.

- *The wrong SZZ labels cannot be recognised individually.* They look like correct ones in every property examined (AUC at most 0.60), which limits any method that tries to find and down-weight them. The noise harms an online learner mainly through variance.

- *The development projects were few.* Three projects are a weak basis for selecting a model.

- *The test projects were not new.* The 18 test projects had also been used in earlier parts of this thesis. The settings were selected only on the tuning projects, but no further projects with reference labels are available.

- *The model is still weak in absolute terms*, with a mean MCC of 0.087 on SZZ labels.

The development also gives results of its own. The rescue of clean-labelled commits and a limit on the training weight did not help on the published learner; removing or down-weighting defect labels with a fixed limit lowers the recall of the defect class; and label quality still matters under NA-ORB, which reaches 0.125 MCC with the reference labels against at most 0.107 with any SZZ variant. A part of the model whose gain comes clearly from the treatment of the noise is the subject of the next stage (Section 8.2).

## 7.5 Threats to Validity {#sec:threats}

### 7.5.1 Construct validity

The most important threat concerns the reference labels. They were obtained by applying blame to manually validated bug-fixing lines and are not a manual judgement about each commit. Errors of the blame step are shared by the reference labels and the SZZ labels and are not detected. The measured noise is therefore a lower bound. In addition, the set of bug-fixing commits given to the SZZ variants was taken from the FIX metric of the dataset and may not be identical to the set from which the reference labels were derived. A part of the disagreement between SZZ and the reference, in particular a part of the false negatives of B-SZZ, may be due to this difference and not to the algorithm.

A second threat concerns the arrival times of the labels. The dataset does not provide the link between a defect-introducing commit and its fix, so the arrival times of the reference labels were taken from the SZZ mappings. For 32.2% of the reference defect-introducing commits no arrival time is available. The check with imputed arrival times (Section 6.2.4) did not change the conclusions, but the arrival times that are available may themselves contain errors. All results of the prequential setting are affected by this.

A third point is the summary of the prequential measures. Neither the terminal nor the time-averaged value is an established standard for MCC. Both were reported, and the conclusions were checked for different fading factors. The check on the datasets of Cabral et al. uses their SZZ labels for scoring, because no reference labels exist for them, so it measures agreement with SZZ and not with the true defects.

### 7.5.2 Internal validity

The batch models are implementations configured for this work. The random forest model follows the design of JITLine but uses only the change metrics. ORB is the compiled release of its authors, run unchanged through an adapter that delivers the labels; the adapter bypasses only the release's own waiting queue, so that a label is not delayed twice. Run with its authors' own evaluation program and settings on their datasets, the release gives G-mean values about 0.02 below those reported in their paper on nine of ten datasets, with the same ordering of the datasets; the cause could not be established from the published material. NA-ORB is a subclass of the release that gives exactly the release's predictions when its parts are switched off, which was checked on every stream.

The hyperparameters of the batch models were not tuned for each label source. The settings of ORB (tuned) and of NA-ORB were chosen on three projects that were not used for reporting. Three projects are a weak basis for such choices. To reduce the risk of errors in the data processing, the consistency of the labels used for training with the labels analysed in the first study is checked automatically before the experiments are run.

### 7.5.3 External validity

The study uses 21 projects that are all written in Java and belong to the Apache Software Foundation, sixteen of them to the Apache Commons family. The results may not hold for projects in other languages, for industrial projects or for much larger projects. The restriction to this dataset is due to the need for reference labels at the level of commits, which are not available for other JIT-SDP datasets. The dataset excludes changes that only delete code, so defects introduced in this way are not covered. Only the fourteen change metrics were used as features.

The mechanism identified for RQ3 (Section 6.3) concerns learners whose training weights depend on the class proportions and their recent predictions. NA-ORB was tested on 18 projects that had been used earlier in this work, although its settings were selected elsewhere; its performance on new projects with reference labels is not known.

### 7.5.4 Conclusion validity

The statistical unit is the project, and there are 21 projects, or 18 for RQ4. Differences below about 0.03 MCC cannot be detected reliably with this number. Non-significant results in this report should therefore not be read as evidence that there is no effect, except where a test of equivalence was made.

The analyses for RQ1 to RQ3 were exploratory. The comparisons and their grouping into families were decided while the results were examined. To account for this, the correction for multiple comparisons was applied over all tests of each study, and the main conclusions rest on the results that remain significant after this correction. The test of NA-ORB was fixed before it was run, and the analyses decided afterwards, including the separation of its two parts, are reported as exploratory. The gain of CSO in MCC on real SZZ labels (0.007) is below the size that 18 projects can detect reliably. All means are unweighted over the projects, which differ in size. The check without the small projects showed that the main results of the impact analysis (Section 6.2.8) do not depend on them.

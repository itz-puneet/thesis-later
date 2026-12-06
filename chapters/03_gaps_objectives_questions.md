# Chapter 3: Research Gaps, Objectives and Research Questions {#ch:gaps}

This chapter states the research gaps that were identified from the literature reviewed in Chapter 2. Based on these gaps, the objectives of the thesis are formulated, and the research questions that follow from them are stated. For each research question, the chapter in which it is answered is indicated.

## 3.1 Research Gaps

The following gaps were identified.

**Gap 1: The noise of SZZ labels has not been measured over complete project histories.** The existing evaluations of SZZ either use indirect criteria \[8\] or check the algorithm on a sample of bug-fixing commits for which the introducing commit is known \[9, 20\]. These evaluations tell how often SZZ finds the right commit for a given fix. They do not tell how many of the commits in the history of a project receive a wrong label, which is the quantity that matters for a JIT-SDP model, because the model is trained on all commits. In particular, the rate of false positives among the clean commits and the rate of false negatives among the defect-introducing commits have not been reported separately for the different variants.

**Gap 2: Models are tested against the same labels on which they are trained.** In the JIT-SDP literature the test labels come from the same SZZ implementation as the training labels. The study that is closest to the present work \[29\] used one SZZ variant as the reference for the others. Hence it is not known how well a model that was trained on SZZ labels predicts labels that were obtained independently of the SZZ variant used for training.

**Gap 3: The effect of label noise has not been separated from the effect of the evaluation procedure.** It is known that random cross-validation gives optimistic results for time-ordered data \[10, 11\], and it is known that SZZ labels contain errors. These two factors are present together in most published results, and their individual contributions have not been measured in a common experimental design.

**Gap 4: Label noise has not been studied under verification latency.** The studies on online JIT-SDP \[12, 31\] model the delay of the labels but assume that the labels which finally arrive are correct. The studies on label noise use batch evaluation \[27, 29\]. The loss caused by SZZ noise for an online learner that receives delayed labels is therefore not known.

**Gap 5: The way in which SZZ noise affects an online learner is not understood, and no remedy designed for this setting exists.** Online learners for imbalanced streams oversample the minority class according to the number of positive labels they observe (Section 2.6), without regard to their correctness. Whether false positives or false negatives are more harmful for such learners is not known. The existing methods for learning with noisy labels assume a batch setting and stable labels \[40, 42\] and cannot be applied directly to a stream with delayed labels.

## 3.2 Objectives

Based on these gaps, the main objectives of the thesis are as follows.

1.  To quantify the label noise introduced by SZZ and its variants, by comparing their labels with independently obtained reference labels over complete project histories.

2.  To measure the effect of this noise on JIT-SDP models under a realistic evaluation, in which the order of the commits and the delay of the labels are respected, and to separate it from the effect of the evaluation procedure.

3.  To identify how the noise affects an online learner, and to develop a noise-aware online learning approach that reduces its effect.

All three objectives are addressed in this report. Objectives 1 and 2 are covered by RQ1 and RQ2, and Objective 3 by RQ3 and RQ4. The results for all four questions are given in Chapter 6 and discussed in Chapter 7.

## 3.3 Research Questions

To meet these objectives, the thesis addresses the following research questions.

**RQ1: How much do the labels of different SZZ variants disagree with one another and with independently obtained reference labels, and what type of error does each variant make?** This question belongs to Objective 1 and corresponds to Gap 1. To answer it, the labels of six SZZ variants are compared with reference labels on the same set of commits, and the false positive and false negative rates of each variant are estimated. Its results are given in Section 6.1.

**RQ2: How does the choice of the label source affect the measured performance of JIT-SDP models under different evaluation settings?** This question belongs to Objective 2 and corresponds to Gaps 2, 3 and 4. To answer it, models are trained on the reference labels and on the labels of each SZZ variant, and are evaluated with random cross-validation, with a chronological split and with prequential evaluation under verification latency. The predictions are scored against the reference labels and, for comparison, against the training labels. Its results are given in Section 6.2.

**RQ3: Through which mechanism does label noise reduce the performance of an online learner, and which of the two types of error is responsible?** This question belongs to Objective 3 and corresponds to the first part of Gap 5. To answer it, the labels on which an online learner is trained are changed in a controlled way, one type of error at a time, and the internal state of the learner is recorded. Its results are given in Section 6.3.

**RQ4: Can an online learner be modified so that it loses less performance when it is trained on SZZ labels, without access to clean labels and without losing performance when the labels are clean?** This question also belongs to Objective 3 and corresponds to the second part of Gap 5. To answer it, modifications of the online learner are designed from the findings for RQ3, tuned on three projects and tested on the remaining eighteen. Its results are given in Section 6.4.

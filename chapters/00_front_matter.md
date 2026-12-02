# Label Noise in Just-In-Time Software Defect Prediction

M.Tech thesis draft. Puneet Deshwani (2025MCS013), supervised by Dr. Santosh Singh Rathore, Department of Computer Science and Engineering, ABV-IIITM Gwalior.

This draft is generated from the report in `MTP 2/report/` by `scripts/report_to_chapters.py`.

## Abstract

Just-in-time software defect prediction (JIT-SDP) aims to identify defect-introducing commits at the time they are submitted, so that review and testing effort can be directed to the changes that are most likely to be faulty. The models used for this task are trained on historical commits whose labels are almost always produced by the SZZ algorithm. SZZ starts from a bug-fixing commit and traces the modified lines back through the version history to find the commits that introduced the defect. This procedure is known to make mistakes, mainly because bug-fixing commits often contain changes that are unrelated to the fix. Since the same SZZ labels are generally used for training and for testing, the effect of these mistakes is not visible in the usual experimental setup.

The aim of this thesis is to measure how the label noise introduced by SZZ affects JIT-SDP models when they are evaluated under realistic conditions, to find out how the noise acts on an online learner, and to reduce its effect. This report presents all the experimental work carried out after the first stage of the thesis, and it answers all four research questions. The study uses the JIT-Defects4J dataset, which contains 27,319 commits from 21 Apache Java projects together with reference labels derived from manually validated bug-fixing lines. These reference labels are used to assess both the SZZ labels and the predictions of the models.

In the first part of the work, six variants of SZZ are executed on all projects and their labels are compared with the reference labels. It is observed that the precision of the variants lies between 18.3% and 27.2%, that the two types of labelling error differ widely between the variants (false-alarm rates of 6.7% to 26.3% and miss rates of 35.9% to 73.3%), and that the variants agree much more with each other than with the reference labels. In the second part, three prediction models are trained on seven label sets and evaluated under four evaluation settings, which results in 16,380 experimental runs. The results show that random $k$-fold cross-validation raises the MCC of a random forest model by 0.137 compared with a chronological split, and that scoring a model against its own training labels raises it further by 0.230. When an online learner is evaluated on a commit stream with delayed labels, the model trained on the reference labels performs better than the models trained on four of the SZZ variants, by 0.054 to 0.062 MCC, whereas B-SZZ labels cost nothing.

In the third part, the cause of this loss is examined with the online learner ORB in the implementation published by its authors. ORB weights each defect label according to how many such labels it receives and not according to whether they are correct. For this learner the loss of genuine defect labels is the costly error: noise that consists mainly of missed defects reduces the MCC four to six times as fast as noise that consists mainly of false positives, and removing the false positives of B-SZZ with the help of the reference labels does not raise the MCC. In the fourth part, a noise-aware version of ORB (NA-ORB) is developed on top of the published learner. A first version gave the learner log-transformed change metrics and lowered the training weight of labels that the model supports less than usual; it was better than ORB, but most of its gain came from the log transform, which helps on clean labels as much as on SZZ labels. An analysis of how the noise reaches the learner shows that the wrong SZZ labels cannot be told apart from the correct ones (AUC at most 0.60), and that the noise harms an online learner mainly by adding variance, which averaging over many labels removes. NA-ORB therefore smooths each label with the labels of the 30 most similar recent commits, with a strength equal to the estimated noise share of the label source, so that clean labels are used as given. In a test whose hypotheses were fixed before it was run, NA-ORB is better than ORB tuned to this data on SZZ labels in both MCC (0.095 against 0.028) and G-mean (0.508 against 0.419). Its noise-handling part raises the G-mean over the same learner without it by 0.026, but its gain in MCC on the real SZZ labels (0.009) is not significant; under injected random noise it improves both measures at every noise level. The remaining work is described at the end of the report.

**Keywords:** just-in-time software defect prediction, SZZ algorithm, label noise, verification latency, online learning, class imbalance, noise-aware learning

## Abbreviations

| Abbreviation | Meaning |
|---|---|
| AG-SZZ | Annotation Graph SZZ |
| AUC | Area Under the ROC Curve |
| B-SZZ | Basic SZZ (the original algorithm) |
| CI | Confidence Interval |
| FN, FP | False Negative, False Positive |
| HL | Hodges--Lehmann estimate |
| JIT-SDP | Just-In-Time Software Defect Prediction |
| L-SZZ | Largest SZZ |
| MA-SZZ | Meta-change Aware SZZ |
| MCC | Matthews Correlation Coefficient |
| NA-ORB | Noise-Aware ORB (the model proposed in this work) |
| ORB-L | ORB with log-transformed change metrics |
| OOB | Oversampling Online Bagging |
| ORB | Oversampling Rate Boosting |
| R-SZZ | Recent SZZ |
| RA-SZZ | Refactoring Aware SZZ |
| SMOTE | Synthetic Minority Oversampling Technique |
| SZZ | Śliwerski--Zimmermann--Zeller algorithm |
| TN, TP | True Negative, True Positive |
| TOST | Two One-Sided Tests (test of equivalence) |

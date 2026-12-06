# Label Noise in Just-In-Time Software Defect Prediction

M.Tech thesis draft. Puneet Deshwani (2025MCS013), supervised by Dr. Santosh Singh Rathore, Department of Computer Science and Engineering, ABV-IIITM Gwalior.

This draft is generated from the report in `MTP 2/report/` by `scripts/report_to_chapters.py`.

## Abstract

Just-in-time software defect prediction (JIT-SDP) aims to identify defect-introducing commits at the time they are submitted. Its models are trained on commits labelled by the SZZ algorithm, which traces the lines modified by a bug fix back to the commits that introduced them. SZZ is known to make mistakes, but since the same labels are generally used for training and testing, their effect is not visible in the usual experimental setup. The aim of this thesis is to measure the label noise introduced by SZZ and its effect on JIT-SDP models under realistic evaluation, to find out how the noise acts on an online learner, and to reduce its effect. The study uses the JIT-Defects4J dataset of 27,319 commits from 21 Apache Java projects, whose reference labels are derived from manually validated bug-fixing lines.

Six variants of SZZ are run on all projects. Their precision against the reference labels lies between 18.3% and 27.2% and their miss rates between 35.9% and 73.3%. In 16,380 runs of three prediction models, random $k$-fold cross-validation raises the MCC of a random forest by 0.137 compared with a chronological split, and scoring the model against its own training labels raises it by a further 0.230. On a commit stream with delayed labels, an online learner trained on the reference labels is better than one trained on four of the SZZ variants by 0.054 to 0.062 MCC, whereas B-SZZ labels cost nothing. The published implementation of this learner, ORB, weights defect labels by their number and not by their correctness, and for it the missed defects are the costly error: noise made mainly of missed defects reduces the MCC four to six times as fast as noise made mainly of false positives. A noise-aware version, NA-ORB, gives the learner log-transformed change metrics and scales down the oversampling of labels that the model supports less than usual. In a test whose hypotheses were fixed in advance, NA-ORB is better than ORB tuned to this data on SZZ labels in both MCC (0.087 against 0.028) and G-mean (0.479 against 0.419). Most of this gain comes from the log transform, which also helps on clean labels; this confidence-scaled oversampling adds a small gain (0.007 MCC) that is about twice as large on SZZ labels. Wrong SZZ labels cannot be recognised individually (AUC at most 0.60), and the noise harms the learner mainly by adding variance.

**Keywords:** just-in-time software defect prediction, SZZ algorithm, label noise, verification latency, online learning, class imbalance, noise-aware learning

## Abbreviations

| Abbreviation | Meaning |
|---|---|
| AG-SZZ | Annotation Graph SZZ |
| AUC | Area Under the ROC Curve |
| B-SZZ | Basic SZZ (the original algorithm) |
| CI | Confidence Interval |
| CSO | Confidence-Scaled Oversampling (part of NA-ORB) |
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

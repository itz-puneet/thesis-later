# Chapter 1: Introduction {#ch:intro}

This chapter gives the background of the work. It introduces just-in-time software defect prediction, explains how the training labels for this task are obtained, and describes the issues that motivated the present study. The problem statement is given at the end of the chapter.

## 1.1 Background

Software systems are changed continuously during their lifetime, and some of these changes introduce defects. A defect that is found during code review can usually be corrected quickly by the developer who wrote the code. If the same defect is found after release, it has to be reported, reproduced, assigned and fixed, and it may already have affected the users of the system. For this reason, software quality assurance activities such as code review and testing try to find defects as early as possible. These activities need time and people, and in most projects it is not possible to review and test every part of the code with the same care.

Software defect prediction was proposed to help in this situation. A defect prediction model learns from the history of a project which parts of the code are likely to be defective, so that the available effort can be spent on those parts first \[1, 2\]. Most of the early work predicts defects at the level of files, classes or modules, and the prediction is generally made for a release of the software. Such models are useful for planning, but they have some practical limitations. A file that is predicted as defect-prone may be large, so the developer still has to find the faulty part. The prediction is made late in the development cycle, when the changes that caused the problem are no longer fresh in the mind of the developer. It is also not always clear who should inspect a file that has been modified by many developers \[3\].

*Just-in-time software defect prediction* (JIT-SDP) addresses these limitations by making the prediction for each code change (commit) instead of each file. When a developer submits a commit, the model estimates whether this commit is likely to introduce a defect. The prediction is available immediately, it concerns a small amount of code, and it can be assigned to the author of the commit. The idea goes back to the work of Mockus and Weiss \[4\] and Kim et al. \[5\], and the formulation that is commonly used today was given by Kamei et al. \[3\]. Figure 1.1 shows the general workflow. The past commits of a project are described by a set of change metrics and are labelled as clean or defect-introducing. A classifier is trained on these commits and is then applied to every new commit.

![Figure 1.1: General workflow of just-in-time software defect prediction.](fig_tikz_workflow.png){#fig:workflow}

Three characteristics of this task are important for the present work. First, commits arrive one after another in time, so the data form a stream and the model is always used on commits that are newer than the ones it was trained on. Second, only a small fraction of the commits introduce defects. In the dataset used in this work the fraction is 8.54%, which means that the data are highly imbalanced. Third, the label of a commit is not known when the commit is made. It becomes known only later, when the defect is noticed and fixed, and for a clean commit it is never confirmed at all.

## 1.2 Labelling of Commits and the SZZ Algorithm

To train a JIT-SDP model, every past commit needs a label that says whether it introduced a defect. Software repositories do not store this information. What can be found in a repository and its issue tracker is the set of commits that *fixed* defects, because developers normally mention the bug report in the commit message. The commits that *introduced* the defects have to be inferred from these bug-fixing commits.

The standard method for this inference is the SZZ algorithm, proposed by Śliwerski, Zimmermann and Zeller \[6\]. The algorithm takes a bug-fixing commit and looks at the lines that were deleted or modified by it. For each of these lines it uses the annotation facility of the version control system (`git blame`) to find the earlier commit in which the line was last changed. These earlier commits are labelled as defect-introducing. All commits that are never reached in this way are treated as clean.

Figure 1.2 illustrates the procedure with a small example. Commit $c_2$ adds a faulty line. The fault is corrected later in the bug-fixing commit $c_5$. When SZZ traces the corrected line back, it reaches $c_2$, which is the right answer. However, the developer of $c_5$ has also edited another line that had nothing to do with the bug, for example to improve the formatting. This line was last changed in $c_3$, so SZZ labels $c_3$ as defect-introducing as well, although it is clean.

![Figure 1.2: Example of how SZZ identifies defect-introducing commits and how a change that is unrelated to the fix leads to a wrong label.](fig_tikz_szzexample.png){#fig:szzexample}

A bug-fixing commit that contains such unrelated modifications is called a *tangled* commit. Tangled commits are common. Herbold et al. \[7\] manually examined a large number of bug-fixing commits and found that only 17% to 32% of the changed lines in them actually contribute to the bug fix. The remaining lines are changes to tests, documentation, formatting, refactoring and other modifications. Several improved versions of SZZ have been proposed to remove such lines before the blame step, and they are reviewed in Chapter 2. It is important to note that all of them still *estimate* the label. None of the labels used in JIT-SDP studies is directly observed.

## 1.3 Motivation

The motivation for this work comes from four issues in the way JIT-SDP models are currently built and evaluated.

**Noise in the SZZ labels.** Since the labels are produced by a heuristic, some clean commits are labelled as defect-introducing (false positives) and some defect-introducing commits are labelled as clean (false negatives). A model trained on such labels learns partly from wrong examples. Earlier studies have evaluated the accuracy of SZZ on small manually checked samples \[8, 9\], but the amount and the type of noise over the complete history of a project, which is what a JIT-SDP model is trained on, has received less attention.

**Evaluation against the same noisy labels.** In nearly all JIT-SDP studies the test set is labelled by the same SZZ implementation as the training set. A model is therefore rewarded when it predicts what SZZ would say, including the cases where SZZ is wrong. The reported performance then measures how well the model reproduces the labelling heuristic, which is not the same as how well it finds real defects. The difference between the two can only be measured if labels from an independent source are available for testing.

**Evaluation that ignores time.** Many studies evaluate their models with random $k$-fold cross-validation. On commit data this means that the model may be trained on commits that were made after the commits on which it is tested. Such a setting cannot occur in practice, and it has been shown for defect prediction in general that it gives optimistic results \[10, 11\].

**Delay in the arrival of labels.** Even when the commits are split by time, it is normally assumed that the label of every training commit is known at training time. In reality a defect-introducing commit is recognised only when its defect is fixed, which may happen months or years later. Cabral et al. \[12\] called this delay *verification latency*. During the delay the commit is treated as clean, so a model that is updated continuously receives a wrong label first and the correct label later. In the dataset used here the median delay is 113 days, and more than half of the defect labels arrive later than 90 days after the commit.

These four issues are related. The first one is about the quality of the training data, and the other three are about the realism of the evaluation. A study that wants to know how much the label noise matters in practice has to control all of them at the same time.

## 1.4 Problem Statement

JIT-SDP models are trained and evaluated on labels generated by the SZZ algorithm, and the evaluation is often carried out without respecting the order of commits and the delay with which labels become available. As a result, it is not known how much the errors made by SZZ reduce the ability of a model to identify real defect-introducing commits when the model is used in a realistic setting, and it is not possible to say how much of the performance reported in the literature is due to the model and how much is due to the way it was evaluated.

The problem addressed in this thesis is therefore to quantify the label noise introduced by SZZ and its variants, to measure the effect of this noise on JIT-SDP models under an evaluation that respects time order and verification latency, and, in the later part of the thesis, to understand how the noise affects an online learner and how its effect can be reduced.

The thesis work is divided into four stages. The first stage consisted of the literature survey, the formulation of the objectives and research questions, the selection of the dataset and the proposed methodology. This report presents all the experimental work carried out after the first stage. The quality of the labels produced by six SZZ variants is analysed, the effect of these labels on JIT-SDP models is measured, the way in which the noise affects an online learner is identified, and a noise-aware online learner is developed and evaluated. All four research questions are therefore answered in this report.

## 1.5 Contributions

The main contributions of the work reported here are the following.

1.  A measurement of the label noise of six SZZ variants over the complete histories of 21 projects, against reference labels that do not come from SZZ. The false positive and false negative rates are reported separately for each variant (Section 6.1).

2.  A common experimental design that separates the effect of the label noise from the effect of the evaluation procedure, with 16,380 evaluation runs. It shows how much random cross-validation and scoring against the training labels raise the measured performance, and how much SZZ labels cost an online learner under verification latency (Section 6.2).

3.  An explanation of how the noise acts on an online learner, obtained by correcting one type of error at a time and by injecting noise at controlled levels. The learner weights defect labels by their number and not by their correctness, and for the published ORB the loss of genuine defect labels is the costly error (Section 6.3).

4.  An analysis of how the noise reaches an online learner: the wrong SZZ labels cannot be recognised individually, and the noise acts mainly by adding variance, which averaging over many labels removes (Section 6.4.5).

5.  A noise-aware online learner, NA-ORB, built on the published ORB with log-transformed change metrics and confidence-scaled oversampling (CSO), which scales the training weight of each label by the model's confidence in it. In a test whose hypotheses were fixed in advance it is better than ORB on SZZ labels in both MCC and G-mean, and also on clean labels. Most of the gain comes from the log transform; CSO adds a small gain that is larger on noisy labels than on clean ones (Section 6.4).

## 1.6 Organisation of the Report

The rest of the report is organised as follows. Chapter 2 reviews the literature on defect prediction, the SZZ algorithm, label noise and online learning. Chapter 3 identifies the research gaps and states the objectives and the research questions. Chapter 4 describes the dataset and how the SZZ labels and the arrival times of the labels were obtained. Chapter 5 describes the methodology of the four studies. Chapter 6 presents their results, and Chapter 7 answers the research questions and discusses the threats to validity. Chapter 8 concludes the report and describes the remaining work.

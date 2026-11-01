# Presentation script for the first-stage deck

Deck: `mtp1_presentation.pptx` (16 slides). The script has about 1440 spoken words, which is about 10 minutes 15 seconds at a steady pace of 140 words per minute.

The time is weighted towards three slides: Motivation (why the problem matters), Research Gaps (what is missing) and Objectives (what the thesis contributes). Together they take about 3 minutes 50 seconds. The related-work and reference slides are kept short.

Text in square brackets is a cue for you and is not meant to be spoken.

---

## Slide 1: Title (0:15)

Good morning, everyone. I am Puneet Deshwani, working under the supervision of Dr. Santosh Singh Rathore. My thesis is on label noise in just-in-time software defect prediction. Today I will present the work of the first stage.

## Slide 2: Contents (0:10)

I will first explain the problem and why it matters, and then the related work, the gaps, my objectives, the dataset and the proposed methodology.

## Slide 3: Overview (0:50)

Just-in-time software defect prediction, or JIT-SDP, predicts whether a commit is likely to introduce a defect at the time it is submitted, so that review and testing effort can go to the risky commits.

To train such a model we need past commits with a label, clean or defect-introducing. This label is not recorded in the repository. It is inferred by the SZZ algorithm, which traces the lines changed in a bug-fixing commit back to the commits that last modified them.

The weak point is that bug-fixing commits often contain unrelated changes. Herbold and others found that only 17 to 32 percent of the changed lines contribute to the fix. So SZZ can blame commits that did nothing wrong.

## Slide 4: Overview, figures (0:35)

[Point to the left figure.] This is the workflow. Past commits are labelled by SZZ, a classifier is trained on them, and every new commit gets a prediction. Everything depends on those labels.

[Point to the right figure.] This is how a wrong label is produced. Commit c5 fixes a bug, and in the same commit it also edits an unrelated line. Blame on the corrected line leads to c2, which really added the fault. Blame on the unrelated line leads to c3, which is innocent, but it is also labelled as defect-introducing.

## Slide 5: Motivation (1:30)

This slide is the reason why I think the problem is important. There are three weaknesses in the way JIT-SDP models are normally evaluated, and they occur together.

First, the model is trained on SZZ labels and is also tested on SZZ labels. If SZZ is wrong, the model is rewarded for repeating the same mistake. So the reported performance tells us how well the model imitates SZZ, and not how well it finds real defects. The error stays invisible.

Second, random k-fold cross-validation is still widely used. On commit data the model then learns from commits that are newer than the ones it is tested on, which cannot happen in practice.

Third, the label arrives late. We learn that a commit was defective only when somebody fixes it, and that can take months or years. Until then the commit looks clean.

Taken together, the published performance values do not tell a practitioner what to expect when the model is deployed. Nobody can say how much SZZ label noise costs a model that is evaluated realistically. And since almost every JIT-SDP study relies on SZZ labels, this is not a question about one model. It concerns how far we can trust the results of the whole area.

## Slide 6: Related Works 1 (0:35)

I will point out only the rows that matter most. SZZ was proposed in 2005, and several refined variants followed. Rosa and others compared them with an oracle built from the developers' own statements, and even the best variant reached a precision of only about 66 percent.

The study closest to mine is by Fan and others. They examined how mislabelled changes affect JIT-SDP, but they took one SZZ variant, RA-SZZ, as the ground truth. So their reference is itself an output of SZZ.

## Slide 7: Related Works 2 (0:25)

This table is about the models and their evaluation. Kamei and others defined the fourteen change metrics that I will use as features. Cabral and others introduced online JIT-SDP with delayed labels and proposed the ORB learner, but they assume that the labels that finally arrive are correct. The last row is the JIT-Defects4J dataset, which I will use.

## Slide 8: Research Gaps (1:00)

From this review I identified five gaps.

One. The noise of SZZ has been measured on samples of bug-fixing commits, but not over the complete history of a project, which is what a model is trained on.

Two. Models are tested against the same labels on which they are trained.

Three. In published results the effect of label noise and the effect of the evaluation procedure are mixed together.

Four. Label noise has been studied in batch settings, and verification latency with labels that are assumed to be correct. The two have not been studied together.

Five. It is not understood how SZZ noise harms an online learner, and no remedy exists for that setting.

So each topic has been studied on its own. What is missing is one study that controls all of them together. That is the place of this thesis.

## Slide 9: Objectives (1:20)

These gaps lead to three objectives. They also describe what the thesis will contribute.

The first objective is to quantify the label noise of SZZ and its variants, by comparing their labels with independent reference labels over complete project histories. The contribution is a false-alarm rate and a miss rate for each of six variants, measured on the same commits.

The second objective is to measure the effect of this noise on JIT-SDP models under a realistic evaluation, where the commit order and the label delay are respected, and to separate it from the effect of the evaluation procedure. The contribution is that the predictions are scored against labels that do not come from the SZZ variants. To the best of my knowledge, the loss caused by the labels and the overestimation caused by the evaluation have not been reported as separate quantities before.

The third objective is to identify how the noise harms an online learner, and to develop a noise-aware online learner that reduces the harm. So the thesis will not stop at measuring the problem. It will also propose a remedy.

## Slide 10: Research Questions (0:20)

The objectives are refined into four research questions. RQ1 is about the errors of the SZZ variants, and RQ2 is about their effect on the measured performance. Both belong to MTP 2. RQ3 is about the mechanism of the harm, in MTP 3, and RQ4 is about the remedy, in MTP 4.

## Slide 11: Dataset (0:45)

The whole study depends on labels that do not come from the SZZ variants I want to assess. That is why I selected JIT-Defects4J.

It has 27,319 commits from 21 Apache Java projects, and about 8.5 percent of them are defect-introducing. The important property is how the reference labels were built. The bug-fixing lines were validated manually by at least three of four annotators, and only the validated lines were traced back. So the unrelated changes that mislead SZZ were removed by people.

The SZZ labels and the label arrival times are not in the dataset. I will add them in MTP 2.

## Slide 12: Proposed Methodology, plan (0:35)

This is the plan of the work. In the first study I will run six SZZ variants on the repositories and compare their labels with the reference. This answers RQ1.

In the second study I will train prediction models on each label set and score their predictions against the reference labels. This answers RQ2.

The measured error rates then feed the controlled noise experiments of MTP 3, and those findings feed the noise-aware learner of MTP 4.

## Slide 13: Proposed Methodology, details (0:40)

In more detail. The six variants will be run with PySZZ, a published implementation, on the same 5,453 bug-fixing commits, so that any difference comes from the variants alone.

I will use three models of different complexity: LApredict, a random forest that follows JITLine, and ORB, an online ensemble.

Each model will be scored twice: against the reference labels, and against its own training labels as in the literature. The difference shows how much the usual practice overestimates. The comparisons will be tested over the 21 projects with the Wilcoxon signed-rank test.

## Slide 14: Evaluation Settings (0:35)

These are the evaluation settings, from the least to the most realistic. In (a), random k-fold, training and test commits are mixed in time. In (b), the model is trained on the first half and tested on the second. In (c), each commit is predicted first, and its label reaches the model only later, as it would in practice.

Because the same models and labels go through all the settings, the effect of the evaluation can be separated from the effect of the labels.

## Slides 15 and 16: References and closing (0:40)

[Show both reference slides briefly, then speak over the last one.]

To conclude. Almost all JIT-SDP research stands on SZZ labels, and what these labels cost a realistically evaluated model has not been measured. In the first stage I identified this gap, set the objectives, selected the dataset and designed the methodology. The thesis is expected to contribute three things: a measurement of how noisy SZZ labels are, a measurement of what this noise costs in practice, separated from the effects of the evaluation, and an online learner that tolerates the noise.

Thank you. I will be happy to take your questions.

---

## If you are running short of time

- Slides 6 and 7: say only the sentences about Fan and about Cabral. These are the two studies that the thesis builds on and differs from.
- Slide 13: skip the last sentence about the statistical test.
- Slide 14: say only the last sentence.
- Do not shorten slides 5, 8 and 9. They carry the argument for importance and contribution.

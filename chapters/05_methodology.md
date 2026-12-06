# Chapter 5: Methodology {#ch:method}

This chapter describes the methodology of the work. It begins with an overview of the approach. It then explains how the quality of the SZZ labels is analysed, describes the prediction models, the evaluation settings and the simulation of verification latency, and gives the performance measures and the statistical analysis. These parts are used by all the studies. The chapter then describes the additional analyses and the experimental setup of the impact analysis, the experiments on the mechanism of the noise effect (RQ3) and the design of the noise-aware online learner (RQ4).

## 5.1 Overview of the Approach

Figure 5.1 shows the overall structure of the work. It consists of four studies that build on each other.

In the first study, the *label quality analysis*, six SZZ variants are executed on the repositories of the 21 projects. Their labels are compared with the reference labels of the dataset. The result is a description of the errors of each variant, in particular its false positive and false negative rates, and a set of SZZ labels for every commit. This study answers RQ1.

In the second study, the *impact analysis*, prediction models are trained on the reference labels and on each of the six SZZ label sets. The models are evaluated in four evaluation settings, and their predictions are scored against the reference labels. This shows how much performance is lost when a model is trained on SZZ labels, and how much the evaluation setting itself changes the measured performance. This study answers RQ2.

In the third study, the *mechanism analysis*, the online learner ORB is trained on labels that are changed in a controlled way. The B-SZZ labels are corrected with the help of the reference labels, one type of error at a time, and noise is injected into the reference labels at the rates measured in the first study. The internal state of the learner is recorded during training. This study answers RQ3.

In the fourth study, the *noise-aware learner*, ORB is modified on the basis of the findings of the third study, so that it is less affected by the label noise without having access to the reference labels of the project on which it learns. The modifications are tuned on three projects and tested on the other eighteen, and the hypotheses of the test are fixed before it is run. This study answers RQ4.

The reference labels have several roles in this design. In the first study they are the standard against which the SZZ labels are assessed. In all later studies they are the standard against which the predictions are scored, and they also provide the best available training labels, which serve as a baseline for the SZZ-trained models. In the third study they are also used to correct the SZZ labels. The noise-aware learner of the fourth study never sees them during training, except in the condition in which it is trained on them; it only uses the noise rates of each label source, estimated once on the three tuning projects.

![Figure 5.1: Overview of the work, with the research question answered by each study and the section in which its results are reported.](fig_tikz_approach.png){#fig:approach}

## 5.2 Analysis of Label Quality {#sec:quality-method}

### 5.2.1 Comparison with the reference labels

For each variant, the SZZ label of every commit is compared with its reference label. The four possible outcomes are shown in Table 5.1. A commit that is flagged by the variant and is defect-introducing according to the reference is a true positive (TP). A commit that is flagged by the variant but is clean according to the reference is a false positive (FP). A commit that is not flagged but is defect-introducing according to the reference is a false negative (FN), and a commit that is clean according to both is a true negative (TN).

::: {#tab:confusion}
+:-------------------+:------------------:+:--------:+
|                    | Reference label               |
+--------------------+--------------------+----------+
| SZZ label          | Defect-introducing | Clean    |
+--------------------+--------------------+----------+
| Defect-introducing | TP                 | FP       |
+--------------------+--------------------+----------+
| Clean              | FN                 | TN       |
+--------------------+--------------------+----------+

: Table 5.1: Outcomes of comparing an SZZ label with the reference label.
:::

From these counts the following measures are computed: $$\begin{aligned}
\text{Precision} &= \frac{TP}{TP+FP}, &
\text{Recall} &= \frac{TP}{TP+FN}, &
F_1 &= \frac{2\cdot\text{Precision}\cdot\text{Recall}}{\text{Precision}+\text{Recall}}.
\end{aligned}$$ Precision is the fraction of the commits flagged by the variant that are defect-introducing according to the reference. Recall is the fraction of the reference defect-introducing commits that the variant finds. In addition, MCC and Cohen's $\kappa$ between the SZZ labels and the reference labels are reported. Both are defined in Section 5.7.

### 5.2.2 Noise rates

For the study of label noise it is useful to describe a variant by the probability with which it changes a reference label. Two rates are defined: $$
\rho_0 = \frac{FP}{FP+TN}, \qquad \rho_1 = \frac{FN}{FN+TP}. \qquad(5.2)
$$ The rate $\rho_0$ is the fraction of the clean commits that the variant labels as defect-introducing. It is called the false-alarm rate in this report. The rate $\rho_1$ is the fraction of the defect-introducing commits that the variant labels as clean. It is called the miss rate and equals one minus the recall. A noise process that is described by these two rates is known as class-conditional noise \[40\]. If both rates were equal, the noise would be symmetric. Describing each variant by the pair $(\rho_0,\rho_1)$ shows whether its noise is symmetric and, if not, which type of error dominates.

Since the two classes have very different sizes, a rate and the corresponding number of wrong labels must be distinguished. The clean class is about eleven times larger than the defect-introducing class, so a small value of $\rho_0$ can correspond to a larger number of wrong labels than a large value of $\rho_1$. Both the rates and the counts are therefore reported.

### 5.2.3 Agreement between variants

The agreement between two label sets is measured with Cohen's $\kappa$ \[36\], $$
\kappa = \frac{p_o - p_e}{1 - p_e},
$$ where $p_o$ is the observed fraction of commits on which the two label sets agree and $p_e$ is the fraction of agreement expected by chance, computed from the proportions of positive labels in the two sets. The value is computed for every pair of variants and for every variant with the reference labels. If the variants made their errors independently of each other, their mutual agreement would not be much higher than their agreement with the reference. A much higher mutual agreement indicates that the variants make the same errors.

### 5.2.4 Variation across projects and sources of false negatives

All measures are computed for the whole dataset and also for each project separately, to see how much the quality of the labels varies between projects.

To understand why the variants miss defect-introducing commits, the false negatives of each refined variant are divided into two groups by comparing them with B-SZZ. B-SZZ applies no filtering, so it traces every line changed by the bug-fixing commits. A false negative of a refined variant that is also a false negative of B-SZZ was missed already before any filtering. A false negative of a refined variant that B-SZZ labels correctly was found by the basic procedure and was then removed by the additional rules of the variant. The sizes of the two groups show how much of the miss rate of a variant is caused by its own filtering.

## 5.3 Prediction Models {#sec:models}

Three prediction models are used in the impact analysis. They were chosen to cover different levels of model complexity and both batch and online learning. All three use the same fourteen change metrics, so that differences between them are not caused by different inputs.

### 5.3.1 LApredict

LApredict \[17\] is a logistic regression model that uses a single feature, the number of added lines (LA). In this work the feature is transformed as $\log(1+\mathrm{LA})$ and standardised, and the logistic regression is trained with class weights that are inversely proportional to the class frequencies, so that both classes contribute equally to the loss. A commit is predicted as defect-introducing when the predicted probability is at least 0.5. The model represents a very simple learner with only two parameters.

### 5.3.2 Random forest model based on JITLine

The second model follows the design of JITLine \[18\]: a random forest classifier combined with oversampling of the minority class. A random forest \[46\] with 100 trees is trained on the fourteen change metrics, which are transformed as $\mathrm{sign}(x)\log(1+|x|)$ to reduce their skewness. Before training, the minority class of the training data is oversampled with SMOTE \[47\] until both classes have the same size. SMOTE creates new minority examples by interpolating between an existing minority example and one of its nearest minority neighbours (five neighbours are used).

A random forest produces a probability for each commit, and a decision threshold is needed to turn it into a class. The threshold is chosen on the training data so that it maximises the G-mean (Section 5.7). To obtain probabilities that are not biased by the model having seen the same commits, the training data are divided into four consecutive blocks in time order. A model trained on the first block predicts the second block, a model trained on the first two blocks predicts the third, and so on. The threshold is selected on these predictions, and the final model is then trained on the complete training data.

The original JITLine additionally uses features derived from the tokens of the changed code. These are not used here, so that all three models work with the same features. For brevity this model is referred to as JITLine in the rest of the report. It represents a learner with high capacity, which can fit complex patterns in the training data.

### 5.3.3 ORB

The third model is ORB \[12\], an online learner that was designed for JIT-SDP with verification latency. This work uses the implementation published by its authors (version 1.1 of their archived release), which is built on the MOA framework \[53\] and is run unchanged. ORB is an ensemble of 20 Hoeffding trees \[54\] that is updated with one training example at a time, and it receives the fourteen change metrics without transformation.

When a training example $(x, y)$ arrives, each tree is trained on it with a weight $k$. In Oversampling Online Bagging (OOB) \[39\], $k$ is drawn from a Poisson distribution whose parameter depends on the class of the example and on the recent proportions $\rho_0$ and $\rho_1$ of clean and defect-inducing examples, which are tracked as decayed averages, $$
\rho_c \leftarrow \theta\, \rho_c + (1-\theta)\,I(y=c), \qquad \theta = 0.99,
$$ where $I(y=c)$ is 1 if the example belongs to class $c$ and 0 otherwise. The parameter is $$
\lambda_{\mathrm{OOB}} =
\begin{cases}
\rho_0/\rho_1 & \text{if } y=1 \text{ and } \rho_1 < \rho_0,\\
\rho_1/\rho_0 & \text{if } y=0 \text{ and } \rho_0 < \rho_1,\\
1 & \text{otherwise.}
\end{cases} \qquad(5.5)
$$ For example, if 10% of the recent training examples are defect-inducing, a defect-inducing example receives on average a weight of nine.

ORB adds a boosting factor that depends on the recent predictions of the model. Let $ma$ be the proportion of defect predictions among the last $ws$ predictions. If $ma$ is at most a threshold $th$, the model predicts the defect class too rarely and defect-inducing examples are boosted; otherwise clean examples are boosted: $$
OBF =
\begin{cases}
l_1\,\dfrac{m^{10(th - ma)} - 1}{m^{10\,th} - 1} + 1 & \text{for } y=1 \text{ if } ma \le th,\\[2.2ex]
l_0\,\dfrac{m^{10\,ma} - m^{10\,th}}{m^{10} - m^{10\,th}} + 1 & \text{for } y=0 \text{ if } ma > th,\\[1.6ex]
1 & \text{otherwise.}
\end{cases} \qquad(5.6)
$$ The weight of the example for a tree is $k = \lfloor k_0 \cdot OBF \rfloor$ with $k_0 \sim \mathrm{Poisson}(\lambda_{\mathrm{OOB}})$. The authors chose the settings $ws = 100$, $th = 0.4$, $l_0 = 10$, $l_1 = 12$ and $m = 1.5$ by a grid search, and these settings are used here unless stated otherwise. A commit is predicted as defect-inducing when the combined votes of the trees favour this class.

The published implementation contains three further mechanisms. First, defect-labelled examples are not learned on arrival: they wait in a buffer, and each time a clean example is learned, the oldest buffered defect example is learned after it. Second, a safety mechanism discards a defect-labelled example whose change metrics are identical to those of more than $o = 3$ earlier clean examples. Third, it has its own waiting queue for clean labels. In this work the labels are delivered by the evaluation described in Section 5.5, so this queue is bypassed and a label is not delayed twice; all other parts of the learner are used as published. Before use, the release was run with its authors' own evaluation program and settings on their ten datasets with 30 executions each. It reproduces the G-mean values of their paper approximately (0.611 against 0.630 on average, lower on nine of the ten datasets, with the same ordering of the datasets); this is discussed in Section 7.5.

It can be seen from Equations 5.5 and 5.6 that the weight of an example depends on the number of examples of each class received and on the predictions of the model, but not on whether the labels are correct. ORB represents the online learners that are used when the commit stream is processed in a realistic way.

## 5.4 Evaluation Settings {#sec:settings}

The models are evaluated in four settings, which are illustrated in Figure 5.2. They are ordered from the least to the most realistic.

![Figure 5.2: The evaluation settings. The commits of a project are ordered by time from left to right.](fig_tikz_settings.png){#fig:settings}

**Random $k$-fold cross-validation.** The commits of a project are divided at random into ten folds, stratified by the training label. Each fold is used once for testing while the model is trained on the other nine. The order of the commits is ignored, so the model is trained on commits that are both older and newer than the test commits. This setting is included because it is widely used in the literature. It is applied to the two batch models.

**Chronological split.** The commits of a project are ordered by time. The model is trained on the first half and tested on the second half. The model never sees commits from the future, but it is assumed that the labels of all training commits are known at the time of training. This setting is also applied to the two batch models.

**Chronological-online.** This setting uses the same split for ORB. The online learner processes the commits of the first half one by one with their labels and is then kept fixed while it predicts the second half. It makes it possible to compare ORB with the batch models on the same test commits, and to see how ORB behaves when it is not updated during testing.

**Prequential evaluation with verification latency.** The commits are processed in time order. Each commit is first predicted by the current model. Its label is given to the model for training only at the time at which it would have become available in practice. The details are given in the next section. The model is updated continuously over the whole stream. This setting is the closest to the actual use of a JIT-SDP model and is applied to ORB.

## 5.5 Simulation of Verification Latency {#sec:latency-method}

In the prequential setting the labels are delivered to the learner according to the procedure of Cabral et al. \[12\] with a waiting period of $W = 90$ days. Let $t$ be the time of a commit. Four cases are distinguished according to the training label of the commit and the time of the bug-fixing commit linked to it (Section 4.9). They are shown in Figure 5.3.

1.  The commit is clean according to the training labels. Nothing is known about it until the waiting period has passed. At time $t+W$ it is given to the learner as a clean example.

2.  The commit is defect-introducing and its fix is made before $t+W$. It is given to the learner as a defect-introducing example at the time of the fix.

3.  The commit is defect-introducing and its fix is made after $t+W$. At time $t+W$ no defect is known yet, so the commit is given to the learner as a clean example. At the time of the fix it is given again, this time as a defect-introducing example.

4.  The commit is defect-introducing according to the training labels, but no fix date is available for it. It is given to the learner as a clean example at $t+W$ and is never corrected.

![Figure 5.3: Delivery of training labels under verification latency. In case 3 the learner first receives a wrong clean label, which is corrected when the defect is fixed.](fig_tikz_latency_cases.png){#fig:latency-cases}

Cases 3 and 4 are the ones in which the learner is trained on a wrong label because of the delay. In case 3 the error is temporary. In case 4 it is permanent. These errors occur with every label source, including the reference labels, and they concern only defect-introducing commits. They add to whatever errors the labels themselves contain.

The prediction for a commit is made at time $t$ and is scored at once, using the label against which the model is evaluated (Section 5.6). The scoring is not delayed, because its purpose is to measure the quality of the predictions and not to simulate what a user of the model would know. Algorithm 1 summarises the procedure.

**Algorithm 1: Prequential evaluation with verification latency**

| **Input:** commits $c_1,\dots,c_N$ of a project in time order, with features $x_i$, time $t_i$, training label $y_i$, evaluation label $e_i$ and fix time $f_i$ (if available); waiting period $W$; online learner $M$
| $Q \gets$ empty priority queue of pending training examples, ordered by delivery time
| **for** $i = 1$ to $N$ **do**
|     **while** $Q$ is not empty and the earliest delivery time in $Q$ is at most $t_i$ **do**
|         remove the earliest example $(x_j, y)$ from $Q$ and update $M$ with it
|     **end while**
|     $\hat{y}_i \gets$ prediction of $M$ for $x_i$
|     update the evaluation measures with $(e_i, \hat{y}_i)$
|     **if** $y_i = 1$ and $f_i$ is available **then**
|         **if** $f_i \le t_i + W$ **then**
|             add $(x_i, 1)$ to $Q$ with delivery time $f_i$
|         **else**
|             add $(x_i, 0)$ to $Q$ with delivery time $t_i + W$
|             add $(x_i, 1)$ to $Q$ with delivery time $f_i$
|         **end if**
|     **else**
|         add $(x_i, 0)$ to $Q$ with delivery time $t_i + W$
|     **end if**
| **end for**

## 5.6 Scoring of the Predictions {#sec:scoring}

The predictions of a model can be compared with two different labels.

**Scoring against the reference labels.** The predictions are compared with the reference labels of the test commits. These labels are never used for training when the model is trained on SZZ labels. The result shows how well the model identifies the commits that are defect-introducing according to the best available standard. This is the main way of scoring in this work, and it is used unless stated otherwise.

**Scoring against the training labels.** The predictions are compared with the labels of the same SZZ variant that was used for training. This is what is done in the literature, where only one set of labels is available. It is called *self-scoring* in this report.

For a model trained on SZZ labels both scores are computed from the same predictions. The difference between them shows how much the usual way of scoring overestimates or underestimates the performance with respect to the reference. For a model trained on the reference labels the two scores are the same by definition.

## 5.7 Performance Measures {#sec:measures}

### 5.7.1 MCC and G-mean

The main performance measure is the Matthews correlation coefficient \[34\], $$
\mathrm{MCC} = \frac{TP\cdot TN - FP\cdot FN}
{\sqrt{(TP+FP)(TP+FN)(TN+FP)(TN+FN)}},
$$ where the four counts are now obtained by comparing the predictions with the evaluation labels. MCC ranges from $-1$ to $+1$. It is 0 for a model that predicts at random or assigns all commits to one class, and it is high only if the model performs well on both classes. It was chosen because of the class imbalance: a model that predicts every commit as clean would reach an accuracy of 91.5% on this dataset but has an MCC of 0. MCC has also been recommended for defect prediction in place of the F-measure \[33, 35\].

As a second measure the G-mean is reported, which is the geometric mean of the recall on the two classes, $$
\text{G-mean} = \sqrt{\frac{TP}{TP+FN}\cdot\frac{TN}{TN+FP}}.
$$ It is commonly used in online JIT-SDP \[12\] and becomes zero when one of the classes is not recognised at all.

### 5.7.2 Measures in the prequential setting

In the prequential setting the performance is not a single value, since the model changes during the stream. The usual practice is to compute the measures from a confusion matrix with a fading factor \[30\]. Before each update, the four counts are multiplied by a factor $f < 1$, and then the count that corresponds to the new prediction is increased by one. Older predictions thus have less weight. With $f = 0.99$, which is used here, the weights add up to $1/(1-f) = 100$, so the matrix effectively describes the last hundred commits.

Let $\mathrm{MCC}_i$ be the MCC computed from the faded matrix after the $i$-th commit of a stream of $N$ commits. Two summaries of this sequence are used.

- The *terminal* value $\mathrm{MCC}_N$ is the value at the end of the stream. It reflects the performance on roughly the last hundred commits.

- The *time-averaged* value $\frac{1}{N}\sum_{i=1}^{N}\mathrm{MCC}_i$ is the mean over the whole stream.

The terminal value depends on a small part of the stream, which contains on average only about eight defect-introducing commits. It therefore varies strongly from project to project. The standard deviation of the project-level values is 0.092 for the terminal value and 0.051 for the time-averaged value. Because it is more stable, the time-averaged value is used as the primary summary in this work, and the terminal value is reported as a secondary one. The convergence result of Gama et al. for the faded error rate does not carry over to MCC, which is not a sum of per-example losses, so neither summary can claim to be the standard one. All results of the prequential setting are therefore given for both summaries, and the sensitivity of the conclusions to the fading factor is examined separately (Section 6.2.8).

## 5.8 Statistical Analysis {#sec:stats}

### 5.8.1 Unit of analysis

Each configuration is run with ten random seeds on each of the 21 projects. The seeds affect the random forest, the oversampling, the assignment of commits to folds and the Poisson draws of ORB. Runs with different seeds on the same project are not independent observations, because they use the same data. For every configuration the results of the ten seeds are therefore averaged for each project first, and the statistical tests are carried out on the 21 project-level values. All comparisons are paired by project: the two conditions that are compared are always evaluated on the same projects.

### 5.8.2 Test and effect sizes

Let $d_1,\dots,d_{21}$ be the differences between two conditions for the 21 projects. The following quantities are reported for each comparison.

**Wilcoxon signed-rank test.** The null hypothesis that the differences are symmetric around zero is tested with the Wilcoxon signed-rank test \[48\]. The absolute differences are ranked, and the sum $W^{+}$ of the ranks of the positive differences and the sum $W^{-}$ of the ranks of the negative differences are computed. The test is non-parametric and does not assume that the differences are normally distributed, which cannot be assumed for MCC values of 21 projects.

**Rank-biserial correlation.** As a measure of how consistently the projects point in the same direction, the matched-pairs rank-biserial correlation is used, $$
r = \frac{W^{+} - W^{-}}{W^{+} + W^{-}}.
$$ It is $+1$ if all differences are positive, $-1$ if all are negative, and 0 if the positive and negative ranks balance. Values of 0.1, 0.3 and 0.5 are commonly regarded as small, medium and large.

**Hodges--Lehmann estimate.** The size of the difference is estimated with the Hodges--Lehmann estimator \[49\], which is the median of all pairwise averages $(d_i + d_j)/2$ with $i \le j$. It is the estimate of location that belongs to the signed-rank test and is less sensitive to single extreme projects than the mean.

**Confidence interval.** A 95% confidence interval for the Hodges--Lehmann estimate is obtained with the percentile bootstrap \[50\]. The 21 projects are resampled with replacement 10,000 times, the estimate is recomputed for each resample, and the 2.5th and 97.5th percentiles of the resulting values are taken as the limits.

### 5.8.3 Correction for multiple comparisons

In total 74 tests are carried out in the impact analysis. They belong to the five families listed in Table 5.2. When many tests are made, some of them are expected to be significant by chance. The $p$-values are therefore adjusted with the method of Holm \[51\]. For $m$ tests with ordered $p$-values $p_{(1)} \le \dots \le p_{(m)}$, the adjusted value of the $i$-th one is $$
\tilde{p}_{(i)} = \max_{j \le i}\,\min\bigl(1,\,(m-j+1)\,p_{(j)}\bigr).
$$

The correction is applied in two ways. First, it is applied within each family of related tests. Second, it is applied to all 74 tests together. The second correction is stricter. It is reported because the families were defined during the analysis and not before it, so that it could be argued that the grouping was chosen favourably. A result that remains significant after the correction over all tests does not depend on how the families were formed. The main conclusions of this report are based on this global correction. A significance level of 0.05 is used.

::: {#tab:families}
| Family | Comparison | Tests |
|:-----------------|:-----------------------------------------------|---------:|
| Evaluation setting | Random $k$-fold against chronological split, for each batch model and label source | 14 |
| Scoring | Self-scored against reference-scored, for each model, SZZ variant and evaluation setting (for the prequential setting with both summaries) | 42 |
| Label source | ORB trained on reference labels against ORB trained on each SZZ variant, prequential setting (both summaries) | 12 |
| Learner | Each batch model against ORB on the chronological split | 4 |
| Online setting | ORB in the chronological-online setting against ORB in the prequential setting | 2 |
| Total |  | 74 |

: Table 5.2: Families of statistical tests in the impact analysis.
:::

## 5.9 Additional Analyses {#sec:additional-method}

Besides the main experiment, some additional analyses were carried out to examine specific questions that arose from the results. Their design is described here, and their results are given in Chapter 6.

**Predictability of SZZ errors.** To examine whether the false positives of SZZ have properties that a model can learn, a classifier is trained to separate the false positives of B-SZZ from its true positives. Only the 8,060 commits flagged by B-SZZ are used. For each project they are split chronologically into two halves, and a random forest with 100 trees is trained on the first half with the fourteen change metrics. Its area under the ROC curve (AUC) on the second half is compared with the AUC of the same procedure when the training labels are randomly permuted. Five seeds are used.

**Separation of label delay and model adaptation.** The chronological-online and prequential settings differ in two respects: whether the labels are delayed, and whether the model continues to learn during testing. To separate the two, ORB is evaluated in all four combinations of these factors with reference labels: frozen or adaptive learner, and immediate or delayed labels. In all four cases the performance is computed on the second half of the stream with the ordinary (not faded) MCC, so that the cells are directly comparable.

**Sensitivity to the prequential summary.** The comparison of label sources in the prequential setting is repeated for five values of the fading factor (0.90, 0.95, 0.99, 0.995 and 0.999) and for four lengths of an initial warm-up period that is excluded from the average (0%, 5%, 10% and 25% of the stream).

**Availability of arrival times.** For the reference labels, an arrival time is available for only 67.8% of the defect-introducing commits (Section 4.9), whereas it is available for all commits flagged by the SZZ variants. To check whether this difference influences the comparison, the missing arrival times of the reference labels are imputed by drawing latencies at random from the observed latency distribution, and the evaluation is repeated.

**Exclusion of small projects.** Some projects contain few defect-introducing commits. The main comparisons are repeated after excluding the projects with fewer than 25 defect-introducing commits in the second half of their history, which leaves 13 projects.

## 5.10 Experimental Setup

The experiment of the impact analysis combines the three models with the seven label sources, the evaluation settings applicable to each model and the two ways of scoring. Table 5.3 summarises the factors. For each project and seed there are 78 configurations: each of the two batch models is evaluated in two settings with seven label sources scored against the reference and six scored against the training labels, and the same holds for ORB with its two settings. With 21 projects and ten seeds this gives $78 \times 21 \times 10 = 16{,}380$ evaluation runs.

::: {#tab:design}
| Factor | Levels |
|:-----------------|:-----------------------------------------------|
| Model | LApredict, JITLine (batch models); ORB (online model) |
| Training labels | Reference labels; labels of B-SZZ, AG-SZZ, MA-SZZ, L-SZZ, R-SZZ and RA-SZZ |
| Evaluation setting | Random 10-fold cross-validation and chronological split (batch models); chronological-online and prequential with verification latency (ORB) |
| Scoring | Against the reference labels; against the training labels |
| Projects |  |
| Random seeds |  |

: Table 5.3: Factors of the experiment in the impact analysis.
:::

The batch models and the evaluation were implemented in Python 3.13 with scikit-learn 1.9.0 for the batch models, imbalanced-learn 0.14.2 for SMOTE, and NumPy, pandas and SciPy for the data handling and the statistical tests. ORB is the compiled Java release of its authors, which is downloaded with a fixed checksum and run on Java 8. The Python evaluation generates the stream of predictions and label arrivals and passes it to the Java learner. It was checked that running many configurations in one Java process gives exactly the predictions of separate runs. The versions of all libraries are fixed in the project, so that the results can be regenerated exactly.

Two measures were taken to keep the results consistent. First, every table and figure in this report is produced by a script from the stored outputs of the experiments. Second, before the experiments of the impact analysis are run, a check recomputes the counts of Table 5.1 from the label columns of the experimental data and compares them with the results of the label quality analysis. This ensures that the models are trained on exactly the labels whose quality is reported.

## 5.11 Experiments on the Mechanism of the Noise Effect {#sec:mech-design}

The comparison of label sources in the impact analysis shows how much the labels of each SZZ variant cost an online learner, but it cannot show why, because two SZZ variants differ at the same time in the number of false positives, in the number of false negatives and in the arrival times of their labels. RQ3 asks through which mechanism label noise reduces the performance of an online learner, and which of the two types of error is responsible.

Two experiments are used. In the *repair experiment*, the real B-SZZ labels are corrected with the help of the reference labels, one type of error at a time, while everything else is kept fixed. In the *noise injection experiment*, the reference labels are flipped at controlled levels, with the two types of error mixed in the proportions measured for the SZZ variants. In both experiments the training weight that ORB gives to each defect label is recorded. ORB is used with the settings of its authors; results for the tuned settings of Section 5.12.2 are mentioned where they differ.

### 5.11.1 Repair of the B-SZZ labels

B-SZZ was chosen for the repair because it contains many errors of both types: 6,565 false positives and 837 false negatives (Section 6.1). From its labels, the conditions of Table 5.4 were constructed. ORB is trained on each of them under identical conditions: the same commit stream, the same random seeds and the same prequential evaluation with verification latency (Section 5.5). All predictions are scored against the reference labels. Since only the training labels differ between the conditions, a difference in performance can be attributed to the repair.

::: {#tab:repair-conditions}
| Condition | Construction |
|:--------------------|:--------------------------------------|
| B-SZZ | The B-SZZ labels without change |
| False positives removed | B-SZZ labels in which every false positive is set to clean (6,565 labels changed) |
| False negatives restored | B-SZZ labels in which every false negative is set to defect-introducing (837 labels changed) |
| Reference | The reference labels |

: Table 5.4: Label conditions of the repair experiment.
:::

The repair uses the reference labels to find the wrong labels, so it is not a method that could be applied in practice. It shows how much performance would be recovered if the errors of one type were known. A restored false negative is a commit that B-SZZ did not link to any bug-fixing commit, so the date at which its label would arrive is not known. Its arrival time is drawn at random from the observed distribution of verification latencies. The same is done for the reference labels without a known arrival time, so that the reference condition is treated in the same way.

### 5.11.2 Injection of noise into the reference labels

The second experiment starts from the reference labels and flips a controlled fraction of them. This fraction, called the *dose*, is the expected fraction of all commits whose label is flipped, and it is varied from 5% to 30% in steps of 5%. Four noise profiles determine how the flips are divided between the two classes (Table 5.5). Three of them keep the ratio between the false-alarm rate $\rho_0$ and the miss rate $\rho_1$ that was measured for one of the SZZ variants, and the fourth flips both classes at the same rate. In each profile the two rates are scaled together so that the expected fraction of flipped labels equals the dose.

::: {#tab:profiles}
| Profile      | Taken from    | $\rho_0$ | $\rho_1$ |
|:--------------|:--------------|:-----------:|:-----------:|
| FP-heavy     | B-SZZ         |  0.263   |  0.359   |
| Intermediate | RA-SZZ        |  0.181   |  0.562   |
| FN-heavy     | L-SZZ         |  0.067   |  0.733   |
| Symmetric    | (equal rates) |    --    |    --    |

: Table 5.5: Noise profiles of the injection experiment. The rates are those measured in Section 6.1; only their ratio is kept.
:::

Every condition is run under three regimes of label delay. In the regime *without delay*, the label of each commit is given to the learner directly after the commit has been predicted. In the regime with a *fixed delay*, every label is given 90 days after the commit. In the *realistic* regime, the labels arrive as described in Section 5.5. The first regime is the control for the effect of verification latency. With 21 projects, ten seeds, four profiles, six doses and three regimes, the experiment consists of 15,120 runs for each learner.

### 5.11.3 Recording of the learner's state

To record the training weight $k$ that ORB gives to each defect label (Section 5.3), the published learner is run through a subclass that only counts these weights and changes nothing else. On every stream it was checked that the subclass gives exactly the predictions of the published learner. For each run the number of defect labels the learner receives and the number of them that are defect-inducing according to the reference are also recorded.

### 5.11.4 Statistical analysis {#statistical-analysis}

The tests follow Section 5.8: the seeds are averaged within each project, the conditions are compared with the Wilcoxon signed-rank test over the 21 projects, and the Hodges--Lehmann estimate, its bootstrap confidence interval and the rank-biserial correlation are reported. The $p$-values of the repair experiment are corrected with the method of Holm over all its 24 comparisons (three repairs, two measures and the four learners of the studies for RQ3 and RQ4). The time-averaged MCC is the primary measure, and the time-averaged G-mean is also tested here, because the two measures react differently to the repairs.

A non-significant difference does not show that two conditions are equal. To test whether restoring the false negatives has *no* effect, the two one-sided tests (TOST) procedure \[52\] is used. It tests whether the difference lies within a margin around zero; the margin is $\pm 0.02$ MCC. For the injection experiment, the loss per 10% of flipped labels is estimated by a straight line fitted to the mean value over the doses. The line is fitted only over the doses at which the stream still contains genuine defect labels, for the reason explained in Section 6.3.2.

## 5.12 Noise-Aware Online Learner {#sec:na-method}

RQ4 asks whether an online learner can be modified so that it loses less performance when it is trained on SZZ labels, without access to clean labels and without losing performance when the labels are clean. The goal set for the thesis is a model that performs better than ORB on noisy labels in both MCC and G-mean.

The design starts from the results for RQ3 (Section 6.3). They show that ORB compensates for scarce defect labels without regard to their correctness, and that for this learner the loss of genuine defect labels costs more than the presence of wrong ones. Three requirements for a learner that is less affected by SZZ noise follow from them.

1.  It should not remove defect labels: discarding doubtful positive labels lowers the recall of the defect class, and removing even all false positives does not raise the MCC.

2.  It should make better use of the defect labels it receives, since their scarcity, not their errors, limits this learner.

3.  It must not reduce the performance on clean labels, since a user does not know in advance how noisy the labels are.

The model developed here, NA-ORB, adds two parts to the published learner: log-transformed change metrics and confidence-scaled oversampling (CSO), which reduces the training weight of labels that the model supports less than usual (Section 5.12.3). This section describes the protocol of the study, how ORB was tuned to the data and how the parts of NA-ORB were selected. The results are given in Section 6.4; they include a separation of the contributions of the two parts, so that a general improvement of the learner is not counted as a treatment of the noise.

### 5.12.1 Experimental Protocol {#sec:na-protocol}

**Tuning and test projects.** A model has settings that must be chosen, and choosing them on the projects on which it is then evaluated makes the result optimistic. Three projects, commons-scxml, opennlp and commons-math, were therefore set aside. All settings and every choice between candidate parts were made on them only. The results for RQ4 are reported on the other 18 projects unless stated otherwise.

**Hypotheses fixed in advance.** Before the test was run, the configuration of the model, the hypotheses, the criterion for success and the correction for multiple comparisons were committed to the project repository, whose history records this order. Analyses decided after the results were seen are called *exploratory*.

**Criteria for success.** The model must be significantly better than ORB on the six SZZ label sets in both the time-averaged MCC and the time-averaged G-mean. Since a user does not know in advance how noisy the labels are, the model must also not be worse on the reference labels. Whether its gain comes from the way it treats the noise is examined separately, by comparing it with the same learner without the part that responds to the labels.

**Evaluation.** All models are evaluated as in the online setting of the impact analysis (Sections 5.4 and 5.5): prequential evaluation on the commit stream with verification latency ($W = 90$ days), scoring against the reference labels, ten seeds, and paired tests over the projects (Section 5.8). Table 5.6 lists the models.

::: {#tab:na-models}
| Model | Description |
|:-------------|:------------------------------------------|
| ORB | The published learner with its authors' settings (Section 5.3) |
| ORB (tuned) | The published learner with settings selected by its authors' grid search on the tuning projects (Section 5.12.2) |
| ORB-L | ORB (tuned) with log-transformed change metrics (Section 5.12.3); used to separate the two parts of NA-ORB |
| NA-ORB | ORB-L with confidence-scaled oversampling (CSO); the model proposed in this report (Section 5.12.3) |

: Table 5.6: Models compared for RQ4.
:::

### 5.12.2 Tuning of ORB {#sec:na-tuning}

The authors of ORB chose its settings by a grid search on the first 5,000 commits of each of their datasets (Section 5.3). Those settings were selected for projects in which about 20% of the commits are defect-inducing, whereas in JIT-Defects4J the share is 8.5%. To compare the new model with ORB at its best rather than at settings chosen for other data, the same grid search was repeated on the three tuning projects. In the first stage, the 729 combinations of the authors' grid were evaluated: window $ws \in \{50, 100, 200\}$, threshold $th \in \{0.3, 0.4, 0.5\}$, $l_0 \in \{5, 10, 15\}$, $l_1 \in \{6, 12, 18\}$, $m \in \{1.5, 2, e\}$ and noise threshold $o \in \{3, 5, 7\}$, with 20 trees and decay 0.99. In the second stage, the ensemble size $\{10, 20, 30, 40\}$ and the decay $\{0.9, 0.99, 0.999\}$ were varied with the best combination of the first stage. The learner was trained on the six SZZ label sets and scored against the reference labels, with three seeds. The setting with the best mean rank over the time-averaged MCC and G-mean was selected, a rule fixed before the search.

The selected setting is $ws = 50$ and $th = 0.3$, with the authors' values for the other parameters, 40 trees and decay 0.99. The noise threshold made no difference, because no defect-labelled commit in these projects has exactly the same change metrics as three earlier clean commits, so the safety mechanism never acts. On the tuning projects, the tuning raised the mean MCC on SZZ labels from 0.021 to 0.044 and the G-mean from 0.385 to 0.399.

### 5.12.3 NA-ORB: Log Transform and Confidence-Scaled Oversampling {#sec:na-first}

The model is a subclass of the published learner. It reimplements only the training step, following the compiled code of the release, and adds optional parts. With every part switched off it gives exactly the predictions of the published learner, which was checked on every stream of every experiment. The release is licensed under Creative Commons Attribution-ShareAlike 3.0, which permits this adaptation with attribution. NA-ORB uses two parts.

**Log transform of the change metrics.** The published learner receives the change metrics without transformation. Most of them are counts and sizes with very skewed distributions; the largest value of LA, for example, is about 390 times its median. The Hoeffding trees of ORB summarise each numeric metric by a mean and a variance per class and consider only ten candidate split points, spaced evenly between the smallest and the largest value observed. On the raw scale, 94% of the commits lie below the first candidate split of LA, so a tree can separate only the very largest commits from the rest. NA-ORB gives the learner $\mathrm{sign}(x)\log(1+|x|)$ of the thirteen numeric metrics instead (FIX is a binary attribute and stays unchanged), after which 10% of the commits lie below the first candidate. The same transform of all metrics except FIX is standard in JIT-SDP since Kamei et al. \[3\], but the published ORB does not use it. The part is not specific to noise.

**Confidence-scaled oversampling (CSO).** For a training example $(x, y)$, let $p_1$ be the probability of the defect class given by the ensemble just before the example is learned, and let $p_y = p_1$ if $y = 1$ and $p_y = 1 - p_1$ if $y = 0$. For each class, the values $p_y$ of the last $W$ examples with that label are kept, and their mean is denoted by $\bar{m}_y$. The *confidence* of the label is $$
c = \max\bigl(0.05,\ \min(1,\ p_y / \bar{m}_y)\bigr). \qquad(5.11)
$$ It compares how strongly the model supports this label with the recent average for the same class; until 30 examples of a class have been seen, $c = 1$. A ratio to the class average is used instead of a fixed threshold because the defect class is rare, so the model gives low probabilities to almost all commits, including the defect-inducing ones. CSO replaces the training weight $k \ge 1$ of ORB, which results from its oversampling and boosting, by $$
w = 1 + (k - 1)\, c, \qquad(5.12)
$$ so that the extra weight $k - 1$ is scaled by the confidence of the label: a label with full confidence is learned as in ORB and a doubtful label about once instead of many times. No label is removed, in line with the first requirement above. It is an online counterpart of confident learning \[42\], which also compares the predicted probability of the given label with a per-class average. Algorithm 2 gives the training step of NA-ORB.

**Algorithm 2: Training step of NA-ORB for a labelled commit $(x, y)$. $x$ holds the log-transformed change metrics; $c$ is the confidence of Equation 5.11; $\lambda$ and $OBF$ are computed as in Equations 5.5 and 5.6.**

| $c \gets$ confidence of $y$ given by the ensemble (Equation 5.11) ▷ *CSO*
| update the class proportions with $y$; compute $OBF$ from the recent predictions
| **for** each tree $h_j$ of the ensemble **do**
|     $k \gets \lfloor k_0 \cdot OBF \rfloor$ with $k_0 \sim \mathrm{Poisson}(\lambda(y))$ ▷ *as in ORB*
|     **if** $k \ge 1$ **then**
|         train $h_j$ on $(x, y)$ with weight $1 + (k - 1)\,c$
|     **end if**
| **end for**

**Development.** The parts were selected in three rounds on the tuning projects with a rule fixed in advance (Table 5.7). A candidate was eligible if it improved both measures on the SZZ labels and lost at most 0.02 in either measure on the reference labels; among the eligible candidates, the best mean rank of the two gains on SZZ labels won. Two further parts were tried: a *rescue* that trains a clean-labelled commit with a high predicted defect probability as a defect example with half weight, and a *limit* on the training weight. Neither was eligible: the limit lowered the G-mean, because it reduces the weight of the defect labels and with it the recall of the defect class, and the rescue lowered both measures. The log transform gave a large gain in both measures, and the log transform with CSO ($W = 200$) was selected.

::: {#tab:na-dev}
+:------+:---------------------------------+:--------:+:--------:+:--------:+:--------:+
|       |                                  | SZZ labels          | Reference labels    |
+-------+----------------------------------+----------+----------+----------+----------+
| Round | Candidate                        | MCC      | G-mean   | MCC      | G-mean   |
+-------+----------------------------------+----------+----------+----------+----------+
| 1     | CSO                              | $-0.007$ | $-0.006$ | $+0.001$ | $+0.003$ |
+-------+----------------------------------+----------+----------+----------+----------+
|       | Rescue                           | $-0.015$ | $-0.018$ | $+0.009$ | $+0.007$ |
+-------+----------------------------------+----------+----------+----------+----------+
|       | Limit 20                         | $+0.009$ | $-0.035$ | $+0.002$ | $-0.055$ |
+-------+----------------------------------+----------+----------+----------+----------+
|       | CSO and limit 20                 | $+0.010$ | $-0.029$ | $+0.005$ | $-0.045$ |
+-------+----------------------------------+----------+----------+----------+----------+
| 2     | Log transform                    | $+0.040$ | $+0.041$ | $+0.038$ | $+0.051$ |
+-------+----------------------------------+----------+----------+----------+----------+
|       | Log transform and CSO            | $+0.043$ | $+0.046$ | $+0.038$ | $+0.049$ |
+-------+----------------------------------+----------+----------+----------+----------+
|       | Log transform, CSO and limit 20  | $+0.046$ | $-0.005$ | $+0.047$ | $+0.034$ |
+-------+----------------------------------+----------+----------+----------+----------+
|       | Log transform and rescue         | $+0.035$ | $+0.019$ | $+0.042$ | $+0.050$ |
+-------+----------------------------------+----------+----------+----------+----------+
| 3     | Log transform and CSO, $W = 200$ | $+0.044$ | $+0.046$ | $+0.038$ | $+0.050$ |
+-------+----------------------------------+----------+----------+----------+----------+

: Table 5.7: Development of NA-ORB on the tuning projects: gain over ORB (tuned) on the SZZ labels (mean of the six sets) and on the reference labels.
:::

## 5.13 Summary

In the first study, six SZZ variants are run with PySZZ on 5,453 bug-fixing commits, and their labels are compared with the reference labels in terms of precision, recall, noise rates and agreement. In the second study, three models of different complexity are trained on seven label sources and evaluated in four settings, from random cross-validation to prequential evaluation with verification latency. The predictions are scored against the reference labels and against the training labels. The comparisons are tested at the level of projects with the Wilcoxon signed-rank test, and the $p$-values are corrected for multiple comparisons.

In the third study, the B-SZZ labels are repaired one type of error at a time and noise is injected into the reference labels at the rates measured in the first study, while the training weights of ORB are recorded. In the fourth study, NA-ORB is built on the published ORB, its parts are selected on three tuning projects, and it is tested on the other eighteen against hypotheses fixed in advance.

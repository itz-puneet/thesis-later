# Chapter 8: Noise-Aware Online Learning {#ch:nalearner}

Chapter 7 showed that ORB compensates for scarce defect labels without regard to their correctness, and that for this learner the loss of genuine defect labels costs more than the presence of wrong ones. This chapter answers RQ4: can an online learner be modified so that it loses less performance when it is trained on SZZ labels, without access to clean labels and without losing performance when the labels are clean? The goal set for the thesis is a model that performs better than ORB on noisy labels in both MCC and G-mean, and whose gain comes from the way it handles the noise.

The model was developed in two steps. The first version gives the published learner log-transformed change metrics and lowers the weight of labels that the model supports less than usual (Section 8.3). It passed its registered test against ORB, but most of its gain came from the log transform, which helps on clean labels as much as on SZZ labels and is therefore not a treatment of the noise. The rest of the chapter starts from that finding. It examines how the noise reaches the learner (Section 8.4), designs parts that act on the noise (Section 8.5), selects one of them on the tuning projects (Section 8.6) and tests the resulting model against ORB and against ORB with log-transformed metrics, so that the log transform cannot be counted as noise handling (Section 8.7).

## 8.1 Experimental Protocol {#sec:na-protocol}

**Tuning and test projects.** A model has settings that must be chosen, and choosing them on the projects on which it is then evaluated makes the result optimistic. Three projects, commons-scxml, opennlp and commons-math, were therefore set aside. All settings, all estimates of the noise rates and every choice between candidate parts were made on them only. The results in this chapter are reported on the other 18 projects unless stated otherwise.

**Hypotheses fixed in advance.** Before each test was run, the configuration of the model, the hypotheses, the criterion for success and the correction for multiple comparisons were committed to the project repository, whose history records this order. Analyses decided after the results were seen are called *exploratory*. Two such tests were run on the 18 test projects, one for each version of the model, and both are reported.

**Criteria for success.** The model must be significantly better than ORB on the six SZZ label sets in both the time-averaged MCC and the time-averaged G-mean. For the claim that it handles the noise, its noise-handling part must in addition be better than the same learner without that part in MCC, must not lower the G-mean by more than 0.01, and its gain must be specific to noisy labels. Since a user does not know in advance how noisy the labels are, the model must also not be worse on the reference labels.

**Evaluation.** All models are evaluated as in the online setting of Chapter 6: prequential evaluation on the commit stream with verification latency ($W = 90$ days), scoring against the reference labels, ten seeds, and paired tests over the projects (Section 5.9). Table 8.1 lists the models.

::: {#tab:na-models}
| Model | Description |
|:-----------------|:--------------------------------------------|
| ORB | The published learner with its authors' settings (Section 5.4) |
| ORB (tuned) | The published learner with settings selected by its authors' grid search on the tuning projects (Section 8.2) |
| ORB-L | ORB (tuned) with log-transformed change metrics (Section 8.3); the baseline for the noise-handling parts |
| ORB-L with damping | ORB-L with confidence damping of the training weights; the first version of the model (Section 8.3) |
| NA-ORB | ORB-L with damping and noise-scaled neighbourhood label smoothing; the model proposed in this thesis (Section 8.5) |
| Fixed smoothing | NA-ORB with the same smoothing strength for every source of labels, including the reference labels; a control (Section 8.8) |

: Table 8.1: Models compared in this chapter.
:::

## 8.2 Tuning of ORB {#sec:na-tuning}

The authors of ORB chose its settings by a grid search on the first 5,000 commits of each of their datasets (Section 5.4). Those settings were selected for projects in which about 20% of the commits are defect-inducing, whereas in JIT-Defects4J the share is 8.5%. To compare the new model with ORB at its best rather than at settings chosen for other data, the same grid search was repeated on the three tuning projects. In the first stage, the 729 combinations of the authors' grid were evaluated: window $ws \in \{50, 100, 200\}$, threshold $th \in \{0.3, 0.4, 0.5\}$, $l_0 \in \{5, 10, 15\}$, $l_1 \in \{6, 12, 18\}$, $m \in \{1.5, 2, e\}$ and noise threshold $o \in \{3, 5, 7\}$, with 20 trees and decay 0.99. In the second stage, the ensemble size $\{10, 20, 30, 40\}$ and the decay $\{0.9, 0.99, 0.999\}$ were varied with the best combination of the first stage. The learner was trained on the six SZZ label sets and scored against the reference labels, with three seeds. The setting with the best mean rank over the time-averaged MCC and G-mean was selected, a rule fixed before the search.

The selected setting is $ws = 50$ and $th = 0.3$, with the authors' values for the other parameters, 40 trees and decay 0.99. The noise threshold made no difference, because no defect-labelled commit in these projects has exactly the same change metrics as three earlier clean commits, so the safety mechanism never acts. On the tuning projects, the tuning raised the mean MCC on SZZ labels from 0.021 to 0.044 and the G-mean from 0.385 to 0.399.

## 8.3 First Version: Log Transform and Damping {#sec:na-first}

The model is a subclass of the published learner. It reimplements only the training step, following the compiled code of the release, and adds optional parts. With every part switched off it gives exactly the predictions of the published learner, which was checked on every stream of every experiment. The release is licensed under Creative Commons Attribution-ShareAlike 3.0, which permits this adaptation with attribution. The first version used two parts.

**Log transform of the change metrics.** The published learner receives the change metrics without transformation. Most of them are counts and sizes with very skewed distributions; the largest value of LA, for example, is about 390 times its median. The Hoeffding trees of ORB summarise each numeric metric by a mean and a variance per class and consider only ten candidate split points, spaced evenly between the smallest and the largest value observed. On the raw scale, 94% of the commits lie below the first candidate split of LA, so a tree can separate only the very largest commits from the rest. NA-ORB gives the learner $\mathrm{sign}(x)\log(1+|x|)$ of the thirteen numeric metrics instead (FIX is a binary attribute and stays unchanged), after which 10% of the commits lie below the first candidate. The same transform of all metrics except FIX is standard in JIT-SDP since Kamei et al. \[3\], but the published ORB does not use it. The part is not specific to noise.

**Confidence damping.** For a training example $(x, y)$, let $p_1$ be the probability of the defect class given by the ensemble just before the example is learned, and let $p_y = p_1$ if $y = 1$ and $p_y = 1 - p_1$ if $y = 0$. For each class, the values $p_y$ of the last $W$ examples with that label are kept, and their mean is denoted by $\bar{m}_y$. The *confidence* of the label is $$
c = \max\bigl(0.05,\ \min(1,\ p_y / \bar{m}_y)\bigr). \qquad(8.1)
$$ It compares how strongly the model supports this label with the recent average for the same class; until 30 examples of a class have been seen, $c = 1$. A ratio to the class average is used instead of a fixed threshold because the defect class is rare, so the model gives low probabilities to almost all commits, including the defect-inducing ones. Damping replaces the training weight $k \ge 1$ of ORB by $$
w = 1 + (k - 1)\, c, \qquad(8.2)
$$ so that a label with full confidence is learned as in ORB and a doubtful label about once instead of many times. No label is removed, in line with the first requirement of Chapter 7. It is an online counterpart of confident learning \[42\], which also compares the predicted probability of the given label with a per-class average.

**Development and result.** The parts were selected in three rounds on the tuning projects with a rule fixed in advance (Table 8.2). Two further parts were tried: a *rescue* that trains a clean-labelled commit with a high predicted defect probability as a defect example with half weight, and a *limit* on the training weight. Neither was eligible: the limit lowered the G-mean, because it reduces the weight of the defect labels and with it the recall of the defect class, and the rescue lowered both measures. The log transform gave a large gain in both measures, and the log transform with damping ($W = 200$) was selected.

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

: Table 8.2: Development of the first version on the tuning projects: gain over ORB (tuned) on the SZZ labels (mean of the six sets) and on the reference labels.
:::

In its registered test on the 18 test projects, the first version was better than ORB (tuned) on the SZZ labels in MCC (0.087 against 0.028, 17 of 18 projects, $p < 0.001$ after Holm) and in G-mean (0.479 against 0.419, 16 of 18 projects, $p < 0.001$). It was better on every SZZ label set, better than ORB at its authors' settings, and not worse on the reference labels. The version without damping, run alongside, separates the two parts (Table 8.3).

::: {#tab:na-ablation}
| Part | Labels | Measure | Difference \[95% CI\] | Projects | $p$ |
|:--------------|:------------|:-----------:|:----------------------:|:-----------:|:----------------:|
| Log transform | SZZ | MCC | $+0.046$ \[$+0.035$, $+0.068$\] | 18/18 | $<$<!-- -->0.001 |
|  | SZZ | G-mean | $+0.053$ \[$+0.033$, $+0.074$\] | 17/18 | $<$<!-- -->0.001 |
| Damping | SZZ | MCC | $+0.007$ \[$+0.003$, $+0.012$\] | 13/18 | 0.009 |
|  | SZZ | G-mean | $+0.005$ \[$-0.001$, $+0.011$\] | 14/18 | 0.10 |
|  | Reference | MCC | $+0.003$ \[$-0.001$, $+0.007$\] | 13/18 | 0.15 |
|  | Reference | G-mean | $+0.001$ \[$-0.001$, $+0.009$\] | 14/18 | 0.11 |

: Table 8.3: Contribution of the log transform and of damping in the first version (exploratory, 18 test projects; $p$ before correction).
:::

Most of the gain comes from the log transform, which helps on the reference labels as much as on the SZZ labels. Under injected noise its contribution also shrinks as the noise grows (Section 8.9). The log transform therefore improves how ORB represents the change metrics, not how it deals with wrong labels. Damping, the part that responds to the labels, adds only 0.007 MCC on SZZ labels. A part that acts on the noise had still to be found, and from here on it is judged against ORB-L, the tuned learner with the log transform, so that the gain of the log transform is not counted twice.

## 8.4 How the Noise Reaches the Learner {#sec:na-diagnosis}

Two analyses on the tuning projects guided the design of the noise-handling part. Both are exploratory and use only the three tuning projects.

**Can the wrong labels be recognised?** Most methods for noisy labels try to find the examples whose labels are wrong and then remove, down-weight or correct them \[27, 41, 42\]. This works only if the wrong labels differ from the correct ones in something that can be observed. For each SZZ variant and each tuning project, logistic models were fitted on the other two tuning projects to predict the reference label of the commits that carry a given SZZ label, and their AUC was measured on the held-out project. Table 8.4 gives the means over the six variants and the three held-out projects.

::: {#tab:na-recognise}
+----------------------------------------------------+------------------+-----------------+
| Information used                                   | SZZ defect label | SZZ clean label |
+:===================================================+:================:+:===============:+
| All change metrics (log-transformed)               | 0.557            | 0.727           |
+----------------------------------------------------+------------------+-----------------+
| Size metrics (LA, LD, NF)                          | 0.597            | 0.737           |
+----------------------------------------------------+------------------+-----------------+
| Number of SZZ variants that agree                  | 0.510            | 0.621           |
+----------------------------------------------------+------------------+-----------------+
| Number of commits blamed by the same fix           | 0.504            | --              |
+----------------------------------------------------+------------------+-----------------+
| Time until the fix                                 | 0.548            | --              |
+----------------------------------------------------+------------------+-----------------+
| Plain defect model on all commits (for comparison) | 0.740                              |
+----------------------------------------------------+------------------------------------+

: Table 8.4: How well the reference label of a commit can be predicted from what is known about it, separately for commits with an SZZ defect label and with an SZZ clean label (AUC, tuning projects, model fitted on the other two projects).
:::

Among the commits that SZZ labels as defect-inducing, about four in five are clean according to the reference labels, but the wrong labels can hardly be told apart from the correct ones: the best AUC is 0.597, and the properties of the labelling itself, such as the number of variants that agree or the number of commits a fix blames, give about 0.5. Among the commits that SZZ labels as clean, the missed defects can be found with an AUC of about 0.73, but a plain defect model trained on all commits reaches 0.740, so this is ordinary defect prediction and not a sign of the noise. Methods that work by finding the wrong labels therefore have little to work with in this data.

**Batch and online learning on the same labels.** A logistic regression was fitted on the commits of the first half of each tuning project and used to rank the second half. The same model was also learned online from the event stream with the 90-day latency, by stochastic gradient steps, once with the current parameters and once with the average of the parameters over all steps so far \[55\]. Averaging makes the online model depend on all labels seen so far instead of mainly on the recent ones. Table 8.5 gives the AUC on the second halves.

::: {#tab:na-batch}
| Training labels | Batch | Online | Online, averaged |
|:---------------|:---------:|:----------:|:----------------:|
| SZZ             | 0.743 | 0.614  |      0.709       |
| Reference       | 0.728 | 0.700  |      0.728       |

: Table 8.5: AUC on the second half of each tuning project for a logistic regression trained on the SZZ labels (mean of six sets) and on the reference labels.
:::

Trained in batch on the first half, the model ranks the second half as well with SZZ labels as with reference labels, so the information needed for ranking is still present in the SZZ labels. Learned online, the model loses 0.086 AUC with SZZ labels. When its parameters are averaged, most of this loss disappears (0.709 against 0.728): averaging adds 0.095 AUC with SZZ labels but only 0.028 with reference labels. The damage that the noise does to an online learner is therefore mainly a matter of variance: each label carries little information about the true class, and an online learner that relies on a limited number of recent labels does not average enough of them for the errors to cancel. ORB-L shows the same gap on the tuning projects, 0.083 MCC with SZZ labels against 0.109 with reference labels, and changing the settings of its trees did not reduce it (Section 8.11).

These two findings shape the design. Since the wrong labels cannot be recognised, the noise-handling part should not try to find them. Since the damage comes from too little averaging, it should average each label with the labels of other commits, and more strongly the noisier the labels are.

## 8.5 Noise-Handling Parts {#sec:na-parts}

Four parts were built on ORB-L. Three of them use the labels of the commits most similar to the one being learned: for each training example, the $k$ nearest examples among the last 500 training examples are found by the Euclidean distance on the standardised, log-transformed inputs, and $\eta$ denotes the share of them that carry a defect label. Two parts also need to know how noisy the source of the labels is.

**Noise rates.** For each source of labels, the rate of missed defects $r_+ = P(y = 0 \mid \text{defect})$ and the rate of false alarms $r_- = P(y = 1 \mid \text{clean})$ were estimated on the three tuning projects only (Table 8.6). Their sum $r_+ + r_-$ is the *noise share* of a source: the part of a label that carries no information about the true class. It is 0 for the reference labels. The model never sees a reference label of the project on which it learns; it only uses these two rates of the source, estimated once on other projects.

::: {#tab:na-rates}
| Variant | Missed defects $r_+$ | False alarms $r_-$ | Noise share $r_+ + r_-$ |
|:-----------|:------------------:|:-----------------:|:-------------------:|
| B-SZZ   |        0.370         |       0.223        |          0.593          |
| AG-SZZ  |        0.524         |       0.190        |          0.715          |
| MA-SZZ  |        0.512         |       0.196        |          0.707          |
| L-SZZ   |        0.736         |       0.065        |          0.800          |
| R-SZZ   |        0.704         |       0.083        |          0.787          |
| RA-SZZ  |        0.537         |       0.185        |          0.722          |

: Table 8.6: Noise rates of the SZZ variants estimated on the tuning projects.
:::

**Neighbour confidence.** An online form of the closest-list noise identification of Kim et al. \[27\]: a label is trusted less when its neighbours mostly carry the other label. The confidence of a defect label is $\eta / \bar{\eta}$ and that of a clean label $(1 - \eta) / (1 - \bar{\eta})$, where $\bar{\eta}$ is the share of defect labels among the last 500 examples, limited to $[0.05, 1]$ and used like the confidence of damping (Equation 8.2).

**Posterior relabelling.** Under class-conditional noise \[40\] with rates $r_+$ and $r_-$, the probability that a commit is truly defect-inducing given its label $y$ follows from Bayes' rule, with the prior estimated from the neighbours as $\pi = (\eta - r_-)/(1 - r_+ - r_-)$, limited to $[0.01, 0.99]$. The example is then learned with this probability as a soft label.

**Noise-scaled label smoothing.** The label is replaced by a mixture of itself and the labels of its neighbours, $$
q = (1 - a)\, y + a\, \eta, \qquad a = r_+ + r_-, \qquad(8.3)
$$ where $q$ is the soft label and $a$ the noise share of the source. Each label is thereby averaged with the labels of 30 similar commits, which reduces the variance that the noise adds, and the strength of the averaging follows the noise of the source: the reference labels ($a = 0$) are used as given, while the labels of the noisiest variants are mostly replaced by the local share of defect labels. The idea is related to bootstrapping \[56\], which mixes each label with the prediction of the model itself.

**Damping.** The damping of the first version (Equations 8.1 and 8.2), which can be combined with the other parts.

**Learning a soft label.** The published learner trains each tree on an example with an integer weight $k$ drawn from a Poisson distribution whose mean depends on the class (Equations 5.5 and 5.6). A soft label $q$ is learned by training every tree on both labels: the given label $y$ with the weight $q_y k$ and the other label with the weight $(1 - q_y) k'$, where $q_y$ is the probability that the label is $y$ and $k'$ is the learner's own weight for the other class. The class proportions and the buffer of defect-labelled commits still follow the given label, so the class balancing of ORB is not changed. Algorithm 2 gives the training step of the model that was finally selected.

**Algorithm 2: Training step of NA-ORB for a labelled commit $(x, y)$ from a source with noise share $a$. $x$ holds the log-transformed change metrics; $\eta$ is the share of defect labels among the 30 nearest of the last 500 examples; $c$ is the confidence of Equation 8.1; $\lambda$ and $OBF$ are computed as in Equations 5.5 and 5.6.**

| $\eta \gets$ share of defect labels among the 30 nearest recent examples; add $(x, y)$ to them
| $q \gets (1 - a)\, y + a\, \eta$; \ $q_y \gets q$ if $y = 1$, otherwise $1 - q$ ▷ *smoothing*
| $c \gets$ confidence of $y$ given by the ensemble (Equation 8.1) ▷ *damping*
| update the class proportions with $y$; compute $OBF$ from the recent predictions
| **for** each tree $h_j$ of the ensemble **do**
|     $k \gets \lfloor k_0 \cdot OBF \rfloor$ with $k_0 \sim \mathrm{Poisson}(\lambda(y))$ ▷ *as in ORB*
|     **if** $k \ge 1$ **then**
|         train $h_j$ on $(x, y)$ with weight $q_y\,(1 + (k - 1)\,c)$
|     **end if**
|     **if** $q_y < 1$ **then**
|         $k' \gets \lfloor k'_0 \cdot OBF \rfloor$ with $k'_0 \sim \mathrm{Poisson}(\lambda(1 - y))$
|         train $h_j$ on $(x, 1 - y)$ with weight $(1 - q_y)\, k'$
|     **end if**
| **end for**

With every new part switched off, the learner gives the predictions of ORB-L; this was checked on every stream. The additional cost is a search among 500 recent examples per training example.

## 8.6 Development on the Tuning Projects {#sec:na-dev}

The candidates were compared on the three tuning projects with the six SZZ label sets and the reference labels and three seeds, against ORB-L. The rule, fixed in the code before the run, was the following. A candidate is eligible if, averaged over the three projects, its gain over ORB-L on the SZZ labels is positive in MCC and at least $-0.01$ in G-mean, and it changes neither measure on the reference labels by more than 0.02. Among the eligible candidates the best mean rank of the two gains on SZZ labels wins; ties go to the smaller neighbourhood and then to the candidate with fewer parts. Table 8.7 gives the results.

::: {#tab:na-dev2}
+:-----------------------------------------+:-------------:+:-------------:+:-------------:+:-------------:+
|                                          | SZZ labels                    | Reference labels              |
+------------------------------------------+---------------+---------------+---------------+---------------+
| Candidate                                | MCC           | G-mean        | MCC           | G-mean        |
+------------------------------------------+---------------+---------------+---------------+---------------+
| Damping                                  | $+0.005$      | $+0.006$      | $-0.001$      | $-0.002$      |
+------------------------------------------+---------------+---------------+---------------+---------------+
| Neighbour confidence, $k = 30$           | $+0.001$      | $-0.018$      | $+0.007$      | $-0.034$      |
+------------------------------------------+---------------+---------------+---------------+---------------+
| Posterior relabelling, $k = 30$          | $-0.002$      | $-0.066$      | $0.000$       | $0.000$       |
+------------------------------------------+---------------+---------------+---------------+---------------+
| Smoothing, $k = 10$, $a = r_+ + r_-$     | $+0.031$      | $+0.060$      | $0.000$       | $0.000$       |
+------------------------------------------+---------------+---------------+---------------+---------------+
| Smoothing, $k = 30$, $a = r_+ + r_-$     | $+0.048$      | $+0.078$      | $0.000$       | $0.000$       |
+------------------------------------------+---------------+---------------+---------------+---------------+
| Smoothing, $k = 50$, $a = r_+ + r_-$     | $+0.042$      | $+0.076$      | $0.000$       | $0.000$       |
+------------------------------------------+---------------+---------------+---------------+---------------+
| Smoothing, $k = 100$, $a = r_+ + r_-$    | $+0.031$      | $+0.070$      | $0.000$       | $0.000$       |
+------------------------------------------+---------------+---------------+---------------+---------------+
| Smoothing, $k = 30$, $a = (r_+ + r_-)^2$ | $+0.041$      | $+0.073$      | $0.000$       | $0.000$       |
+------------------------------------------+---------------+---------------+---------------+---------------+
| Smoothing, $k = 50$, $a = (r_+ + r_-)^2$ | $+0.037$      | $+0.075$      | $0.000$       | $0.000$       |
+------------------------------------------+---------------+---------------+---------------+---------------+
| Smoothing, $k = 30$, window 1,000        | $+0.046$      | $+0.076$      | $0.000$       | $0.000$       |
+------------------------------------------+---------------+---------------+---------------+---------------+
| Smoothing, $k = 30$, and damping         | $+0.053$      | $+0.085$      | $-0.001$      | $-0.002$      |
+------------------------------------------+---------------+---------------+---------------+---------------+
| *Controls: the same strength $a = 0.72$ for every source*                                                |
+------------------------------------------+---------------+---------------+---------------+---------------+
| Fixed smoothing, $k = 30$                | $+0.048$      | $+0.077$      | $+0.014$      | $+0.049$      |
+------------------------------------------+---------------+---------------+---------------+---------------+
| Fixed smoothing, $k = 50$                | $+0.045$      | $+0.081$      | $+0.018$      | $+0.055$      |
+------------------------------------------+---------------+---------------+---------------+---------------+

: Table 8.7: Development of the noise-handling part on the tuning projects: gain over ORB-L on the SZZ labels (mean of the six sets) and on the reference labels. $k$ is the number of neighbours, $a$ the smoothing strength.
:::

Neighbour confidence and posterior relabelling were not eligible. Posterior relabelling lowered the G-mean strongly: with SZZ precision of about 20%, the posterior probability of a defect label is low for most commits, so the model learns far fewer defect examples, as it would with the reference labels. Every form of smoothing gained in both measures on the SZZ labels, and the rule selected smoothing with 30 neighbours and strength $a = r_+ + r_-$ together with damping. This is NA-ORB. The controls apply the average strength of the SZZ variants also to the reference labels. There they gain 0.014 to 0.018 MCC, against 0.045 to 0.048 on SZZ labels, so on the tuning projects about two thirds of the gain in MCC was specific to noisy labels, while the gain in G-mean appeared on both.

## 8.7 Registered Results {#sec:na-test}

The test used the 18 test projects, the six SZZ label sets and the reference labels, and ten seeds, with ORB (tuned), ORB-L, ORB-L with damping, NA-ORB and the fixed-smoothing control. Four primary hypotheses were corrected together with the method of Holm: NA-ORB is better than ORB (tuned) on the SZZ labels in MCC (P1) and G-mean (P2), NA-ORB is better than ORB-L on the SZZ labels in MCC (P3), and it is not worse than ORB-L in G-mean by more than 0.01 (P4). For each project the values are averaged over the six SZZ label sets. Two further hypotheses tested whether the gain is specific to noisy labels (Section 8.8), and fourteen secondary tests compare NA-ORB with ORB-L on each SZZ label set and with ORB-L with damping. Table 8.8 gives the results.

::: {#tab:na-tests}
+---------------------------+------------+------------+------------+------------------------+------------+------------------+
| Test                      | NA-ORB     | Other      | Difference | 95% CI                 | Projects   | $p$ (Holm)       |
+:==========================+:===========+:==========:+:==========:+:======================:+:==========:+:================:+
| *Primary, on the six SZZ label sets*                                                                                      |
+---------------------------+------------+------------+------------+------------------------+------------+------------------+
| P1: MCC vs ORB (tuned)    | 0.095      | 0.028      | $+0.063$   | \[$+0.041$, $+0.088$\] | 17/18      | $<$<!-- -->0.001 |
+---------------------------+------------+------------+------------+------------------------+------------+------------------+
| P2: G-mean vs ORB (tuned) | 0.508      | 0.419      | $+0.083$   | \[$+0.061$, $+0.108$\] | 18/18      | $<$<!-- -->0.001 |
+---------------------------+------------+------------+------------+------------------------+------------+------------------+
| P3: MCC vs ORB-L          | 0.095      | 0.080      | $+0.009$   | \[$-0.002$, $+0.019$\] | 13/18      | 0.18             |
+---------------------------+------------+------------+------------+------------------------+------------+------------------+
| P4: G-mean vs ORB-L       | 0.508      | 0.473      | $+0.026$   | \[$+0.013$, $+0.041$\] | 16/18      | $<$<!-- -->0.001 |
+---------------------------+------------+------------+------------+------------------------+------------+------------------+
| *Secondary, against ORB-L, MCC*                                                                                           |
+---------------------------+------------+------------+------------+------------------------+------------+------------------+
| B-SZZ                     | 0.104      | 0.099      | $+0.003$   | \[$-0.008$, $+0.015$\] | 12/18      | 1.00             |
+---------------------------+------------+------------+------------+------------------------+------------+------------------+
| AG-SZZ                    | 0.090      | 0.070      | $+0.013$   | \[$-0.007$, $+0.038$\] | 12/18      | 1.00             |
+---------------------------+------------+------------+------------+------------------------+------------+------------------+
| MA-SZZ                    | 0.094      | 0.072      | $+0.014$   | \[$-0.004$, $+0.032$\] | 13/18      | 0.76             |
+---------------------------+------------+------------+------------+------------------------+------------+------------------+
| L-SZZ                     | 0.110      | 0.098      | $+0.011$   | \[$-0.009$, $+0.028$\] | 12/18      | 1.00             |
+---------------------------+------------+------------+------------+------------------------+------------+------------------+
| R-SZZ                     | 0.074      | 0.062      | $+0.005$   | \[$-0.015$, $+0.025$\] | 11/18      | 1.00             |
+---------------------------+------------+------------+------------+------------------------+------------+------------------+
| RA-SZZ                    | 0.101      | 0.080      | $+0.017$   | \[$-0.004$, $+0.030$\] | 13/18      | 0.66             |
+---------------------------+------------+------------+------------+------------------------+------------+------------------+
| *Secondary, against ORB-L, G-mean*                                                                                        |
+---------------------------+------------+------------+------------+------------------------+------------+------------------+
| B-SZZ                     | 0.524      | 0.512      | $+0.009$   | \[$-0.004$, $+0.024$\] | 11/18      | 1.00             |
+---------------------------+------------+------------+------------+------------------------+------------+------------------+
| AG-SZZ                    | 0.505      | 0.465      | $+0.033$   | \[$+0.011$, $+0.055$\] | 14/18      | 0.19             |
+---------------------------+------------+------------+------------+------------------------+------------+------------------+
| MA-SZZ                    | 0.511      | 0.471      | $+0.034$   | \[$+0.011$, $+0.064$\] | 15/18      | 0.19             |
+---------------------------+------------+------------+------------+------------------------+------------+------------------+
| L-SZZ                     | 0.507      | 0.470      | $+0.025$   | \[$-0.002$, $+0.061$\] | 11/18      | 0.66             |
+---------------------------+------------+------------+------------+------------------------+------------+------------------+
| R-SZZ                     | 0.488      | 0.445      | $+0.027$   | \[$+0.007$, $+0.060$\] | 13/18      | 0.21             |
+---------------------------+------------+------------+------------+------------------------+------------+------------------+
| RA-SZZ                    | 0.515      | 0.476      | $+0.028$   | \[$+0.012$, $+0.065$\] | 16/18      | 0.11             |
+---------------------------+------------+------------+------------+------------------------+------------+------------------+
| *Secondary, against ORB-L with damping*                                                                                   |
+---------------------------+------------+------------+------------+------------------------+------------+------------------+
| MCC                       | 0.095      | 0.087      | $-0.000$   | \[$-0.007$, $+0.007$\] | 8/18       | 1.00             |
+---------------------------+------------+------------+------------+------------------------+------------+------------------+
| G-mean                    | 0.508      | 0.479      | $+0.016$   | \[$+0.007$, $+0.033$\] | 15/18      | 0.11             |
+---------------------------+------------+------------+------------+------------------------+------------+------------------+

: Table 8.8: Registered tests of NA-ORB (18 test projects, ten seeds, time-averaged values). "Projects" is the number of projects in which NA-ORB is better.
:::

P1, P2 and P4 pass and P3 does not. NA-ORB is clearly better than the tuned ORB on SZZ labels, in MCC (0.095 against 0.028, 17 of 18 projects) and in G-mean (0.508 against 0.419, all 18 projects), so the requirement of the thesis is met. Against ORB-L, its G-mean is higher by 0.026 (16 of 18 projects), but its MCC is higher by only 0.009 (Hodges--Lehmann; 0.015 in the mean), the interval includes zero and the test is not significant. In the mean, NA-ORB gains in MCC over ORB-L for every SZZ label set, but none of the differences is significant on its own. Compared with the first version (ORB-L with damping), smoothing adds G-mean (0.016) and no MCC. On the reference labels NA-ORB gives exactly the predictions of ORB-L with damping, since the noise share of the reference labels is zero; this was verified for every project and seed. (The check registered with the test compared NA-ORB with ORB-L instead of ORB-L with damping, which was a mistake in the registration, since NA-ORB keeps the damping of the first version.)

The gain on the tuning projects did not carry over in full. There, smoothing added 0.048 MCC, but most of it came from the two smaller and noisier tuning projects (0.080 on commons-scxml and 0.069 on opennlp, against 0.008 on commons-math). On the test projects the gain in MCC varies from $-0.031$ to $+0.188$ between projects and is not related to their size or to how noisy their SZZ labels are (exploratory, Spearman correlations of 0.02 and 0.11).

## 8.8 Is the Gain Specific to Noisy Labels? {#sec:na-specific}

Since the smoothing strength is zero for the reference labels, NA-ORB cannot gain there by construction. Whether smoothing helps only when labels are noisy was therefore tested with the fixed-smoothing control, which applies the average strength $a = 0.72$ to every source. The first hypothesis (N1) states that the control gains more MCC over ORB-L on the SZZ labels than on the reference labels; the second (N2) states that within a project, NA-ORB's gain over ORB-L across the six SZZ variants increases with their noise share. Neither passed. The control gains 0.017 MCC on SZZ labels and 0.010 on the reference labels ($p = 0.45$), and the median correlation between noise share and gain is 0.17 ($p = 0.20$ after Holm). Figure 8.1 shows the gains for each source.

![Figure 8.1: Gain over ORB-L in MCC (a) and G-mean (b) for each source of training labels, ordered by its noise share (18 test projects; means with 95% bootstrap intervals). NA-ORB uses the noise share of each source as its smoothing strength; fixed smoothing uses 0.72 for every source.](fig_gain_noise.png){#fig:na-gain}

On the real labels the test projects provide, the gain of smoothing in MCC is therefore small, and part of it would also appear with clean labels. The real SZZ variants differ in more than their noise share, however, and their errors depend on the commit, so they are a weak test of a dose-response relation. Controlled noise is a cleaner test, and it is examined next.

## 8.9 Behaviour under Injected Noise {#sec:na-dose}

Noise was injected into the reference labels of the 18 test projects at six doses (5% to 30% of the labels flipped) with three profiles: symmetric flips, class-conditional flips with the rates of RA-SZZ, and *size-dependent* flips with the same class-level rates, where false alarms are concentrated in large commits and missed defects in small ones, as with real SZZ labels (Chapter 6). Injected false alarms received fix times drawn from the project's own fix delays, as in Chapter 7. ORB (tuned), ORB-L and NA-ORB were run with ten seeds; the smoothing strength of NA-ORB was the noise share of each profile and dose, measured by applying the same injection to the tuning projects. Table 8.9 and Figure 8.2 give the results (exploratory; Holm over twelve tests, including the G-mean differences of the log transform, which are not shown).

::: {#tab:na-dose}
+----------------+--------------+---------------------------------+--------------+------------------+-----------------+
| Profile        | Measure      | Difference \[95% CI\]           | Projects     | $p$ (Holm)       | Trend with dose |
+:===============+:=============+:===============================:+:============:+:================:+:===============:+
| *NA-ORB against ORB-L (the noise-handling part)*                                                                    |
+----------------+--------------+---------------------------------+--------------+------------------+-----------------+
| Symmetric      | MCC          | $+0.018$ \[$+0.011$, $+0.028$\] | 16/18        | 0.001            | $-0.11$         |
+----------------+--------------+---------------------------------+--------------+------------------+-----------------+
|                | G-mean       | $+0.026$ \[$+0.016$, $+0.033$\] | 16/18        | 0.001            | $+0.11$         |
+----------------+--------------+---------------------------------+--------------+------------------+-----------------+
| RA-SZZ rates   | MCC          | $+0.019$ \[$+0.010$, $+0.028$\] | 15/18        | 0.003            | $-0.14$         |
+----------------+--------------+---------------------------------+--------------+------------------+-----------------+
|                | G-mean       | $+0.029$ \[$+0.019$, $+0.039$\] | 16/18        | $<$<!-- -->0.001 | $-0.34$         |
+----------------+--------------+---------------------------------+--------------+------------------+-----------------+
| Size-dependent | MCC          | $+0.007$ \[$+0.000$, $+0.013$\] | 12/18        | 0.06             | $-0.31$         |
+----------------+--------------+---------------------------------+--------------+------------------+-----------------+
|                | G-mean       | $+0.012$ \[$+0.005$, $+0.020$\] | 15/18        | 0.009            | $-0.20$         |
+----------------+--------------+---------------------------------+--------------+------------------+-----------------+
| *ORB-L against ORB (tuned) (the log transform)*                                                                     |
+----------------+--------------+---------------------------------+--------------+------------------+-----------------+
| Symmetric      | MCC          | $+0.028$ \[$+0.018$, $+0.037$\] | 16/18        | $<$<!-- -->0.001 | $-0.69$         |
+----------------+--------------+---------------------------------+--------------+------------------+-----------------+
| RA-SZZ rates   | MCC          | $+0.029$ \[$+0.021$, $+0.040$\] | 18/18        | $<$<!-- -->0.001 | $-0.66$         |
+----------------+--------------+---------------------------------+--------------+------------------+-----------------+
| Size-dependent | MCC          | $+0.050$ \[$+0.034$, $+0.061$\] | 17/18        | $<$<!-- -->0.001 | $-0.37$         |
+----------------+--------------+---------------------------------+--------------+------------------+-----------------+

: Table 8.9: Injected noise, 18 test projects: differences averaged over the six doses, and the median per-project Spearman correlation of the difference with the dose.
:::

![Figure 8.2: Injected noise, 18 test projects: (a) MCC of NA-ORB minus that of ORB-L; (b) MCC of ORB-L minus that of ORB (tuned), for each profile and dose.](fig_ns_dose.png){#fig:na-dose}

Under random noise, the noise-handling part works as intended. NA-ORB is better than ORB-L by 0.018 to 0.019 MCC and 0.026 to 0.029 G-mean, in 15 or 16 of the 18 projects, and the gain is present at every dose, while without noise the two models differ only by the damping (0.003 MCC). The gain does not grow with the dose; it stays about constant in absolute terms while the MCC of ORB-L falls, so its relative size grows. The log transform behaves the other way: its gain is significant but shrinks as the noise grows, which confirms that it is not a treatment of the noise.

Under size-dependent noise the picture is different. Such noise hardly lowers the performance of ORB-L (from 0.113 MCC at 5% to 0.109 at 30%), because flipping clean large commits to defect-inducing and defect-inducing small commits to clean reinforces the relation between size and defects that the model learns anyway. There is little damage to repair, and smoothing adds only 0.007 MCC. Since the commits of a neighbourhood have similar sizes, they also share the same error rates, and averaging their labels cannot remove a bias that they have in common.

## 8.10 Behaviour of the Model

Figure 8.3 shows the four models for each source of labels and Figure 8.4 the individual projects. Table 8.10 shows what the models predict on the SZZ label sets of the test projects; the proportion of defect-introducing commits is 8.5%.

![Figure 8.3: Mean MCC and G-mean of ORB (tuned), ORB-L, ORB-L with damping and NA-ORB for each source of training labels (18 test projects). All models are scored against the reference labels.](fig_models.png){#fig:na-models}

![Figure 8.4: MCC (a) and G-mean (b) of NA-ORB against ORB (tuned) and ORB-L for each of the 18 test projects, averaged over the six SZZ label sets. Points above the dashed line are projects in which NA-ORB is better.](fig_paired.png){#fig:na-paired}

::: {#tab:na-behaviour}
| Model              | Flagged | Precision | Recall | Recall of clean | Cost of noise |
|:-----------------|:-----------:|:------------:|:----------:|:---------------:|:--------------:|
| ORB (tuned)        |  33.7%  |   0.097   | 0.381  |      0.667      |     0.052     |
| ORB-L              |  32.4%  |   0.122   | 0.462  |      0.689      |     0.042     |
| ORB-L with damping |  31.7%  |   0.129   | 0.475  |      0.698      |     0.037     |
| NA-ORB             |  36.4%  |   0.126   | 0.536  |      0.652      |     0.029     |

: Table 8.10: Predictions of the models on SZZ labels (pooled over commits, six label sets and ten seeds, 18 test projects; recall and precision with respect to the reference labels), and the cost of the noise: MCC on the reference labels minus MCC on the SZZ labels (mean over projects).
:::

Smoothing changes the predictions in a consistent way. NA-ORB flags more commits than ORB-L, finds more of the defect-introducing ones (recall 0.536 against 0.462) at about the same precision, and gives up some recall of the clean commits. This raises the G-mean, which rewards balanced recall of the two classes, more than the MCC. The mean training weight of a defect label falls from 22.7 to 4.5, because each defect label is shared with its neighbours. The cost of the noise, the loss of MCC when SZZ labels replace the reference labels, falls from 0.052 for the tuned ORB to 0.042 with the log transform and to 0.029 for NA-ORB; the step from ORB-L to NA-ORB is not significant (exploratory, $p = 0.42$). The model remains a weak predictor in absolute terms: it flags about one commit in three, and about one flagged commit in eight is defect-introducing according to the reference.

## 8.11 Further Attempts {#sec:na-further}

Further ways of acting on the noise were tried on the tuning projects with two seeds, alongside ORB-L and NA-ORB (exploratory). None gave a gain that was specific to noisy labels, and none was taken to the test projects. In this run NA-ORB gained 0.054 MCC and 0.084 G-mean over ORB-L on the SZZ labels of the tuning projects.

- *Settings of the trees and of ORB.* A larger grace period (1,000 and 5,000), a stricter split confidence, a smaller tie threshold, majority-class leaves, 120 instead of 40 trees, limits of 2 and 4 on the training weight, no boosting, a prediction window of 500 and a slower decay of the class proportions (0.999). On SZZ labels they changed the MCC by $-0.022$ to $+0.006$, and none reduced the gap between SZZ and reference labels. The limits, the removal of boosting and the slower decay lowered the G-mean by 0.10 to 0.24.

- *Gini impurity.* Decision trees that split on Gini impurity learn the same tree from data with symmetric label noise as from clean data when the leaves contain enough examples \[57\]. With the Gini criterion, the MCC on SZZ labels rose by only 0.002, while the MCC on the reference labels rose by 0.035, so the change helps clean labels rather than noisy ones.

- *Bootstrapping with an averaged model.* Following the finding of Section 8.4, the neighbourhood in Equation 8.3 was replaced by an online logistic regression with averaged parameters, learned from the same labels, or by the mean of this model and the neighbourhood. The MCC on SZZ labels rose by 0.001 and 0.015 respectively, against 0.054 with the neighbourhood alone. Such a model gives every commit some probability of being defect-inducing, so every clean label receives a share of defect weight, which the oversampling of ORB multiplies; with the averaged model alone the learner flagged 48% of the commits. The labels of the nearest commits are mostly all clean in clean regions and do not have this effect.

- *Agreement between the SZZ variants.* Since the variants agree with each other much more than with the reference labels, their agreement does not indicate which labels are correct (AUC 0.51, Table 8.4), and it was not used.

## 8.12 External Check on the Datasets of ORB's Authors {#sec:na-published}

As a check on other projects, the first version was run without any change on the ten datasets of the paper that introduced ORB \[12\], with the label timing of those datasets and ten seeds. These datasets have no independent reference labels, so the models are trained and scored with their SZZ labels, and the check measures agreement with SZZ rather than with the true defects. The settings of ORB used here were chosen by its authors for these datasets. Table 8.11 and Figure 8.5 give the results (exploratory; Holm over six comparisons). NA-ORB itself could not be checked in this way: its smoothing strength depends on the noise rates of the labels, which cannot be estimated without reference labels, and scoring against SZZ labels would count a correction of wrong labels as an error.

::: {#tab:na-authors}
| Comparison | Measure | ORB-L with damping | Other | Difference | Projects | $p$ (Holm) |
|:-----------------|:-----------:|:-----------------:|:---------:|:-------------:|:-----------:|:-------------:|
| Against ORB | MCC | 0.322 | 0.245 | $+0.074$ | 10/10 | 0.012 |
|  | G-mean | 0.647 | 0.599 | $+0.047$ | 9/10 | 0.016 |
| Against ORB (tuned) | MCC | 0.322 | 0.246 | $+0.075$ | 10/10 | 0.012 |
|  | G-mean | 0.647 | 0.601 | $+0.046$ | 9/10 | 0.016 |
| Against ORB-L | MCC | 0.322 | 0.316 | $+0.008$ | 9/10 | 0.17 |

: Table 8.11: ORB-L with damping on the ten datasets of Cabral et al. (time-averaged values, scored against the datasets' SZZ labels).
:::

![Figure 8.5: MCC (a) and G-mean (b) of ORB, ORB (tuned) and ORB-L with damping on the ten datasets of Cabral et al., scored against their SZZ labels.](fig_authors.png){#fig:na-authors}

The first version is better than ORB at its authors' own settings on every dataset in MCC and on nine of ten in G-mean. The data, the projects and the source of the labels differ from JIT-Defects4J, so this supports the generality of the gain of the log transform, although it cannot show whether the model is closer to the true defects there.

## 8.13 Discussion and Answer to RQ4

RQ4 asked whether an online learner can be modified so that it loses less performance when it is trained on SZZ labels, without access to clean labels and without losing performance when the labels are clean.

On the projects studied, the answer is yes for the performance on noisy labels, and only in part for the claim that the gain comes from handling the noise. NA-ORB is better than the tuned published ORB on the SZZ labels in both MCC and G-mean (in 17 and 18 of the 18 projects), its mean is higher for each of the six variants, and it is not worse on clean labels. Its noise-handling part, neighbourhood label smoothing whose strength follows the noise share of the labels, raises the G-mean significantly over the same learner without it, reduces the cost of the noise in the mean from 0.042 to 0.029 MCC (not significantly), and under injected random noise it improves both measures at every dose. On the real SZZ labels of the test projects, however, its gain in MCC (0.009 to 0.015) is not significant, and a fixed amount of smoothing gains almost as much on clean labels.

Several points must be stated.

- *Most of the gain over ORB is not specific to noise.* The log transform of the change metrics gives the largest part of the improvement and helps on clean labels as much as on SZZ labels; under injected noise its gain shrinks as the noise grows.

- *The wrong SZZ labels cannot be recognised individually.* They look like correct ones in every property examined (AUC at most 0.60), which limits any method that tries to find and correct them. The noise harms an online learner mainly through variance, and smoothing, the part that helped, is aimed at this.

- *Structured noise is harder.* When the errors follow commit size, as with real SZZ labels, neighbouring commits share them, and averaging their labels removes little. This is one explanation for the small gain on real labels compared with random noise.

- *The noise rates must be known.* The smoothing strength of NA-ORB is set from noise rates estimated on three projects with reference labels and used unchanged for every project, although the rates differ considerably between projects (Chapter 6).

- *The development projects were few.* The large gain of smoothing on the tuning projects came mainly from two small projects and did not carry over in full; three projects are a weak basis for selecting a model.

- *The test projects were not new.* Both versions were tested on the same 18 projects, which had also been used in earlier parts of this thesis. The settings were selected only on the tuning projects, but no further projects with reference labels are available.

- *The model is still weak in absolute terms*, with a mean MCC of 0.095 on SZZ labels.

The development also gives results of its own. Methods that look for wrong labels, by neighbour disagreement or by a posterior under class-conditional noise, did not help; removing or down-weighting defect labels with a fixed limit lowers the recall of the defect class; and label quality still matters under NA-ORB, which reaches 0.125 MCC with the reference labels against at most 0.110 with any SZZ variant.

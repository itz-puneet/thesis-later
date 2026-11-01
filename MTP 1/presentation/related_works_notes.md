# Notes on the related works (slides 6 and 7)

These notes are for questions asked while you are on the two Related Works slides. For each paper there is a one-line answer, what the authors did, what they found, why it is on your slide, and short answers to the questions most likely to be asked.

The figures were checked against the abstracts of the papers (and the full text for Kamei et al. and Rosa et al.). If you are asked for a detail that is not written here, say that you will check the paper. Do not guess.

---

## Slide 6: how the labels are made and how wrong they are

### 1. Śliwerski, Zimmermann and Zeller (2005), "When Do Changes Induce Fixes?"

**In one line.** This is the paper that introduced the SZZ algorithm. The name comes from the initials of the three authors.

**What they did.** They linked the version archive (CVS) with the bug database (Bugzilla) of Mozilla and Eclipse. First, they found the bug-fixing changes by looking for bug numbers and keywords in the commit messages. Second, for every line that a fix modified or deleted, they used the annotate command (now called blame) to find the earlier change that last touched that line. Changes made after the bug was reported were dropped, since they cannot have caused it. The remaining changes are called fix-inducing.

**What they found.** Fix-inducing changes are larger than other changes, and changes made on Fridays are the most likely to need a fix later.

**Why it is on the slide.** Every label used in JIT-SDP comes from this algorithm or from a variant of it. Its two assumptions are the source of the noise that I study: that the lines changed by the fix are the faulty lines, and that the last change to such a line introduced the fault.

**If asked: what are its weaknesses?** Three. A fix often contains unrelated changes, and SZZ traces them too. The last change to a line may be cosmetic, such as re-indentation, so blame points to the wrong commit. And a fix that only adds new lines cannot be traced at all.

**If asked: what does blame do?** For each line of a file it reports the commit that last changed that line.

### 2. da Costa et al. (2017), "A Framework for Evaluating the Results of the SZZ Approach"

**In one line.** A way to judge SZZ implementations when no ground truth is available, together with a new variant, MA-SZZ.

**What they did.** They proposed three criteria. Earliest bug appearance: does the blamed change come before the earliest version that the bug report says is affected? Future impact: how many later bugs is one change blamed for? Realism of bug introduction: how far apart in time are the changes blamed for the same bug? They applied these to five SZZ implementations on ten open-source projects.

**What they found.** The existing implementations still lack mechanisms to identify bug-introducing changes accurately. Improvements proposed earlier tend to inflate the number of incorrectly identified changes, a single change may be blamed for hundreds of later bugs, and for at least 46% of the bugs the blamed changes are years apart from one another.

**MA-SZZ.** It builds on AG-SZZ and ignores meta-changes.

**How my work differs.** Their criteria are indirect checks of plausibility. I compare the SZZ labels directly with reference labels, commit by commit.

**If asked: what is a meta-change?** A commit that changes the structure of the repository and not the code, for example a merge, a branch change or a change of file properties.

### 3. Rosa et al. (2021), "Evaluating SZZ Implementations Through a Developer-Informed Oracle"

**In one line.** The first evaluation of SZZ variants against what the developers themselves said.

**What they did.** They searched 19.6 million GitHub commits for bug-fixing commits whose message names the commit that introduced the bug. Candidates were found with natural language processing and then checked manually by four evaluators. The result is an oracle of 1,930 bug-fixing commits in eight programming languages. They ran the SZZ variants on these commits.

**What they found.** R-SZZ was the best, with a precision of 0.66, a recall of 0.57 and an F-measure of 0.61. B-SZZ had a recall of 0.69 but a precision of only 0.39. So even the best variant is wrong in about one case out of three. They also released PySZZ, the implementation I will use (version 2, from their journal extension of 2023).

**How my work differs.** Their oracle has only bug-fixing commits and their introducing commits. It has no clean commits, so it cannot give a false-alarm rate over the history of a project, and it cannot be used to train or test a prediction model. It also covers only fixes where the developer knew and named the introducing commit. I measure the noise over all commits of 21 projects.

**If asked: why not use their oracle?** Because it contains no clean commits. A JIT-SDP model needs a label for every commit.

### 4. Herbold et al. (2022), "A Fine-grained Data Set and Analysis of Tangling in Bug Fixing Commits"

**In one line.** They measured, line by line, how much of a bug-fixing commit is really the fix.

**What they did.** In a large crowd-sourced study, every changed line of the bug-fixing commits of several Apache Java projects was labelled by four participants, for example as bug fix, test, documentation, refactoring or unrelated improvement. A label is accepted when at least three of the four agree. The dataset is called LLTC4J.

**What they found.** Only 17% to 32% of all changed lines contribute to the bug fix. In production code files alone the share is 66% to 87%. For about 11% of the lines the participants disagreed. They estimate that 3% to 47% of the data is noisy without manual untangling, depending on the use.

**Why it is on the slide.** It quantifies the cause of the wrong labels of SZZ. Its dataset is also the basis of my reference labels, through JIT-Defects4J.

**If asked: 17% to 32% looks very low. Why?** Because all changed lines are counted, including tests, documentation and comments. In production code files it is 66% to 87%. That still leaves 13% to 34% of the changed production lines that are not part of the fix, and SZZ traces those lines as well.

**If asked: what is a tangled commit?** A commit that mixes several unrelated changes, for example a bug fix together with a refactoring.

### 5. Fan et al. (2021), "The Impact of Mislabeled Changes by SZZ on Just-in-Time Defect Prediction"

**In one line.** This is the study closest to mine. It asks whether the changes mislabelled by SZZ harm JIT-SDP models.

**What they did.** They labelled 126,526 changes from ten Apache projects with four variants: B-SZZ, AG-SZZ, MA-SZZ and RA-SZZ. They regarded RA-SZZ as the variant least likely to mislabel, and built the test set with it. The labels of the other variants were then compared against it.

**What they found.** The changes mislabelled by B-SZZ and MA-SZZ do not reduce the prediction performance considerably. Those mislabelled by AG-SZZ cause a statistically significant reduction of 1% to 5% on average. In terms of inspection effort, B-SZZ leads to 9% to 10% more wasted effort and AG-SZZ to 1% to 15% more. The most important metric, the number of modified files, is robust to the noise.

**How my work differs.** This is the answer to remember.

1. Their reference is itself an SZZ variant. Errors that all variants share, such as those caused by tangled changes, stay invisible, and the noise of RA-SZZ itself cannot be measured. My reference labels come from manually validated bug-fixing lines.
2. They do not consider the delayed arrival of labels. I evaluate an online learner under verification latency.
3. I include six variants, also L-SZZ and R-SZZ, and I plan to separate the effect of the labels from the effect of the evaluation procedure.

**If asked: they found only a small effect. Why do you expect more?** Their effect is measured relative to another SZZ variant, so it can only show the differences between variants. It cannot show the errors that the variants have in common. Whether the effect is larger against independent labels is what my second objective will measure. I do not claim the answer in advance.

---

## Slide 7: how the models are built and evaluated

### 6. Kamei et al. (2013), "A Large-Scale Empirical Study of Just-in-Time Quality Assurance"

**In one line.** The foundational study of the area. It introduced the term just-in-time and the fourteen change metrics.

**What they did.** They studied six open-source projects (Bugzilla, Columba, Eclipse JDT, Eclipse Platform, Mozilla and PostgreSQL) and five commercial projects. Each change is described by fourteen metrics in five groups, and a logistic regression model predicts whether it is defect-inducing. The labels came from SZZ, and the evaluation used 10-fold cross-validation.

**What they found.** An average accuracy of 68% and a recall of 64%. With an effort-aware model, 35% of the defect-inducing changes can be found with only 20% of the effort needed to inspect all changes. In the open-source projects the number of modified files, the relative churn and whether the change is a fix increase the risk.

**Why it is on the slide.** I use the same fourteen metrics as features. This study also set the pattern that most later work follows, namely SZZ labels and cross-validation, and these are the two practices that my thesis examines.

**If asked: what are the fourteen metrics?** Diffusion: NS, ND, NF and Entropy (subsystems, directories and files modified, and how the change is spread over the files). Size: LA, LD and LT (lines added, lines deleted, lines in the files before the change). Purpose: FIX. History: NDEV, AGE and NUC (developers, time since the last change, and unique changes of the modified files). Experience: EXP, REXP and SEXP (overall, recent and subsystem experience of the developer).

**If asked: why just-in-time?** Because the prediction is made when the change is submitted, while it is still fresh in the developer's mind.

### 7. McIntosh and Kamei (2018), "Are Fix-Inducing Changes a Moving Target?"

**In one line.** It shows that what makes a change risky does not stay the same over time.

**What they did.** A longitudinal study of 37,524 changes from Qt (25,150) and OpenStack (12,374). Models were trained on one period and tested on later periods.

**What they found.** A model loses a large part of its discriminatory power about one year after it was trained, and the importance of the different properties fluctuates as the project evolves. Models should therefore be retrained with recent data.

**Why it is on the slide.** It is the reason to evaluate in time order and to use a learner that is updated continuously. A random split hides this effect.

**If asked: what is this effect called?** Concept drift.

### 8. Cabral et al. (2019), "Class Imbalance Evolution and Verification Latency in Just-in-Time Software Defect Prediction"

**In one line.** The first study that treats JIT-SDP as online learning with delayed labels. It proposes the ORB learner.

**What they did.** On ten GitHub projects, the commits are processed as a stream. A commit becomes a clean training example when a waiting period of 90 days has passed without a defect being linked to it, and a defect-inducing example as soon as a defect is linked to it.

**What they found.** The proportion of the two classes seen by the learner changes over time. They call this class imbalance evolution, and it hurts the existing methods (up to 97.2% lower G-mean). Their method, ORB, keeps top-ranked G-means and gives up to 63.59% more balanced recalls on the two classes.

**How my work differs.** They take the labels that finally arrive as correct. I use their evaluation procedure and their learner, and ask what happens when the arriving labels are noisy.

**If asked: what is verification latency?** The delay between the time a commit is made and the time its true label becomes known.

**If asked: how does ORB work?** It is an online ensemble that oversamples the minority class. In addition it watches its own recent predictions. If it predicts one class too often, it increases the resampling rate of the other class.

**If asked: what is G-mean?** The geometric mean of the recall on the two classes. It is zero if one class is never recognised.

**If asked: why 90 days?** It is the waiting period used by Cabral et al. I keep it so that my setting is comparable with theirs.

### 9. Zeng et al. (2021), "Deep Just-in-Time Defect Prediction: How Far Are We?"

**In one line.** It checks whether deep learning really helps JIT-SDP, and finds that a model with one feature does as well.

**What they did.** They replicated the deep models DeepJIT and CC2Vec on a dataset of 310,370 changes, about eight times larger than the original one.

**What they found.** CC2Vec does not consistently beat DeepJIT, and neither consistently beats the traditional approaches. A logistic regression that uses only the number of added lines, called LApredict, outperforms both in most cases and is tens of thousands of times faster to train and to test.

**Why it is on the slide.** LApredict is the simplest of my three models. Since complexity does not guarantee better prediction, I include models of different complexity and will see whether label noise affects them differently.

**If asked: why do you not use deep models?** For two reasons. This paper shows that they do not consistently perform better. And they need the code tokens as input, whereas I give all three models the same fourteen metrics, so that differences between models are not caused by different inputs.

### 10. Ni et al. (2022), "The Best of Both Worlds"

**In one line.** The source of my dataset, JIT-Defects4J. The paper also proposes the JIT-Fine model.

**What they did.** They built JIT-Defects4J from LLTC4J, the dataset of Herbold et al. It has 27,319 commits from 21 Java projects, of which 2,332 are defect-introducing and 24,987 are clean. The bug-fixing lines confirmed by at least three of four annotators were traced back with git blame to the commits that introduced them. JIT-Fine combines semantic features from a pre-trained code model (CodeBERT) with the fourteen expert metrics, and predicts both the defective commit and the defective lines.

**What they found.** JIT-Fine outperforms six baseline approaches on ten performance measures.

**Why it is on the slide.** I use the dataset and not the model. Its labels do not come from the SZZ variants that I want to assess.

**If asked: these labels also use blame. Are they not SZZ labels too?** The last step is the same, but the starting point is different. Only the lines that were confirmed as part of the fix are traced. So the error caused by tangled changes is removed. An error of blame itself, such as a cosmetic last change, remains in both. For this reason I call them reference labels and not ground truth, and the noise I measure should be read as a lower bound.

**If asked: why only Java projects of Apache?** Because the manual line labels exist only for these projects. It is a limitation, and I will state it as a threat to generalisation.

---

## The six SZZ variants, in case a name is asked

| Variant | Proposed by | Idea |
|---|---|---|
| B-SZZ | Śliwerski et al., 2005 | The original. Every line modified or deleted by the fix is traced back with blame. |
| AG-SZZ | Kim et al., 2006 | Uses an annotation graph and ignores blank lines, comments and formatting changes. |
| MA-SZZ | da Costa et al., 2017 | Builds on AG-SZZ and ignores meta-changes (merges, branch and property changes). |
| R-SZZ | Davies et al., 2014 | Keeps only the most recent candidate commit for each fix. |
| L-SZZ | Davies et al., 2014 | Keeps only the candidate commit with the largest number of changed lines. |
| RA-SZZ | Neto et al., 2018 | Ignores lines changed by refactoring. Available for Java only. |

## Questions about the two slides as a whole

**Which of these is closest to your work, and what is new in yours?** Fan et al. They compare SZZ variants with another SZZ variant in a batch setting. I compare six variants with labels built from manually validated fix lines, and I evaluate with time order and delayed labels.

**Why these ten papers?** The first five are about how the labels are produced and how wrong they are. The other five are about how the models are built and evaluated. My thesis lies where the two meet.

**Has anyone studied label noise and verification latency together?** To the best of my knowledge, no. Fan et al. study the noise without label delay, and Cabral et al. study the delay with labels that are taken as correct.

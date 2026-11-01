# Chapter 9 — Conclusion and Future Work

## 9.1 What this thesis set out to do

The thesis began with a question about cost: how much does SZZ label noise cost a just-in-time defect prediction model? The question presumes that the cost is the interesting quantity, and that measuring it would tell the field how much to invest in better labels.

The phases answered that question — under realistic streaming evaluation, training on SZZ rather than the reference costs between 0.034 and 0.064 MCC against a deployable baseline near 0.097 — and in answering it exposed a larger one. **Most of what the field reports is not capability but measurement artefact**, and the artefact is created by the same labelling weakness the thesis set out to quantify.

## 9.2 Contributions

**A characterisation of SZZ noise as a class-conditional channel.** Six variants scored over an identical 27,319-commit denominator, with a precision ceiling of 27.2%, bifurcated bias (ρ₀ 0.067–0.263, ρ₁ 0.359–0.733), and inter-variant agreement up to κ 0.933 against reference agreement of κ 0.158–0.202. **Variants share failure modes; their agreement is not evidence of correctness.** The flip-rate pairs are released as a calibration artefact for downstream noise modelling.

**A quantification of evaluation-protocol inflation, separated from label effects.** Random *k*-fold inflates a high-capacity model by +0.137 MCC (21/21 projects); scoring against the training labels inflates it by a further +0.230. **The protocol effects are roughly nine times the label-source effect**, and the inflation scales with model capacity, so it flatters exactly the models the field most promotes. The inflation ladder — 0.4129 under the field's standard configuration, 0.0970 under a defensible one — is the thesis's single most consequential number.

**A controlled identification of which SZZ error costs an online learner, with its mechanism.** Repairing false positives recovers +0.040 MCC; restoring false negatives is *equivalent to no repair* (TOST *p* = 0.0008) under three delivery regimes. An error-matched control establishes that this is a **volume** effect, not a per-label one. The mechanism is measured rather than inferred: the learner's oversampling rate is a near-perfect inverse of delivered defect-label supply (ρ = −1.000), so **the machinery that corrects class imbalance is the machinery that magnifies wrong labels**.

**A pre-registered negative result, with the reason it failed.** A train-time false-positive filter is adoptable but not demonstrably effective: the non-degradation gate passes, no confirmatory test survives correction. The gap between the oracle-assisted repair (+0.040) and the deployable approximation (+0.017) is **the price of not knowing which labels are wrong** — a confidence signal cannot separate "this label is wrong" from "I have not learned this yet", and defect labels are too scarce under latency for that confusion to be cheap.

**A second pre-registration that confirmed an effect and refuted its explanation on injected noise.** Phase 5 registered confidence damping and tested it on the noise-injection grid. Damping beat both the baseline and the filter, and a control showed that plain online bagging, which has no boost, does equally well there and beats the boosted learner in **18 of 18 projects**. On real SZZ labels the same contrasts differ: removing the boost has no significant effect, and damping beats online bagging on B-SZZ. Results on injected noise therefore do not transfer directly to real SZZ noise.

**An improved online learner, tuned on held-out projects and then tested.** Phase 6 combines confidence damping, rescue and a cap on the oversampling rate. It beats ORB by +0.038 MCC pooled over the six SZZ variants (17 of 18 projects, Holm 0.0001) and on each variant, beats damping (+0.020) and online bagging (+0.037), and is non-inferior on reference labels. An exploratory ablation attributes the gain mainly to damping and rescue. The model also gains on clean labels, so much of the gain is not specific to noise; it remains weak in absolute terms, with a precision of about 0.12; and its test projects had been seen in the earlier phases.

**A reproducibility apparatus.** The full pipeline runs on a continuous-integration runner from two small committed files, gated by an assertion that recomputes the training data's confusion matrix and refuses to spend compute if it disagrees with the reported noise rates. The gate exists because the study encountered exactly the label-provenance failure it was written to study.

## 9.3 Limitations

The reference is `git blame` seeded with verified fix lines, not ground truth, so all measured noise is a **lower bound** and every comparison isolates tangling rather than total labelling error. The reference condition's label *timing* is SZZ-derived, which is the study's most serious construct threat and is not bounded by any analysis performed here. The corpus is one benchmark family of 21 Apache Java repositories and excludes deletion-introduced defects by construction. At *n* = 21, effects below roughly 0.04 MCC are unresolvable, which leaves the latency decomposition unresolved rather than null. The mechanism identified in Phase 3 is specific to learners whose oversampling responds to observed class rate. The Phase 6 model was tested on projects that had been seen earlier, because no unseen project with reference labels is available.

## 9.4 Future work

**Validate against a non-blame reference.** The lower-bound claim is currently an argument, not a measurement. A developer-informed oracle — one in which the *developer* named the defect-introducing commit in the commit message, with no blame step in the chain — would test it directly. Such datasets exist but contain only fix-to-inducing links and no clean commits, so they cannot train a model; they can, however, validate Phase 1 against a reference that does not share SZZ's failure mode. **A caution for anyone attempting this:** precision figures reported against such oracles are conditional on fixes already known to have an inducing commit, whereas this thesis scores over an entire project history. The two are not comparable without reconciling the denominator, and the difference is large enough to look like a contradiction.

**Test the Phase 6 model on unseen projects.** This is the most important next step. It needs projects with reference labels that were not used here, or line-level validation of a new sample.

**Resolve the rescue anomaly.** Rescue helps although about seven in eight rescued commits are clean according to the reference, while restoring genuinely missing defects does nothing. A supply-based account was tested and failed (ρ = +0.357, *p* = 0.385). A candidate that has not been tested is that rescue raises the observed positive rate and so lowers the oversampling applied to all positive labels. This can be tested directly by holding that rate fixed while rescue is active.

**Explain why injected and real noise differ.** Removing the boost helps under injected noise and has no significant effect on real SZZ labels, where damping keeps a significant advantage on B-SZZ. The cheapest experiment is a factorial of boost on or off crossed with clean, randomly flipped and real labels, at matched error rates.

**Explain why damping fails where the positive stream is entirely wrong.** Phase 5's registered mechanism test was refuted in the opposite direction: damping helps *least* under false-negative-heavy noise at high dose, where every surviving positive label is false. Two explanations are offered — no discriminative signal when nothing is correct, and a lower performance ceiling — and neither was tested.

**Effort-aware evaluation.** JIT-SDP is deployed as an inspection-prioritisation aid, so recall at a fixed inspection budget is closer to the practitioner's objective than MCC. Whether the inflation ladder has the same shape under effort-aware metrics is unknown and directly testable from the committed predictions.

**Cross-project and cross-language streams.** Every conclusion here is within-project and within-language. Whether the amplification mechanism survives a transfer setting, where the positive rate and the feature distribution both shift, is untested.

**Latency-aware label acquisition.** If false-positive volume is what costs the learner and 53% of defect labels arrive too late to help, the highest-value intervention may be neither a better labeller nor a better learner but a *faster* one — reducing the interval between defect introduction and label availability. Nothing in this thesis tests that, and it follows more directly from the results than any method it did test.

## 9.5 Closing

The thesis asked how much SZZ label noise costs a defect prediction model. The answer turned out to be less interesting than a question it exposed along the way: **how much of what the field reports is measurement artefact rather than capability?**

On this corpus, most of it. A number that reads as 0.41 under the field's standard protocol is 0.10 once the model is scored against something other than the heuristic that trained it and evaluated in an order that time permits. That gap — roughly four-fifths of the reported signal — is quantified here, bounded by confidence intervals, corrected for multiple comparisons, stable across every analytical choice tested, and reproducible from a single commit hash.

The later phases asked the obvious follow-up, *so fix it*. The damage on real SZZ labels comes mainly from the volume of false positives, not from the defects SZZ misses. A learner cannot act on that directly, because it cannot tell a wrong label from an unlearned pattern, and a filter built to do so was not demonstrated to work.

It turned out that the learner does not have to tell them apart. A model that reduces the amplification of doubtful labels and adds low-weight positives from its own confident predictions beats ORB on all six variants, and also beats damping and online bagging. It does this without identifying the wrong labels, for reasons that are only partly understood, and it improves on clean labels as well. It is still weak in absolute terms, and it has yet to be tested on projects unseen by this work.

So the thesis ends with two instructions. **Measure honestly first**, since that is where most of the reported signal goes. **Then improve both the labels and the way the learner uses them**: under this model reference labels are still better than any SZZ source, and on B-SZZ labels the choice of learner matters about as much as moving ORB to reference labels.

That the thesis arrived there by refuting two of its own registered hypotheses, rather than by confirming a design it set out with, is not incidental to the result. It is how the result was found.

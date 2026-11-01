# Quantifying and Mitigating SZZ-Induced Label Noise in Just-In-Time Software Defect Prediction under Verification-Latency-Aware Online Evaluation

**Puneet Deshwani** — M.Tech Thesis

---

## Abstract

Just-in-time software defect prediction (JIT-SDP) labels almost universally descend from the SZZ algorithm, which infers defect-introducing commits by blaming the lines a bug fix modifies. That inference fails whenever bug-fixing commits are tangled, and the field has no measurement of what the resulting noise costs a model under realistic deployment conditions — in part because models are conventionally evaluated against the same SZZ labels that trained them.

This thesis separates four quantities across 21 Apache Java projects and 27,319 commits, holding out an independently constructed reference label set so that a model trained on SZZ can be scored against something other than SZZ.

**Label quality.** Six SZZ variants are scored over an identical denominator. No variant exceeds **27.2% precision**. Noise is class-conditional rather than symmetric (false-alarm rates 6.7–26.3%, miss rates 35.9–73.3%). Variants agree with one another at κ up to **0.933** while agreeing with the reference at κ **0.158–0.202** — they share failure modes, so mutual agreement is not evidence of correctness.

**Evaluation protocol.** Random *k*-fold cross-validation inflates a high-capacity model by **+0.137 MCC** (21 of 21 projects); scoring against the training labels inflates it by a further **+0.230**. The two protocol effects together are roughly nine times the label-source effect, and both scale with model capacity. A result reading 0.41 MCC under the field's standard configuration is **0.10** under a defensible one.

**Mechanism.** A controlled repair experiment shows that removing SZZ's false positives recovers **+0.040 MCC** while restoring its false negatives is statistically *equivalent to no repair*. An error-matched control establishes this as an effect of error **volume**, not per-label severity. The mechanism is measured: the online learner's oversampling rate is a near-perfect inverse of delivered defect-label supply (ρ = −1.000), so the machinery that corrects class imbalance is the machinery that amplifies wrong labels.

**Mitigation.** A train-time false-positive filter passes its non-degradation gate but no confirmatory test survives correction, since a confidence signal cannot separate a wrong label from an unlearned pattern. Confidence damping beats baseline and filter on injected noise, where plain online bagging does equally well; on real SZZ labels removing the boost has no significant effect. A further model combines damping, rescue and a cap on the oversampling rate. Tuned on held-out projects, it beats the baseline by **+0.038 MCC** pooled over the six variants (**17 of 18 projects**, corrected *p* = 0.0001) and on each variant, and also beats damping and online bagging.

Much of this gain also appears on clean labels, so it is not specific to noise. The model does not identify wrong labels, remains weak in absolute terms (precision about 0.12), and was tested on projects seen in the earlier phases, so it needs testing on unseen projects.

Honest evaluation matters most, since it removes about four-fifths of the reported signal. After that, both the labels and the way the learner uses them matter.

---

## Abbreviations

| | |
|---|---|
| **AUC** | Area under the ROC curve |
| **CI** | Confidence interval |
| **CL** | Confident Learning |
| **FN / FP / TN / TP** | False negative / false positive / true negative / true positive |
| **HL** | Hodges–Lehmann estimator |
| **JIT-SDP** | Just-in-time software defect prediction |
| **MCC** | Matthews correlation coefficient |
| **ND** | Non-degradation (Phase 4 acceptance gate) |
| **OOB** | Oversampling Online Bagging |
| **ORB** | Oversampling Rate Boosting |
| **SZZ** | Śliwerski–Zimmermann–Zeller algorithm (variants: B-, AG-, MA-, R-, L-, RA-) |
| **TOST** | Two one-sided tests (equivalence testing) |
| **ρ₀ / ρ₁** | Class-conditional false-alarm rate / miss rate |
| **λ** | Poisson oversampling rate in online bagging |
| **W** | Verification-latency decision window (90 days) |

---

## A note on corrections

Several findings in this thesis contradict claims made earlier in the same project: the false-negative starvation hypothesis Phase 4 was originally designed around, a decomposition of the verification-latency effect, a conclusion about whether latency masks label quality, and the mechanism attributed to confidence damping — refuted by its own registered test. In each case the superseded claim is stated together with the design error or the control that overturned it, rather than removed.

This is deliberate. The corrections are part of the evidence — they record which conclusions survived contact with a control and which did not, and in three of the four cases the control that overturned the claim had been built for a different purpose. A caveat is not a control, and most of the substantive revisions in this work exist because that distinction was eventually enforced.

# Chapter 7 — Phases 4 to 6: Noise-Aware ORB, and What Actually Helps

Chapter 6 established what an online learner cannot survive: the volume of false positives SZZ invents, amplified by the very mechanism that corrects class imbalance. It also showed what recovering from that is worth — **+0.040 MCC** — using the reference labels to remove exactly the wrong ones.

This chapter answers **RQ4**: can a learner approximate that repair *without* the reference, and without sacrificing performance when the labels are clean?

It reports three experiments. **Phase 4** tests a train-time false-positive filter and returns a characterised negative. **Phase 5** tests confidence damping on injected noise, and a control shows that plain online bagging does equally well there. **Phase 6** combines the components that the earlier phases left unused, tunes the combination on held-out projects, and tests it on the reporting projects.

**The answer depends on what is asked.** No method tested here can identify which labels are wrong, and the filter built for that purpose is not demonstrated to work. A learner can nevertheless gain substantially on SZZ labels without identifying them: the Phase 6 model beats ORB on all six variants after correction, and also beats damping and plain online bagging. Much of that gain also appears on clean labels, so it is not purely a defence against noise, and the projects used for the test had been seen in the earlier phases. The chapter reports both the result and these limits.

---

## 7.1 Pre-registration, and a registration that was rewritten

### 7.1.1 Why Phase 4 is pre-registered and Phases 1–3 are not

Phases 1–3 are exploratory. Their hypotheses were formed during analysis, their test families were defined after seeing the data, and every result is labelled accordingly, with a conservative global multiplicity correction applied so that no claim depends on how the families were drawn.

Phase 4 is different in kind. It proposes a method and asks whether it works — a question that invites the analytic flexibility pre-registration exists to constrain. Its hypotheses, its primary model, its acceptance bar and its multiplicity correction were therefore committed to version control **before the first Phase 4 run**, and the commit history timestamps that claim independently of this chapter's narration.

### 7.1.2 The registration was revised once, and the revision is part of the record

The original registration made a **false-negative rescue** mechanism the headline: when the ensemble confidently disagrees with a clean label, train the commit as a provisional positive. That design followed directly from the starvation hypothesis Phase 4 was planned under.

Chapter 6 refuted that hypothesis. Restoring genuinely missing defect labels is *equivalent to no repair* (TOST *p* = 0.0008). A mechanism that manufactures positives therefore targets an error shown to cost nothing — and worse, every incorrect rescue manufactures exactly the error type Chapter 6 showed to be costly.

Because Phase 4 had produced **zero results** at that point, the registration was rewritten and re-committed. **That is the only moment at which revising a pre-registration is legitimate**: before any outcome is visible. Revising afterwards is the practice pre-registration exists to prevent, and the distinction between the two is entirely a matter of timing, which is why the timing is recorded rather than asserted.

The rescue mechanism was not discarded. It was **demoted to a mechanism probe carrying a predicted sign**, so that it would test Chapter 6's account rather than merely be excluded by it.

### 7.1.3 The registered tests

| Tag | Test | Prediction |
|---|---|---|
| **ND** | Filter vs baseline on reference labels | **No significant drop** (TOST, ±0.02). The acceptance bar |
| **H1** | Filter beats baseline on B-SZZ | Positive (6,565 false positives — the most available) |
| **H2a/b** | Filter beats baseline on MA-SZZ and AG-SZZ | Positive (5,030 and 4,786) |
| **H3** | Benefit rank-correlates with each variant's false-positive count | ρ > 0, one-sided |
| **MP** | Rescue vs baseline on every SZZ source | **≤ 0** on all six |
| **R1** | λ self-antagonism arm | `suppress` underperforms `observed` |

**H3 is the sharpest test in the chapter**, and it exists because of Chapter 6's error-matched control. If the benefit is driven by false-positive *volume*, it should track how many false positives each source contains — a predicted ordering over six variants whose counts were fixed in advance (6565, 5030, 4786, 4531, 2316, 1665). An ordering is far harder to satisfy by chance than a binary comparison.

**ND is the acceptance bar, not H1.** A filter that wins on noisy labels and damages clean ones is not deployable, because a practitioner cannot know in advance which case they are in.

---

## 7.2 Design

### 7.2.1 The intervention

`FPFilterORB` extends ORB with train-time false-positive suppression. A defect-labelled arrival that the ensemble confidently contradicts is treated as a suspected SZZ false positive: trained at weight ε (with ε = 0 discarding it) and excluded from the boost. **Clean-labelled arrivals are untouched**, since Chapter 6 showed that intervening on the negative side recovers nothing.

### 7.2.2 Two decision rules, and why the obvious one fails

The natural rule — and the one originally specified — is a running quantile: suppress a positive whose probability falls in the lowest *q* of recently delivered positives. It requires no calibration, which is its appeal.

**Measured on this corpus that rule is degenerate.** The ensemble's members agree almost completely, so the predicted probability is bimodal at 0 and 1, and the 10th percentile of a trailing window is **0.0000 in nearly every segment of every stream**. A strict comparison against a threshold of zero can never fire: on opennlp/B-SZZ it suppressed **0 of 75** positive arrivals. The rule was not wrong in conception; it was wrong in its comparison operator, and a non-strict comparison repairs it.

The alternative is a fixed threshold τ. §7.4.1 shows it fails for a deeper reason.

```
FPFilterORB.learn_one(x, y):
    if y == 0:
        ORB.learn_one(x, y);  return          # negatives untouched

    p1  ← ensemble_probability(x)
    thr ← τ                    if mode = fixed
          quantile(window, q)  if mode = quantile and |window| ≥ min_pos
          ⊥                    otherwise      # inert during warm-up
    suspect ← (thr ≠ ⊥) and (p1 < thr  if fixed  else  p1 ≤ thr)
    window.append(p1)

    if suspect:
        if rate_update = "observed":
            r₁ ← decay·r₁ + (1−decay)·1       # distrust the LABEL, not the class rate
        if ε > 0:
            k ~ Poisson(ε);  update_members(x, 1, k)
        return                                 # no boost, no full-weight update

    ORB.learn_one(x, y)
```

**Complexity.** One additional ensemble forward pass per defect-labelled arrival and one quantile over a bounded window, so *O*(*M* + log *W*) per positive with *M* ensemble members and window *W*, against ORB's *O*(*M*·λ) update. Since positives are 8.5% of arrivals and λ routinely exceeds 20, the filter's cost is negligible.

**Warm-up is counted in positive labels, not arrivals.** Positives are what is scarce: under realistic latency some projects deliver fewer than 30 across an entire stream, and a quantile over an empty window is undefined. Below `min_pos` the filter is inert and the model is plain ORB — the safe direction.

### 7.2.3 The registered risk: λ self-antagonism

Chapter 6 measured ORB's oversampling rate to be a near-perfect inverse of delivered defect-label supply (ρ = −1.000), and the mechanism is explicit in the update: λ₁ = (1 − r₁)/r₁. **Every positive this filter suppresses therefore raises λ for the positives that survive it.** The filter works against the machinery it is bolted onto.

The `rate_update` switch controls whether it does:

- **`observed`** — r₁ is updated as though the label had been accepted. Suppressing a label expresses distrust of *that label* without telling the ensemble the defect class is rarer than it is. λ is left alone.
- **`suppress`** — the arrival is skipped entirely, r₁ drifts down, λ rises.

**Registered prediction: `suppress` underperforms `observed`, with the gap widening as filter rate rises.** A second risk — that a suppressed positive is never learned, so its probability stays low and it is suppressed again — is instrumented rather than assumed: every decision is traced.

---

## 7.3 Experimental setup

**Models.** OOB and ORB as baselines; `NA(fp_filter)` as the registered primary; `NA(fp_filter/suppress)` as the R1 arm, carrying identical hyperparameters with only the switch flipped; `NA(damp)`, the prior confidence-damping defence, for comparison; `NA(rescue)` as the MP probe.

A composed `NA(fp_filter+damp)` arm appeared in the first draft of the registration but was **never implemented** — the placeholder returned a duplicate of the primary, which would have reported one model under two names and made the ablation look richer than it is. It was dropped before any Phase 4 run, at the same moment and for the same reason the registration itself could legitimately be revised.

**Conditions.** Reference labels (the ND gate), all six SZZ variants, and a 20% injected-noise condition bridging to Chapter 6.

**Held-out projects.** `commons-scxml`, `opennlp` and `commons-math` are excluded from every reported number. Hyperparameters were chosen by looking at them, so including them would leak the tuning set into the results. Reporting is therefore on **18 projects**.

**Statistics.** Project-paired Wilcoxon on `mcc_avg`, Hodges–Lehmann with bootstrap interval, matched-pairs rank-biserial, Holm within the registered family. Both estimators recorded.

---

## 7.4 Results

### 7.4.1 Tuning, and what the acceptance bar caught

Forty-two configurations were evaluated on the held-out projects under a selection rule declared before the sweep: apply the ND gate **first**, then maximise gain on B-SZZ, then prefer the more conservative filter. `rate_update` was deliberately **not** tuned — it is the R1 arm, and optimising it would convert a registered prediction into a fit.

**Twenty-four configurations passed the gate, and every one of them uses the quantile rule.** Every fixed-threshold configuration failed, several catastrophically: on the reference arm, where every positive label is correct and there is nothing to remove, τ = 0.35 suppressed 57% of defect labels and cost **−0.0989** MCC.

> **The reason generalises well beyond this model.** A fixed confidence threshold suppresses however many positives the model happens to be unsure about, with no reference to how many false positives the source actually contains. It cannot distinguish *"this label is probably wrong"* from *"my model has not learned this pattern yet."* A quantile rule removes about *q* by construction, so its worst case is bounded. **An intervention on scarce labels must be bounded in size, not in confidence.**

The frozen configuration is quantile with *q* = 0.30, ε = 0.1, `min_pos` = 30, `rate_update` = `observed`. Extending the sweep to *q* = 0.40 and 0.50 lowered the B-SZZ gain to 0.0402 and 0.0288, confirming *q* = 0.30 as an interior optimum rather than a grid edge.

### 7.4.2 The registered verdict

Eighteen reporting projects.

| Test | HL | 95% CI | Projects | *p* | **Holm** |
|---|---|---|---|---|---|
| **ND** — non-degradation on reference labels | −0.0001 | [−0.0091, +0.0081] | 5/18 | 0.807 | **PASS** |
| H1 — filter beats baseline on B-SZZ | +0.0166 | [+0.0009, +0.0328] | 12/18 | 0.054 | 0.215 ✗ |
| H2a — on MA-SZZ | +0.0110 | [−0.0005, +0.0235] | 13/18 | 0.074 | 0.221 ✗ |
| H2b — on AG-SZZ | +0.0072 | [−0.0075, +0.0221] | 12/18 | 0.246 | 0.492 ✗ |
| H3 — benefit tracks false-positive count | ρ = 0.714 | — | 6 variants | 0.055 | ✗ |

**The gate passes; nothing else does.**

![Phase 4 ablation across models and label conditions](../reports/figures/fig_p4_ablation.png)

**Figure 7.1 — Reading the figure.** Six models across six label conditions, 18 reporting projects, error bars 95% intervals. Every noise-aware variant sits above the ORB baseline on every SZZ source, and the intervals overlap heavily — which is the visual form of "consistent in direction, not significant after correction". Note that `NA(damp)` (green), the arm the re-registration demoted, is the tallest bar on B-SZZ, MA-SZZ and AG-SZZ.

![H3 — benefit against each source's false-positive count](../reports/figures/fig_p4_h3_volume.png)

**Figure 7.2 — Reading the figure.** Each point is one SZZ variant, positioned by how many false positives Chapter 4 measured in it and by the filter's mean gain over the baseline. The dashed line is the fitted trend. **The ordering is broadly as predicted** — the gain rises with false-positive volume — but with six variants and one inversion (RA-SZZ), ρ = 0.714 does not reach significance.

![Project-paired comparison of the filter against the baseline](../reports/figures/fig_p4_paired_scatter.png)

**Figure 7.3 — Reading the figure.** One point per project per condition; points above the dashed diagonal are projects where the filter beat the baseline. The cloud sits slightly above the line and straddles it — a majority of projects improve, not enough of them to establish the effect.
 Every confirmatory test points in the predicted direction and not one survives correction.

The honest reading is narrow. The filter is **adoptable** — it does not damage clean labels, which is the property that gates deployment — but it is **not demonstrated to work**. Four independent tests agreeing in direction is worth a sentence; it is not a result, and this thesis does not treat it as one. H1's interval barely excludes zero and its raw *p* of 0.054 would not have survived even without correction.

**The hold-out protocol paid for itself.** On the three tuning projects the filter gained **+0.045** on B-SZZ. On the 18 reporting projects it gains **+0.017** — an optimism factor of **2.7×**. Had the hyperparameters been selected on the reporting set, this chapter would have claimed an effect nearly three times its real size, and would have been wrong.

### 7.4.3 The mechanism probe was refuted, 0 for 6

Rescue was registered with an explicit prediction that it would be **at or below zero** on every SZZ source. It is **positive on all six**:

| Source | Rescue − baseline | 95% CI | Projects | *p* |
|---|---|---|---|---|
| L-SZZ | **+0.0166** | [+0.0057, +0.0289] | 13/18 | 0.006 |
| MA-SZZ | **+0.0142** | [+0.0013, +0.0266] | 12/18 | 0.027 |
| AG-SZZ | +0.0117 | [−0.0007, +0.0270] | 13/18 | 0.090 |
| B-SZZ | **+0.0116** | [+0.0033, +0.0262] | 13/18 | 0.024 |
| R-SZZ | +0.0068 | [−0.0033, +0.0202] | 12/18 | 0.246 |
| RA-SZZ | +0.0002 | [−0.0164, +0.0213] | 8/18 | 1.000 |

The registration stated that if rescue helped, the mechanism account would need revision. **It helps, and the revision is owed.**

**The candidate reconciliation, and why it is not yet a claim.** Chapter 6 restored the *reference-known* missing positives; rescue adds *model-confident* ones. These are different sets — rescue is closer to self-training on high-confidence commits than to label correction. So "restoring what SZZ missed recovers nothing" and "adding confidently-predicted defects helps" are not contradictory, **provided** the benefit comes from label *supply* rather than label *accuracy*.

That explanation was tested directly. The Spearman correlation between a condition's delivered positive supply and the filter-minus-rescue advantage is **ρ = +0.357, *p* = 0.385**. **The supply account is not supported**, and it is recorded here as an open question rather than presented as an explanation.

### 7.4.4 R1: a clean null in both directions

| Condition | observed − suppress | 95% CI | *p* |
|---|---|---|---|
| B-SZZ | −0.0016 | [−0.0075, +0.0045] | 0.61 |
| Reference | +0.0002 | [−0.0018, +0.0031] | 0.51 |

The registered prediction is not supported, and neither is its converse. λ *does* rise when positives are suppressed — the coupling is real and was measured at ρ = −1.000 — but at this filter rate it has no detectable effect on performance. The trace confirms the feedback loop exists: the two settings produce *different filter rates on identical inputs*. It simply does not matter at this magnitude.

### 7.4.5 An uncomfortable finding, reported rather than smoothed

The prior confidence-damping arm — the one the re-registration demoted — **outperforms the new primary on six of eight conditions**, including B-SZZ (0.0874 against the baseline's 0.0551).

Because damping was not the registered primary, every such contrast is exploratory. Corrected across the 21 exploratory contrasts, only damping-beats-baseline on B-SZZ survives global Holm: +0.0329, CI [+0.0194, +0.0456], 15/18, *p* = 0.0040. **The defensible statement is that damping leads numerically and is established on one label source.**

The re-registration was correctly motivated by Chapter 6 and correctly timed before any run, and it still bet on the wrong arm. The commit history records this either way, so the thesis states it.

---

## 7.5 Phase 5 — the registered follow-up, and what it overturned

Phase 4's exploratory analysis left one loose end. `NA(damp)` — the arm the
re-registration demoted — outperformed the registered primary on six of eight
conditions. That observation was generated by the Phase 4 data, so testing it
there would confirm a hypothesis on the sample that produced it.

Phase 5 therefore registers the damping hypothesis and tests it on data that
did not exist at registration time: the **noise-injection grid** of four
profiles crossed with six doses, which Chapter 6 ran with plain ORB only and
Phase 4 touched at a single dose. The registration was committed with no
results in the commit; the run follows it in the history.

### 7.5.1 The registered scorecard

34,560 records — 18 reporting projects × 10 seeds × 4 profiles × 6 doses ×
2 latency arms × 4 models.

| Test | Prediction | Result | |
|---|---|---|---|
| **H1** damp > ORB, FP-heavy | positive | **+0.0168** [+0.0092, +0.0272], 15/18, Holm **0.0021** | ✅ |
| **H4** damp > filter, FP-heavy | positive | **+0.0081** [+0.0022, +0.0141], 15/18, Holm **0.018** | ✅ |
| **ND** no degradation | no drop | **+0.0193** [+0.0092, +0.0299], Holm 0.0039 | ✅ |
| **H3** FN-heavy advantage > FP-heavy | positive | **−0.0217** [−0.0341, −0.0118], **2/18**, Holm **0.0021** | ❌ refuted, opposite direction |
| **H2** advantage grows with dose | ρ > 0 | ρ = **−0.486**, *p* = 0.84 | ❌ |

Two pass; two fail — and **the two that fail are the ones about the mechanism.**

H4 is worth isolating, because it settles a question Phase 4 could only
speculate about: **down-weighting a suspect label beats discarding it**, by
+0.0081 with 15 of 18 projects agreeing. Under the label scarcity that
verification latency imposes, the cheaper error is to keep a doubtful label at
reduced influence rather than to throw it away.

**A defect in the registration, recorded rather than quietly repaired.** The ND
gate was registered as a TOST for *equivalence* at ±0.02. It returns "not
equivalent" — because damping is **better** than the baseline by more than the
margin, not worse. The gate's intent is met decisively; the registered
statistic was simply the wrong one, since the correct test for a
non-degradation gate is **non-inferiority**, one-sided against −margin. The
direction is unambiguous either way, so nothing is rescued by substituting it,
and the mis-specification is reported because it was registered.

### 7.5.2 H3's refutation is the informative half

H3 predicted that damping should help *most* under FN-heavy noise at doses
≥ 0.20 — the regime where Chapter 6 measured the stream retaining no genuine
defect labels while still carrying roughly 204 positive labels, **every one of
them false**. If damping suppresses the influence of wrong positives, an
entirely wrong positive stream is where it should shine.

It helps **least** there, significantly so, with only 2 of 18 projects moving
the predicted way. Two candidate explanations, neither tested:

1. **No discriminative signal.** Confidence damping needs a *mixture* of correct
   and incorrect positives to tell them apart. When every positive is wrong
   there is no reference class for what a trustworthy positive looks like.
2. **A lower ceiling.** Every model scores ≈ 0.02 under FN-heavy against ≈ 0.05
   under FP-heavy, leaving less room for any advantage. The relative gap
   (1.19× against 1.57×) suggests this contributes without being sufficient.

### 7.5.3 The control that explains H1 away

ORB is OOB plus a prediction-bias boost; `NA(damp)` is ORB plus confidence
damping. Including plain OOB in the grid separates the two contributions:

| Profile | NA(damp) − ORB | **OOB − ORB** | **NA(damp) − OOB** |
|---|---|---|---|
| FP-heavy | +0.0168 (Holm 0.0047) | **+0.0172 — 18/18, Holm 0.0001** | +0.0019 (9/18, Holm 1.00) |
| symmetric | +0.0181 (Holm 0.0014) | **+0.0199 — 17/18, Holm 0.0002** | +0.0005 (8/18, Holm 1.00) |
| mid | +0.0139 (Holm 0.0023) | **+0.0139 — 15/18, Holm 0.0026** | +0.0020 (10/18, Holm 1.00) |
| FN-heavy | +0.0028 (n.s.) | +0.0075 (15/18, Holm 0.109) | −0.0050 (6/18, Holm 1.00) |

> **Damping adds nothing over simply not boosting.** Against plain OOB it is a
> coin flip in every profile — 8 to 10 wins out of 18, every interval spanning
> zero, every corrected *p* at 1.000. The entire H1 effect is reproduced by
> removing the boost and adding no noise-awareness at all.

**H1 passes and, on this injected-noise grid, the control explains it away.** This is what pre-registration is for: the registered effect test confirmed the effect, the registered mechanism test refuted the explanation, and a control identified a simpler cause. §7.5.5 shows that this explanation does not carry over to real SZZ labels.

### 7.5.4 What Phase 5 establishes

**Under injected noise, ORB's prediction-bias boost is what costs performance.** Eighteen of eighteen projects on the FP-heavy profile with a fixed 90-day delay. This agrees with Chapter 6's amplification account, obtained by intervention rather than by measuring the oversampling rate. It holds for the injected profiles and not, as §7.5.5 shows, for real SZZ labels.

It is also consistent with, though not established by, the clean-label
comparison: on reference labels in Phase 4 the same contrast was +0.0050 (*p* = 0.47, not significant) against +0.0172 under injected FP-heavy noise
here. The boost appears roughly neutral on correct labels and harmful on
randomly flipped ones, which is what the amplification account predicts. The
interaction was not formally tested and is not claimed.

### 7.5.5 The control does not carry over to real labels

Phase 5 compared damping with plain OOB only on injected noise. The Phase 4
models were also run on the real SZZ labels, so the same contrasts can be made
there, with the same paired statistics and Holm correction over all 24 contrasts.

| Labels | NA(damp) − OOB | Projects | Holm | OOB − ORB | Projects | Holm |
|---|---|---|---|---|---|---|
| B-SZZ | **+0.0289** [+0.0156, +0.0413] | 16/18 | **0.0035** | +0.0028 [−0.0122, +0.0158] | 10/18 | 1.00 |
| L-SZZ | −0.0035 [−0.0171, +0.0098] | 9/18 | 1.00 | +0.0145 [+0.0028, +0.0261] | 14/18 | 0.33 |
| Six variants pooled | +0.0133 [+0.0044, +0.0204] | 14/18 | 0.084 | +0.0061 [−0.0006, +0.0120] | 14/18 | 0.99 |
| Reference | +0.0055 [−0.0161, +0.0257] | 10/18 | 1.00 | +0.0050 [−0.0075, +0.0188] | 8/18 | 1.00 |

On real labels, removing the boost has no significant effect on any source, and
damping is significantly better than OOB on B-SZZ. An earlier version of this
chapter recommended switching off the boost under SZZ labels. That recommendation
generalised from injected noise and is withdrawn. Why randomly flipped labels and
real SZZ labels behave differently has not been tested. One possibility is that
real SZZ errors depend on the commit, so a confidence signal can carry information
about them that it cannot carry about random flips.

---

## 7.6 Phase 6: a model built from what the earlier phases found

Phases 4 and 5 left two results unused. On real SZZ labels damping had the highest means, and rescue, registered only as a mechanism probe, helped on all six sources and most on L-SZZ, where damping helped least. The two had never been run together. In addition, `NA(damp)` scales only the boost, so a suspect positive still receives the plain OOB rate, and Chapter 6 measured that rate to be largest when positive labels are scarce. Phase 6 asks whether a model that combines these components performs better than ORB, damping and OOB.

### 7.6.1 Design

Twelve candidates cross three options, all with confidence damping:

| Option | Levels | Meaning |
|---|---|---|
| Damping scope | boost, all | Whether the confidence scales only the boost, or the whole amplification so that a doubtful label is trained about once |
| Rescue | off, on | Clean labels that the ensemble confidently contradicts are trained as positives at weight 0.5 |
| Cap on λ | none, 20, 10 | Upper limit on the oversampling rate |

**Selection used only the three held-out projects**, under a rule declared in the runner before any run: non-degradation on reference labels first (within 0.02 of ORB), then the largest mean gain over ORB across the six SZZ variants, with a candidate of fewer active components preferred if within 0.001 of the best. All twelve passed the first step. The rule selected damping scope `all`, rescue on and a cap of 20. The simpler candidate with scope `boost` missed the tie margin by 0.00004, which is effectively a tie; the declared choice was kept. This model is written `NA(new)`.

**The registered tests were committed before the test run**, and the frozen configuration was committed before it as well. The primary test compares `NA(new)` with ORB, per project, averaged over the six variants. All tests use `mcc_avg`, 10 seeds and the 18 reporting projects, with Holm correction over the family of ten.

**The limit of this design.** The 18 reporting projects had already been seen in Phases 4 and 5, and no unseen project with reference labels is available. Held-out tuning protects against fitting the configuration, but the choice of what to try was informed by earlier results on these projects. The result is therefore weaker evidence than a test on new projects.

### 7.6.2 The registered result

| Test | `NA(new)` | Comparison | HL | 95% CI | Projects | Holm |
|---|---|---|---|---|---|---|
| **Primary: six variants pooled, vs ORB** | 0.0771 | 0.0370 | **+0.0382** | [+0.0223, +0.0547] | **17/18** | **0.0001** |
| B-SZZ vs ORB | 0.1000 | 0.0551 | +0.0441 | [+0.0247, +0.0622] | 18/18 | 0.0001 |
| AG-SZZ vs ORB | 0.0701 | 0.0291 | +0.0425 | [+0.0212, +0.0644] | 16/18 | 0.0023 |
| MA-SZZ vs ORB | 0.0754 | 0.0284 | +0.0476 | [+0.0253, +0.0649] | 16/18 | 0.0006 |
| L-SZZ vs ORB | 0.0834 | 0.0512 | +0.0295 | [+0.0137, +0.0487] | 15/18 | 0.0021 |
| R-SZZ vs ORB | 0.0552 | 0.0232 | +0.0337 | [+0.0203, +0.0451] | 16/18 | 0.0016 |
| RA-SZZ vs ORB | 0.0785 | 0.0349 | +0.0412 | [+0.0201, +0.0654] | 16/18 | 0.0021 |
| Pooled vs `NA(damp)` | 0.0771 | 0.0564 | +0.0204 | [+0.0111, +0.0316] | 15/18 | 0.0021 |
| Pooled vs OOB | 0.0771 | 0.0427 | +0.0371 | [+0.0212, +0.0479] | 16/18 | 0.0015 |
| Non-inferiority on reference labels vs ORB (margin 0.02) | 0.1223 | 0.0971 | +0.0163 | [−0.0005, +0.0377] | 13/18 | 0.0011 |

All ten registered tests pass. Unlike the filter in Phase 4, the gain did not shrink from the tuning projects (+0.031) to the reporting projects. The secondary measures point the same way: pooled G-mean 0.511 against 0.478 and terminal MCC 0.065 against 0.022, neither corrected. The values for ORB and `NA(damp)` reproduce those of Phase 4 exactly.

### 7.6.3 Which components produce the gain

This ablation was written after the registered tests were seen, so it is exploratory. It crosses damping (off, boost, all), rescue (off, on) and the cap (none, 20) on the same projects and seeds. Holm correction is over the 16 comparisons of this analysis.

| Model | Six variants pooled | Reference |
|---|---|---|
| ORB | 0.0370 | 0.0971 |
| ORB + cap | 0.0388 | 0.0852 |
| ORB + rescue | 0.0482 | 0.1079 |
| ORB + damping (boost), i.e. `NA(damp)` | 0.0564 | 0.1082 |
| ORB + damping (all) | 0.0578 | 0.1098 |
| Damping (boost) + rescue | 0.0676 | 0.1118 |
| Damping (boost) + rescue + cap | 0.0759 | 0.1228 |
| Damping (all) + rescue + cap, i.e. `NA(new)` | 0.0771 | 0.1223 |

| Removing from `NA(new)`, six variants pooled | Loss | 95% CI | Projects | Holm |
|---|---|---|---|---|
| Damping | 0.0227 | [0.0143, 0.0312] | 18/18 | 0.0001 |
| Rescue | 0.0193 | [0.0119, 0.0285] | 16/18 | 0.0011 |
| Cap | 0.0039 | [0.0001, 0.0175] | 13/18 | 0.43 |
| Scope `all`, replaced by `boost` | 0.0014 | [−0.0006, 0.0033] | 13/18 | 0.92 |

**Damping and rescue produce the gain, and their contributions are roughly additive.** Added to ORB alone, damping gives about +0.017 and rescue about +0.010 (Holm 0.009 and 0.07), and together they give about +0.031 in means. The evidence for the cap is weak: alone it has no effect on SZZ labels and its mean on reference labels is lower (0.0852), although it raises the means when combined with rescue. Widening the damping scope, which was the new idea in this design, adds nothing detectable. A model with damping (boost), rescue and the cap would be simpler and almost as good, but it was not the model registered.

### 7.6.4 What the model does

These checks are exploratory and cover the 18 reporting projects, with `experiments/phase6_diagnostics.py`.

**Leakage control.** With training labels shuffled within each project and scoring against the reference, `NA(new)` averages −0.009 MCC (per project −0.047 to +0.046) and ORB −0.004. There is no sign that the learner receives information about the evaluation labels.

**Behaviour.** The results are pooled over commits, six variants and three seeds. The defect rate is 8.5%.

| Model | Commits flagged | Precision | Recall | Mean λ on positives |
|---|---|---|---|---|
| ORB | 46.0% | 0.099 | 0.530 | 22.5 |
| `NA(new)` | 40.8% | 0.119 | 0.565 | 4.0 |

The model flags fewer commits and finds more defects, and its oversampling rate is much lower. **It remains a weak predictor.** It flags about two commits in five, and about one flagged commit in eight is defect-introducing according to the reference. Per project the flagged share is 26% to 49%.

**Rescue does not find the missing defects.** It fires on 15% to 23% of clean-labelled arrivals, depending on the variant. Of the rescued commits, 12.3% are defect-introducing according to the reference, against 6.5% of the clean-labelled arrivals that were not rescued. So about seven in eight rescues add a wrong positive, yet removing rescue costs 0.019 MCC. This sits awkwardly with Chapter 6, where false positives are what costs the learner. One candidate explanation is that each rescue raises the observed positive rate r₁, which lowers λ for all positive labels and so reduces the amplification Chapter 6 measured. This agrees with the fall in mean λ, part of which comes from the cap and damping, but the explanation has not been tested. An earlier supply-based account failed its test (§7.4.3).

---

## 7.7 Discussion: answering RQ4

**Can a learner recover performance lost to SZZ noise without reference labels, and without losing performance on clean labels?** On these projects, in terms of measured performance, yes, with limits on what the gain means. It does not do so by identifying the wrong labels.

| Approach, on B-SZZ against its baseline | Gain | Uses the reference? | Status |
|---|---|---|---|
| Chapter 6 false-positive repair (21 projects) | +0.040 | Yes | Exploratory |
| Phase 4 filter | +0.017 | No | Registered, not significant |
| `NA(damp)` | +0.033 | No | Exploratory |
| `NA(new)` | +0.044 | No | Registered in Phase 6 |

The first row uses 21 projects and the others 18, so the values are not strictly comparable. They do show that the repair is not an upper bound on what a learner can gain on B-SZZ labels, which an earlier version of this chapter claimed. The two are also different in kind: the repair removes wrong labels, while `NA(new)` changes how the learner uses its labels.

**Much of the gain is not specific to noise.** `NA(new)` also gains on reference labels (0.122 against 0.097). The drop from reference labels to SZZ labels shrinks from 0.060 to 0.045 pooled over the variants, and from 0.042 to 0.022 on B-SZZ, but these differences were not tested. Calling the model noise-aware describes its design. Its effect is partly a general improvement of ORB on this corpus.

**What stands from Phases 4 and 5.** A confidence signal cannot reliably separate a wrong label from an unlearned pattern: at its tuned setting the filter suppresses 30% of defect labels on B-SZZ and still 15% on reference labels, and a fixed threshold is harmful on clean labels. Down-weighting a suspect label beats discarding it (H4, +0.0081, 15/18, Holm 0.018). Knowing which kind of error hurts does not confer the ability to identify which instances are that error, and Phase 6 does not change this, since it gains without identifying them.

**What does not stand.** The earlier conclusions that the information needed for a defence is unavailable to a learner, and that the practical remedy is to switch off the boost. On real SZZ labels switching off the boost has no significant effect (§7.5.5), and a model that keeps the boost for trusted labels is significantly better.

**Label quality still matters.** Under `NA(new)`, reference labels are still better than any SZZ source (0.122 against 0.100 at best).

### 7.7.1 What this chapter licenses, and what it does not

**Licensed.** That train-time false-positive filtering is adoptable but not demonstrated effective on this corpus. That a fixed confidence threshold is harmful on clean labels. That held-out tuning was necessary in Phase 4, with a measured optimism factor of 2.7×. That down-weighting a suspect label beats discarding it. That under injected noise removing ORB's boost recovers as much as damping. That `NA(new)` beats ORB on all six SZZ variants and is non-inferior on reference labels, and beats `NA(damp)` and OOB, on these 18 projects. That damping and rescue account for most of this gain (exploratory).

**Not licensed.** That `NA(new)` will perform the same on unseen projects: the test projects had been seen earlier. That its gain is a defence against noise specifically: it also gains on clean labels, and the interaction was not tested. That it finds wrong or missing labels: most rescues are wrong by the reference. That it is a good predictor in absolute terms. That rescue helps through the candidate mechanism in §7.6.4, which has not been tested. That the cap or the wider damping scope contributes: the first is uncertain and the second shows nothing detectable. Why damping fails where the positive stream is entirely wrong (H3): two candidate explanations are offered and neither was tested.

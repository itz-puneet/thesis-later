# Comparison with the published ORB implementation

This comparison uses Cabral et al.'s archived V1.1 Java binaries, rather than a
Python reimplementation. Source: https://doi.org/10.5281/zenodo.2594681.
The authors' licence and attribution remain in the downloaded archive. No
upstream classes are redistributed or edited here.

## Scope fixed before running

Compare the published learner, the existing adapted ORB, and the frozen Phase 6
model. Use the 18 reporting projects, all seven label sources, ten existing seeds,
14 change metrics, and reference scoring. Average seeds within projects, then the
six SZZ sources within projects for the pooled contrast. Primary outcome is the
time average of the fading MCC trajectory (factor 0.99); report G-mean and terminal
values as secondary outcomes. Report a two-sided paired comparison of each Python
model against the published learner, pooled and for each source, with Holm over
all 16 contrasts. Do not select a model or hypothesis after seeing these results.
This is a retrospective external-baseline comparison: these projects have already
informed earlier experiments and model design.

The Java model uses the release's recommended settings: 20 Hoeffding trees,
class-size decay 0.99, prediction window 100, and parameters
`100;0.4;10;12;1.5;3`. These are fixed recommended settings, not a tuned upper bound
on published ORB performance. The Python model keeps its frozen configuration.
If the result is sensitive to settings, a later experiment can tune the Java
model only on the three tuning projects.

## What the adapter changes

The Java schema follows the release ARFF: FIX is nominal False/True and is
placed first, followed by the other thirteen numeric metrics. Python keeps its
existing numeric feature representation. No log transform or standardisation is
added to the published tree learner.

Python creates one event sequence per project and label source. It emits one
prediction at each commit and delivers labels using the existing 90-day policy:
known early fixes give a positive at the fix; known late fixes give a tentative
negative at 90 days and a positive at the fix; unknown fixes give only the
90-day negative. Equal-time events use the same heap ordering as the existing
Python evaluator. Events after the final commit are not consumed. A fix earlier
than its introducing commit, if present in the data, follows the existing
next-iteration delivery policy and is not silently repaired here.

The Java wrapper supplies already-delivered examples to the upstream learner,
bypassing its waiting queue so a label is not delayed twice. For delivered clean
examples it registers the example in the upstream safety history and calls the
provided `superTrainOnInstanceImpl` method. Positives use the regular upstream
training method. The release's positive-example buffering, safety mechanism,
trees, prediction history and recovery logic remain active. Training timestamps
are delivery timestamps; timestamps are removed by upstream code before tree
learning. Predictions have a missing class value. Scoring labels stay in Python; reference
labels enter Java training only in the explicitly designated reference-training
condition, just as they do for the Python models. All models are scored by the same Python metric code.

This establishes a comparison of the **authors' learner under the thesis label
arrival protocol**. It does not reproduce the authors' original datasets,
parameter search, full evaluation framework or published Table II. The existing
`replicate_cabral_orb.py` experiment is not used as evidence of fidelity.

The release contains both source and compiled classes. The adapter calls the
archived compiled classes directly. Archive and relevant class hashes are checked
and recorded, so results identify the executable release rather than assuming
that source and bytecode are equivalent. The release overwrites its seed during
initialisation. The wrapper therefore sets the requested seed after preparation
and resets learning through the public API; no upstream class is changed.

## Running

Use the `Published ORB comparison` GitHub Actions workflow. Run `pilot` first:
one tuning project (`commons-scxml`), seven label sources, one seed, no inference.
It records per-run runtime so the full cost can be estimated. No substantial
experiment runs locally. A full run has 1,260 Java runs plus two Python comparisons
per run, split over 18 projects with at most three jobs in parallel. Each Java
run has a ten-minute timeout and 2 GB heap limit; each project has a two-hour job
limit. These are ceilings, not runtime estimates. Private-repository Actions
usage is billable against the account's allowance.

The workflow records every result and its provenance in job logs and uploads
artifacts when storage is available; it does not commit or push. The full analysis
collects results from completed job logs, so artifact quota does not block it. Full inference is refused for incomplete seeds, sources, models or projects.

For a small local correctness check only, compile the wrapper against an already
available release, then run:

```
python -m experiments.published_orb.check /path/to/release /path/to/bridge/classes
```

The check uses eight synthetic commits. It verifies early/late/missing fixes,
Python-evaluator parity, repeatability and isolation from reference labels. It
checks the bridge, not reproduction of the paper's numerical results.

If collection or analysis fails after the 18 project jobs finish, dispatch
`analyse-existing` with `source_run` set to that full run ID. It retrieves the
completed jobs and performs only the paired analysis; no models are retrained.
The raw log download explicitly allows terminal formatting sequences, which the
GitHub CLI otherwise rejects. Parsing uses only the structured result records.

## Recall and additional datasets

Each run now records both class recalls from the same fading confusion matrix as
MCC and G-mean: terminal values and averages over prediction times. A class with
no observed example yet has recall zero, consistently with the existing G-mean
convention. The mean G-mean is the average of per-time geometric means and is not
the square root of the two average recalls. Unfaded TP/FN/TN/FP and class recalls
are also saved. Packed prediction bits are retained in structured result logs so
future metric requests do not require repeating the models.

Select `dataset=authors` to use the archived ARFF files. Ten paper projects form
the primary cohort; all fourteen release projects form a secondary cohort.
Evaluate the frozen model, adapted ORB and the authors' Java learner with ten
seeds, no extra tuning. Original row types 0, 1 and 2 are scored once; type 3
is a training-only fix notification with the supplied timestamp. Early defect
labels are never delivered at commit time merely because the file says type 2.
Clean-label arrivals are drained before predictions, matching native WFL timing.
The original file order is retained. The loader rejects malformed interior rows;
the single incomplete last record in twelve files is excluded and recorded in
provenance. These exclusions cannot be reconstructed reliably from partial data.

The primary metric remains average faded MCC. Two-sided paired tests compare
the frozen model and adapted ORB with the authors' learner in each cohort, with
Holm over all four comparisons. G-mean and both recalls are descriptive secondary
measures. Release SZZ labels are used for scoring; no independent clean reference
exists for these projects. These are additional benchmark tests, not new evidence
of SZZ label correctness. Earlier adapted-model experiments already inspected
this release. No model parameter is selected using these new comparison results.
Run `pilot` on NPM first to measure runtime; only then run `full`.

## Native paper validation

Select `dataset=paper` for the ten Table II projects, 30 executions (seeds 0--29),
and the PDF's bold selected settings: 20 trees, class decay .99, 90 days, window
100, threshold .4, boost limits 10/12, exponent 1.5 and noise threshold 3. These
match the existing recommended values; the first-5,000 grid search is not rerun.
No parameter is selected using these validation results.

`NativePaperTask` runs the archived `EvaluatePrequentialWFL` task directly. It
retains native waiting queues, original training timestamps, early-label index
bookkeeping and metric updates. Its subclass only sets the requested random seed
after preparation and calls the learner's public reset API. No upstream learner,
task or evaluator is edited. A learner subclass overrides only the outer
`measureByteSize()` resource-accounting call to return zero: the task otherwise
traverses the entire model at every commit to calculate unused RAM-hours. Tree
memory management and every prediction/training method are inherited unchanged.
The Java 8 synthetic check also compares against the original class with that
profiling enabled. Both the original v1.0 package linked by the paper
(DOI 10.5281/zenodo.2555695) and the later V1.1 bug-fix learner are evaluated.
v1.0 hard-codes the selected boost settings; V1.1 exposes the same values as
options. Task, evaluator and learner bytecode hashes are checked. Only Neutron is
included in v1.0; its data hash matches V1.1 exactly. The full project collection
therefore comes from V1.1. Incomplete final records are excluded and recorded as
in the earlier additional-data comparison. Java's timezone is explicitly UTC.

G-mean and both recalls use the actual archived class-wise fading evaluator
(factor .99), at every scored commit. All four models' saved predictions are
scored through it; dense native task trajectories in the synthetic check must
agree with this rescoring to 1e-12. Full runs retain every prediction but sample
the diagnostic CSV only at the end, avoiding costly per-commit model-size
traversals. The available terminal native recalls must agree with rescoring;
dense and sparse output must produce identical predictions in the check and NPM
pilot. Evaluator updates still occur at every commit. Class-wise fading advances
only the observed class's estimator. It differs
from the thesis confusion matrix, which decays at every commit. The latter's MCC
and G-mean are retained in separately named columns for continuity.

The frozen proposed model and adapted ORB receive the release's original label
notifications and the same 90-day availability policy. The paper G-mean is the
primary outcome of this validation; common-scorer MCC is secondary. Project-paired
tests average executions within each project, with Holm over eight contrasts:
two Python models versus two native releases, for each of those two metrics.
The archived task and estimator are also checked on seven synthetic event rows.
Run the one-seed NPM pilot before the 1,200-run full grid.

Analysis reports original Table II means and standard deviations beside both
native reruns for every project, with mean differences and the combined Monte
Carlo standard error. This is a diagnostic of stochastic agreement, not an
equivalence test or proof of identical reproduction. Original random seeds are
unavailable, and incomplete records/data version differences remain limitations.
The authors-data comparison is retrospective, with SZZ scoring labels and
different base learners; exact paper reproduction and new-model superiority must
be assessed separately. Results remain in logs if artifact storage is unavailable.

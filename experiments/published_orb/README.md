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

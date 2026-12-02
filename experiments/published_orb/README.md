# The published ORB and NA-ORB

All online-learning results of the thesis use Cabral et al.'s archived Java
release of ORB (Zenodo V1.1, https://doi.org/10.5281/zenodo.2594681, class
`moa.classifiers.spdisc.meta.WFL_OO_ORB_Oza`). The release is downloaded by
each workflow and checked against its archive and class hashes; no upstream
class is redistributed or edited here. Its licence (CC BY-SA 3.0) and
attribution remain in the downloaded archive.

## Files

| File | Purpose |
|---|---|
| `PublishedORBBridge.java` | Runs the release on one event stream read from standard input and prints one prediction per commit. |
| `PublishedORBGrid.java` | Batch driver: many settings and seeds on one stream in one JVM, with the same event handling as the bridge. |
| `NAORB.java` | NA-ORB, a subclass of the release: log-transformed change metrics and confidence damping of the training weight. With every part switched off it gives the release's predictions. |
| `NativePaperTask.java`, `native_paper.py` | The authors' own task and class-wise evaluator on their ten datasets, for the comparison with Table II of the paper. |
| `stream.py` | The 90-day verification-latency event schedule, the calls to the bridge, and prequential scoring. |
| `regimes.py` | Event streams for the other online settings of RQ2 and RQ3 (uniform and no latency, chronological-online, the latency factorial). |
| `authors_data.py` | Reads the authors' ARFF files with their native label timing. |
| `javarun.py` | Writes event streams for the batch driver and runs it in parallel. |
| `tune.py` | Tuning of the published ORB with the authors' parameter grid on the three tuning projects. |
| `evaluate.py` | All other experiments (dev, test, repair, authors, rq2, dose, sens) and their analysis. |
| `phase2_tables.py` | Builds `results/published_orb_phase2/` from the RQ2 runs and the batch-model results. |
| `models.json` | The named settings: `ORB_default`, `ORB_tuned`, the development candidates, `NAORB`, `NAORB_log_only`. |
| `check.py` | Synthetic checks of the event schedule, the scoring and the bridge. |

## How a label reaches the learner

Python builds one event sequence per project and label source. It emits one
prediction at each commit and delivers labels with the 90-day policy: a defect
label whose fix is known within 90 days arrives at the fix; a later fix gives a
tentative clean label at 90 days and the defect label at the fix; a defect
label without a known fix gives only the clean label at 90 days. Equal-time
events keep their push order. The Java side receives labels that have already
arrived and passes them to the learner, bypassing the release's own waiting
queue so that a label is not delayed twice. The release's defect-label buffer,
safety mechanism, trees and prediction history remain active. Reference labels
are used only for scoring, except in the reference-label training condition.

## Running

Every experiment runs on GitHub Actions; nothing substantial runs locally.

- **Published ORB tuning** (`published_orb_tuning.yml`): `grid1`, then `grid2`.
- **Published ORB experiments** (`published_orb_experiments.yml`): one
  experiment per run (`dev`, `test`, `repair`, `authors`, `rq2`, `dose`,
  `sens`). Each job first checks that the batch driver gives the bridge's
  predictions for `ORB_default`, and that NA-ORB with every part switched off
  gives the predictions of `ORB_tuned`.
- **Published ORB paper reproduction** (`published_orb_comparison.yml`): the
  authors' task and evaluator on their ten datasets, v1.0 and V1.1, 30
  executions each. Run `pilot` (NPM, one seed) before `full`. If the analysis
  fails after the project jobs finish, dispatch `analyse-existing` with
  `source_run` set to the full run ID.

Results are printed to the job logs as structured lines. Download the logs
(`gh api repos/<owner>/<repo>/actions/jobs/<job id>/logs`) into a folder and
collect them with

```
python -m experiments.published_orb.evaluate --experiment <name> --collect <folder> --out <results folder>
```

For a small local check, compile the bridge against a downloaded release and run

```
python -m experiments.published_orb.check /path/to/release /path/to/bridge/classes
```

It uses eight synthetic commits. It checks early, late and missing fixes,
that each event builder gives the schedule of the matching function in
`codebase/evaluation/regimes.py`, the scoring, the determinism of the bridge
and that reference labels do not reach Java.

## Reproduction of the paper

The paper's selected settings are used directly: 20 trees, class decay 0.99,
90 days, window 100, threshold 0.4, boost limits 10 and 12, exponent 1.5 and
noise threshold 3. `NativePaperTask` runs the archived `EvaluatePrequentialWFL`
task; its subclass only sets the requested seed after preparation and makes
the unused RAM-hour accounting return zero. G-mean is computed with the
archived class-wise fading evaluator at every scored commit. The analysis
reports the Table II means and standard deviations beside both reruns for
every project. The original random seeds are not available, and the incomplete
final record of twelve files is excluded and recorded in the provenance.
Results and the comparison with the paper: `docs/published_orb_vs_reimplementation.md`
and `docs/published_orb_results.md`.

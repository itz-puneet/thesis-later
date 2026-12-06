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
| `NAORB.java` | NA-ORB, a subclass of the release with optional parts: log-transformed change metrics, confidence-scaled oversampling of the training weight (CSO, switched on with `damp=1`), and parts that use the labels of the most similar recent commits (neighbour confidence, posterior relabelling, noise-scaled label smoothing). With every part switched off it gives the release's predictions. |
| `NativePaperTask.java`, `native_paper.py` | The authors' own task and class-wise evaluator on their ten datasets, for the comparison with Table II of the paper. |
| `stream.py` | The 90-day verification-latency event schedule, the calls to the bridge, and prequential scoring. |
| `regimes.py` | Event streams for the other online settings of RQ2 and RQ3 (uniform and no latency, chronological-online, the latency factorial). |
| `authors_data.py` | Reads the authors' ARFF files with their native label timing. |
| `javarun.py` | Writes event streams for the batch driver and runs it in parallel. |
| `tune.py` | Tuning of the published ORB with the authors' parameter grid on the three tuning projects. |
| `evaluate.py` | All other experiments (dev, test, repair, authors, rq2, dose, sens, nsdev, nstest, nsdose) and their analysis. |
| `phase2_tables.py` | Builds `results/published_orb_phase2/` from the RQ2 runs and the batch-model results. |
| `models.json` | The named settings (see the table of names below), the development candidates and the controls. |
| `noise_rates.py` | Noise rates of every label source (missed defects `rp`, false alarms `rm`) estimated on the tuning projects only; writes `noise_rates.json`, which fills the placeholders `{rp}`, `{rm}`, `{alpha_lin}`, `{alpha_sq}` of a setting. |
| `noise_diagnostics.py` | How the noise reaches an online learner, on the tuning projects: can wrong labels be recognised commit by commit, and how a batch model, an online model and an averaged online model are affected. |
| `check.py` | Synthetic checks of the event schedule, the scoring and the bridge. |

## Names in the code and in the thesis

| Code | Thesis | Setting |
|---|---|---|
| `ORB_default` | ORB | the authors' settings |
| `ORB_tuned` | ORB (tuned) | the authors' grid search on the tuning projects |
| `ORB_L` (= `NAORB_log_only`) | ORB-L | ORB (tuned) with log-transformed change metrics |
| `NAORB` | NA-ORB | ORB-L with confidence-scaled oversampling, CSO (W = 200); the model of the MTP 2 report |
| `NAORB_S` | NA-ORB with smoothing | NA-ORB with noise-scaled neighbourhood label smoothing (30 neighbours, strength = noise share of the label source); a noise-handling part for the next stage, not part of the MTP 2 report |
| `NAORB_S_control` | fixed smoothing | as `NAORB_S`, but strength 0.72 for every label source, including the reference labels |

## Noise-scaled label smoothing

For a training example with label y, the 30 most similar commits among the last
500 training examples are found (Euclidean distance on the standardised
inputs), and eta is the share of them with a defect label. The learner is
trained on the soft label q = (1 - a) y + a eta, where a = rp + rm is the noise
share of the label source estimated on the tuning projects (0 for the
reference labels, so they are used as given). A soft label is learned by
training each tree on both labels, with the learner's own oversampled weights
multiplied by q and 1 - q; the class sizes and the defect-label buffer still
follow the given label.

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
  `sens`, `nsdev`, `nstest`, `nsdose`). Each job first checks that the batch
  driver gives the bridge's predictions for `ORB_default`, and that NA-ORB
  with every part switched off gives the predictions of `ORB_tuned`; the
  `ns` experiments also check that the neighbourhood parts switched off give
  ORB-L's predictions. `nsdev` selects the noise-handling part on the tuning
  projects (rule in `select_smooth_dev`), `nstest` is the registered test of
  the selected model (`analyse_ns_test`), and `nsdose` runs random and
  size-dependent injected noise.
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

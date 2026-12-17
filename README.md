# RepliScope

**Project 2 · LLM and AI Agent for Scientific Discovery**

How does team size relate to disruption and citation impact? This backend reproduces the article panel of [Wu, Wang & Evans, Nature 566, 378–382 (2019)](https://doi.org/10.1038/s41586-019-0941-9). The agent chooses sources, checks the plotted quantities, writes numerical expressions, reviews discrepancies and selects a diagnostic. A deterministic executor saves its estimates before it opens the publisher's comparison worksheet.

[Four-page report](deliverables/fig2a/RepliScope-Fig2a.pdf) · [Interactive evidence guide](deliverables/RepliScope-Evidence.html) · [Evaluation](deliverables/RepliScope-Experiments.pdf) · [Narrated demo](deliverables/RepliScope-Demo.mp4) · [System diagram](deliverables/RepliScope-Architecture.pdf) · [中文入口](使用说明.md)

Open the HTML locally after extracting the package. It replays recorded evidence and works offline. The MP4 uses synthetic English narration and includes a selectable English subtitle track. A [separate subtitle file](deliverables/RepliScope-Demo.en.srt) is provided. The release-run terminal excerpt and the earlier comparison run are labeled separately.

## Findings and scope

The dataset contains 24,174,022 article records with precomputed disruption scores. The displayed groups cover 23,573,988 articles with one through ten authors. The disruption percentile falls from 86.41 to 36.41. Mean citations generally rise from 22.03 to 30.23, with a dip between two and three authors.

| Primary curve | Mean absolute error | Largest absolute error |
|---|---:|---:|
| Citations per article | 0.038139 | 0.058473 at ten authors |
| Disruption, percentile points | 0.371000 | 0.980000 at four authors |

Errors are unweighted across the ten team sizes. None of the twenty primary points matches to an absolute tolerance of 1e-8. At four authors the disruption estimate is 58.68 against 57.70. The published value lies outside the central 95% range of 200 further reference draws. This descriptive check cannot explain the cause of the difference. The main seed and curve remain fixed.

The article caption on p. 380 refers to median citations. Notebook cell 12, line 3 aggregates with the arithmetic mean. Cell 13, line 9 plots the resulting vector. In the [controlled run](runs/integrated/assessment.json), switching from the code-based mean to the textual median increases citation MAE from 0.038 to 14.705. This is evidence of numerical consistency, without establishing author intent. The wording about disruption leaves the order of mathematical operations open. Under the same full reference distribution the rank of the group mean has MAE 0.333, compared with 14.570 for the average of individual ranks. The published code samples a reference, so the primary MAE remains 0.371.

The development team had inspected the source data before the agent study. Only the agent's numerical comparison was delayed. There is no claim of independent blind discovery, exact numerical replication, a causal effect, a full citation-graph reconstruction or coverage of the other panels.

## Run locally

Use 64-bit CPython 3.12. The tested environment was Python 3.12.14 on Windows. Allow at least 2 GB of free space for cached inputs, plus working memory for the arrays and distribution sorts. A full verification recomputes several runs and can take multiple minutes.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python verify_package.py
python -m unittest discover -s tests -v
python verify_all.py
```

On macOS or Linux activate with `source .venv/bin/activate`. The tests and quick verification use no API key. Run in the project root. Keep files byte-identical because the hashes include whitespace and line endings. The [validation record](VALIDATION.md) documents the clean-environment replay and the number of actual model responses.

### Rebuild the inputs and verify the entire study without LLM calls

```text
python -m scope fetch --data cache
python verify_all.py --data cache
```

Fetching requires internet access to public sources. Verification itself runs without a model or network access. The full check reconstructs the initial evidence and pre-target prompts from primary material, matches their digests, reruns the locked calculations, checks both controls, reconstructs the synthetic cases and every audit payload, recomputes the scores and checks the release reports. Content hashes establish consistency relative to the supplied record. They are neither a public timestamp nor an independent attestation from the provider.

### Start a new agent run

Set `DASHSCOPE_API_KEY` in your local process through your preferred secret manager. The default provider is the DashScope compatible endpoint with `qwen3.8-flash` at temperature zero. Model availability depends on your account and region. Calls may incur costs. The live CLI sends public source excerpts, the aggregate profile, the question and generated evidence to the provider. After scoring it sends the numerical summaries for writing and diagnostics. The raw article table stays local. No key is written into the run.

```text
python run.py --data cache --out local/attempt-01
python run.py --verify local/attempt-01/evidence --data cache
python run.py --report-only local/attempt-01/evidence --out local/reprinted
```

The release entry is `run.py`. The output is `report/RepliScope-Fig2a.pdf` plus a separate `evidence/` directory with individual provider receipts, the plan, estimates, comparison and diagnostics. The published text derives numerical trends from the result rows. Source assertions are labeled as model judgments. New calls can yield different diagnoses and may fail validation. New directories must be unused. The optional `--question` accepts a research question about this fixed panel. Arbitrary papers and unrestricted Python are outside this version.

The default run allows 24 provider requests, including bounded formatting and transport retries. The model requests evidence through a catalog, receives notebook code with outputs removed, and has no terminal, web search or arbitrary file reader. The interpreter accepts a constrained subset of Python and NumPy, checks its abstract syntax tree and prohibits imports, arbitrary calls and file I/O. Numerical tools, allowed columns, output labels and the scoring sheet are implemented in the harness. The harness never forwards the experimental grading key, pilot analysis or the comparison workbook during planning.

When revising a completed attempt, preserve the prior directory and use a reason.

```text
python run.py --data cache --out local/attempt-02 --parent local/attempt-01/evidence --reason "Describe the identified issue and the intended correction"
```

The parent hash and reason are logged outside model context. A change after locking requires a new run. The software rejects modifications to registered artifacts and checks the pinned engine before execution. A failed preflight cannot unlock the benchmark. The distribution can simplify a redundant null check only after proving equivalence on every row. The original expression and the proof are retained.

The lower-level `project.py`, `release.py` and `scope/` files preserve the evaluated versions and historical receipts. Their fixed-layout draft writers are retained for provenance. Use `run.py` for new work.

## How to inspect the autonomy claim

| Question | Direct evidence |
|---|---|
| What did the model see? | [Source adapter](scope/materials.py), [initial prompt](scope/discovery.py), [generic structural constraints](scope/pipeline.py), [recorded events](runs/integrated/events.jsonl) |
| What was the unedited response? | [Initial response](runs/integrated/responses/02.json), [referee response](runs/integrated/responses/03.json), [resolution](runs/integrated/responses/04.json) |
| Did the program come from the model? | [Provider return](runs/integrated/responses/05.json), [proposal](runs/integrated/proposal.json), [locked program](runs/integrated/lock.json) |
| What changed after scoring? | [All estimates](runs/integrated/estimates.csv), [errors](runs/integrated/point_errors.csv), [fresh draws](runs/integrated/draw_check.csv) |
| Can the supported CLI finish? | [Fresh CLI log](history/release_cli.txt), [final assessment](runs/release/evidence/assessment.json), [fresh report](runs/release/report/RepliScope-Fig2a.pdf) |

Read `events.jsonl` in order. Each send includes the system and task instructions, a canonical payload digest, field names, model and token budget. Each receive has a provider ID, usage and text. The local machine also retains raw request bodies under `private/`. Those copies contain full public-source excerpts and are excluded from the portable package. The data-backed verifier reconstructs the planning requests without them. The scripts in `evaluation/` and `design/` run separately and contain post-run annotations or external test labels. The scientific runtime never imports them.

## Evaluation

[Study protocol](evaluation/PROTOCOL.md) · [Challenge registration](experiments/challenge/registration.json) · [Case judgments](experiments/results/judgments.csv) · [Wording sensitivity](experiments/wording_results/judgments.csv) · [Experiment commands and version history](STUDY.md)

All approaches returned exactly the same primary numerical values. The static control also recognized the citation discrepancy. The single-call model described it correctly but marked agreement. The integrated review corrected that label.

| Audit condition | Located with required IDs | False alarms on consistent cases | Exact cases | Exact pairs |
|---|---:|---:|---:|---:|
| Notebook-specific rules | 8/10 | 0/10 | 18/20 | 8/10 |
| First model pass | 8/10 | 10/10 | 2/20 | 0/10 |
| Model with review | 8/10 | 1/10 | 16/20 | 6/10 |

These scores concern structured labels and citation locations. An explanation can still be wrong. The model recognized two paraphrased conflicts missed by the rules. It missed both interval-level conflicts. In the post-hoc wording repeat, the corresponding exact scores were 18, 7 and 17 on the same twenty cases. The repeat adds no independent examples. The evidence supports a benefit from review within this setup. The tailored rule program scored highest.

## Input provenance

- [Published article](https://doi.org/10.1038/s41586-019-0941-9) and [archived article copy](https://gwern.net/doc/statistics/bias/2019-wu.pdf) used for caption extraction.
- [Authors' research materials](https://lingfeiwu.github.io/smallTeams/), [source notebook](https://dl.dropboxusercontent.com/s/2k9sqq9nhnxstjy/SmallTeam_CodeForMainFigures.ipynb) and [author ZIP](https://dl.dropboxusercontent.com/s/tb8ofxji7wr1pdy/SmallTeam_DataForMainFigures.zip).
- [Publisher workbook](https://static-content.springer.com/esm/art%3A10.1038%2Fs41586-019-0941-9/MediaObjects/41586_2019_941_MOESM4_ESM.xlsx), worksheet `a_main`.

The authors' W table is the closest available input to this panel. Each record already contains team size, received citations, disruption, reference age and reference popularity. A new OpenAlex or SciSciNet sample would change the underlying population. External-data generalization is outside this check.

The fetcher validates the article, notebook and comparison workbook as opaque files. Only the scoring adapter parses the workbook during a live reproduction. The decoder checks 93 pinned byte ranges for the first archive member and reads known numeric fields without unpickling objects or executing the source notebook. If range requests are unavailable, save the authors' original archive and run `python -m scope fetch --data cache --archive path/to/archive.zip`. For a populated cache use `python -m scope fetch --data cache --local-only`. Input changes fail closed. All third-party materials remain subject to their original terms.


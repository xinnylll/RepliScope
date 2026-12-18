# Reproduce RepliScope

## Start with the two-panel study

[Watch the 4 min 31 s demonstration](https://youtu.be/ayF5QqMmY8E) · [Match each chapter to the saved run](DEMO.md) · [English captions](deliverables/demo/RepliScope.en.srt) · [中文字幕](deliverables/demo/RepliScope.zh-CN.srt)

The video shows a local run of `python -m study.check --data cache` alongside the original Fig. 2a reader and a guided view of the recorded evidence. The calculations run again. The model replies come from the original experiments. The time spent waiting is shortened in the recording.

Download the [v1.4.1 source ZIP](https://github.com/xinnylll/RepliScope/releases/download/v1.4.1/Project2-RepliScope.zip) or check out tag `v1.4.1`. Keep its `SHA256SUMS` file. The [main report](deliverables/study/RepliScope-Report.pdf) and [release PDF](https://github.com/xinnylll/RepliScope/releases/download/v1.4.1/RepliScope-Report.pdf) have identical bytes. Its bookmarks open the overview (p. 1), Fig. 2a (pp. 2–5), Fig. 2a sensitivity (p. 6), the reviewed Fig. 3a study (pp. 7–11), the matched comparison (p. 12), agent evidence (p. 13) and sign shares (p. 14). The assembler renumbers the footers in the combined copy only. The [Fig. 3a record](FIG3A.md) explains the interrupted run and corrections to the model's prose.

The smaller [review ZIP](https://github.com/xinnylll/RepliScope/releases/download/v1.4.1/RepliScope-Review.zip) opens with `index.html` after extraction. Use the source ZIP for the commands below. Both packages use the same report, v5 diagram and captions.

From the extracted project root, standard Python can check the supplied files, provider-response links, locked estimates, both sensitivity gaps, all 60 residuals, slopes, interval counts, 12 claim audits, 12 separate readings, sign totals and report receipts. The second command also regrades the original synthetic evaluation. Neither requires a key or a cache.

```text
python -m study.check
python replay.py
```

For numerical replay use a 64-bit Python 3.12 or 3.13 environment. Install the pinned dependencies, fetch the originals once, then run the offline checks. The cache includes the 24,174,022-row W table, paper, notebook and two workbooks. The fetcher supports `--archive path/to/archive.zip` and `--local-only`. To keep published Fig. 3a values in a separate folder during a live experiment, add `--benchmark directory` to both fetch and run.

```text
python -m pip install -r requirements.txt
python -m investigation fetch --data cache
python -m study.check --data cache
python -m unittest discover -s tests -v
```

Full replay reconstructs **77 requests** across the five runs (12 + 16 + 12 + 25 + 12). It reruns the estimators, diagnostic queries, independent tie and sign checks, then regenerates the PDFs without contacting a provider. A mismatch stops replay. Differences in SQLite or numerical libraries can affect exact matching. The ledger records the study environment. To focus on the new panel or rebuild a report in a new directory, use the following independent commands.

```text
python -m investigation verify --out runs/fig3a
python -m investigation replay --data cache --out runs/fig3a
python -m study.fig2 --data cache --out local/expanded-2a
python -m study.bind_study --out local/checked-study
```

The first command checks the ledger and stage order. The second recomputes the experiment. The third reissues Fig. 2a with its rank-order analysis. The fourth publishes both panels from their closed records and supplied numerical audits. It only accepts the reviewed experiment. The original CLI transcript preserves unverified prose after its numerical pages.

## Replay the sensitivity study

The [evidence guide](SENSITIVITY.md) explains the chronology. These focused commands never call a provider. Use the installed dependencies. Only the commands with `--data` need the article cache. The three CSV exports expect new paths in an existing directory.

```text
python -m sensitivity verify --protocol protocols/sensitivity.json --out runs/sensitivity
python -m finish_sensitivity replay --out runs/sensitivity --data cache
python -m claim_audit replay --protocol protocols/claim-audit.json --out runs/claim-audit
python -m stratum_read replay --protocol protocols/stratum-read.json --out runs/stratum-read
python -m study.trends --out new-trends.csv
python -m study.balance --data cache --out new-balance.csv
python -m study.strata --data cache --out new-strata.csv
```

For this published study, `finish_sensitivity replay` reconstructs the first seven calls, the stopped log, the registered adjustment for metadata and the remaining five calls. The other two replays reconstruct the literal assertions and per-stratum inputs without needing the worksheet. The three exports correspond to [trends.csv](deliverables/study/trends.csv), [balance.csv](deliverables/study/balance.csv) and [strata.csv](deliverables/study/strata.csv). The reviewer scripts never supply data to the model.

### Optional new sensitivity experiment

The following commands **incur model charges** during `run`. Use a new directory and a registered protocol. The two arms share the fixed Fig. 3a groups. One also reads the full prior Fig. 2a proposal. Neither receives prior measurements or review text. A new agent can choose different expressions or stop at validation. The paired run has a budget of 20 requests including errors.

```text
python -m sensitivity register --protocol new-sensitivity.json
python -m sensitivity run --protocol new-sensitivity.json --data cache --out local/new-sensitivity
python -m sensitivity replay --protocol new-sensitivity.json --data cache --out local/new-sensitivity
```

Use ordinary `sensitivity replay` for a new uninterrupted run. The published continuation refers only to the exact recorded prefix. For separate live audits, `claim_audit` and `stratum_read` have their own `register` and `run` commands. They read the **published** sensitivity records under `runs/sensitivity`. They are independent of any new live run in `local/`. The reviewed PDF and the independent cross-checks are specific to the published plans.

### Optional independent checks

The standard replay uses only the pinned project dependencies. In a separate environment with the same pins, adding SciPy 1.16.3 and Matplotlib 3.10.7 allows independent regrouping and percentile scoring, a check of both hypergeometric tails per point and a direct check of the author's color assignment. These post-run scripts are outside model context.

```text
python -m pip install scipy==1.16.3 matplotlib==3.10.7
python -m study.independent --data cache
python -m study.audit --data cache --scipy
python -m study.palette --data cache
```

### Start a new Fig. 3a investigation

This path makes real provider calls and can incur charges. Set `DASHSCOPE_API_KEY` locally or use the compatible endpoint instructions below. The default for this panel is `qwen3.8-max-0902`, temperature zero, up to 24 sends including failures. Pass `--model` during registration to change it. Registration writes the protocol to a new file, and the run refuses a changed engine or reused output directory.

```text
python -m investigation register --protocol my-protocol.json
python -m investigation run --protocol my-protocol.json --data cache --out local/trial-01
python -m investigation replay --data cache --out local/trial-01
```

The only pre-scoring inputs are the task, caption, output-free notebook source, W profile, the model's prior replies and validation feedback. The model receives aggregate points and tool results after scoring. The article table stays local. The model chooses a read-only SQL query, a W profile, a new cell calculation, reference resampling or a stop. Expressions run in a constrained interpreter. SQL runs on an isolated in-memory copy of aggregate rows. It has no raw W table. Each tool request and result is saved under `evidence/tools`. A failed query remains in the record.

To revise a run, register a new file with `--parent local/trial-01 --reason "Explain the change"`. The parent reference stays out of model context. The separate [one-time recovery](investigation/recovery.py) verifies the stopped audit in the historical record. Use ordinary replay to reproduce that history. Starting a new investigation does not reuse old answers.

For a new diagnostic investigation of an already scored Fig. 2a series, register with `--series S3` for the release disruption curve or `--series S1` for citations. Then use the same run command with the new protocol and a new destination. This optional path inspects an existing result, makes live calls, and leaves the original 12-call experiment intact. It writes a new evidence directory. A reference-draw diagnostic is offered only when applicable.

## Earlier Fig. 2a study

[Home](README.md) · [Study and chronology](STUDY.md) · [Validation record](VALIDATION.md) · [Model comparison](experiments/model_check/comparison.json)

For Fig. 2a only, open the [evidence index](REVIEW.md) or download the [archived interactive reader](https://github.com/xinnylll/RepliScope/releases/download/v1.2.0/RepliScope-Evidence.html). The [earlier demo](https://github.com/xinnylll/RepliScope/releases/download/v1.2.0/RepliScope-Demo.mp4) shows the comparison run. [English subtitles](deliverables/RepliScope-Demo.en.srt) are available. See the [Fig. 3a investigation](FIG3A.md) for the second panel.

The following tagged checkout is only for reproducing the historical Fig. 2a release. The updated two-panel analysis requires the checkout described above.

```sh
git clone --depth 1 --branch v1.2.0 https://github.com/xinnylll/RepliScope.git
cd RepliScope
```

## Check stored results with standard Python

From the extracted repository run the following with 64-bit CPython 3.12 or later. No package installation, data cache, network or API key is needed.

```text
python replay.py
```

The [independent checker](replay_checks.py) verifies the supplied file inventory, event and lock links, the selected PDF receipt, point errors, the common 20 primary estimates across five stored records and all 120 published case grades. The two batches share 20 case designs, each scored for three methods. This path uses stored estimates. It cannot rederive them without the authors’ data. The default report is `release`. Choose `--run integrated` or `--run max` to check either other report.

## Run locally

Use 64-bit CPython 3.12 or newer with the pinned dependencies. We verified 3.12.14 and 3.13.2 on Windows. For a version above 3.13, check that the pins install and pass the suite before relying on numerical replay. Allow at least 2 GB of free space for cached inputs, plus working memory for the arrays and distribution sorts. A full verification recomputes several runs and can take multiple minutes.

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

### Replay every request from a recorded run

After installing dependencies and fetching the inputs, choose one or more of these commands. The [replay adapter](replay.py) operates offline and writes to a fresh temporary workspace. No credentials are required.

```text
python replay.py --data cache --out local/replay-01
python replay.py --run integrated --data cache --out local/replay-02
python replay.py --run max --data cache --out local/replay-03
```

| Run | Program | Recorded requests | Published report |
|---|---|---:|---|
| `release` | `9fbc17d5` | 12 | [Formal CLI output](runs/release/report/RepliScope-Fig2a.pdf) |
| `integrated` | `74b73bbd` | 9 | [Original comparison](deliverables/fig2a/RepliScope-Fig2a.pdf) |
| `max` | `c0d01df2` | 9 | [Single supplementary trial](experiments/model_check/attempt_01/report/RepliScope-Fig2a.pdf) |

At each step the adapter rebuilds the outgoing request from the sources, tools and previously matched replies. It checks the full request digest and stage metadata before decoding the next recorded answer. This includes the retries, diagnosis, writing and editing calls. It runs the original validators and numerical tools, compares every emitted event to the archive and checks the regenerated publication. It reuses the historical timestamps. Replay demonstrates consistency with recorded answers. A fresh model call may give a different answer.

Omit `--out` to keep no artifacts. If supplied, the destination must be new. It receives the PDF, estimates, point and series errors, reference check and `replay.json`. The JSON lists each matched request and response digest, whether it received format feedback and the PDF comparison. On a platform where the PDF encoding differs, a page-by-page text match is reported separately from a byte match. The recorded PDF is always checked against its receipt.

### Start a new agent run with DashScope

Set `DASHSCOPE_API_KEY` in your local process through your preferred secret manager. The default provider is the DashScope compatible endpoint with `qwen3.8-flash` at temperature zero. Model availability depends on your account and region. Calls may incur costs. The live CLI sends public source excerpts, the aggregate profile, the question and generated evidence to the provider. After scoring it sends the numerical summaries for writing and diagnostics. The raw article table stays local. No key is written into the run.

```text
python run.py --data cache --out local/attempt-01
python run.py --verify local/attempt-01/evidence --data cache
python run.py --report-only local/attempt-01/evidence --out local/reprinted
```

The original Fig. 2a entry is `run.py`. The output is `report/RepliScope-Fig2a.pdf` plus a separate `evidence/` directory with individual provider receipts, the plan, estimates, comparison and diagnostics. The published text derives numerical trends from the result rows. Source assertions are labeled as model judgments. New calls can yield different diagnoses and may fail validation. New directories must be unused. The optional `--question` accepts a research question about this fixed panel. Arbitrary papers and unrestricted Python are outside this version.

The default run allows 24 provider requests, including bounded formatting and transport retries. The model requests evidence through a catalog, receives notebook code with outputs removed, and has no terminal, web search or arbitrary file reader. The interpreter accepts a constrained subset of Python and NumPy, checks its abstract syntax tree and prohibits imports, arbitrary calls and file I/O. Numerical tools, allowed columns, output labels and the scoring sheet are implemented in the harness. The harness never forwards the experimental grading key, pilot analysis or the comparison workbook during planning.

When revising a completed attempt, preserve the prior directory and use a reason.

```text
python run.py --data cache --out local/attempt-02 --parent local/attempt-01/evidence --reason "Describe the identified issue and the intended correction"
```

The parent hash and reason are logged outside model context. A change after locking requires a new run. The software rejects modifications to registered artifacts and checks the pinned engine before execution. A failed preflight cannot unlock the benchmark. The distribution can simplify a redundant null check only after proving equivalence on every row. The original expression and the proof are retained.

The lower-level `project.py`, `release.py` and `scope/` files preserve the evaluated versions and historical receipts. Their fixed-layout draft writers are retained for provenance. Use `run.py` for new work.

### Use a different Chat Completions endpoint

Set `REPLISCOPE_BASE_URL` to an API root including the service's version path, such as `https://host.example/v1`. The adapter appends `/chat/completions`. Set `REPLISCOPE_MODEL` to a model supported by that service, or pass `--model` to override it. Supply a dedicated `REPLISCOPE_API_KEY` via a process secret manager for remote endpoints. Never put secrets in the URL, command history or repository.

For a server that you already run locally, an example in PowerShell follows. Replace the model ID and port with those of the server. An unauthenticated loopback server can omit the custom key.

```powershell
$env:REPLISCOPE_BASE_URL = "http://127.0.0.1:8000/v1"
$env:REPLISCOPE_MODEL = "your-local-model-id"
python run.py --data cache --out local/custom-01
python run.py --verify local/custom-01/evidence --data cache
```

The same configuration works in a POSIX shell.

```sh
REPLISCOPE_BASE_URL=http://127.0.0.1:8000/v1 REPLISCOPE_MODEL=your-local-model-id \
  python run.py --data cache --out local/custom-01
```

The custom client never falls back to the DashScope key. It requires HTTPS away from loopback and refuses redirects. The endpoint receives the same public excerpts, profile and model-generated material as the default path. Choose a service you trust. The client expects non-streaming Chat Completions with `temperature=0`, `max_tokens`, JSON object mode, unique response IDs, a model name and `choices[0].message.content` containing an object encoded as text. Some services use other fields or only support streaming. Compatibility is limited to this contract.

The [adapter](providers.py) preserves the canonical request that the frozen verifier reconstructs. It removes the DashScope-specific `enable_thinking` flag on the custom connection. Each custom send records the canonical digest, a separate wire-body digest and a digest of the endpoint. When private canonical bodies are available, verification also checks the wire digest against the transformed JSON. No authorization header is saved. Unset the three custom environment variables to return to the default account. Earlier lower-level experiment runners remain on the frozen provider.

### Reprint the formal report

```text
python run.py --verify runs/release/evidence
python run.py --report-only runs/release/evidence --out local/cli-reprint
```

The original [CLI receipt](runs/release/report/publication.json) binds the report to program `9fbc17d5`. The [study edition](deliverables/fig2a/publication.json) comes from the earlier comparison. The two PDFs have different provenance. Verify the locked source data, plan and numerical output for each separately. The [v1.2.0 archive](https://github.com/xinnylll/RepliScope/releases/tag/v1.2.0) combined the four original Fig. 2a pages with seven evaluation pages. Use the [current two-panel report](deliverables/study/RepliScope-Report.pdf) for the sensitivity analysis and Fig. 3a.

## How to inspect the autonomy claim

| Question | Direct evidence |
|---|---|
| What did the model see? | [Source adapter](scope/materials.py), [initial prompt](scope/discovery.py), [generic structural constraints](scope/pipeline.py), [recorded events](runs/integrated/events.jsonl) |
| What was the unedited response? | [Initial response](runs/integrated/responses/02.json), [referee response](runs/integrated/responses/03.json), [resolution](runs/integrated/responses/04.json) |
| Did the program come from the model? | [Provider return](runs/integrated/responses/05.json), [proposal](runs/integrated/proposal.json), [locked program](runs/integrated/lock.json) |
| What changed after scoring? | [All estimates](runs/integrated/estimates.csv), [errors](runs/integrated/point_errors.csv), [fresh draws](runs/integrated/draw_check.csv) |
| Can the supported CLI finish? | [Fresh CLI log](history/release_cli.txt), [final assessment](runs/release/evidence/assessment.json), [fresh report](runs/release/report/RepliScope-Fig2a.pdf) |

Read `events.jsonl` in order. Each send includes the system and task instructions, a canonical payload digest, field names, model and token budget. Each receive has a provider ID, usage and text. Each live run writes a local request copy under `private/`. Those copies contain full public-source excerpts and are excluded from the portable package. The data-backed verifier reconstructs the planning requests without them. The scripts in `evaluation/` and `design/` run separately and contain post-run annotations or external test labels. The live agent never imports them.

## Rebuild and test the evidence reader

`python -m design.collect cache` recreates the single HTML file from the closed logs, original sources and synthetic cases. The collector checks each regenerated input against its registered digest before including the short target excerpts. `python verify_all.py --data cache` rebuilds it in memory for comparison.

Regenerate the [case chart](deliverables/RepliScope-Cases.svg) with `python -m design.paired`. It uses the main batch only. The Python tests compare the SVG with a fresh rendering.

Browser tests are optional. With Node.js, Playwright and its Chromium browser available in the test environment, run `node tests/reader.cjs`. Set `REPLISCOPE_CHROME` to an installed Chrome executable if needed. Set `REPLISCOPE_QA_OUT` to a scratch folder for screenshots. The tests open local files with networking disabled. The reader itself needs no Node installation.

## Input provenance

- [Published article](https://doi.org/10.1038/s41586-019-0941-9) and [archived article copy](https://gwern.net/doc/statistics/bias/2019-wu.pdf) used for caption extraction.
- [Authors' research materials](https://lingfeiwu.github.io/smallTeams/), [source notebook](https://dl.dropboxusercontent.com/s/2k9sqq9nhnxstjy/SmallTeam_CodeForMainFigures.ipynb) and [author ZIP](https://dl.dropboxusercontent.com/s/tb8ofxji7wr1pdy/SmallTeam_DataForMainFigures.zip).
- [Publisher workbook](https://static-content.springer.com/esm/art%3A10.1038%2Fs41586-019-0941-9/MediaObjects/41586_2019_941_MOESM4_ESM.xlsx), worksheet `a_main`.

The authors' W table is the closest available input to this panel. Each record already contains team size, received citations, disruption, reference age and reference popularity. A new OpenAlex or SciSciNet sample would change the underlying population. External-data generalization is outside this check.

The fetcher validates the article, notebook and comparison workbook as opaque files. Only the scoring adapter parses the workbook during a live reproduction. The decoder checks 93 pinned byte ranges for the first archive member and reads known numeric fields without unpickling objects or executing the source notebook. If range requests are unavailable, save the authors' original archive and run `python -m scope fetch --data cache --archive path/to/archive.zip`. For a populated cache use `python -m scope fetch --data cache --local-only`. Input changes fail closed. All third-party materials remain subject to their original terms.

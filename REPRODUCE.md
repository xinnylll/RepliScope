# Reproduce RepliScope

[Home](README.md) · [Study and chronology](STUDY.md) · [Validation record](VALIDATION.md) · [Model comparison](experiments/model_check/comparison.json)

For a small checkout, use a shallow clone. The full history retains the demo in the initial import. The current checkout links to the [video and combined report](https://github.com/xinnylll/RepliScope/releases/tag/v1.1.0). Downloading either asset is optional for the checks below.

```sh
git clone --depth 1 https://github.com/xinnylll/RepliScope.git
cd RepliScope
```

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

### Start a new agent run with DashScope

Set `DASHSCOPE_API_KEY` in your local process through your preferred secret manager. The default provider is the DashScope compatible endpoint with `qwen3.8-flash` at temperature zero. Model availability depends on your account and region. Calls may incur costs. The live CLI sends public source excerpts, the aggregate profile, the question and generated evidence to the provider. After scoring it sends the numerical summaries for writing and diagnostics. The raw article table stays local. No key is written into the run.

```text
python run.py --data cache --out local/attempt-01
python run.py --verify local/attempt-01/evidence --data cache
python run.py --report-only local/attempt-01/evidence --out local/reprinted
```

The supported entry is `run.py`. The output is `report/RepliScope-Fig2a.pdf` plus a separate `evidence/` directory with individual provider receipts, the plan, estimates, comparison and diagnostics. The published text derives numerical trends from the result rows. Source assertions are labeled as model judgments. New calls can yield different diagnoses and may fail validation. New directories must be unused. The optional `--question` accepts a research question about this fixed panel. Arbitrary papers and unrestricted Python are outside this version.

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

The original [CLI receipt](runs/release/report/publication.json) binds the report to program `9fbc17d5`. The [study edition](deliverables/fig2a/publication.json) comes from the earlier comparison. The two PDFs have different provenance. Verify the locked source data, plan and numerical output for each separately. The [optional combined review PDF](https://github.com/xinnylll/RepliScope/releases/download/v1.1.0/RepliScope-Review.pdf) binds the four original pages and seven evaluation pages in that order. Its page numbers restart with the evaluation.

## How to inspect the autonomy claim

| Question | Direct evidence |
|---|---|
| What did the model see? | [Source adapter](scope/materials.py), [initial prompt](scope/discovery.py), [generic structural constraints](scope/pipeline.py), [recorded events](runs/integrated/events.jsonl) |
| What was the unedited response? | [Initial response](runs/integrated/responses/02.json), [referee response](runs/integrated/responses/03.json), [resolution](runs/integrated/responses/04.json) |
| Did the program come from the model? | [Provider return](runs/integrated/responses/05.json), [proposal](runs/integrated/proposal.json), [locked program](runs/integrated/lock.json) |
| What changed after scoring? | [All estimates](runs/integrated/estimates.csv), [errors](runs/integrated/point_errors.csv), [fresh draws](runs/integrated/draw_check.csv) |
| Can the supported CLI finish? | [Fresh CLI log](history/release_cli.txt), [final assessment](runs/release/evidence/assessment.json), [fresh report](runs/release/report/RepliScope-Fig2a.pdf) |

Read `events.jsonl` in order. Each send includes the system and task instructions, a canonical payload digest, field names, model and token budget. Each receive has a provider ID, usage and text. Each live run writes a local request copy under `private/`. Those copies contain full public-source excerpts and are excluded from the portable package. The data-backed verifier reconstructs the planning requests without them. The scripts in `evaluation/` and `design/` run separately and contain post-run annotations or external test labels. The live agent never imports them.

## Input provenance

- [Published article](https://doi.org/10.1038/s41586-019-0941-9) and [archived article copy](https://gwern.net/doc/statistics/bias/2019-wu.pdf) used for caption extraction.
- [Authors' research materials](https://lingfeiwu.github.io/smallTeams/), [source notebook](https://dl.dropboxusercontent.com/s/2k9sqq9nhnxstjy/SmallTeam_CodeForMainFigures.ipynb) and [author ZIP](https://dl.dropboxusercontent.com/s/tb8ofxji7wr1pdy/SmallTeam_DataForMainFigures.zip).
- [Publisher workbook](https://static-content.springer.com/esm/art%3A10.1038%2Fs41586-019-0941-9/MediaObjects/41586_2019_941_MOESM4_ESM.xlsx), worksheet `a_main`.

The authors' W table is the closest available input to this panel. Each record already contains team size, received citations, disruption, reference age and reference popularity. A new OpenAlex or SciSciNet sample would change the underlying population. External-data generalization is outside this check.

The fetcher validates the article, notebook and comparison workbook as opaque files. Only the scoring adapter parses the workbook during a live reproduction. The decoder checks 93 pinned byte ranges for the first archive member and reads known numeric fields without unpickling objects or executing the source notebook. If range requests are unavailable, save the authors' original archive and run `python -m scope fetch --data cache --archive path/to/archive.zip`. For a populated cache use `python -m scope fetch --data cache --local-only`. Input changes fail closed. All third-party materials remain subject to their original terms.

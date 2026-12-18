# Validation record

## Release v1.4.1

The [source ZIP](https://github.com/xinnylll/RepliScope/releases/download/v1.4.1/Project2-RepliScope.zip) includes the experiment records and their `SHA256SUMS` inventory. The [review ZIP](https://github.com/xinnylll/RepliScope/releases/download/v1.4.1/RepliScope-Review.zip) has its own `SHA256SUMS.txt` for the files inside. The [release inventory](https://github.com/xinnylll/RepliScope/releases/download/v1.4.1/SHA256SUMS.txt) covers both ZIPs and the individual release attachments.

The source and review packages use identical copies of the report, v5 diagram and bilingual captions. The diagram also opens as a [single-page PDF](deliverables/RepliScope-Architecture.pdf) and [offline HTML](deliverables/workflow.html). The guide connects [15 video chapters](DEMO.md) to the evidence. The underlying study and report remain unchanged.

## Release v1.4.0

We disabled network connections and removed model credentials during the full replay. On Windows, **Python 3.12.14 and 3.13.2 each passed 75 tests**. Both reconstructed all 77 requests and produced byte-identical copies of the two standalone reproduction PDFs and the 14-page [main report](deliverables/study/RepliScope-Report.pdf). [Run the checks](REPRODUCE.md#replay-the-sensitivity-study).

* The first 28 requests reproduce Fig. 2a and Fig. 3a. Both sets of original estimates, responses and standalone reports remain unchanged. Pages 2–11 match the original text except for continuous numbering. Bookmarks open pages 1, 2, 6, 7, 12, 13 and 14.
* The [follow-up](SENSITIVITY.md) contributed 49 more requests. We checked the original private payloads locally and reconstructed the public request hashes separately. All 12 sensitivity responses survive, including six validation errors and the first 29 events before a metadata rule changed. Each plan was fixed before either plan's results were computed.
* Replaying the 25 audit calls executes the agent's SQL, reproduces the first rejected query and checks all 12 decisions. The 12 stratum readings use fresh contexts containing only the question, formulas and original rows. A synthetic test modifies a claim's context and another changes an answer. Both changes cause validation to fail.
* The [independent ranking implementation](study/strata.py) sorts 24,174,022 scores, assigns midranks to ties and checks both plans of 60 × 6 measurements. All 60 decompositions recover the average article rank. Counts of D > 0, D = 0 and D < 0 sum to the ten original group sizes and to 23,573,988 articles overall.
* These checks verify reconstruction and arithmetic. They cannot establish that a model judgment is correct or that a fresh model call will return identical text. Developers knew the direction of the prior exploratory calculation. The two additional reviews were registered after the first reports.

## Earlier two-panel study (v1.3.0)

The [11-page report](https://github.com/xinnylll/RepliScope/releases/tag/v1.3.0) was assembled from receipts. The [Fig. 3a evidence index](FIG3A.md) separates successful tests from rejected claims and identifies the single pre-lock validator revision. Checks performed for this edition include the following.

- Python 3.12.14 and 3.13.2 passed 50 tests, including the earlier 32. The additional tests exercise synthetic grouping and keyed scoring, restricted queries, isolation of the second review, exact continuation of the interrupted prefix, tampering, offline replay, small enumerated sampling distributions and the final report's page text.
- The combined PDF has a single counter per page, running from 1/11 through 11/11. Bookmarks point to pages 1, 2, 6 and 7. Tests compare every character on pages 2–11 against the source sections except for that counter. Missing counters stop assembly. The standalone reports retain their original bytes.
- Both interpreters reconstructed the same 16 Fig. 3a requests without the private payload directory. The original Fig. 2a replay matched its 12 requests, raw outputs and PDF. The earlier control and synthetic studies also passed full verification.
- [Independent regrouping](study/independent.py) used citation quantiles, NumPy digitization and SciPy percentile ranks. All 60 keys, article counts, means, estimates and worksheet values matched. The group-mean tolerance was 1e-14 and the rank tolerance was 1e-10.
- The [conditional sampling check](study/audit.py) matched SciPy 1.16.3 for both tails of all cells. The [color check](study/palette.py) used Matplotlib 3.10.7 and the literal arguments in notebook cell 21. These dependencies are optional for ordinary replay.
- The Fig. 3a source audit stopped before locking. The new version retained every request in the stopped record. The agent selected the same 12 cells only once. It sent 16 requests in total, including the first four. Hashes are local consistency evidence. They cannot establish blind discovery.

## Earlier Fig. 2a reader and replay

The formal CLI PDF, study PDF, evaluation appendix and all scientific ledgers retain their earlier bytes. The [interactive reader](deliverables/RepliScope-Evidence.html) opens on `9fbc17d5`. The [review index](REVIEW.md) links to the corresponding events and raw responses.

- Replayed the formal run (12 requests), the earlier comparison (9) and the single Max supplement (9) with the original data and no provider. All 30 reconstructed requests matched, including post-score requests. The three regenerated PDFs matched the original publication files byte for byte on the test machine.
- Checked `python -S replay.py` without third-party packages. It regraded both closed batches against their committed keys. These are two views of the same 20 case designs.
- The Fig. 2a suite included 32 tests, including a byte check of the [case chart](deliverables/RepliScope-Cases.svg). Added failures for altered request text, mismatched stage, changed receipt bytes, out-of-order events, modified comparisons and an existing output path. A network-blocked test exercises the original selection request.
- [Browser checks](tests/reader.cjs) ran with networking disabled in headless Chrome at widths of 320, 390, 768, 820, 1024, 1170, 1366 and 1600 pixels. They exercised all eight sections, keyboard and pointer input, model switches, point details, case filters and partner selection. Cross-checks covered all 30 response texts, 16 expressions across runs, 40 packet views and 120 method views. A detached HTML copy also opened offline.
- Replaying stored answers consumes no tokens and adds no observations. A successful replay cannot independently attest to who produced the archive.

## Previous reviewer edition

The [formal run](runs/release/report/publication.json) remains the four-page CLI output. Its original runtime used the [archived wrapper](history/live_v1.py.txt). The supported CLI also accepts a [custom provider](providers.py) for new attempts. All modules in `scope/`, the prompts, the primary scoring code, the original ledgers and both original PDF receipts retain the bytes from the initial import.

- We verified the pinned dependencies under 64-bit CPython 3.12.14 and 3.13.2 on Windows. The tests and offline study replay do not require a key. The full replay rebuilds the planning inputs from primary documents, recomputes the numeric series and regrades both hidden batches.
- The [comparison protocol](experiments/model_check/protocol.json) was committed locally before the single Max attempt. The run reached its final edited event on the first attempt. Its nine distinct receipts contributed 42,764 reported tokens. The combined record contains **199 unique response IDs** and **987,420 reported tokens**. The original Flash totals below exclude this additional trial.
- We reconstructed the same 200 random reference draws. All 20 interval endpoints match the stored values exactly. At four authors, offsets 64 and 198 were at or below the workbook point. The [distribution table](deliverables/reference_draws.csv) was derived after the original experiment. The main seed and estimate remain unchanged.
- A local HTTP fixture replayed the twelve archived responses through the custom CLI. We checked all twelve outgoing messages against their original digests after accounting for model and transport fields. The entire pipeline reproduced the saved CSVs, then verified the new ledger and wire hashes. The fixture exercised transport only. It contributes zero scientific observations and no provider token counts. A remote third-party provider has not been independently tested.
- Local acceptance checks covered malformed base URLs, missing credentials, model precedence, an unauthenticated loopback server, refusal of redirects, an HTTP 401, altered wire hashes and absence of secrets in logs. The original DashScope credential never went to the custom server.
- We checked all seven evidence-guide sections and the twelve-call dialog in headless Chrome at widths of 390, 820, 1170, 1366 and 1600 pixels. The revised evaluation has seven pages. The combined PDF preserves every original page stream, with four CLI pages followed by seven evaluation pages.

The Max trial head is `cadc3992ba887806abcbf0a85d3cea087bf667d339774a53a609195535589a32`. The protocol's raw SHA-256 is `9b5c6998528f0f75d3ca0f4bed59e4154ec9f881426b02d84a7fc1157800ed2c`. The [demo](https://github.com/xinnylll/RepliScope/releases/download/v1.1.0/RepliScope-Demo.mp4) is a separate release asset. Its SHA-256 is `e6a9e7e339274b1dd2a8de49a826c92a9dd97cf33890152614e3b80eb6a0a1b1`.

## Original study

The live backend, the original comparison and the two synthetic batches were exercised on 17 December 2026 UTC. Records are produced by the software itself. The event hashes and this document do not constitute third-party attestation.

## What was validated

- Installed all seven pinned dependencies into a fresh 64-bit CPython 3.12.14 virtual environment.
- Rebuilt the 24,174,022-row array from the 93 locally cached, hashed archive ranges. Confirmed the full array hash. Separately re-fetched the paper, author notebook, publisher workbook, and first and last archive ranges from their public URLs and confirmed the pinned digests.
- Ran 23 automated tests, including changed formula, tampered response, altered request, ledger truncation, early workbook access, unapproved program expression, matching of evidence IDs, finite-row equivalence and long report text.
- Started the final CLI in the clean environment. A fresh provider context completed selection, audit, review, resolution, specification, locked execution, benchmark comparison, reference-draw check and a paginated English PDF. The release record spans 13:59:10 to 14:01:54 UTC. The recorded material hashes can be verified separately from the PDF.
- Reran the complete study verifier in a separate copy with no provider key, no local request bodies and no synthetic input packets. The verifier regenerated the pre-comparison request hashes from pinned records, replayed every completed numerical study, reconstructed the two challenge batches, checked all 123 synthetic-request digests, and recomputed both sets of scores. This took roughly seven minutes on the validation machine. Historical incomplete attempts have no locked point estimates.
- Exercised the original evidence guide in Chromium at 390, 820, 1170, 1366 and 1600 pixels wide. Checked the audit instructions, stage and metric switches, click-throughs to challenge evidence and layout overflow. Reviewed the original four-page report and the first five-page evaluation. The video decoded with a 1920 × 1080 H.264 stream, an English AAC audio stream and 55 embedded English subtitle entries matching the supplied SRT. Running time is approximately 3 minutes 25 seconds.

## Provider usage

The five runs linked to the v1.4.0 report contain **77 distinct response IDs** and **429,228 provider-reported tokens**. The three new stages used qwen3.8-max-0902 at temperature zero with 125,923, 63,393 and 29,913 tokens respectively, totaling **219,229**. Across all releases, controls and development histories in this checkout, 275 receipt files represent 264 distinct IDs and 1,358,617 tokens after removing copied prefixes. No fees are inferred.

The earlier Flash study contains **190 unique response IDs** from qwen3.8-flash and **944,656 provider-reported total tokens** across development, controls, trials and release checks. Seven receipts were copied when preserving the failed parent of the recovered execution. Counts are deduplicated by response ID. These are usage measures, not a bill. No monetary cost is inferred. The first completed unattended comparison arm alone has 9 responses and 38,831 tokens. The final clean CLI execution has 12 responses.

## Local anchors

| Evidence | Canonical SHA-256 |
|---|---|
| Frozen scientific runtime declaration | `8500707340a16688517ac9422e421db26214e2b93047994e783598be9d381348` |
| First complete unattended study event chain | `6077c77bb29477e458ec6df8cc8c3e0878143cdb90e4126fd143bb593c1a818c` |
| Primary challenge registration | `866fd33f1b863b5470a759a44f55e840f94a079df34cfc16958332e02b0b5657` |
| Primary challenge closure | `00a780c43a866bab6003c332ea52a3dba6c3c7f68cfa682f0c55cbc6cdecac6e` |
| Wording repeat registration | `d70461ccd11e606af78fade1481d7a3edb90cb4d7aa11c9646f1e224f2e88316` |
| Wording repeat closure | `d83d0ef9d3e0d73b26509282568afd06b118bb4d1c7bda5354771065fae29104` |
| Fresh release CLI event chain | `3f925b97a7f1f4613509b95290127f73392283aad454847877463c234c460b43` |
| Fig. 3a formal reproduction | `39df929668a8b2a56c236a00b5b3ee4c43b27a9e5edd165b93c3ce736aca5b62` |
| Paired sensitivity study | `a2b386c5a120421aee80e64db538c5ceb81ccf89af60aef783a1c337b5bbdbfa` |
| Claim audit | `94104fea40f28e718741f1138284a718ea319031a7576b22a45d201321fe5337` |
| Separate stratum readings | `9537b314d425b3dff50219f0f7a2f221907d7299006a955a34875d5b5579768a` |

These anchors use canonical JSON or the last event digest. The separate SHA256SUMS inventory hashes raw file bytes, so the values have different purposes. Run `python verify_package.py` before regenerating any deliverable.

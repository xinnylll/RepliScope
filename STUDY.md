# Experiments and version history

**[Two-panel report](deliverables/study/RepliScope-Report.pdf) · [Demo and evidence](DEMO.md) · [v1.4.1 downloads](https://github.com/xinnylll/RepliScope/releases/tag/v1.4.1)**

The v1.4.1 release adds the v5 diagram, captions and a guide to the recorded demonstration. The research code, results and 14-page report are unchanged from v1.4.0.

The first Git commit imports the Fig. 2a project. The [history directory](history/) preserves earlier wrappers, the original [CLI code](history/live_v1.py.txt) and selected terminal transcripts. The [run ledgers](runs/) preserve the actual development attempts. Their hashes provide local consistency checks. They do not establish an independent timestamp.

The [extension](FIG3A.md) examines how the team-size gradient varies with citations and compares two ways of defining disruption ranks in Fig. 2a. It retains the original releases, commits both versions of the input validator, and distinguishes model-generated diagnoses from later numerical checks. The original synthetic controls apply to the earlier Fig. 2a agent only.

The [v1.4.0 follow-up](SENSITIVITY.md) applies two independently chosen sets of measures to the same 60 Fig. 3a cells. One plan had access to the earlier Fig. 2a proposal. A separate review of every claim and a single reading of every plan and band followed the initial reports. The earlier [v1.3.0 study](https://github.com/xinnylll/RepliScope/releases/tag/v1.3.0) remains available.

## Which record answers which question?

| Directory | What happened |
|---|---|
| [`runs/sensitivity`](runs/sensitivity/evidence/) | Two locked plans. Twelve calls including six rejected column citations and the recorded continuation. |
| [`runs/claim-audit`](runs/claim-audit/evidence/) | Each of the twelve claims received a separate SQL check. Twenty-five calls including a query repair. |
| [`runs/stratum-read`](runs/stratum-read/evidence/) | Twelve fresh contexts, one per band and plan, with only the study question, formulas and measurements. |
| `runs/fig3a-initial` | The source reader stopped after four receipts because the validator rejected real data-profile identifiers. |
| `runs/fig3a` | The same 4 receipts plus 12 further calls. The log includes the validator revision and two failed SQL attempts. [Decisions and errors](FIG3A.md) |
| `deliverables/study` | The canonical combined report, linked source editions, full-reference checks, simulation counts and color verification. |
| `runs/original` | First staged live development run. The model found the citation discrepancy and initially misread an inactive helper for disruption. The referee and resolution outputs survive. A program revision occurred before locking. |
| `runs/confirmation` | First unattended attempt. Stopped before scoring on invalid evidence identifiers. |
| `runs/unattended` | Retried with an explicit set of allowed source IDs. Stopped before locking because the generated filter compared a numeric column with None. |
| `runs/integrated` | First unattended completion, used for the natural comparison, earlier study edition and narrated demo. The control protocol was written after this result was known. |
| `experiments/natural` | The static and one-call controls use the same material digests, task and executor. They were run after the integrated system. The two controls were planned prospectively. The system run was already known. |
| `experiments/challenge`, `responses`, `results` | Twenty counterfactual inputs, evaluation receipts and scores. The checker can reconstruct omitted input packets from the public material. |
| `experiments/wording*` | A post-hoc sensitivity analysis. One sentence was clarified without changing the agent, implementation, labels or scoring function. |
| `runs/cli/evidence` | Clean environment attempt. The program again emitted an unsupported redundant null check. No benchmark was opened. |
| `runs/recovered` | Copied that failed history without overwriting it, checked an equivalent predicate across all rows, then completed the scientific computation. Long evidence was republished using a flowing layout. |
| `runs/final_cli` | The old draft layout overflowed after the model returned its last answer. The complete sealed evidence was republished without calling the model again. |
| `runs/release` | Formal CLI output in one invocation. The validator returned three invalid ID lists. The model revised its answers. A separate editorial retry followed scoring. |
| `experiments/model_check` | One subsequent Max run recorded under the same CLI as the release. Its results stay separate from the original natural and hidden comparisons. |

The frozen scientific modules remain unchanged across the controls and hidden tasks. Compatibility and publication changes are separate from the measured comparison. No numerical result was selected by trying seeds. A separate run can choose different sensitivity formulas. See `history/` for the earlier integration wrappers and selected terminal output.

## How the two original reports relate

| | [Formal CLI run](runs/release/report/publication.json) | [Study edition](deliverables/fig2a/publication.json) |
|---|---|---|
| Program ID | `9fbc17d5` | `74b73bbd` |
| Purpose | End-to-end release demonstration | Original comparison and narrated demo |
| Model responses | 12 | 9 |
| Uncertainty about disruption wording | Recorded as unclear | Flagged by the agent, treated as ambiguous in evaluation |
| Report generator | [publish_live.py](publish_live.py) | [scope/publication.py](scope/publication.py) |

Each program identifier is a prefix of the hash of the complete locked record, which includes the assessment digest, model-authored decisions and previous event. The five numerical expressions, filter, input files and seed agree. The stored estimates, comparisons and reference-check CSV files match byte for byte. The verifier independently checks the original PDF receipts and rebuilds their text.

## What changed during the 12 calls

The [event log](runs/release/evidence/events.jsonl#L3-L51) and the [evaluation, page 4](deliverables/RepliScope-Experiments.pdf#page=4) show the order. The first model call selected the three resources. The validator returned calls [02](runs/release/evidence/responses/02.json), [03](runs/release/evidence/responses/03.json) and [06](runs/release/evidence/responses/06.json) because profile fields appeared in lists reserved for document line IDs. Feedback supplied the error and the allowed IDs. It did not supply a conclusion.

[Call 04](runs/release/evidence/responses/04.json) passed the ID check while giving P05 and C12L03 both agreement and conflict labels. [Call 05](runs/release/evidence/responses/05.json) traced the plotted variable. [Call 07](runs/release/evidence/responses/07.json) kept the citation conflict and changed the disruption reading to unclear. Call 08 specified the program. The executor sealed it at 14:00:36.419 UTC, saved the estimates at 14:01:33.582 and opened the workbook at 14:01:33.588. The developer had already seen the target worksheet. The six-millisecond separation is an event-order check only.

Call 09 requested the reference diagnostic. Calls 10–12 drafted and edited the prose. The [editor check](scope/editor.py) rejected bootstrap wording in the uncertainty paragraph of call 11. The final draft still overstated what the diagnostic could exclude. The report therefore describes the range directly from the saved values. A structure check cannot validate a scientific conclusion.

## Four-author diagnostic

For 3,556,098 four-author articles, the locked estimate is 58.68 and the workbook reports 57.70. The exercise below uses the original reference sample size of 10,000 and the same offsets 1–200 from seed 3034972256. It reuses the original group means. The main estimate and seed remain fixed.

- The [recorded diagnostic](runs/release/evidence/draw_check.csv) places nine of the ten publisher values within their pointwise central 95% ranges. At four authors the range is 57.77875–59.79075. The source falls 0.07875 below the lower endpoint.
- The [draw-by-draw replay](deliverables/reference_draws.csv) contains two ranks at or below 57.70, **57.45** at offset 64 and **56.97** at offset 198. A rare draw is possible under the recorded procedure. These are descriptive counts from a group selected for its largest error across ten sizes. They do not constitute a formal significance test.
- The full-reference alternative yields 58.793965, leaving a residual of +1.093965. The model's plot bootstrap instead varies rows within the team group and yields a wider 56.86–61.18 interval. Those bands answer a different question.
- The authors' exact draw, row-level snapshot and reference-pool membership are unknown. Candidate explanations include a rare draw, a revision to the underlying release, or a different eligible reference pool. The workbook alone cannot distinguish them. Checking the latter two requires versioned rows or a sampling log.

## A single post-study model comparison

We saved a [one-attempt protocol](experiments/model_check/protocol.json) in commit `ca5c3a9` and retained the first result in `8242a60`. The run used the [Qwen3.8-Max snapshot](https://help.aliyun.com/zh/model-studio/qwen3-8-max) with the same question, input bytes, harness, seed, temperature and budget used by the release. The published Flash run remained the reference. Each model received its own prior outputs during review. No test key, stored answer or human assessment entered the new context.

| [Recorded outcomes](experiments/model_check/comparison.json) | Flash release | Max supplement |
|---|---:|---:|
| Responses | 12 | 9 |
| Source ID checks rejected | 3 | 1 |
| Provider-reported tokens | 58,031 | 42,764 |
| Candidate curves | 5 | 6 |
| Citation MAE | 0.038139 | 0.038139 |
| Disruption MAE | 0.371000 | 0.371000 |

Both marked P05/C12L03 as a conflict, left the order of disruption operations unclear and selected the reference diagnostic. The [Max specification](experiments/model_check/attempt_01/evidence/proposal.json) included one additional calculation of individual ranks against a sampled reference. Both runs returned identical primary values at full precision. The [supplemental PDF](experiments/model_check/attempt_01/report/RepliScope-Fig2a.pdf) preserves the actual output. This single comparison cannot rank the models. Max was never run on the hidden cases.

## Post-study case comparison

The [paired review](REVIEW.md#what-did-review-add) compares the same 20 case IDs across arms after grading. The main batch produced 14 shared exact passes, four passes unique to the rules and two unique to the reviewed agent. These categories describe errors. A reader cannot infer which method to trust on a new case from the answer key.

The first pass already handled both paraphrases that escaped the rules. Relative to that pass, review recovered nine clean cases and five changed cases. Both passes cited the required lines in eight of ten changed packets, gaining one match on pair 04 and losing one on pair 08. The first pair-08 match also illustrates how a valid location can accompany an inadequate explanation.

The wording repeat changed the overlap to 15 shared, three rules-only and two agent-only passes. The repeat uses the same packets. We report these paired counts separately from the original outcomes. Recompute them with `python replay.py`. The live model never reads this analysis.

## Scientific decisions

1. Source selection and auditing are model actions. The user question and a fixed panel adapter limit the problem. The agent gets the original caption, raw notebook source for this panel without outputs, and a numerical profile. Only the articles in W are analyzed.
2. The static dependency tool follows drawing calls back through assignments. It provides context to a referee. Only the model classifies source claims in the agent arm. The static comparator is separate.
3. The model writes the group rule, filter, estimands, optional alternatives and bootstrap settings in a constrained expression language. The preflight enforces generic safety and coverage requirements. It asks for a deterministic counterpart to a sampled primary expression, independent of fit.
4. Hashes bind the plan, selected material and executor. The seed is the first 32 bits of the canonical task digest. For each sampled field and size one draw is shared by the groups. The author's original random seed is unavailable. The published bands cannot be checked against exact workbook endpoints.
5. The model chooses whether to perform a diagnostic. In the evaluated run, the executor repeats the random reference draw 200 times. The reconstructed plot bands instead use 50 bootstrap draws with replacement, each of size floor(0.1 n). They answer different questions.
6. The model drafts analysis and an editor checks it. Released reports derive numerical claims from the stored results. Model source judgments are labeled and fallible. The developer-selected benchmark column names, input mapping, source extraction, output schema and diagnostic tools are explicit. There is no access-control claim against a malicious operator with write privileges.

## Reproduce the tests

To verify the saved study without using model credits, run `python verify_all.py`. With the cache prepared, run `python verify_all.py --data cache` to reconstruct requests and recompute numerical results. The latter can take several minutes. `--private` is for the operator's local copy only.

To run additional checks that incur live API usage, use unused destination paths. These commands do not edit the bundled study.

```text
python -m evaluation.controls cache local/controls
python -m evaluation.cases local/challenge cache
python -m evaluation.runner local/challenge/inbox local/challenge/registration.json local/responses
python -m evaluation.grade local/challenge local/responses local/results
python -m evaluation.wording local/challenge local/wording
python -m evaluation.runner local/wording/inbox local/wording/registration.json local/wording-responses
python -m evaluation.grade local/wording local/wording-responses local/wording-results
```

The controls command holds the archived integrated run fixed and runs the other two arms anew. The challenge builder checks the archived natural study, then creates new opaque IDs and a new shuffle. To reconstruct the archived packet set exactly, pass the seed stored in `experiments/challenge/answer_key.json` as the third argument to `evaluation.cases`. The runner sees the inbox and public registration, and never receives the separate key. All tasks use fresh provider contexts. The hidden test isolates source auditing and uses the same first model response in both model arms. Retrieval, execution and drafting are outside this ablation. A live rerun may differ at temperature zero.

The [precommitted grading rules](evaluation/PROTOCOL.md) score the presence and location of a structured conflict, count any alarm on a consistent case, and require zero surplus flags for exact case credit. Case identifiers and rubric anchors were hidden at execution time. The design is synthetic and developer-authored. Its local SHA-256 commitment does not establish third-party preregistration.

### Specific failure checks

- In the natural control, the single-call response described the citation conflict but returned `agrees`. The reviewed agent corrected this status. In the integrated run, the final model also classified operation order as a conflict. We treat the caption wording as ambiguous and preserve its original label.
- The first pass on the eighth synthetic pair received a localization hit even though its prose said the settings agreed. A correct line reference cannot guarantee a correct explanation. The reviewed system missed both central interval discrepancies. In those cases the 5th and 95th percentiles enclose 90%, whereas the synthetic caption requests 95%.
- The integrated editorial draft misstated the change from seven to eight authors. The recorded values are 40.24 and 38.99. The release calculates every change from the ledger. The raw draft survives under `runs/integrated`.
- The later export attempt incorrectly asserted that NumPy choice defaults to sampling without replacement. See the [NumPy documentation](https://numpy.org/doc/stable/reference/random/generated/numpy.random.choice.html) and `tests/test_release.py`. The executor resamples with replacement. The final clean run got this right.
- Verification of a figure can test arithmetic and chronology. It cannot prove absence of model pretraining knowledge, unique scientific discovery, or transfer to another field.

## Regenerate presentation files

The [system figure](deliverables/RepliScope-Architecture-v5.png) is the source for the [offline HTML](deliverables/workflow.html) and [one-page PDF](deliverables/RepliScope-Architecture.pdf). The HTML export needs only standard Python. The PDF export uses the pinned ReportLab dependency.

```text
python design/workflow.py local/workflow.html
python design/workflow.py local/RepliScope-Architecture.pdf
```

### Earlier Fig. 2a presentation files

```text
python -m scope.publication runs/integrated local/study-report
python -m design.diagnostic --data cache --out local/reference_draws.csv
python -m design.study local/evaluation.pdf
python -m design.collect cache
python -m design.packet local/RepliScope-Review.pdf
```

The historical Fig. 2a reader opens on the formal CLI ledger. Its selector also exposes the original comparison and Max ledgers. Controls and hidden cases stay attached to their historical experiment. The [current video](DEMO.md) covers both panels and the follow-up checks.

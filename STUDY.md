# Experiments and version history

## Which record answers which question?

| Directory | What happened |
|---|---|
| `runs/original` | First staged live development run. The model found the citation discrepancy and initially misread an inactive helper for disruption. The referee and resolution outputs survive. A program revision occurred before locking. |
| `runs/confirmation` | First unattended attempt. Stopped before scoring on invalid evidence identifiers. |
| `runs/unattended` | Retried with an explicit set of allowed source IDs. Stopped before locking because the generated filter compared a numeric column with None. |
| `runs/integrated` | First complete unattended run. This is the prespecified full-system arm for the natural comparison and the basis of the main study report and viewer. |
| `experiments/natural` | The static and one-call controls use the same material digests, task and executor. They were run after the integrated system. The two controls were planned prospectively. The system run was already known. |
| `experiments/challenge`, `responses`, `results` | Twenty counterfactual inputs, evaluation receipts and scores. The checker can reconstruct omitted input packets from the public material. |
| `experiments/wording*` | A post-hoc sensitivity analysis. One sentence was clarified without changing the agent, implementation, labels or scoring function. |
| `runs/cli/evidence` | Clean environment attempt. The program again emitted an unsupported redundant null check. No benchmark was opened. |
| `runs/recovered` | Copied that failed history without overwriting it, checked an equivalent predicate across all rows, then completed the scientific computation. Long evidence was republished using a flowing layout. |
| `runs/final_cli` | The old draft layout overflowed after the model returned its last answer. The complete sealed evidence was republished without calling the model again. |
| `runs/release` | Direct paginated output from the current CLI in one invocation. The model made its own decisions, including three generic format retries. |

The frozen scientific modules remain unchanged across the controls and hidden tasks. Compatibility and publication changes are separate from the measured comparison. No numerical result was selected by trying seeds. A separate run can choose different sensitivity formulas. See `history/` for the earlier integration wrappers and selected terminal output.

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

```text
python -m scope.publication runs/integrated local/study-report
python -m design.study local/evaluation.pdf
python -m design.collect cache
python design/workflow.py local/workflow.html
```

The collector refreshes the local evidence guide. The diagram is an editable, self-contained SVG in HTML and can be printed to PDF at native page size. The demo uses actual recorded events and UI states, with English narration synthesized locally using Microsoft Zira. It is a guided replay with condensed timing. It does not connect to a provider during playback.


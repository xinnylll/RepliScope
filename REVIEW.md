# Check the evidence for Fig. 2a

The [two-panel report](deliverables/study/RepliScope-Report.pdf) adds a [sensitivity analysis](deliverables/study/fig2a/Sensitivity.pdf) derived from S4 and S5 and a [separate Fig. 3a experiment](FIG3A.md). The evidence below concerns the earlier Fig. 2a study.

[Formal report](runs/release/report/RepliScope-Fig2a.pdf) · [Interactive reader](https://github.com/xinnylll/RepliScope/releases/download/v1.2.0/RepliScope-Evidence.html) · [Replay instructions](REPRODUCE.md) · [Home](README.md)

**The notebook’s mean reproduces the published citation points closely.** The mean absolute error is 0.038 citations for the mean and 14.705 for the caption’s median. All three methods in the original comparison produced the same primary estimates. The agent’s contribution lies in tracing and testing competing readings. [Compare all points](runs/release/evidence/point_errors.csv)

## Did the instructions give away the answer?

Read the [audit task](scope/discovery.py#L11) and [formatting instructions](scope/pipeline.py#L43) before opening the replies. The auditor receives the question, caption excerpt, notebook cells without outputs and an aggregate data profile. Neither the expected discrepancy nor the publisher’s values are supplied. The audit can return agreement.

The later [programming task](scope/spec.py#L22) explicitly asks for the active code as primary, defensible alternatives from the text, and a full-reference sensitivity for sampling. The model chooses the expressions within a limited vocabulary. The executor provides the seed and runs the formulas. This distinction matters when interpreting what the agent discovered.

## Trace the formal run

The first column links to raw replies. The second links to the corresponding send events. The [ledger](runs/release/evidence/events.jsonl) records the stage instructions, input field names and request digests. Rebuild the complete requests from pinned inputs with [offline replay](replay.py).

| Call | Log line | What to check |
|---|---|---|
| [01](runs/release/evidence/responses/01.json) | [3](runs/release/evidence/events.jsonl#L3) | The model requests all three available sources. |
| [02](runs/release/evidence/responses/02.json) | [8](runs/release/evidence/events.jsonl#L8) | The validator rejects `records:impact.low` as a document ID. |
| [03](runs/release/evidence/responses/03.json) | [11](runs/release/evidence/events.jsonl#L11) | The retry uses `records:n`. The validator rejects it again. |
| [04](runs/release/evidence/responses/04.json) | [14](runs/release/evidence/events.jsonl#L14) | The IDs pass. The same source pair P05 and C12L03 receives both agreement and conflict labels. |
| [05](runs/release/evidence/responses/05.json) | [18](runs/release/evidence/events.jsonl#L18) | The referee flags the discrepancy. Follow `yimpPaper` to the [plotted array](runs/release/evidence/dependencies.json). |
| [06](runs/release/evidence/responses/06.json) | [21](runs/release/evidence/events.jsonl#L21) | The first resolution again cites a profile field. |
| [07](runs/release/evidence/responses/07.json) | [24](runs/release/evidence/events.jsonl#L24) | The [assessment](runs/release/evidence/assessment.json) keeps the citation conflict and leaves the disruption wording unclear. |
| [08](runs/release/evidence/responses/08.json) | [27](runs/release/evidence/events.jsonl#L27) | The [proposal](runs/release/evidence/proposal.json) includes both citation formulas and three disruption formulas. |
| Executor | [31–38](runs/release/evidence/events.jsonl#L31-L38) | At 14:00:36.419 UTC the program locks. Estimates are saved at 14:01:33.582. The workbook opens at 14:01:33.588. |
| [09](runs/release/evidence/responses/09.json) | [39](runs/release/evidence/events.jsonl#L39) | The model selects the reference check. The executor runs [200 draws](deliverables/reference_draws.csv). |
| [10](runs/release/evidence/responses/10.json) | [44](runs/release/evidence/events.jsonl#L44) | The writer receives estimates and scores for the first draft. |
| [11](runs/release/evidence/responses/11.json) | [47](runs/release/evidence/events.jsonl#L47) | The uncertainty field mentions bootstrap. A separate [editorial check](scope/editor.py#L30) triggers one retry. |
| [12](runs/release/evidence/responses/12.json) | [49](runs/release/evidence/events.jsonl#L49) | The editor still overstates what the diagnostic rules out. The [CLI report](runs/release/report/RepliScope-Fig2a.pdf) uses the numerical tables. |

The developers had seen the worksheet during a pilot. The timestamps establish the sequence of this reproduction. The three evidence-ID rejections and one editorial retry concern different checks. Passing either check leaves scientific interpretation open to review.

## Inspect the six disagreements

![Exact grades for ten clean and changed pairs. Rules passed 18, the first model pass passed two, and the reviewed agent passed 16.](deliverables/RepliScope-Cases.svg)

This post hoc comparison uses the [main 20 synthetic packets](experiments/results/judgments.csv). A changed case needs exactly one conflict citing every required line. A clean case needs valid findings and zero conflicts. Both the rules and reviewed agent passed 14 cases. Rules alone passed four, the reviewed agent alone passed two. Neither method was selected per case.

| Pair and key | Rules | Reviewed agent | Why the scores differ |
|---|---|---|---|
| 03 · conflict | [Pass](experiments/responses/66e2f2cc902516e1/static.json) | [Miss](experiments/responses/66e2f2cc902516e1/assessment.json) | Both locate the operation order. The agent flags an extra interval issue. |
| 07 · conflict | [Pass](experiments/responses/db503f01e1b183c1/static.json) | [Miss](experiments/responses/db503f01e1b183c1/assessment.json) | The 5th and 95th percentiles enclose 90%, while the text specifies 95%. |
| 08 · conflict | [Pass](experiments/responses/186defdbf4fb5426/static.json) | [Miss](experiments/responses/186defdbf4fb5426/assessment.json) | The same coverage error recurs. The reviewer calls it agreement. |
| 09 · clean | [Pass](experiments/responses/7de89cb5a138c55b/static.json) | [Miss](experiments/responses/7de89cb5a138c55b/assessment.json) | The agent raises a false alarm on the clean partner. |
| 09 · conflict | [Miss](experiments/responses/d03892e5a014fbd0/static.json) | [Pass](experiments/responses/d03892e5a014fbd0/assessment.json) | The caption describes the middle value in words. The code uses the mean. |
| 10 · conflict | [Miss](experiments/responses/b3faa200c09eb858/static.json) | [Pass](experiments/responses/b3faa200c09eb858/assessment.json) | The caption excludes counts below six. The code admits five. |

### What did review add?

The first response and the reviewed result come from the same trial. **Fourteen cases moved from miss to pass, and none moved from pass to miss.** Nine of the improvements came from clean cases. The other five came from changed cases. The first response already handled both paraphrases that escaped the rules, [the middle citation count](experiments/responses/d03892e5a014fbd0/responses/01.json) and [the eligibility cutoff](experiments/responses/b3faa200c09eb858/responses/01.json). These two cases show how the model handled unfamiliar wording. The 14 improvements measure the difference after the full review sequence, which includes format repair.

Both passes scored 8/10 on locating the target. The cases differed.

- **Pair 04** moved from [agreement on the target lines](experiments/responses/2c021d1f43cb7bf7/responses/01.json) to [one correctly cited conflict](experiments/responses/2c021d1f43cb7bf7/assessment.json).
- **Pair 08** moved from [three flags](experiments/responses/186defdbf4fb5426/responses/01.json) to [zero](experiments/responses/186defdbf4fb5426/assessment.json). One initial flag included P60 and C65L20, earning a location hit. Its explanation never identified the width discrepancy. Neither pass earned an exact score.

The [wording repeat](experiments/wording_results/judgments.csv) reuses these 20 packets. Rules scored 18 and the reviewed agent scored 17. The repeat changed one sentence after the first results and cannot isolate wording effects from model variation.

## Recheck the record

Run `python replay.py` from the extracted repository with standard Python. To rebuild every request and calculation with the original data and pinned dependencies, run `python replay.py --data cache --out local/replay-01`. Neither path makes a provider call. [Setup, scope and other runs](REPRODUCE.md)

The [formal CLI](runs/release/report/publication.json) is `9fbc17d5`. The [original comparison](deliverables/fig2a/publication.json) is `74b73bbd`. The [single Max supplement](experiments/model_check/attempt_01/report/publication.json) is `c0d01df2`. All three agree on the 20 primary estimates. The synthetic study used Flash only.

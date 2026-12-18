# RepliScope · Team size and scientific disruption

## Start here

**The share of papers with positive disruption scores falls as team size grows. In the two lowest citation bands, the fitted trend depends on how we rank the papers.**

[14-page report](deliverables/study/RepliScope-Report.pdf) · [Download v1.4.0](https://github.com/xinnylll/RepliScope/releases/tag/v1.4.0) · [中文说明](使用说明.md) · [Reproduce](REPRODUCE.md)<br>
[Agent discovery and misses](SENSITIVITY.md) · [Four agent decisions](#four-agent-decisions) · [Controls and hidden tests](REVIEW.md)

An LLM agent studied the captions and notebook from [Wu, Wang & Evans (2019)](https://doi.org/10.1038/s41586-019-0941-9), wrote formulas and chose diagnostic tests. It saved its estimates before opening the journal worksheets. Developers had seen pilot results.

| Evidence | Result across 23,573,988 cited papers with 1–10 authors |
|---|---|
| [Disruption scores](deliverables/study/balance.csv) | From one to ten authors, the share with **D > 0** fell from **34.86% to 16.38%**. The share with D < 0 rose from **58.16% to 78.43%**. |
| [Fig. 2a](deliverables/study/fig2a/Sensitivity.pdf) | The one-author advantage was **49.70 percentile points** when ranking group means and **5.31** when averaging individual ranks. |
| [Fig. 3a reproduction](FIG3A.md) | The mean absolute error was **0.894 points** over [60 estimates](runs/fig3a/evidence/point_errors.csv). All six fitted slopes were negative under the authors’ method. |
| [Fig. 3a sensitivity](deliverables/study/trends.csv) | Averaging article ranks gave **+3.83** and **+0.55** points from one to ten authors in the two lowest bands. The other four fell. This changes the quantity being measured. |

## What the agent caught and missed

**Fig. 3a.** Only the run with an earlier Fig. 2a proposal chose to average paper ranks. Its [first report](runs/sensitivity/evidence/archive/report.json) overgeneralized. A later reading [identified the reversal in the lowest band](runs/stratum-read/evidence/archive/01/reading.json) and [called the next band stable](runs/stratum-read/evidence/archive/02/reading.json). We computed the slopes separately. [All plans, prompts, failures and checks](SENSITIVITY.md) are available.

**Fig. 2a.** The model traced a mismatch between median citations in the caption and mean citations in code. The rules and agent produced identical primary estimates. On [20 synthetic cases](REVIEW.md#inspect-the-six-disagreements), notebook-specific rules written after seeing the result passed **18** and the reviewed agent **16**. The agent caught two paraphrases the rules missed. Review cut false alarms from 10 to 1. Transfer to a new paper remains untested.

## Four agent decisions

| Fig. 2a | Recorded evidence |
|---|---|
| Select sources | [Caption, notebook and data profile](runs/release/evidence/responses/01.json) |
| Resolve contradictory readings | [Initial labels](runs/release/evidence/responses/04.json) · [Reviewed assessment](runs/release/evidence/assessment.json) |
| Specify five calculations | [Proposal](runs/release/evidence/proposal.json) · [Locked program](runs/release/evidence/lock.json) |
| Test reference sampling | [Tool choice](runs/release/evidence/tool_choice.json) · [200 draws](deliverables/reference_draws.csv) |

## Verify offline

Use `python -m study.check` with standard Python. With the [pinned data and dependencies](REPRODUCE.md), add `--data cache` to reconstruct all **77 requests**, rerun the calculations and regenerate the report without a model call.

## History

[Fig. 2a formal run](runs/release/) · [Fig. 3a formal run](runs/fig3a/) · [Follow-up](SENSITIVITY.md) · [Run history](STUDY.md#which-record-answers-which-question) · [Validation](VALIDATION.md) · [System diagram](deliverables/RepliScope-Architecture.pdf)

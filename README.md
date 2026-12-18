# RepliScope · Team size and scientific disruption

## Start here

**Disruption declined with team size on average in all six citation groups. The gap depends on how the scores are ranked.**<br>
[11-page report](deliverables/study/RepliScope-Report.pdf) · [Download v1.3.0](https://github.com/xinnylll/RepliScope/releases/tag/v1.3.0) · [中文说明](使用说明.md) · [Reproduce](REPRODUCE.md)<br>
[Four agent decisions](#four-agent-decisions) · [Fig. 3a investigation](FIG3A.md) · [Controls and hidden tests](REVIEW.md)

An LLM agent read the caption and notebook from [Wu, Wang & Evans (2019)](https://doi.org/10.1038/s41586-019-0941-9), wrote calculations and chose follow-up tests. Both runs saved their estimates before opening the journal worksheets. The developers had seen pilot results.

| Question | Result for 23,573,988 papers with 1–10 authors |
|---|---|
| [Fig. 2a · What gets ranked?](deliverables/study/fig2a/Sensitivity.pdf) | The one-to-ten-author gap was **49.70 percentile points** when ranking group means and **5.31** when averaging individual ranks. |
| [Fig. 3a · How close were the estimates?](runs/fig3a/evidence/point_errors.csv) | Mean absolute error was **0.894 points** across 60 estimates. All six fitted slopes were negative. **50 of 54** adjacent steps declined. |

## What the agent caught and missed

**Fig. 3a.** The model [flagged the two largest errors](runs/fig3a/evidence/tools/t4_decision.json) and requested 200 reference draws. Both discrepancies remain unexplained. It missed six ordering discrepancies from the pilot. [Independent checks](FIG3A.md#which-claims-held-up) found a third large error and corrected the model's coverage count and color interpretation.

**Fig. 2a.** The agent traced a conflict between the caption's median and the notebook's mean citations. Mean absolute errors were **14.705** and **0.038** citations, respectively. The rules, a single model call and the reviewed agent produced the same primary estimates.

On [20 synthetic cases](REVIEW.md#inspect-the-six-disagreements), rules written for this notebook after seeing the result passed **18**. The reviewed agent passed **16**. The model caught two paraphrases the rules missed. Review cut false alarms from 10 to 1. Both panels use the same paper and different models. Transfer to a new paper remains untested.

## Four agent decisions

| Fig. 2a | Recorded evidence |
|---|---|
| Select sources | [Caption, notebook and data profile](runs/release/evidence/responses/01.json) |
| Resolve contradictory readings | [Initial labels](runs/release/evidence/responses/04.json) · [Reviewed assessment](runs/release/evidence/assessment.json) |
| Specify five calculations | [Proposal](runs/release/evidence/proposal.json) · [Locked program](runs/release/evidence/lock.json) |
| Test reference sampling | [Tool choice](runs/release/evidence/tool_choice.json) · [200 draws](deliverables/reference_draws.csv) |

## Verify offline

Run `python -m study.check` with standard Python. With the [pinned data and dependencies](REPRODUCE.md), add `--data cache` to reconstruct all 28 requests and both reports without calling a model.

## History

[Fig. 2a formal run](runs/release/) · [Fig. 3a formal run](runs/fig3a/) · [All runs and earlier attempts](STUDY.md#which-record-answers-which-question) · [Validation](VALIDATION.md) · [System diagram](deliverables/RepliScope-Architecture.pdf)

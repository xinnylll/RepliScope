# RepliScope · Reproducing team size and scientific disruption

## Start here

**Larger teams score lower on disruption in all six fitted citation groups. How much lower depends on what gets ranked.**<br>
[Main report · 11 pages](deliverables/study/RepliScope-Report.pdf) · [中文说明](使用说明.md) · [Verify or rerun](REPRODUCE.md)<br>
[Fig. 2a · Ranking sensitivity](deliverables/study/fig2a/RepliScope-Fig2a.pdf#page=5) · [Fig. 3a · All 60 errors](runs/fig3a/evidence/point_errors.csv)<br>
[What the model caught and missed](FIG3A.md) · [Its first diagnostic request about two outliers](runs/fig3a/evidence/tools/t4_decision.json)<br>
[Fig. 2a decisions](#four-agent-decisions) · [Controls and hidden tests](REVIEW.md) · [Evaluation PDF](deliverables/RepliScope-Experiments.pdf)

## Two questions, one article table

The runs use 23,573,988 articles with one through ten authors from the authors' 24,174,022-row W table. Both use precomputed disruption scores. The developers saw pilot results. Each run saved its own program and estimates before opening the comparison worksheet. The results describe associations in this dataset.

| Panel | What the model chose | What the measurements support |
|---|---|---|
| [2a](deliverables/study/fig2a/RepliScope-Fig2a.pdf) | Competing citation definitions and disruption formulas | Both full-reference curves decline. The gap between one and ten authors is **49.70** points for the rank of the group mean and **5.31** for the mean of individual ranks. |
| [3a](deliverables/study/fig3a/RepliScope-Fig3a.pdf) | Selected 12 notebook cells, wrote six predicates and an estimator, then requested tests | Mean absolute error is **0.894** points. Endpoint gaps increase from **5.91** to **76.78** across citation groups. Fifty of 54 adjacent steps decline. |

The Fig. 3a reviewer flagged both largest residuals, requested 200 reference draws and tried a median. The median worsened overall error. The final answer overstated coverage and misread the palette. [Independent checks](FIG3A.md#which-claims-held-up) correct these mistakes and document a third discrepancy. The model missed a separate pilot finding. A change of model and workflow between panels prevents a controlled comparison of the two versions.

Run `python -m study.check` for the stored evidence. Add `--data cache` with the [pinned inputs](REPRODUCE.md) to rebuild all 28 requests and both primary runs offline. The [report command](study/bind_study.py) combines the original Fig. 2a pages, the sensitivity analysis and a reviewed Fig. 3a section. Model answers remain intact in each ledger.

## What did the Fig. 2a agent add?

In [Wu, Wang & Evans (2019)](https://doi.org/10.1038/s41586-019-0941-9), the caption specifies **median citations** (p. 380, P05). The notebook computes the **mean** (cell 12, line 3) and plots it (cell 13, line 9). The agent cited both sources and wrote both calculations. Mean absolute error across ten published points was **0.038** for the mean and **14.705** for the median.

The [audit instruction](scope/discovery.py#L11) names neither statistic. The [programming instruction](scope/spec.py#L22) specifies how to prioritize code and test alternatives. Rules, a single model call and the reviewed agent produced the same 20 primary estimates. Developers knew the original result when writing the [rules](evaluation/baseline.py) for this notebook. New syntax can require new rules. Both systems were developed on this paper. Transfer remains untested.

| [20 synthetic cases](experiments/results/judgments.csv) | Exact | Clean cases flagged | Target IDs located |
|---|---:|---:|---:|
| Notebook rules | **18/20** | **0/10** | 8/10 |
| First model pass | 2/20 | 10/10 | 8/10 |
| Reviewed agent | 16/20 | 1/10 | 8/10 |

The first pass already caught two paraphrases the rules missed. Review turned 14 other misses into passes by clearing nine false alarms and correcting five conflict cases. It still missed both interval errors. [Inspect the six cases where rules and agent scored differently](REVIEW.md#inspect-the-six-disagreements).

## Four agent decisions

| Decision in the [formal run](runs/release/) | Evidence |
|---|---|
| Choose the caption, output-free notebook and data profile | [Call 01](runs/release/evidence/responses/01.json) |
| Resolve the citation conflict and mark disruption wording as ambiguous | [Contradictory labels in call 04](runs/release/evidence/responses/04.json) · [Call 07](runs/release/evidence/assessment.json) |
| Write five expressions before seeing errors | [Call 08](runs/release/evidence/proposal.json) · [Locked program](runs/release/evidence/lock.json) |
| Request a reference-sampling check after scoring | [Call 09](runs/release/evidence/tool_choice.json) · [200 draws](deliverables/reference_draws.csv) |

The [12-call log](REVIEW.md#trace-the-formal-run) includes three invalid evidence lists and a separate editorial retry. The executor saved estimates before opening the worksheet. Developers had seen it during the pilot. This is a reproduction with delayed scoring.

At four authors, disruption was **58.68** versus **57.70** published. Only two of 200 reference draws fell at or below 57.70. The cause remains open. [Point errors](runs/release/evidence/point_errors.csv) · [Diagnostic](STUDY.md#four-author-diagnostic)

## Verify offline

Run `python replay.py` to check the original Fig. 2a study and regrade its two hidden-test batches. The [offline reader](deliverables/RepliScope-Evidence.html) covers Fig. 2a only. The [Fig. 3a index](FIG3A.md) links directly to decisions, tool results, failed queries and corrections.

## History

- [fig3a](runs/fig3a/) contains one continuous 16-response experiment. [fig3a-initial](runs/fig3a-initial/) preserves its stopped four-response prefix. The first four requests were reused exactly once, with a documented [validator revision](protocols/fig3a-revision.json) before locking. The [original CLI transcript](runs/fig3a/report/RepliScope-Fig3a.pdf) includes unchecked model claims. Use the [reviewed edition](deliverables/study/fig3a/RepliScope-Fig3a.pdf) for results.

- [release](runs/release/) is the formal CLI run and reader default. The demo follows the earlier [integrated](runs/integrated/) comparison (`74b73bbd`). Their logs differ. Their numerical tables match byte for byte. [One Max run](experiments/model_check/comparison.json) matched all 20 primary points.
- [original](runs/original/), [confirmation](runs/confirmation/) and [unattended](runs/unattended/) document development and early stops.
- [cli](runs/cli/), [recovered](runs/recovered/) and [final_cli](runs/final_cli/) document installation, recovery and export.

[System diagram](deliverables/RepliScope-Architecture.pdf) · [Study and history](STUDY.md) · [Validation](VALIDATION.md)

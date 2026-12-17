# RepliScope · Fig. 2a

## Start here

**The agent found a median–mean conflict before scoring. In 20 hidden synthetic cases, notebook rules passed 18 and the reviewed agent passed 16.**<br>
[Main CLI report · 9fbc17d5](runs/release/report/RepliScope-Fig2a.pdf) · [Agent evaluation](deliverables/RepliScope-Experiments.pdf) · [Combined PDF](https://github.com/xinnylll/RepliScope/releases/download/v1.2.0/RepliScope-Review.pdf)<br>
[Read the evidence on GitHub](REVIEW.md) · [Download the interactive reader](https://github.com/xinnylll/RepliScope/releases/download/v1.2.0/RepliScope-Evidence.html) and open it offline.<br>
[Watch the narrated demo · 3 min 25 s](https://github.com/xinnylll/RepliScope/releases/download/v1.2.0/RepliScope-Demo.mp4) · [English captions](deliverables/RepliScope-Demo.en.srt)<br>
[Four agent decisions](#four-agent-decisions) · [Verify or rerun](REPRODUCE.md) · [Project ZIP](https://github.com/xinnylll/RepliScope/archive/refs/tags/v1.2.0.zip) · [中文说明](使用说明.md)

## What did the agent add?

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

Run `python replay.py` in the extracted repository. Standard Python checks the file inventory, recalculates point errors and regrades both batches. With [pinned inputs and dependencies](REPRODUCE.md), `python replay.py --data cache` rebuilds all 12 requests, reruns the calculations and regenerates the PDF using recorded answers. Neither command calls a provider.

## History

- [release](runs/release/) is the formal CLI run and reader default. The demo follows the earlier [integrated](runs/integrated/) comparison (`74b73bbd`). Their logs differ. Their numerical tables match byte for byte. [One Max run](experiments/model_check/comparison.json) matched all 20 primary points.
- [original](runs/original/), [confirmation](runs/confirmation/) and [unattended](runs/unattended/) document development and early stops.
- [cli](runs/cli/), [recovered](runs/recovered/) and [final_cli](runs/final_cli/) document installation, recovery and export.

[System diagram](deliverables/RepliScope-Architecture.pdf) · [Study and history](STUDY.md) · [Validation](VALIDATION.md)

# RepliScope · Fig. 2a

## Start here

**The agent traced a median–mean conflict before scoring, and all three methods produced the same 20 primary estimates.**<br>
[Main PDF from the CLI · 9fbc17d5](runs/release/report/RepliScope-Fig2a.pdf) · [Agent evaluation and correction timeline](deliverables/RepliScope-Experiments.pdf) · [Combined PDF](https://github.com/xinnylll/RepliScope/releases/download/v1.1.0/RepliScope-Review.pdf)<br>
[Offline evidence viewer](deliverables/RepliScope-Evidence.html) · [Download the project ZIP](https://github.com/xinnylll/RepliScope/archive/refs/heads/main.zip) and open the HTML after extraction.<br>
[Watch the narrated demo · 3 min 25 s](https://github.com/xinnylll/RepliScope/releases/download/v1.1.0/RepliScope-Demo.mp4) · [English captions](deliverables/RepliScope-Demo.en.srt)<br>
[Four agent decisions](#four-agent-decisions) · [Verify or rerun](REPRODUCE.md) · [中文说明](使用说明.md)

## Why use an agent?

In [Wu, Wang & Evans (2019)](https://doi.org/10.1038/s41586-019-0941-9), the caption says **median citations** (p. 380, P05). The notebook calculates the **mean** (cell 12, line 3) and plots it (cell 13, line 9). From the source material, the agent identified the disagreement, cited both sides and tested both readings. The [audit prompt](scope/discovery.py) names neither statistic. Mean absolute error was **0.038** for the mean and **14.705** for the median.

The [rule program](evaluation/baseline.py) also caught this conflict. Its developers knew the original result and tailored the parser to this notebook. New code patterns can require new rules. Both systems were developed on this paper. Transfer to new papers remains untested.

| [20 hidden synthetic cases](experiments/results/judgments.csv) | Exact cases | Clean cases flagged | Conflicts located |
|---|---:|---:|---:|
| Notebook rules | **18/20** | **0/10** | 8/10 |
| First model pass | 2/20 | 10/10 | 8/10 |
| Reviewed agent | 16/20 | 1/10 | 8/10 |

Review cut false alarms from ten clean cases to one. The agent caught two paraphrases the rules missed, [a median described in words](experiments/responses/d03892e5a014fbd0/assessment.json) and [a five-versus-six citation cutoff](experiments/responses/b3faa200c09eb858/assessment.json). It missed both interval errors. Use the rules for repeated checks of this notebook. The agent helps examine unfamiliar wording and propose alternatives that a reviewer can trace.

## Four agent decisions

| Decision in the [formal run](runs/release/) | Evidence |
|---|---|
| Select the caption, output-free notebook and data profile | [Call 01](runs/release/evidence/responses/01.json) |
| Resolve the citation conflict and mark disruption wording as ambiguous | [Conflicting labels in call 04](runs/release/evidence/responses/04.json) · [Call 07](runs/release/evidence/assessment.json) |
| Write five expressions before seeing errors | [Call 08](runs/release/evidence/proposal.json) · [Locked program](runs/release/evidence/lock.json) |
| Request a reference-sampling check after scoring | [Call 09](runs/release/evidence/tool_choice.json) · [200 draws](deliverables/reference_draws.csv) |

The [log](runs/release/evidence/events.jsonl) records three invalid evidence lists, corrected before locking. The executor saved estimates before opening the worksheet. Developers had seen it during the pilot. This is a reproduction with delayed scoring.

## What the numbers support

Across one to ten authors, disruption fell from 86.41 to 36.41 percentile points. Mean citations rose from 22.03 to 30.23 overall. The largest disruption gap was **+0.98** at four authors. Only 2 of 200 draws fell at or below 57.70. A rare draw remains possible. [Point errors](runs/release/evidence/point_errors.csv) · [Limits and diagnostic](STUDY.md#four-author-diagnostic)

## History

**`runs/release` is the formal CLI output.** The viewer and controls use [integrated](runs/integrated/) (`74b73bbd`). Their judgments and logs differ. The two runs produced byte-identical estimates, comparisons and reference checks. [One additional Max run](experiments/model_check/comparison.json) matched all 20 primary points.

- [original](runs/original/), [confirmation](runs/confirmation/), [unattended](runs/unattended/) cover development and early stops.
- [cli](runs/cli/), [recovered](runs/recovered/), [final_cli](runs/final_cli/) document installation, recovery and export.

[System diagram](deliverables/RepliScope-Architecture.pdf) · [Study protocol and history](STUDY.md) · [Validation](VALIDATION.md)

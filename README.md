# RepliScope · Team size and scientific disruption

**[Watch the demo · 4:31](https://youtu.be/ayF5QqMmY8E) · [Read the report · 14 pages](deliverables/study/RepliScope-Report.pdf) · [System diagram](https://raw.githubusercontent.com/xinnylll/RepliScope/v1.4.1/deliverables/RepliScope-Architecture-v5.png) · [Evidence](DEMO.md) · [Reproduce](REPRODUCE.md) · [中文说明](使用说明.md)**

RepliScope is an LLM agent system for reproducing Figures 2a and 3a of [Wu, Wang & Evans, *Nature* (2019)](https://doi.org/10.1038/s41586-019-0941-9). It asks how team size relates to whether later papers build on earlier work or move away from it.

**Among 23,573,988 cited papers, the share with positive disruption scores fell from 34.86% for one author to 16.38% for ten.** In the two lowest citation bands, the direction of the fitted trend depended on how we ranked the papers.

[![RepliScope locks the Fig. 3a estimates before comparison, investigates discrepancies, then checks a claim with SQL and separate readings of each citation band.](deliverables/RepliScope-Architecture-v5.png)](https://raw.githubusercontent.com/xinnylll/RepliScope/v1.4.1/deliverables/RepliScope-Architecture-v5.png)

**[Full-size PNG](https://raw.githubusercontent.com/xinnylll/RepliScope/v1.4.1/deliverables/RepliScope-Architecture-v5.png) · [Printable PDF](deliverables/RepliScope-Architecture.pdf)** · **(a)** The reviewer investigated the two largest errors, shown in orange. A third point, [G015 (+3.49)](runs/fig3a/evidence/point_errors.csv), also exceeded the two-point threshold. **(b)** A [separate follow-up](SENSITIVITY.md) checked the agent’s claim against the measurements.

## What the agent did

The agent read the captions, selected notebook cells and proposed executable formulas. The [Python harness](investigation/engine.py) validated and locked the plan. It saved the estimates before [opening the journal worksheets](investigation/scoring.py). The developers had seen pilot results. This was a source-guided reproduction.

For Fig. 3a, the investigator and reviewer could [choose a diagnostic tool](investigation/tools.py), inspect a result or an error, and try again within a fixed budget. The reviewer worked without the investigator’s report or tool results. These checks left the original estimates unchanged.

| Decision | Recorded evidence | Outcome |
|---|---|---|
| Interpret Fig. 2a | [Source audit](runs/release/evidence/assessment.json) · [Five formulas](runs/release/evidence/proposal.json) | The caption says median citations. Cell 12 uses the mean. Mean absolute error was 14.705 citations for the median and 0.038 for the mean. |
| Reproduce Fig. 3a | [Locked formulas](runs/fig3a/evidence/lock.json) · [60 point errors](runs/fig3a/evidence/point_errors.csv) | All six fitted slopes were negative under the original method. Mean absolute error was 0.894 percentile points. |
| Diagnose discrepancies | [Reviewer request](runs/fig3a/evidence/tools/t4_decision.json) · [200 reference draws](runs/fig3a/evidence/tools/t4_result.json) | The reviewer flagged errors of +7.57 and +7.47 points. Both published values fell outside the central 95% of draws. The cause remains unresolved. |
| Test a claim | [First report](runs/sensitivity/evidence/archive/report.json) · [Model-written SQL](runs/claim-audit/evidence/archive/01/design1.json) · [Verdict](runs/claim-audit/evidence/archive/01/decision.json) | The report claimed every measure declined in every band. A follow-up audit found that the average paper rank rose at all nine steps in the lowest band. |

## What changed when we ranked each paper first?

For papers cited once, the change from one to ten authors was **−5.81 points** when ranking the group mean and **+3.83** when averaging individual ranks. Only the run that received the earlier Fig. 2a proposal chose to compare both measures. They answer different questions.

In separate readings, the agent [identified that reversal](runs/stratum-read/evidence/archive/01/reading.json) and [called the next band stable](runs/stratum-read/evidence/archive/02/reading.json). The **+0.55** change in the second band comes from [independent calculations](deliverables/study/trends.csv). Three of its nine steps went down. [See the analysis and limitations](SENSITIVITY.md).

**Control experiment.** Notebook-specific rules written after seeing the result passed 18 of 20 [synthetic cases](REVIEW.md#inspect-the-six-disagreements). The reviewed agent passed 16, including two paraphrases those rules missed. Review reduced false alarms from 10 to 1. All methods gave identical primary estimates. Transfer to another paper remains untested.

## Run it locally

[Download the v1.4.1 source ZIP](https://github.com/xinnylll/RepliScope/releases/download/v1.4.1/Project2-RepliScope.zip) and extract it. From the repository root, check the saved evidence with Python 3.12 or 3.13. This needs no API key, data download or third-party packages.

```bash
python -m study.check
```

For full replay, use a fresh 64-bit Python environment. The first two commands download the [pinned dependencies](requirements.txt) and the authors’ inputs. The last runs offline.

```bash
python -m pip install -r requirements.txt
python -m investigation fetch --data cache
python -m study.check --data cache
```

The replay reconstructs 77 requests, matches their hashes to the saved records, repeats the calculations and compares the rebuilt PDF byte for byte. [New agent runs](REPRODUCE.md#start-a-new-fig-3a-investigation) require a provider key and can incur charges.

## Scope and records

We used the authors’ article-level disruption scores. We did not rebuild the citation graph or reproduce the patent and software analyses. These results describe associations. They cannot tell us what adding an author would do to a given paper.

[Fig. 2a records](runs/release/) · [Fig. 3a investigation](FIG3A.md) · [Score shares](deliverables/study/balance.csv) · [Run history](STUDY.md#which-record-answers-which-question) · [Validation](VALIDATION.md)

[All v1.4.1 downloads](https://github.com/xinnylll/RepliScope/releases/tag/v1.4.1) · [Review ZIP](https://github.com/xinnylll/RepliScope/releases/download/v1.4.1/RepliScope-Review.zip) · [Offline system diagram](deliverables/workflow.html)

The review ZIP contains the report, system diagram, six data files, bilingual transcript and captions. Extract it and open `index.html`. The video and linked run records require an internet connection.

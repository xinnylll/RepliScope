# RepliScope demo and evidence

**[Watch on YouTube · 4 min 31 s](https://youtu.be/ayF5QqMmY8E)** · [Main report](deliverables/study/RepliScope-Report.pdf) · [English captions](deliverables/demo/RepliScope.en.srt) · [中文字幕](deliverables/demo/RepliScope.zh-CN.srt) · [Review ZIP](https://github.com/xinnylll/RepliScope/releases/download/v1.4.1/RepliScope-Review.zip) · [Home](README.md)

The recording follows one question through two figures. Which findings about team size hold up after checking the published points and changing the way papers are ranked?

Use the [full-size system diagram](https://raw.githubusercontent.com/xinnylll/RepliScope/v1.4.1/deliverables/RepliScope-Architecture-v5.png) alongside the video. Panel (a) follows the Fig. 3a investigation from 01:15. Panel (b) covers the follow-up checks from 02:20.

## Follow a decision

Each time opens the corresponding chapter. The links in the final column lead to the underlying records.

| Video | What to look for | Evidence |
|---|---|---|
| [00:00](https://youtu.be/ayF5QqMmY8E?t=0) | The research question and the article sample | [Original task](runs/release/evidence/job.json) · [Study scope](STUDY.md) |
| [00:13](https://youtu.be/ayF5QqMmY8E?t=13) | A local Python process starts the offline replay | [Commands](REPRODUCE.md#start-with-the-two-panel-study) · [Verification code](study/check.py) |
| [00:26](https://youtu.be/ayF5QqMmY8E?t=26) | The agent selects 12 notebook cells. Estimates are saved before worksheet access. | [Selection](runs/fig3a/evidence/selection.json) · [Proposal](runs/fig3a/evidence/proposal.json) · [Event order](runs/fig3a/evidence/events.jsonl) |
| [00:43](https://youtu.be/ayF5QqMmY8E?t=43) | Fig. 2a cites a median. The notebook calculates a mean. | [Assessment](runs/release/evidence/assessment.json) · [Point errors](runs/release/evidence/point_errors.csv) |
| [01:04](https://youtu.be/ayF5QqMmY8E?t=64) | The rule baseline wins overall. The agent catches two paraphrases. | [Six disagreements](REVIEW.md#inspect-the-six-disagreements) |
| [01:15](https://youtu.be/ayF5QqMmY8E?t=75) | Fig. 3a crosses 10 team sizes with six citation bands. | [60 errors](runs/fig3a/evidence/point_errors.csv) · [Fitted slopes](runs/fig3a/evidence/series_errors.csv) |
| [01:37](https://youtu.be/ayF5QqMmY8E?t=97) | A Python function fails in SQLite. A revised query returns endpoint gaps under the name `slope`. | [First query](runs/fig3a/evidence/tools/t1_decision.json) · [Error](runs/fig3a/evidence/tools/t1_result.json) · [Retry](runs/fig3a/evidence/tools/t2_decision.json) · [Rows](runs/fig3a/evidence/tools/t2_result.json) |
| [01:48](https://youtu.be/ayF5QqMmY8E?t=108) | The reviewer names G026 and G049 and asks for 200 new reference samples. | [Request](runs/fig3a/evidence/tools/t4_decision.json) · [Results](runs/fig3a/evidence/tools/t4_result.json) · [Remaining uncertainty](FIG3A.md) |
| [02:04](https://youtu.be/ayF5QqMmY8E?t=124) | The one-author advantage in Fig. 2a changes from 49.70 to 5.31 points. | [Two calculations](deliverables/study/fig2a/sensitivity.json) |
| [02:20](https://youtu.be/ayF5QqMmY8E?t=140) | Only the second planning context receives the earlier formula proposal. | [Sources only](runs/sensitivity/evidence/source/plan.json) · [With prior proposal](runs/sensitivity/evidence/archive/plan.json) · [Prompt code](sensitivity/questions.py) |
| [02:43](https://youtu.be/ayF5QqMmY8E?t=163) | The agent claims universal decline while reporting an increase in the same answer. | [Original report](runs/sensitivity/evidence/archive/report.json) · [Measurements](runs/sensitivity/evidence/archive/points.csv) |
| [02:54](https://youtu.be/ayF5QqMmY8E?t=174) | The agent writes SQL to test a claim. The reviewer rejects it after inspecting the returned rows. | [SQL](runs/claim-audit/evidence/archive/01/design1.json) · [Rows](runs/claim-audit/evidence/archive/01/results.json) · [Verdict](runs/claim-audit/evidence/archive/01/decision.json) |
| [03:10](https://youtu.be/ayF5QqMmY8E?t=190) | Separate readings identify one reversal and call the next band stable. | [One citation](runs/stratum-read/evidence/archive/01/reading.json) · [2–9 citations](runs/stratum-read/evidence/archive/02/reading.json) · [Independent trends](deliverables/study/trends.csv) |
| [03:45](https://youtu.be/ayF5QqMmY8E?t=225) | Count positive, zero and negative disruption scores. | [Overall shares](deliverables/study/balance.csv) · [Shares within each band](deliverables/study/strata.csv) |
| [04:04](https://youtu.be/ayF5QqMmY8E?t=244) | Verify the 77 requests and compare the rebuilt report to the published PDF. | [Release files and checksums](https://github.com/xinnylll/RepliScope/releases/tag/v1.4.1) · [PDF](deliverables/study/RepliScope-Report.pdf) |

## What ran during recording

The recording ran `python -m study.check --data cache` on v1.4.0 with the authors’ data. The [v1.4.1 source ZIP](https://github.com/xinnylll/RepliScope/releases/download/v1.4.1/Project2-RepliScope.zip) includes the same study code, records and report. It reconstructed requests for Fig. 2a (12), Fig. 3a (16), sensitivity (12), claim audits (25) and band readings (12). The model replies came from the recorded experiments. No new provider calls were made. Verification took 4 min 50 s. The video cuts about one minute of waiting.

The screen combines a guided presentation of the saved evidence, selected command output, the original [Fig. 2a reader](deliverables/RepliScope-Evidence.html) and pages from the report. Download the HTML and open it locally to use the team-size slider and hidden-test filters. The research system runs from the command line.

## Read the report

| Pages | Contents |
|---|---|
| 1 | Main findings and scope |
| 2–6 | Fig. 2a, caption and code audit, point errors and ranking sensitivity |
| 7–11 | Fig. 3a, diagnostic tools, failed queries and corrections |
| 12–14 | Matched comparison, what the agent found and missed, and disruption score shares |

The original experiments used a delayed worksheet comparison. Developers had already explored the data. The SQL audit and separate band readings were later checks. [See the sequence of experiments](SENSITIVITY.md).

# Fig. 3a · Does the order of ranking matter?

[Report, pp. 12–14](deliverables/study/RepliScope-Report.pdf#page=12) · [Complete measurements](runs/sensitivity/evidence/archive/points.csv) · [All fits](deliverables/study/trends.csv) · [Reproduce](REPRODUCE.md#replay-the-sensitivity-study) · [Home](README.md)

**The agent identified a reversal for papers cited once.** Its [separate reading of that band](runs/stratum-read/evidence/archive/01/reading.json) compared a fall from 80.29 to 74.48 with a rise from 58.51 to 62.34. Its [next reading](runs/stratum-read/evidence/archive/02/reading.json) described the article ranks as stable. An independent fit shows a small positive slope there. We credit the model with one explicit reversal.

The developers had explored this comparison after v1.3.0. This is a source-guided follow-up with an outcome known to the developers. The model received no pilot analysis, target values, flags, fitted slopes or preferred answer. The two later checks were designed **after** the initial reports. We kept the first reports, bad SQL, omissions and errors.

## A matched comparison

The [authors’ article table](https://lingfeiwu.github.io/smallTeams/) provides D for 24,174,022 articles. The analysis includes 23,573,988 cited articles with one to ten authors. Each group and the reference population stay fixed. Ties receive their average ordinal rank.

* **A** asks where a group's mean D falls among individual articles. This follows the order of operations in the notebook.
* **B** asks for the average percentile of the individual articles in that group.

The two measures use the **full** reference. The [original reproduction](FIG3A.md) uses a fixed sample of 10,000 for A. We retain its 60 estimates and its 0.894-point mean absolute error. The two full-reference definitions are columns `v2` and `v3` of the [archive plan](runs/sensitivity/evidence/archive/plan.json). Field numbers are local to a plan.

| Citation band | Citations | A change | B change | A slope | B slope | B upward steps |
|---|---|---:|---:|---:|---:|---:|
| 0–10% | 1 | −5.81 | **+3.83** | −0.682 | **+0.415** | 9/9 |
| 10–50% | 2–9 | −26.43 | **+0.55** | −3.537 | **+0.104** | 6/9 |
| 50–75% | 10–23 | −47.69 | −3.59 | −5.356 | −0.272 | 0/9 |
| 75–90% | 24–52 | −60.55 | −8.69 | −6.414 | −0.767 | 0/9 |
| 90–95% | 53–83 | −68.59 | −13.15 | −7.819 | −1.270 | 0/9 |
| 95–100% | 84 or more | −76.71 | −19.65 | −10.358 | −1.981 | 0/9 |

Change is ten authors minus one in percentile points. The report cover uses one minus ten to show the size of the original gap. Each least-squares slope weights all ten team sizes equally. The band labels follow the paper, so citation ties affect actual group shares. The positive slope in the second band coexists with three downward steps. No significance test or causal claim follows. A and B address different questions. These results alone do not establish a mistake in the paper.

### Why the share of positive scores can fall while the average rank rises

Among articles cited once, the positive share falls from 44.66% to 33.89%. Meanwhile, the average rank **among negative scores** moves from 36.95 to 53.58. The weighted average over all three signs rises even though mean D falls from 0.001108 to 0.000098. In each cell, multiplying the three sign shares by their corresponding mean ranks and summing recovers B. See [all 60 decompositions](deliverables/study/strata.csv).

Across **all** citation groups, D > 0 falls from 34.86% to 16.38%, D = 0 from 6.99% to 5.19% and D < 0 rises from 58.16% to 78.43%. These are [shares of papers](deliverables/study/balance.csv). The score comes from the authors. We did not rebuild the citation graph.

## What the agent saw

| Stage | Recorded inputs and decisions | Limits |
|---|---|---|
| [Two plans](https://github.com/xinnylll/RepliScope/commit/741e0822c0d21f7332e2ec9eb172d695a2c7ca39) | Both contexts received the same question, captions, notebook source without outputs, data profile and fixed Fig. 3a design. Only the archive context also received the complete [pre-scoring Fig. 2a proposal](runs/release/evidence/proposal.json). | The earlier proposal includes both formulas. This tests reuse of prior work. The [source-only plan](runs/sensitivity/evidence/source/plan.json) did not choose B. |
| [Measurements](runs/sensitivity/evidence/lock.json) | Both plans were locked before any measurements. Each chose five additional expressions. [Source results](runs/sensitivity/evidence/source/points.csv) and [archive results](runs/sensitivity/evidence/archive/points.csv) include every cell. | The [source query](runs/sensitivity/evidence/source/query1.json) labels a range divided by a range as a slope. It loses the ordering of values. The [archive report](runs/sensitivity/evidence/archive/report.json) noticed a rise in a supporting paragraph and still claimed a decline everywhere. |
| [All-claim audit](https://github.com/xinnylll/RepliScope/commit/2c3fdfef99958f5c6feca9e1613d06a7e88f21cd) | The agent saw one verbatim claim and a schema at a time. A fresh judgment received only those inputs and the agent's SQL with returned rows. It checked all 12 claims. | [Archive claim 1](runs/claim-audit/evidence/archive/01/decision.json) rejected a universal decline and counted nine and six non-declining steps. Its SQL did not fit an overall trend. |
| [Separate readings](https://github.com/xinnylll/RepliScope/commit/a019bca446a29d792a8fe1f835e9c47320abd86f) | Each of the 12 contexts received the unchanged question, all formulas in that plan and its ten original rows for one band. No prior prose, SQL verdicts or calculated summaries were supplied. | One reading per band per plan. The first archive reading recognized the difference but incorrectly called the original sampled curve monotone. Its two increases occur at 2→3 and 9→10 authors. |

The [planning prompts](sensitivity/questions.py), [claim audit](claim_audit.py) and [separate reading prompt](stratum_read.py) are public. The [original registration](protocols/sensitivity.json) covers only the first stage. After response 7, a validator rejected real metadata columns alongside measured fields. A [recorded amendment](https://github.com/xinnylll/RepliScope/commit/06f95fea23c260a429f67cd4690cb92612548131) retained the first 29 events. It admitted each unchanged final answer after the retry budget only when each finding still cited a measured field and a valid cell. All six validation errors remain in the [ledger](runs/sensitivity/evidence/events.jsonl).

## All twelve claim checks

Click a case for the model's SQL, a question for the returned rows or a verdict for the unedited judgment. A verdict is a model output. The final column records our review. There is no accuracy score for this exercise.

| Case | Question | Model verdict | Review |
|---|---|---|---|
| [source/01](runs/claim-audit/evidence/source/01/design1.json) | [Monotone sampled ranks](runs/claim-audit/evidence/source/01/results.json) | [contradicted](runs/claim-audit/evidence/source/01/decision.json) | The tabulated series has four upward steps. The second query confuses cell numbers with team sizes and omits three cited endpoints. |
| [source/02](runs/claim-audit/evidence/source/02/design1.json) | [Reference choice](runs/claim-audit/evidence/source/02/results.json) | [qualified](runs/claim-audit/evidence/source/02/decision.json) | Over 60 cells the largest absolute difference is 0.767 points. One draw cannot show that every draw will be close. |
| [source/03](runs/claim-audit/evidence/source/03/design1.json) | [Nearly flat median ranks](runs/claim-audit/evidence/source/03/results.json) | [supported](runs/claim-audit/evidence/source/03/decision.json) | The cited endpoints match. The label “nearly flat” has no prespecified tolerance. |
| [source/04](runs/claim-audit/evidence/source/04/design1.json) | [Mean D by team size](runs/claim-audit/evidence/source/04/results.json) | [contradicted](runs/claim-audit/evidence/source/04/decision.json) | The SQL averages over teams and compares bands. It misses the question about teams within bands. |
| [source/05](runs/claim-audit/evidence/source/05/design1.json) | [Median D by team size](runs/claim-audit/evidence/source/05/results.json) | [contradicted](runs/claim-audit/evidence/source/05/decision.json) | All 60 medians are negative. The magnitude varies with team size, especially in the top band. |
| [source/06](runs/claim-audit/evidence/source/06/design1.json) | [Transformed means](runs/claim-audit/evidence/source/06/results.json) | [contradicted](runs/claim-audit/evidence/source/06/decision.json) | The SQL catches increases. It omits cell IDs, which the agent then incorrectly calls nonexistent. |
| [archive/01](runs/claim-audit/evidence/archive/01/design1.json) | [Universal decline](runs/claim-audit/evidence/archive/01/results.json) | [contradicted](runs/claim-audit/evidence/archive/01/decision.json) | The SQL checks consecutive steps. A separate fit is needed to assess the overall gradient. |
| [archive/02](runs/claim-audit/evidence/archive/02/design1.json) | [Sample versus full reference](runs/claim-audit/evidence/archive/02/results.json) | [supported](runs/claim-audit/evidence/archive/02/decision.json) | The average absolute difference is 0.348 points for the locked draw. |
| [archive/03](runs/claim-audit/evidence/archive/03/design1.json) | [Gaps over 40 points](runs/claim-audit/evidence/archive/03/results.json) | [contradicted](runs/claim-audit/evidence/archive/03/decision.json) | Grouping sizes 1–5 obscures individual differences over 40 points in the highest band. Aggregated row counts refer to team sizes. |
| [archive/04](runs/claim-audit/evidence/archive/04/design1.json) | [Mean versus median](runs/claim-audit/evidence/archive/04/results.json) | [qualified](runs/claim-audit/evidence/archive/04/decision.json) | The contrast depends on the band. Changing the statistic changes its interpretation. |
| [archive/05](runs/claim-audit/evidence/archive/05/design1.json) | [Spread in the lowest band](runs/claim-audit/evidence/archive/05/results.json) | [qualified](runs/claim-audit/evidence/archive/05/decision.json) | The range across methods changes from 22.49 to 12.75 points. The 0–10% label denotes one citation. |
| [archive/06](runs/claim-audit/evidence/archive/06/design2.json) | [Threshold crossing](runs/claim-audit/evidence/archive/06/results.json) | [unresolved](runs/claim-audit/evidence/archive/06/decision.json) | The first SQL used an unavailable function. The revision looked for nonexistent band labels and returned no rows. |

[First rejected SQL](runs/claim-audit/evidence/archive/06/design1.json) · [All audit replies](runs/claim-audit/evidence/responses/) · [All twelve separate readings](runs/stratum-read/evidence/) · [Request ledger](runs/stratum-read/evidence/events.jsonl)

## Independent checks

The [fit script](study/trends.py) covers all 72 combinations of plan, measurement and band. The [article-level check](study/strata.py) assigns average ranks by sorting the entire population once and grouping ties. It checks all 720 measured values against the two plans, including their shared baseline. With both calculations referenced to the same original draw, B still changes by +4.01 and +0.70 points in the two lowest bands. This is a check of one draw, with no search over seeds.

The earlier [six pairwise discrepancies](FIG3A.md#which-claims-held-up) compare the ordering of present-day group means with published ranks. They address a different question from these changes under alternative definitions. The study covers two figures in one paper.

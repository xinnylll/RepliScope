# Figure 3a · What the agent tested

[Main report](deliverables/study/RepliScope-Report.pdf) · [Reviewed Fig. 3a](deliverables/study/fig3a/RepliScope-Fig3a.pdf) · [Full point table](runs/fig3a/evidence/point_errors.csv) · [Run instructions](REPRODUCE.md) · [Home](README.md)

The [paper](https://doi.org/10.1038/s41586-019-0941-9) reports a stronger decrease in disruption with team size for highly cited articles. Our six fitted slopes range from **−0.685** to **−10.377** percentile points per additional author. The published slopes range from −0.854 to −10.360. All six lines slope down when ranking the mean disruption score in each group. Four of 54 adjacent reconstructed steps break the downward pattern. The fitted slopes describe these points only.

The [later sensitivity study](SENSITIVITY.md) compares this order of operations with averaging article ranks under a common reference. The second calculation gives two small positive slopes in the lowest bands and four negative slopes elsewhere. The original estimates and errors below remain unchanged.

## What was available when

The task specified the article, panel and the goal of reconstructing its values. The [source adapter and prompts](investigation/design.py) supplied the Figure 3a caption, all 26 nonempty notebook cells as source only, and a profile of the W table. The model selected 12 cells, including the earlier reference definition. Notebook outputs, pilot notes, previous runs, worksheet values and labels from the synthetic evaluation were absent from those requests. The checked data came from the [authors](https://lingfeiwu.github.io/smallTeams/) and the [journal worksheet](https://static-content.springer.com/esm/art%3A10.1038%2Fs41586-019-0941-9/MediaObjects/41586_2019_941_MOESM5_ESM.xlsx).

The harness supplied the read-only expression language, an integer x axis, a series label format, the disjoint coverage check, a task-derived seed, keyed scoring and a tool budget. The model chose source cells, predicates, the calculation, questions, SQL and new expressions. It could also stop. Each decision received a fresh API context. The second review saw the same measured points and program, including the model's pre-lock assumptions, but none of the first review's post-score decisions. The model and its earlier assumptions are common to both passes.

| Calls | Decision and evidence |
|---|---|
| [01](runs/fig3a/evidence/responses/01.json) | [Select notebook cells](runs/fig3a/evidence/selection.json) from the source catalog. |
| [02](runs/fig3a/evidence/responses/02.json)–[04](runs/fig3a/evidence/responses/04.json) | Interpret code and caption. A strict field validator stopped the run. The [last assessment](runs/fig3a/evidence/assessment.json) was preserved unchanged. |
| [05](runs/fig3a/evidence/responses/05.json)–[06](runs/fig3a/evidence/responses/06.json) | Remove the unsupported `np.isfinite` calls after validation feedback. The [locked expressions](runs/fig3a/evidence/lock.json) include the six band predicates, full input digests and seed 2565488783. |
| No model call | The engine saved [60 estimates](runs/fig3a/evidence/estimates.csv) before reading worksheet `a` and matching on team size and legend label. [Scoring code](investigation/scoring.py) rejects missing and duplicated keys. |
| [07](runs/fig3a/evidence/tools/t1_decision.json)–[10](runs/fig3a/evidence/investigator.json) | An [invalid query](runs/fig3a/evidence/tools/t1_result.json) mixed SQL with Python. A [second query](runs/fig3a/evidence/tools/t2_decision.json) used the existing table and calculated [six endpoint gaps](runs/fig3a/evidence/tools/t2_result.json). The model [stopped](runs/fig3a/evidence/tools/t3_decision.json). The field it named slope is an endpoint difference. The [series table](runs/fig3a/evidence/series_errors.csv) also fits all ten points by least squares. |
| [11](runs/fig3a/evidence/responses/11.json) | The reviewer named G026 and G049 in its [first diagnostic request](runs/fig3a/evidence/tools/t4_decision.json) and requested [200 reference draws](runs/fig3a/evidence/tools/t4_result.json). The worksheet had already been opened. This is residual diagnosis. |
| [12](runs/fig3a/evidence/tools/t5_decision.json) | A suggested change of bin boundaries could not run because the SQL workspace [does not expose raw W](runs/fig3a/evidence/tools/t5_result.json). The two cells also belong to different bands, contrary to the request's premise. The cutoff explanation remains untested. |
| [13](runs/fig3a/evidence/tools/t6_decision.json)–[14](runs/fig3a/evidence/tools/t7_decision.json) | Recalculate [group medians](runs/fig3a/evidence/tools/t6_result.json) and [the ranks of those medians](runs/fig3a/evidence/tools/t7_result.json). The trial worsened overall MAE to 15.487 points. The primary result stayed fixed at 0.894. |
| [15](runs/fig3a/evidence/referee.json)–[16](runs/fig3a/evidence/conclusion.json) | The model combined its assessments. These unedited statements contain mistakes. Read the checks below before interpreting them. |

## Which claims held up

| Claim | Independent check |
|---|---|
| Larger declines at higher impact | Supported by all six endpoint gaps and all six slopes. The model's stronger claim of a decline at every step fails. The reproduction has 50 downward steps and the source has 48, each out of 54. |
| 58 cells match under both criteria | Incorrect. 57 of 60 are within two points. 52 published values fall in the respective central 95% simulated ranges, and 52 meet both criteria. [Recount](deliverables/study/fig3a/checked.json) |
| Two large discrepancies | G026 is +7.57 and G049 is +7.47. Both lie outside their simulated ranges. Their cause is unknown. A difference between the mean and median cannot establish an outlier mechanism. |
| Reversed color mapping | False alarm. For notebook cell 21, the [evaluated palette](deliverables/study/palette.json) goes from light green at index 1 to dark green at 6, consistent with the caption. [Matplotlib color reference](https://matplotlib.org/stable/gallery/color/colormap_reference.html) |
| Evidence of generalization | The second task uses the same paper and W table and a different model. Transfer to a new paper remains untested. |

A separate pilot had found six pairwise ordering discrepancies between current group means and published ranks. The agent did **not** identify that issue. It found two large pointwise errors in its own investigation. No subsequent model run was used to chase the pilot finding. Neither observation establishes that the paper is wrong.

### Could the reference draw alone explain the largest errors?

This was an **additional check after the agent finished**. It applies to all 60 cells. Conditional on the released W table, each fixed cell mean and a uniform sample of 10,000 records without replacement, the number of reference scores below the mean has a [hypergeometric distribution](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.hypergeom.html). No full-table raw score exactly equals any of the 60 observed means. The implementation also handles ties conservatively.

For a published rank y in percentile points, allow rounding by 0.005 points. A rank at or below y + 0.005 requires at most floor(100 × (y + 0.005)) sampled values strictly below the cell mean. Apply the same bound to the other side with strictly greater values. Double the smaller tail, multiply by 60 and cap at 1. This Bonferroni bound does not require independence across the 60 groups. [Implementation](study/audit.py) · [All counts and bounds](deliverables/study/numerical_audit.json)

| Cell | Authors | Citation band | Published | Run | Full reference | Adjusted bound |
|---|---:|---:|---:|---:|---:|---:|
| G026 | 5 | 10–50% | 67.19 | 74.76 | 74.09 | 2.61e−51 |
| G049 | 9 | 0–10% | 66.90 | 74.37 | 73.72 | 7.82e−50 |
| G015 | 3 | 50–75% | 62.86 | 66.35 | 66.10 | 6.63e−10 |

These three cells have adjusted bounds below 0.05. G015 came from the numerical check. A different shared draw is an implausible sole explanation under these assumptions. This exploratory check concerns the reference draw only. It cannot establish the methods used at publication or quantify uncertainty in article selection. Versioned data, the original sampling record and the original analysis environment would help resolve the discrepancy.

## The interruption and the single continuation

The [initial protocol](protocols/fig3a.json) set a 24-request cap, including failures. It used `qwen3.8-max-0902` at temperature zero. Three source readings included references to real profile keys alongside the required paper and code lines. The validator only recognized line IDs and stopped. [Original engine and validator](history/fig3a-registration-01/) · [Stopped record](runs/fig3a-initial/evidence/events.jsonl)

The [revision](protocols/fig3a-revision.json) admitted exact top-level profile paths while retaining both source-line requirements. [Recovery](investigation/recovery.py) reconstructed all four requests, checked their hashes, copied the event prefix byte for byte and admitted response 04 without editing it. The prompt constants, model, seed rule, total budget, estimator language and diagnostic tools stayed fixed. No estimate or worksheet had been computed or opened within the run. Call 05 resumed live work. The [continuous log](runs/fig3a/evidence/events.jsonl) contains 16 distinct responses including the four in the stopped prefix. Provider usage totals 151,968 tokens.

The [reviewed report](deliverables/study/fig3a/RepliScope-Fig3a.pdf) preserves the numerical and method pages and replaces unchecked prose with evidence-based findings. The [original CLI output](runs/fig3a/report/RepliScope-Fig3a.pdf) retains the model's wording for audit. Hashes verify local consistency against the supplied artifacts. They provide no independent timestamp or guarantee about the model's prior knowledge.

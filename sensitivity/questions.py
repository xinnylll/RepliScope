"""The model selects every additional estimator and all follow-up queries."""
from investigation.tools import syntax


QUESTION = (
    "How robust is the scientific interpretation of Wu, Wang and Evans (2019), "
    "Figure 3a, to defensible choices in measuring the outcome?"
)

PLAN = """Design a sensitivity analysis for the research question. Read the supplied captions,
the executable analysis and the record schema. Use your own scientific judgment to choose
informative, distinct definitions of the quantity being measured. Explain which scientific
question each would answer and why it is defensible. Treat any earlier specifications as
unverified proposals. Keep the original groups and data fixed. Each test must be the same
scalar expression in every cell. Include appropriate controls so that individual choices can
be assessed separately. The supplied original expression is already included as v0.
Decide on up to five additional expressions before seeing any numerical result. You may
submit an empty list if you can justify no further test. No particular conclusion is expected.
There will be no changes after registration. Return exactly one JSON object
{"rationale":"brief design rationale","tests":[{"name":"short test name",
"expr":"executable expression","units":"units","basis":"scientific reason with source references"}]}.
Do not output predictions or estimates. Use only this expression language:
""" + syntax()

EXPLORE = """Assess the evidence from your frozen sensitivity analysis. Decide whether any
further calculation using these measurements would clarify the scientific interpretation.
Give a short factual observation. You may stop at any time. For further calculations use
one read-only SQLite SELECT with an ORDER BY on the supplied table named points. Its
columns are exactly those in the table header. Use simple AS aliases for computed fields.
Only the original table is queryable. It holds one measured row per cell. Window functions
are available. SQL errors are not evidence. Supply one JSON object
{"observation":"concise evidence or uncertainty","purpose":"motivation",
"sql":"one SELECT or the empty string to stop"}."""

REPORT = """Report your sensitivity study to a scientist. Based solely on your measurements,
explain which conclusions are warranted and which have limits. Account for the complete
set of series and the tested definitions, including uninformative tests. Address meaningful
features with concrete numbers. Check each claim directly against the table. Distinguish
a change in the scientific question from an error. Do not claim causality or statistical
significance. A null finding is acceptable. Give a concise answer with verifiable evidence.
Return {"answer":"brief answer to the question","findings":[{"claim":"one precise claim",
"cells":["individual cell IDs from the points table"],"columns":["measurement column names"],
"interpretation":"scope and limitations"}],"limitations":["remaining uncertainties"]}.
Use only individual IDs and measurement keys as printed in the table. Do not provide ranges
as identifiers. Include at least one row and measurement citation per finding."""

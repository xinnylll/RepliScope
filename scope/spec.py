"""Agent-authored specification, recorded before any comparison workbook is read."""
from .materials import locate
from .record import digest, filehash, load
from .review import slice_plot

SETTLE="""Act as the final source editor. Reconstruct the displayed quantities directly from the
primary materials and active plotting dependencies. Earlier notes are fallible. Check both their
claims and their status labels. You may accept or reject any note. A status must describe ONLY
the relationship between the two sources, never disagreement between reviewers. Reserve 'conflict'
for explicitly incompatible rules. Assign 'unclear' to wording with multiple defensible readings.
Do not collapse different orderings of mathematical operations. Assess eligibility and each
central series separately. Only use source identifiers that exist; identify the direct definition,
not just a reference to its name. Do not speculate about agreement with numeric benchmarks.
Return JSON with these keys:
{"findings":[{"subject":"short topic","paper":"rule","code":"rule","evidence":["individual source IDs"],
"consequence":"short testable implication","status":"agrees|unclear|conflict"}],
"corrections":["any unsupported earlier observations you withdrew"],
"limits":["remaining limitations"],"recipe":"brief stepwise reconstruction based on actual dependencies"}.
All findings need a caption ID and a direct implementation ID, plus transformation or filter IDs
where relevant. No requirement to find a conflict. No benchmark is available to you."""

PROGRAM="""Write a reproducible numerical program for all central series of the requested panel.
Implement what is drawn in the released code as the primary specification. Independently derive
every distinct, defensible alternative suggested by the article. When order of operations could
matter, implement the alternative as a separate expression. For any stochastic intermediate
population used in a point, include its deterministic full-population analogue as a sensitivity
variant. Never invent target numbers. Respect the original data universe; do not adjust for fit.
The executor interprets a small read-only subset of Python/Numpy. Choose and write the actual
expressions yourself. Each expression must return one scalar per group. No imports or statements.
Each column is an array of current group values, exactly as named in fields_in_order. 'all_' plus
the field name accesses that original full column before filtering. Available functions:
np.min, np.max, np.mean, np.sum, np.std, np.var, np.median, np.quantile, np.percentile, np.abs,
np.log, np.sqrt, np.size, percentileofscore(reference_array, value_or_vector) with SciPy default
rank convention and range 0 to 100, sample(full_array, integer_count) without replacement using
one fixed draw shared across groups. No scipy prefix. Scalar arithmetic + - * / permitted.
The filter is a separate single vector of booleans using field names, comparisons, parentheses and
& or |. Group inclusion is independently handled by inclusive integer start and stop.
The engine supplies the seed. Bootstrap requests apply to primary curves only. Use the published
procedure if specified in code. Supply fraction (0-1), integer repeats, confidence level (0-1),
or null if not recoverable. 'metric' is a column label in the output contract. All programs
for that metric must have the same units. Do not output actual estimates.
Return JSON exactly:
{"group":"field name","start":0,"stop":0,"filter":"Python predicate or True",
"bootstrap":{"fraction":0.0,"repeats":0,"level":0.0},
"series":[{"metric":"one output contract key","role":"primary|alternative|sensitivity",
"label":"short descriptive label under 45 characters","expr":"Python expression","basis":["source IDs"],
"rationale":"concise derivation"}],"decisions":["any implementation assumptions"]}.
Replace all numeric placeholders with the values inferred from the sources. One primary per
metric. Avoid duplicate expressions. Document uncertainty rather than selecting by results."""

OUTPUT={"citations":"Received citation count summary (citations per article)",
        "disruption":"Disruption percentile (0 to 100)"}


def settle(rec,live,job,docs,review):
    rec.stage('resolved')
    a=live.ask(SETTLE,{'task':job,'materials':docs,'plot_traces':slice_plot(docs["implementation"]),
                     'review_notes':review},'resolution',3500)
    locate(a,docs)
    for row in a['findings']:
        if row["status"] not in ('agrees','unclear','conflict'):
            raise ValueError("Invalid status")
        if not all(set(row['evidence'])&set(docs[k]) for k in ('article','implementation')):
            raise ValueError("Missing dual-source evidence")
    return rec.seal('assessment.json',a,'resolved')


def propose(rec,live,job,docs,assessment):
    rec.stage('proposed')
    data={"task":job,"materials":docs,"assessment":assessment,"output_contract":OUTPUT}
    program=live.ask(PROGRAM,data,'program',3200)
    return rec.seal('proposal.json',program,'proposed')


if __name__=='__main__':
    import sys
    from .review import context
    from .record import Live
    rec,docs,job=context(sys.argv[1],sys.argv[2])
    rec.emit('extension',label='specification',component=filehash(__file__))
    live=Live(rec)
    a=settle(rec,live,job,docs,load(rec.root/'review.json'))
    propose(rec,live,job,docs,a)


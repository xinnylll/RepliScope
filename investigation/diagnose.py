"""A bounded, adaptive post-score investigation over immutable estimates."""
import sqlite3

from scope.record import digest
from scope.verify import require
from .tools import Bench

PASSES = (("investigator", 5), ("referee", 4))

ACTION = """Investigate the locked reproduction. Use the primary sources and measured results
to decide what, if anything, deserves further testing. You choose the question and design the test.
Use a tool only if it can discriminate between plausible explanations or verify an important claim.
You may stop. Never tune the plan or choose a run for its fit. Earlier model statements are fallible.
Make one decision in JSON with keys "observation" (a brief factual observation or uncertainty),
"purpose" (a testable question or reason to stop), "tool" (one available name) and "args" (object).
Do not report the result of an unexecuted test. Prior results are available by table name when
listed. Use the supplied column names. An error does not confirm a hypothesis."""

FINDINGS = """Summarize this investigation for a replication scientist. Answer the study question
to the extent possible. Give priority to testable conclusions and the strongest evidence for and
against them. Check numerical statements against the supplied tables. Distinguish unresolved
issues, measurement limitations and documented incompatibilities. No discrepancy is required.
Return one JSON object {"answer":"short summary","findings":[{"claim":"one observation",
"support":["individual evidence IDs from the allowed keys"],"scope":"what can be concluded"}],
"unresolved":["uncertainties or further evidence needed"]}. For numerical observations cite
the corresponding point IDs or tool IDs, for methodological ones use original line IDs.
Use only exact identifiers, never ranges. Do not include private reasoning."""

REFEREE = """You are conducting a second, independent technical review. Derive your own checks
from the scientific procedure and the available data. Address weaknesses in the evidence for
any claims. You can choose any available operation or stop. No result is preferred.
"""
MERGE = """Evaluate the two independent investigations against the recorded evidence. Correct
unsupported statements. Distinguish differences in definitions from differences in measured
results and keep explanations provisional unless demonstrated. Treat both drafts as fallible.
"""


def ask_valid(rec, agent, prompt, context, stage, check, tokens, attempts=3):
    """Schema and execution preconditions only. Never supply human editorial feedback."""
    payload = dict(context)
    for i in range(attempts):
        obj = agent.ask(prompt, payload, stage, tokens)
        try:
            check(obj)
            return obj
        except (ValueError, KeyError, TypeError, IndexError, OverflowError, ArithmeticError) as ex:
            problem = {"issue":str(ex)[:400], "previous_response":obj}
            rec.emit("validation_error", label=stage, error=problem["issue"], response=digest(obj))
            if i+1 == attempts:
                raise
            payload["validation"] = problem


def decision(obj):
    require(set(obj) == {"tool","args","observation","purpose"} and
            all(isinstance(obj[k], str) for k in ("tool","observation","purpose")) and
            isinstance(obj["args"], dict), "Use the four requested fields and types")


def supported(obj, allowed):
    require(isinstance(obj["answer"], str) and isinstance(obj["findings"], list) and
            isinstance(obj["unresolved"], list) and all(isinstance(x, str) for x in obj["unresolved"]),
            "Need answer, findings and unresolved")
    for it in obj["findings"]:
        require(isinstance(it["claim"], str) and isinstance(it["scope"], str)
                and isinstance(it["support"], list) and it["support"], "Incomplete finding")
        bad = set(it["support"])-allowed
        require(not bad, "Use only individual supplied evidence keys. Invalid: "+str(sorted(bad))[:260])


def table(rows):
    keys = list(rows[0])
    return dict(columns=keys, rows=[[r[k] for k in keys] for r in rows])


def inspect(rec, agent, job, docs, plan, points, bench_factory):
    """Second pass sees original sources and points, without the first pass or its results."""
    context = dict(task=job, sources=docs, plan=plan, points=table(points),
                   schema={"cell":"point ID", "band":"series label", "team":"authors",
                           "n":"article count", "stat":"scalar before final transform, if available",
                           "estimate":"locked output", "source":"published value",
                           "error":"estimate minus source"})
    base = set(docs["article"]) | set(docs["implementation"]) | {p["cell"] for p in points}
    records, keys, sequence = [], base.copy(), 0
    for role, budget in PASSES:
        bench = bench_factory()
        require(isinstance(bench, Bench), "Expects a read-only diagnostic workspace")
        checks = []
        allowed = base.copy()
        intro = REFEREE if role == "referee" else ""
        for j in range(budget):
            sequence += 1
            key = f"t{sequence}"
            data = dict(context, tools=bench.menu(), history=checks, remaining=budget-j)
            op = ask_valid(rec, agent, intro+ACTION, data, role+"_decision", decision, 1250)
            rec.seal(f"tools/{key}_decision.json", op, "choice")
            try:
                result = bench.execute(key, op)
            except (KeyError, TypeError, ValueError, IndexError, sqlite3.Error, ArithmeticError) as err:
                result = dict(error=str(err)[:300])
            rec.seal(f"tools/{key}_result.json", result, "observation")
            view = result
            if result.get("rows"):
                view = {**result, "rows":table(result["rows"])}
            if "rows" in result:
                allowed.add(key)
            checks.append(dict(id=key, decision=op, result=view))
            if result.get("stopped"):
                break
        del bench
        keys.update(allowed)
        report = ask_valid(rec, agent, intro+FINDINGS,
                           dict(context, checks=checks, allowed=sorted(allowed)), role+"_report",
                           lambda obj: supported(obj, allowed), 2800)
        rec.seal(f"{role}.json", report, "reviewed")
        records.append(dict(role=role, checks=checks, report=report))
    final = ask_valid(rec, agent, MERGE+FINDINGS,
                      dict(context, reviews=records, allowed=sorted(keys)), "conclusion",
                      lambda obj: supported(obj, keys), 3500)
    return rec.seal("conclusion.json", final, "diagnosed")

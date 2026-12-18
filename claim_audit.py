"""Separate, exhaustive audit of sealed empirical claims, with model-written SQL."""
import argparse
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from investigation.engine import code, DEFAULT
from investigation.offline import Recorded, details
from investigation.tools import select
from providers import agent_for, verify_transport
from replay import ReplayRecord
from scope.pipeline import versions
from scope.record import Record, canonical, digest, filehash, load, save
from scope.verify import check_calls, registered, require

BASE = Path(__file__).resolve().parent
INPUT = BASE/"runs/sensitivity/evidence"
ARMS = ("source","archive")

DESIGN = """You are an independent empirical fact checker. The supplied statement is an unverified
assertion from a prior analyst. Design one or two read-only SQLite queries that test it using
the measured table. Choose the tests yourself. Cover every part of its stated scope, including
all applicable combinations for any universal claim. Keep the evidence for individual cases
distinguishable. Select concise results a separate reader can verify. Do not state a verdict.
You have only a table named points. Its columns are specified in the schema. The measures are
numeric. Other columns identify the observations. SQLite supports grouped aggregates, CASE,
common table expressions and windows. Include ORDER BY for multirow output. Use simple,
unique aliases for computed columns. Maximum per query: 2200 characters, 20 columns,
100 output rows. No external access or recursive SQL. If the data cannot answer the claim
you may submit no queries. Return {"method":"brief description","queries":["SQL"]}."""

JUDGE = """Act as a scientific evidence auditor. Evaluate the exact assertion against the
executed queries and their returned values. No outcome is preferred. Account for the whole
scope of the claim. Check whether the tests actually address it. Identify the relevant
measurement fields, cases and numerical evidence explicitly. Preserve exceptions as well as
supporting observations. Distinguish an imprecise term or inconclusive test from contradictory
evidence. Never infer an observation from missing data or failed SQL. Give a precise
replacement statement justified by the evidence, or keep the claim if fully warranted.
Return {"verdict":"supported|qualified|contradicted|unresolved","evidence":"specific numbers
with identifiers","statement":"what the evidence warrants","limits":"remaining limits"}.
Use one of the four labels. No private reasoning."""


def tasks(arm):
    report = load(INPUT/arm/"report.json")
    data = load(INPUT/arm/"measurements.json")
    keys = list(data["rows"][0])
    context = dict(table="points",columns=keys,
                   labels=dict(cell="record identifier",band="citation percentile band label",
                               team="number of authors",n="article count"),
                   measurements={k:v for k,v in data["fields"].items() if k in keys})
    return [(f"{arm}/{j:02}",dict(schema=context,claim=f["claim"]),data["rows"])
            for j,f in enumerate(report["findings"],1)]


def queue():
    return [item for arm in ARMS for item in tasks(arm)]


def config(model=DEFAULT):
    items = queue()
    return dict(study="subsequent SQL audit of every frozen finding", model=model,
                distribution={**code(),"claim_audit.py":filehash(__file__),
                              "replay.py":filehash(BASE/"replay.py")},
                sources={p.relative_to(BASE).as_posix():filehash(p) for arm in ARMS
                         for p in (INPUT/arm/"report.json",INPUT/arm/"measurements.json")},
                jobs={name:digest(prompt) for name,prompt,_ in items},
                policy=["all findings in stored order, no filtering, no feedback across claims",
                        "planner sees only the literal claim and table schema",
                        "fresh verdict sees that context and executed queries with their results",
                        "one optional mechanical repair for invalid SQL or output format only",
                        "retain all errors, abstentions and verdicts including unsupported judgments"],
                max_requests=5*len(items), versions={**versions(),"sqlite":sqlite3.sqlite_version})


def assert_config(cfg, portable=False):
    expected = config(cfg["model"])
    if portable:
        expected["versions"] = cfg["versions"]
    require(expected==cfg, "Audit configuration mismatch")


def run_queries(plan, rows):
    queries = plan.get("queries")
    require(isinstance(plan.get("method"),str) and isinstance(queries,list) and len(queries)<=2
            and all(isinstance(q,str) and q.strip() for q in queries),"Supply method and up to two SELECT queries")
    results = []
    for q in queries:
        data, truncated = select({"points":rows},q)
        require(len(canonical(data))<=38000, "Narrow the result to fit the response size limit")
        results.append(dict(sql=q,rows=data,truncated=truncated))
    return results


def validate_verdict(obj):
    require(obj.get("verdict") in ("supported","qualified","contradicted","unresolved") and
            all(isinstance(obj.get(k),str) for k in ("evidence","statement","limits")),
            "Use one verdict label and three text fields named evidence, statement and limits")
    return obj


def attempt(rec,agent,job,role,context,check):
    prompt = DESIGN if role=="design" else JUDGE
    supplied = dict(context)
    for j in range(2):
        draft = agent.ask(prompt,supplied,job.replace("/","_")+"_"+role,2600)
        rec.seal(f"{job}/{role}{j+1}.json",draft,"model_output")
        try:
            result = check(draft)
            return result
        except (ValueError,TypeError,KeyError,IndexError,sqlite3.Error,ArithmeticError) as err:
            detail = str(err)[:260]
            rec.emit("format_error",job=job,role=role,attempt=j+1,error=detail)
            supplied["validation"] = dict(previous=draft,error=detail)
    return None


def perform(rec,agent):
    done = {}
    for name,context,rows in queue():
        rec.emit("case",name=name,context=digest(context),measurements=digest(rows))
        results = attempt(rec,agent,name,"design",context,lambda plan:run_queries(plan,rows))
        rec.seal(name+"/results.json",results,"execution")
        outcome = None
        if results:
            outcome = attempt(rec,agent,name,"judge",dict(context,tests=results),validate_verdict)
        done[name] = rec.seal(name+"/decision.json",outcome,"decision")
    registered(rec)
    require(rec.events[0]["distribution"]==config(rec.events[0]["model"])["distribution"],
            "Code changed during audit")
    rec.emit("complete",outcomes=digest(done))


def verify(root,cfg):
    assert_config(cfg,portable=True)
    rec=Record(root)
    registered(rec)
    calls,answers,_=check_calls(rec)
    verify_transport(rec,calls)
    require(rec.events[0]["action"]=="registered" and
            all(rec.events[0][k]==v for k,v in cfg.items()) and len(calls)<=cfg["max_requests"]
            and all(c["model"]==cfg["model"] for c in calls.values()),"Unregistered audit")
    require([e["name"] for e in rec.events if e["action"]=="case"]==list(cfg["jobs"]),
            "Different or missing claims")
    for i,e in enumerate(rec.events):
        if e["action"]=="model_output":
            received=rec.events[i-1]
            require(received["action"]=="receive" and
                    json.loads(load(root/received["path"])["text"])==load(root/e["path"]),
                    "Edited model output")
    done = {k:load(root/k/"decision.json") for k in cfg["jobs"]}
    require(rec.events[-1]["action"]=="complete" and rec.events[-1]["outcomes"]==digest(done),
            "Missing or edited verdicts")
    print("PASS",len(done),"claims and",len(answers),"audit receipts")
    return rec


def replay(root,cfg):
    source=verify(root,cfg)
    with TemporaryDirectory() as d:
        rec=ReplayRecord(source,Path(d)/"evidence")
        rec.emit("registered",**details(source.events[0]))
        agent=Recorded(rec)
        perform(rec,agent)
        require(rec.head==source.head and len(rec.events)==len(source.events),"Missing audit events")
        print("PASS",agent.count,"rebuilt audit requests, all executed queries and decisions. Zero API calls.")
        return rec.head


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command",choices=["register","run","verify","replay"])
    parser.add_argument("--protocol",type=Path,required=True)
    parser.add_argument("--out",type=Path)
    parser.add_argument("--model",help="At registration only")
    args=parser.parse_args()
    if args.command=="register":
        job=config(args.model or DEFAULT)
        save(args.protocol,job)
        print("Audit registration",len(job["jobs"]),"claims",digest(job))
        return
    if not args.out or args.model:
        parser.error("--out required. Specify a model only at registration.")
    cfg=load(args.protocol)
    root=args.out/"evidence"
    if args.command=="run":
        assert_config(cfg)
        require(not args.out.exists(),"Choose a new directory")
        rec=Record(root,create=True)
        rec.emit("registered",**cfg)
        perform(rec,agent_for(rec,cfg["model"],limit=cfg["max_requests"]))
    if args.command=="replay":
        replay(root,cfg)
    else:
        print(verify(root,cfg).head)


if __name__=="__main__":
    main()

"""Lock both model plans before either is measured. Do not open any published outcomes."""
import ast
import json
from pathlib import Path
import sqlite3

from investigation.design import assignments, groups, materials, band_key
from investigation.diagnose import ask_valid, table
from investigation.engine import code as parent_code, DEFAULT
from investigation.tools import Runtime, scalar, select
from providers import agent_for, verify_transport
from scope.execute import tabulate
from scope.materials import SOURCE, sources
from scope.pipeline import versions
from scope.record import Record, filehash, load, digest
from scope.verify import check_calls, registered, require
from .questions import PLAN, QUESTION, EXPLORE, REPORT


BASE = Path(__file__).resolve().parents[1]
TARGET = "runs/fig3a/evidence/lock.json"
ARCHIVE = "runs/release/evidence/proposal.json"
ARMS = ("source", "archive")
BUDGET = 20
QUERIES = 3
MAX_TESTS = 5


def distribution():
    files = list((BASE/"sensitivity").glob("*.py")) + [BASE/"replay.py"]
    return {**parent_code(), **{p.relative_to(BASE).as_posix():filehash(p) for p in sorted(files)}}


def register(model=DEFAULT):
    return dict(
        study="prospective sensitivity analysis of a previously reproduced panel",
        question=QUESTION, model=model, arms=list(ARMS), max_requests=BUDGET, queries_per_arm=QUERIES,
        max_tests_per_arm=MAX_TESTS, source_files=SOURCE,
        prior_files={n:filehash(BASE/n) for n in (TARGET, ARCHIVE)},
        access={"source":"original caption excerpts, notebook source, W profile and fixed design",
                "archive":"same materials plus the complete earlier Fig. 2a model proposal"},
        rules=["one plan per arm, both locked before computation",
               "no conversation or feedback between arms",
               "same documents and instructions except for the recorded access difference",
               "one final report per arm, retain all attempts, errors and null results",
               "format and executable checks only, at most three attempts per structured response"],
        distribution=distribution(), versions={**versions(), "sqlite":sqlite3.sqlite_version})


def assert_registered(cfg, portable=False):
    expected = register(cfg["model"])
    if portable:
        expected["versions"] = cfg["versions"]
    require(expected == cfg, "Experiment code, environment or sources differ from the registration")


def inputs(data):
    docs, rows = materials(data)
    other_caption, _ = sources(data)
    lock = load(BASE/TARGET)
    fixed = {k:lock["plan"][k] for k in ("group","start","stop","filter","bands","expr")}
    common = dict(question=QUESTION, captions={"2a":other_caption,"3a":docs["article"]},
                  notebook=docs["notebook"], profile=docs["records"], fixed_design=fixed)
    return ({"source":common, "archive":dict(common, earlier_proposal=load(BASE/ARCHIVE))},
            rows, fixed, lock["seed"])


def text(value):
    return isinstance(value,str) and bool(value.strip())


def validate_plan(plan, baseline):
    require(set(plan)=={"rationale","tests"} and text(plan["rationale"])
            and isinstance(plan["tests"],list) and len(plan["tests"])<=MAX_TESTS,
            "Use rationale and a list of up to five tests")
    seen = {ast.dump(scalar(baseline).tree)}
    for test in plan["tests"]:
        require(isinstance(test,dict) and set(test)=={"name","expr","units","basis"}
                and all(text(v) for v in test.values()), "Each test needs four nonempty text fields")
        tree = scalar(test["expr"]).tree
        key = ast.dump(tree)
        require(key not in seen, "Duplicate expression, including the supplied original")
        seen.add(key)


def validate_query(op):
    require(set(op)=={"observation","purpose","sql"} and text(op["observation"]) and
            text(op["purpose"]) and isinstance(op["sql"], str), "Query response schema")


def validate_report(obj, rows, columns):
    require(text(obj["answer"]) and isinstance(obj["findings"],list)
            and isinstance(obj["limitations"],list) and all(text(s) for s in obj["limitations"]),
            "Use answer, findings and limitations")
    ids = {r["cell"] for r in rows}
    for item in obj["findings"]:
        require(text(item["claim"]) and text(item["interpretation"]), "Describe and qualify each claim")
        for key, permitted in (("cells",ids),("columns",set(columns))):
            require(isinstance(item[key],list) and item[key] and set(item[key])<=permitted,
                    "Use individual "+key+" from the measured table, no ranges or formulas")


def measure(arr, fixed, seed, plan):
    fields = {"v0":fixed["expr"]}
    fields.update({f"v{i}":test["expr"] for i,test in enumerate(plan["tests"],1)})
    compiled = {k:scalar(v) for k,v in fields.items()}
    mapping = assignments(arr, fixed)
    rt = Runtime(arr, seed)
    rows = []
    failures = {}
    bands = [band_key(b["label"]) for b in fixed["bands"]]
    for j,(cell, subset) in enumerate(groups(arr, fixed, mapping)):
        row = dict(cell=cell, band=bands[j%len(bands)],
                   team=fixed["start"]+j//len(bands), n=len(subset))
        for k,e in compiled.items():
            if k in failures:
                continue
            try:
                row[k] = rt.value(e, subset)
            except (ValueError, TypeError, ArithmeticError, IndexError) as err:
                if k=="v0":
                    raise
                failures[k]=str(err)[:240]
        rows.append(row)
    # An ill-defined test has no partial series and is never replaced after locking.
    for row in rows:
        for k in failures:
            row.pop(k,None)
    return dict(fields=fields, failures=failures, rows=sorted(rows,key=lambda r:(bands.index(r["band"]),r["team"])))


def assess(rec, agent, arm, design, plan, measured):
    tests = measured["fields"]
    rows = measured["rows"]
    payload = dict(question=QUESTION, captions=design["captions"], plan=plan,
                   measurements=tests, unavailable=measured["failures"], points=table(rows))
    checks = []
    for step in range(1,QUERIES+1):
        op = ask_valid(rec,agent,EXPLORE,dict(payload,history=checks,remaining=QUERIES+1-step),
                       arm+"_query",validate_query,1500)
        rec.seal(f"{arm}/query{step}.json", op, "choice")
        if not op["sql"].strip():
            break
        try:
            data, truncated = select({"points":rows}, op["sql"])
            reply = dict(result=data,truncated=truncated)
        except (ValueError,TypeError,ArithmeticError,sqlite3.Error) as err:
            reply = dict(error=str(err)[:240])
        rec.seal(f"{arm}/result{step}.json", reply, "observation")
        checks.append(dict(decision=op,output=reply))
    valid = set(tests)-set(measured["failures"])
    report = ask_valid(rec,agent,REPORT,dict(payload,checks=checks),arm+"_report",
                       lambda obj:validate_report(obj,rows,valid),4500)
    rec.seal(f"{arm}/report.json",report,"reported")
    return digest(report)


def perform(rec, agent, data):
    packets, arr, fixed, seed = inputs(data)
    rec.emit("intake", packets={k:digest(v) for k,v in packets.items()})
    plans = {}
    for arm in ARMS:
        proposal = ask_valid(rec,agent,PLAN,packets[arm],arm+"_plan",
                             lambda p:validate_plan(p,fixed["expr"]),3000)
        plans[arm] = rec.seal(f"{arm}/plan.json",proposal,"planned")
    locked = dict(prior=rec.head, plans=plans, seed=seed, fixed=fixed,
                  registration=digest({k:v for k,v in rec.events[0].items()
                                       if k not in {"hash","previous","action","at"}}))
    rec.seal("lock.json",locked,"locked")
    registered(rec)
    require(distribution()==rec.events[0]["distribution"], "Change before computation")
    results = {}
    for arm in ARMS:
        computed = measure(arr,fixed,seed,plans[arm])
        results[arm] = rec.seal(f"{arm}/measurements.json",computed,"computed")
        tabulate(rec,arm+"/points.csv",computed["rows"])
    require([r["v0"] for r in results[ARMS[0]]["rows"]]==[r["v0"] for r in results[ARMS[1]]["rows"]],
            "Original estimates differ between workspaces")
    reports = {a:assess(rec,agent,a,packets[a],plans[a],results[a]) for a in ARMS}
    registered(rec)
    require(distribution()==rec.events[0]["distribution"], "Change before closing")
    rec.emit("complete", reports=reports, lock=digest(locked))


def live(root, data, cfg):
    assert_registered(cfg)
    rec = Record(root,create=True)
    rec.emit("registered",**cfg)
    perform(rec,agent_for(rec,cfg["model"],limit=BUDGET),data)
    return rec


def verify(root, cfg):
    assert_registered(cfg,portable=True)
    rec = Record(root)
    registered(rec)
    require(rec.events[0]["action"]=="registered" and all(rec.events[0][k]==v for k,v in cfg.items()),
            "Registration mismatch")
    calls, answers, _ = check_calls(rec)
    verify_transport(rec,calls)
    require(len(calls)<=BUDGET and all(v["model"]==cfg["model"] for v in calls.values()),
            "Changed call budget or model")
    phases = ["registered","intake","planned","planned","locked","computed","table","computed","table",
              "reported","reported","complete"]
    require([e["action"] for e in rec.events if e["action"] in phases]==phases and
            rec.events[-1]["action"]=="complete", "Unexpected sequence")
    prior = load(root/"lock.json")
    require(prior["registration"]==digest(cfg) and prior["prior"]==next(
        e["previous"] for e in rec.events if e["action"]=="locked"), "Detached registration")
    require(digest(prior)==rec.events[-1]["lock"], "Lock changed")
    last = None
    stage = 0
    for e in rec.events:
        kind = e["action"]
        if kind=="send":
            expect = (ARMS[stage]+"_plan",) if stage<2 else tuple(
                ARMS[stage-2]+"_"+label for label in ("query","report")) if stage<4 else ()
            require(e["label"] in expect, "Out-of-order agent call")
        elif kind=="receive":
            last = answers[Path(e["path"]).stem]["text"]
        elif kind in ("choice","planned","reported"):
            obj = json.loads(last)
            require(obj==load(root/e["path"]), "Model object was edited")
            if kind=="planned":
                require(prior["plans"][ARMS[stage]]==obj,"Changed proposal")
                stage += 1
            if kind=="reported":
                require(rec.events[-1]["reports"][ARMS[stage-2]]==digest(obj),"Changed conclusion")
                stage += 1
    require(stage==4, "Incomplete investigation")
    print("PASS",len(answers),"responses, both plans sealed, all decisions and final answers unchanged.")
    return rec

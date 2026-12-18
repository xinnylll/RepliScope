"""One fixed analytic protocol, with the publication layer outside model context."""
import sqlite3
from pathlib import Path
import numpy as np

from scope.pipeline import components, versions
from scope.materials import COLUMNS, SOURCE, packet, raw
from scope.execute import tabulate
from scope.record import Record, digest, filehash, load
from scope.verify import require, registered, check_calls
from providers import agent_for, verify_transport
from .design import TASK, plan_run, groups, calculate, assignments
from .diagnose import PASSES, inspect
from .tools import Bench, Runtime, mask, scalar, intermediate
from .scoring import score, SHA

BASE = Path(__file__).resolve().parents[1]
DEFAULT = "qwen3.8-max-0902"
BUDGET = 24


def code():
    d = {"scope/"+name:v for name, v in components().items()}
    for path in sorted((BASE/"investigation").glob("*.py")) + [BASE/"providers.py"]:
        d[path.relative_to(BASE).as_posix()] = filehash(path)
    return dict(sorted(d.items()))


def protocol(panel, model, series=None, lineage=None):
    return dict(panel=panel, model=model, input_hashes=SOURCE, distribution=code(), parent=lineage,
                series=series, passes=[list(p) for p in PASSES], max_requests=BUDGET,
                reference_sha256=SHA if panel == "3a" else None,
                versions={**versions(), "sqlite":sqlite3.sqlite_version})


def assert_code(rec):
    active = [e for e in rec.events if e["action"] in ("registered","revision")][-1]
    require(code() == active["distribution"], "Implementation changed during a run")


def investigate3(rec, agent, folder, benchmark):
    docs, arr, locked = plan_run(rec, agent, folder)
    assert_code(rec)
    rec.check()
    plan, seed = locked["plan"], locked["seed"]
    mapping = assignments(arr, plan)
    rec.emit("execute", lock=digest(locked))
    estimates = calculate(arr, plan, mapping, seed)
    tabulate(rec, "estimates.csv", estimates["rows"])
    rec.seal("estimates.json", estimates, "computed")
    assert_code(rec)
    scored = score(rec, benchmark, locked, estimates)
    def workspace():
        return Bench(arr, seed, plan["expr"], scored["rows"], lambda:groups(arr, plan, mapping))
    inspect(rec, agent, TASK, docs, plan, scored["rows"], workspace)


def legacy(folder, series):
    """Use the same diagnostics on ONE already scored primary of the release, offline or live."""
    from live import check
    source = BASE/"runs/release/evidence"
    head = check(source)
    lock = load(source/"lock.json")
    plan = lock["plan"]
    spec = {f"S{i}":item for i, item in enumerate(plan["series"], 1)
            if item["role"] == "primary"}
    require(series in spec, "Choose an existing primary series ID")
    data = raw(folder)
    x = data[:, COLUMNS.index(plan["group"])]
    use = mask(data, plan["filter"])
    selected = [p for p in load(source/"comparison.json")["points"] if p["id"] == series]
    def grouped():
        for j, p in enumerate(selected, 1):
            yield f"G{j:03d}", data[(x == p["team"]) & use]
    rt = Runtime(data, lock["seed"])
    formula = spec[series]["expr"]
    expr = scalar(formula)
    points = []
    for p, (cell, group) in zip(selected, grouped(), strict=True):
        require(len(group) == p["n"] and abs(rt.value(expr, group)-p["estimate"]) < 1e-10,
                "Reconstructed parent differs")
        points.append(dict(cell=cell, band=p["metric"], team=p["team"], n=p["n"],
                           stat=intermediate(rt, expr, group), estimate=p["estimate"],
                           source=p["source"], error=p["delta"]))
    def workspace():
        return Bench(data, lock["seed"], formula, points, grouped)
    job = {**lock["task"], "diagnostic_series":series}
    return head, job, plan, points, workspace


def investigate2(rec, agent, folder, series):
    head, job, plan, points, workspace = legacy(folder, series)
    rec.seal("parent.json", dict(head=head, task=job, plan=plan, points=points), "loaded_scored_record")
    inspect(rec, agent, job, packet(folder), plan, points, workspace)


def perform(rec, agent, folder, benchmark):
    config = rec.events[0]
    if config["panel"] == "3a":
        investigate3(rec, agent, folder, benchmark)
    else:
        investigate2(rec, agent, folder, config["series"])
    assert_code(rec)
    rec.check()
    rec.emit("complete", conclusion=digest(load(rec.root/"conclusion.json")))


def live(out, folder, benchmark, config):
    require(config == protocol(config["panel"], config["model"], config["series"], config["parent"]),
            "The protocol must match the checked-out code")
    rec = Record(out, create=True)
    rec.emit("registered", **config)
    client = agent_for(rec, config["model"], limit=BUDGET)
    perform(rec, client, folder, benchmark)
    return rec


def verify(root):
    rec = Record(root)
    registered(rec)
    meta = rec.events[0]
    require(meta["action"] == "registered" and meta["panel"] in ("2a","3a"), "Invalid registration")
    expected = protocol(meta["panel"], meta["model"], meta["series"], meta["parent"])
    expected["versions"] = meta["versions"]  # interpreter may differ on another host
    if meta["distribution"] != expected["distribution"]:
        from .recovery import verify_revision
        verify_revision(rec)
        expected["distribution"] = meta["distribution"]
    require(all(meta[k] == v for k,v in expected.items()), "Protocol mismatch")
    actions = [e["action"] for e in rec.events]
    require(actions[-2:] == ["diagnosed","complete"] and actions.count("complete") == 1,
            "Unfinished record")
    calls, answers, private = check_calls(rec)
    verify_transport(rec, calls)
    require(calls and len(calls) <= BUDGET and all(c["model"] == meta["model"] for c in calls.values()),
            "Model or budget changed")
    if meta["panel"] == "3a":
        phases = ["registered","intake","selected","assessed","validated","locked","execute",
                  "computed","benchmark_access","compared","diagnosed","complete"]
        require([a for a in actions if a in phases] == phases, "Improper scoring order")
        plan = load(rec.root/"lock.json")
        est = load(rec.root/"estimates.json")
        frozen = rec.events[actions.index("locked")]
        opening = rec.events[actions.index("benchmark_access")]
        require(frozen["previous"] == plan["prior_event"] and plan["engine"] == code()
                and plan["seed"] == int(digest(TASK)[:8],16) and
                plan["plan"] == load(rec.root/"proposal.json") and
                plan["assessment"] == digest(load(rec.root/"assessment.json")) and
                rec.events[actions.index("execute")]["lock"] == digest(plan) and
                opening["estimates"] == digest(est) and opening["object_sha256"] == SHA,
                "Broken plan or estimate lineage")
        for i, ev in enumerate(rec.events):
            if ev["action"] != "send":
                continue
            early = ev["label"] in {"curate", "reading", "estimator"}
            require(i < actions.index("locked") if early else i > actions.index("compared"),
                    "Out-of-phase request")
    require(rec.events[-1]["conclusion"] == digest(load(rec.root/"conclusion.json")),
            "Conclusion changed")
    print(f"PASS {len(calls)} sends, {len(answers)} receipts, {private} local bodies. Head {rec.head}")
    return rec

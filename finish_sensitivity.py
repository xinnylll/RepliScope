"""Versioned continuation of a stopped study. The registered engine stays byte-identical.

Only after the registered format attempts are exhausted may an unaltered final
answer ALSO cite row metadata actually present in the measured table. Each
claim must still name at least one measured value and a valid cell. No new
prompts, measurements or analytical feedback are introduced by this wrapper.
"""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from investigation.offline import Recorded, details
from providers import agent_for
from replay import ReplayRecord
from scope.record import Record, canonical, digest, filehash, load, save
from scope.verify import check_calls, registered, require
from sensitivity import experiment as exp

BASE = Path(__file__).resolve().parent
REG = BASE/"protocols/sensitivity.json"
CHANGE = BASE/"protocols/sensitivity-continuation.json"
ERROR = "Use individual columns from the measured table, no ranges or formulas"


def check_coordinates(obj, measurements):
    values = set(measurements["fields"])-set(measurements["failures"])
    rows = measurements["rows"]
    exp.validate_report(obj,rows,set(rows[0]))
    require(all(set(f["columns"]) & values for f in obj["findings"]),
            "A measurement column is required for each claim")


def rejected(rec, arm):
    failures = [e for e in rec.events if e["action"]=="validation_error"
                and e["label"]==arm+"_report"]
    require(len(failures)==3 and rec.events[-1]==failures[-1] and failures[-1]["error"]==ERROR,
            "Only the final column-list error after the registered attempts can be considered")
    send, received = rec.events[-3:-1]
    require(send["action"]=="send" and send["label"]==arm+"_report" and
            received["action"]=="receive" and received["path"]==f"responses/{send['call']}.json",
            "Expected an unmodified final report response")
    answer = json.loads(load(rec.root/received["path"])["text"])
    require(failures[-1]["response"]==digest(answer), "Changed rejected object")
    check_coordinates(answer,load(rec.root/arm/"measurements.json"))
    return answer


def amendment(rec):
    first = exp.ARMS[0]
    answer = rejected(rec,first)
    return dict(stopped_head=rec.head, events=len(rec.events),
                prefix_sha256=hashlib.sha256(b"".join(canonical(e)+b"\n" for e in rec.events)).hexdigest(),
                registration=digest(load(REG)), program=filehash(__file__),
                reason="Table metadata may accompany measured columns. Keep every original attempt. "
                       "After exhaustion, admit only the final unchanged answer if it names actual "
                       "columns and each claim still cites a measured field and cell. Apply to either arm.",
                retained_response=digest(answer))


def check_prefix(rec):
    cfg = load(REG)
    require(all(rec.events[0][k]==v for k,v in cfg.items()), "Different protocol")
    exp.assert_registered(cfg,portable=True)
    registered(rec)
    calls,answers,_ = check_calls(rec)
    require(len(calls)==len(answers) and len(calls)<cfg["max_requests"], "Unfinished transport")
    return amendment(rec)


def complete(rec,agent,data,revision):
    require(revision==amendment(rec), "Unregistered continuation")
    first,second = exp.ARMS
    obj = rejected(rec,first)
    rec.emit("continuation", **revision)
    rec.seal(f"{first}/report.json",obj,"reported")
    packets,_,_,_ = exp.inputs(data)
    require({k:digest(v) for k,v in packets.items()}==rec.events[1]["packets"], "Inputs changed")
    lock = load(rec.root/"lock.json")
    measured = load(rec.root/second/"measurements.json")
    try:
        last = exp.assess(rec,agent,second,packets[second],lock["plans"][second],measured)
    except ValueError as err:
        if str(err)!=ERROR:
            raise
        final = rejected(rec,second)
        rec.emit("metadata_admission", retained_response=digest(final), program=revision["program"])
        rec.seal(f"{second}/report.json",final,"reported")
        last=digest(final)
    registered(rec)
    require(exp.distribution()==rec.events[0]["distribution"] and filehash(__file__)==revision["program"],
            "Implementation changed during continuation")
    rec.emit("complete",reports={first:digest(obj),second:last},lock=digest(lock))


def replay(root, data):
    cfg,revision=load(REG),load(CHANGE)
    archive=exp.verify(root,cfg)
    with TemporaryDirectory() as tmp:
        rec=ReplayRecord(archive,Path(tmp)/"evidence")
        rec.emit("registered",**details(archive.events[0]))
        agent=Recorded(rec)
        try:
            exp.perform(rec,agent,data)
        except ValueError as err:
            require(str(err)==ERROR and rec.head==revision["stopped_head"],
                    "The original format check must fail at the registered event")
        else:
            raise ValueError("Unexpected end of first attempt")
        complete(rec,agent,data,revision)
        require(rec.head==archive.head and len(rec.events)==len(archive.events),"Unused responses")
        print("PASS",agent.count,"rebuilt sensitivity requests, original interruption, results and reports. Zero API calls.")
        return rec.head


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=["register","continue","replay"])
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--data",type=Path,default=Path("cache"))
    args=parser.parse_args()
    root = args.out/"evidence"
    if args.action=="replay":
        replay(root,args.data)
        return
    rec = Record(root)
    revision = check_prefix(rec)
    require(filehash(rec.log)==revision["prefix_sha256"],"Changed original log bytes")
    if args.action=="register":
        save(CHANGE,revision)
        print("Recorded continuation",digest(revision))
        return
    require(revision==load(CHANGE),"Unregistered stop")
    cfg = load(REG)
    exp.assert_registered(cfg)
    agent = agent_for(rec,cfg["model"],limit=cfg["max_requests"])
    complete(rec,agent,args.data,revision)
    exp.verify(root,cfg)


if __name__=="__main__":
    main()

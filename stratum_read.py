"""One fresh reading of each complete stratum. No scoring, generated features or feedback."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from investigation.engine import code, DEFAULT
from investigation.offline import Recorded, details
from providers import agent_for, verify_transport
from replay import ReplayRecord
from scope.pipeline import versions
from scope.record import Record, digest, filehash, load, save
from scope.verify import check_calls, registered, require

BASE=Path(__file__).resolve().parent
REG="protocols/sensitivity.json"
ARMS=("source","archive")
TASK="""Answer the supplied research question for this one citation stratum.
Each row describes a group of articles. Team denotes its author count, n its article count,
and cell its identifier. The remaining values are measurements defined by the supplied
formulas. Use your own judgment to interpret the relationship between team size and
disruption. For each measurement describe the whole series with specific numerical evidence.
Use the appropriate units. Synthesize a scientific conclusion across the definitions and
state its limits. Avoid causal and significance claims. No particular finding is expected.
Return a JSON object {"series":[{"field":"column name","finding":"quantitative assessment"}],
"conclusion":"answer for this stratum","limits":"what cannot be inferred"}."""


def packets(root=BASE):
    question=load(root/REG)["question"]
    for arm in ARMS:
        data=load(root/"runs/sensitivity/evidence"/arm/"measurements.json")
        rows=data["rows"]
        for i,band in enumerate(dict.fromkeys(r["band"] for r in rows),1):
            group=[r for r in rows if r["band"]==band]
            formulas={k:v for k,v in data["fields"].items() if k in group[0]}
            yield f"{arm}/{i:02}",dict(question=question,formulas=formulas,rows=group)


def specification(model=DEFAULT):
    paths=[REG]+[f"runs/sensitivity/evidence/{arm}/measurements.json" for arm in ARMS]
    return dict(model=model,study="Post hoc, separate reading of every stratum in every plan",
                distribution={**code(),"stratum_read.py":filehash(__file__),
                              "replay.py":filehash(BASE/"replay.py")},
                sources={p:filehash(BASE/p) for p in paths},
                jobs={k:digest(ctx) for k,ctx in packets()},
                rules=["Keep every stratum and every original measurement in file order.",
                       "Use a fresh context with the original question, formulas and original rows.",
                       "One answer per stratum. No outcome filtering, correction or resubmission.",
                       "Keep all transport errors. End the study after this complete pass."],
                versions=versions(),max_requests=2*len(list(packets())))


def perform(rec,agent):
    readings={}
    for key,context in packets():
        rec.emit("case",name=key,packet=digest(context))
        obj=agent.ask(TASK,context,key.replace("/","_")+"_read",2400)
        rec.seal(key+"/reading.json",obj,"reading")
        readings[key]=digest(obj)
    registered(rec)
    require(rec.events[0]["distribution"]==specification(rec.events[0]["model"])["distribution"],
            "Changed implementation")
    rec.emit("complete",readings=readings)


def verify(root,cfg):
    require(cfg==dict(specification(cfg["model"]),versions=cfg["versions"]),"Study drift")
    rec=Record(root)
    registered(rec)
    calls,answers,_=check_calls(rec)
    verify_transport(rec,calls)
    require(rec.events[0]["action"]=="registered" and all(rec.events[0][k]==v for k,v in cfg.items())
            and len(calls)<=cfg["max_requests"] and
            [(e["name"],e["packet"]) for e in rec.events if e["action"]=="case"]==
            [(k,digest(data)) for k,data in packets()],"Different study or jobs")
    stored={}
    for i,e in enumerate(rec.events):
        if e["action"]=="reading":
            before=rec.events[i-1]
            item=load(root/e["path"])
            require(before["action"]=="receive" and json.loads(load(root/before["path"])["text"])==item,
                    "Edited or missing reading")
            stored[e["path"].rsplit("/",1)[0]]=digest(item)
    require(list(stored)==list(cfg["jobs"]) and rec.events[-1]["action"]=="complete"
            and rec.events[-1]["readings"]==stored,"Incomplete readings")
    print("PASS",len(stored),"strata and",len(answers),"receipts")
    return rec


def replay(root,cfg):
    source=verify(root,cfg)
    with TemporaryDirectory() as d:
        rec=ReplayRecord(source,Path(d)/"evidence")
        rec.emit("registered",**details(source.events[0]))
        agent=Recorded(rec)
        perform(rec,agent)
        require(rec.head==source.head and len(rec.events)==len(source.events),"Replay incomplete")
        print("PASS",agent.count,"reconstructed stratum requests. Zero API calls.")
        return rec.head


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("command",choices=("register","run","verify","replay"))
    p.add_argument("--protocol",type=Path,required=True)
    p.add_argument("--out",type=Path)
    p.add_argument("--model",help="At registration only")
    a=p.parse_args()
    if a.command=="register":
        cfg=specification(a.model or DEFAULT)
        save(a.protocol,cfg)
        print("Registered",len(cfg["jobs"]),"readings",digest(cfg))
        return
    if not a.out or a.model:
        p.error("--out required. Only set a model at registration.")
    cfg=load(a.protocol)
    root=a.out/"evidence"
    if a.command=="run":
        require(cfg==specification(cfg["model"]) and not a.out.exists(),"Check protocol and output path")
        rec=Record(root,create=True)
        rec.emit("registered",**cfg)
        perform(rec,agent_for(rec,cfg["model"],limit=cfg["max_requests"]))
    if a.command=="replay":
        replay(root,cfg)
    else:
        print(verify(root,cfg).head)


if __name__=="__main__":
    main()

"""Challenge worker. Reads only the case inbox, frozen config and public commitments."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
import time
import contextlib
from scope.record import Record, filehash, digest, save, load, now
from scope.materials import task, manifest
from scope.discovery import AUDIT
from scope.review import review
from scope.spec import settle
from scope.pipeline import Structured
from scope.verify import registered, check_calls
from .baseline import analyze
from .controls import frozen,HERE


def check_protocol(reg):
    if digest(frozen())!=reg["frozen_agent"] or reg["protocol"]!=filehash(HERE/"PROTOCOL.md"):
        raise ValueError("Frozen protocol changed")
    for name,sha in reg["scripts"].items():
        if filehash(HERE/name)!=sha:raise ValueError("Changed evaluator "+name)


def session(docs,out,model):
    # No source filenames, trial IDs, mutation parameters, evaluation rubric or scores in context.
    rec=Record(out,create=True)
    job=task()
    rec.seal("job.json",{"task":job,"resources":manifest(docs)},"intake")
    start=time.monotonic()
    try:
        static,_,_=analyze(docs)
        rec.seal("static.json",static,"static")
    except Exception as err:
        rec.emit("static_error",error=type(err).__name__,detail=str(err)[:240])
    live=Structured(rec,model=model,limit=10)
    try:
        a=live.ask(AUDIT,{"task":job,"materials":docs},"audit",3300)
        rec.seal("discovery.json",a,"discovered")
        b=review(rec,live,job,docs,a)
        settle(rec,live,job,docs,b)
        rec.emit("finished",seconds=round(time.monotonic()-start,3))
    except Exception as err:
        rec.emit("failed",error=type(err).__name__,detail=str(err)[:240],seconds=round(time.monotonic()-start,3))
    registered(rec)
    check_calls(rec,required=True)
    return rec.head


def run(inbox,registration,out,workers=3):
    if not 1<=workers<=3:raise ValueError("Use one to three concurrent cases")
    reg=load(registration)
    check_protocol(reg)
    out=Path(out)
    out.mkdir(exist_ok=False,parents=True)
    def process(ident):
        if not (len(ident)==16 and all(c in "0123456789abcdef" for c in ident)):raise ValueError("Unexpected ID")
        docs=load(Path(inbox)/(ident+".json"))
        if set(docs)!={"article","implementation","records"} or digest(docs)!=reg["schedule"][ident]:
            raise ValueError("Unexpected evidence packet")
        return session(docs,out/ident,reg["model"])
    names=list(reg["schedule"])
    with (out/"activity.log").open("x",encoding="utf-8") as log,contextlib.redirect_stdout(log):
        with ThreadPoolExecutor(workers) as pool:
            heads=dict(zip(names,pool.map(process,names)))
    check_protocol(reg)
    receipt={"at":now(),"protocol":digest(reg),"heads":heads}
    save(out/"closed.json",receipt)
    print("Closed",len(heads),"trials. Receipt:",digest(receipt))


if __name__=="__main__":run(*sys.argv[1:4])


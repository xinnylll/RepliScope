"""Run the real-source experiment once per new directory. Does not touch agent source."""
from pathlib import Path
import sys
import time
import traceback
from scope.record import Record, Live, save, load, now, digest, filehash
from scope.materials import manifest, packet, task
from scope.pipeline import components, instructions, structure
from scope.discovery import AUDIT
from scope.spec import OUTPUT, PROGRAM
from scope.lock import lock
from scope.execute import run
from scope.benchmark import score
from scope.verify import registered, check_calls, verify
from .baseline import fixed

HERE=Path(__file__).resolve().parent
HOME=HERE.parent
SINGLE=instructions(AUDIT,'audit')+"\n\n"+instructions(PROGRAM,'program')+"""
For this single-call session return both objects in one outer JSON dictionary with keys
"assessment" (the first requested schema) and "program" (the second requested schema).
There are no later turns or retries for scientific or validation errors."""


def frozen():
    item=load(HERE/'frozen_agent.json')
    if item['components']!=components() or item['entry']!=filehash(HOME/'project.py'):
        raise ValueError('Frozen agent changed')
    return item


def plan(home=HOME):
    ref=frozen()
    return {"time":now(),"agent":digest(ref),"model":ref['model'],
            "scripts":{file.name:filehash(file) for file in [HERE/"baseline.py",Path(__file__)]},
            "full_run":ref['reference_run'],"one_call":digest(SINGLE),
            "input":"Same task, three documents including a profile, no target points. No run memories.",
            "arms":["static translator plus literal rules","one combined model response","first complete unattended agent"],
            "primary":"Report MAE per series and highest absolute error vs a_main, no mixing units. A failed attempt has no numerical score.",
            "audit":"One uncontested issue from human reading of original documents. Require explicit conflict and both direct lines. Count claims about underdetermined wording separately.",
            "exposure":"The full arm predates this protocol and guided development. The other two are prospective. Do not claim a clean held-out test.",
            "cost":"All model receipts. Compare point estimates only. The full run includes the written report and diagnostics.",
            "rules":"Same executor and seed from question. One combined generation, no semantic retry. Baselines need valid primary curves, sensitivity optional. No changes after comparison."}


def run_arm(base,data,docs,job,arm,pre):
    rec=Record(base/arm,create=True)
    rec.emit("control",arm=arm,protocol=digest(pre))
    rec.seal("job.json",{"task":job,"resources":manifest(docs)},"intake")
    begin=time.monotonic()
    try:
        if arm=="static":
            assessment,program=fixed(docs)
        elif arm=="single":
            reply=Live(rec,model=pre["model"],limit=1).ask(SINGLE,{"task":job,"materials":docs,
                                 "output_contract":OUTPUT},"combined",5200)
            assessment,program=reply["assessment"],reply["program"]
        else:raise ValueError("Unknown arm")
        rec.seal("assessment.json",assessment,"resolved")
        rec.seal("proposal.json",program,"proposed")
        try:
            structure(assessment,docs,True)
        except (KeyError,ValueError,TypeError) as err:
            rec.emit("audit_format_issue",error=str(err))
        lock(rec,job,docs,assessment,program,complete=False)
        run(rec,data)
        score(rec,data)
        rec.emit("finished",seconds=round(time.monotonic()-begin,3))
    except Exception as err:
        rec.emit("failed",error=type(err).__name__,detail=str(err)[:280],seconds=round(time.monotonic()-begin,3))
        traceback.print_exc()
    registered(rec)
    check_calls(rec,required=True)
    return rec.head


def compare(data,out):
    current=plan()
    ref=HOME/'runs'/'integrated'
    verify(ref,current["full_run"])
    out=Path(out)
    out.mkdir(exist_ok=False,parents=True)
    save(out/"protocol.json",current)
    print("Protocol digest",digest(current),flush=True)
    docs=packet(data)
    job=task()
    if {"task":job,"resources":manifest(docs)}!=load(ref/"job.json"):
        raise ValueError("Asymmetric source exposure")
    results={"integrated":current["full_run"]}
    for arm in ["static","single"]:
        results[arm]=run_arm(out,data,docs,job,arm,current)
    save(out/'heads.json',results)
    print("Both controls closed",flush=True)


if __name__=='__main__':compare(sys.argv[1],sys.argv[2])


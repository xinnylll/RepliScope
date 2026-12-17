"""Offline, read-only verification. A ledger is tamper-evident relative to a trusted head."""
import csv
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from .record import Record, load, digest, filehash, canonical, SYSTEM
from .materials import packet, manifest, CATALOG, raw, task, SOURCE
from .discovery import AUDIT, DECIDE
from .review import REVIEW, slice_plot
from .spec import SETTLE, PROGRAM, OUTPUT
from .pipeline import guidance, instructions, structure
from .compute import validate
from .execute import assert_locked, calculate
from .benchmark import compare, targets, random_reference, BOOK_SHA
from .writing import validate_text

PRE={"select":DECIDE,"audit":AUDIT,"referee":REVIEW,"resolution":SETTLE,"program":PROGRAM}
PRE["preflight_revision"]=PROGRAM+"""
The last program failed preflight. Rewrite the complete program, addressing the check without
altering valid primary formulas. Review the distinct interpretations of every compound operation
in the source; only include defensible variants. Give each expression an unambiguous short label.
Record the revision in decisions. No score or reference points are available."""
RESULTS={"discovered":"audit","reviewed":"referee","resolved":"resolution",
         "proposed":"program","prelock_revision":"preflight_revision",
         "written":"write","edited":"editor"}


def require(ok,message):
    if not ok: raise ValueError(message)


def registered(rec,head=None):
    require(rec.events,"Missing event log")
    if head: require(rec.head==head,"Unexpected terminal event")
    files=[x['path'] for x in rec.events if 'path' in x]
    require(len(set(files))==len(files),"Duplicate registered file")
    for name in files:
        require((rec.root/name).resolve().is_relative_to(rec.root.resolve()),"Unsafe file path")
    rec.check()
    for a,b in zip(rec.events,rec.events[1:]):
        require(a["at"]<=b["at"],"Non-monotonic event times")
    return files


def check_calls(rec,required=False):
    """Reconcile each response with its request digest. Check local exact payloads if present."""
    calls={}
    linked={}
    receipts=set()
    private=0
    for e in rec.events:
        kind=e["action"]
        if kind=="send":
            n=e["call"]
            require(n==f"{len(calls)+1:02d}" and e['system']==SYSTEM,"Unrecognized call stream")
            calls[n]=e
            file=rec.root/"private"/(n+".json")
            if file.exists() or required:
                payload=load(file)
                require(digest(payload)==e["request"],"Request body changed")
                user=payload["messages"][1]["content"]
                prefix=e["task"]+"\n\n"
                require(user.startswith(prefix),"Request instruction changed")
                obj=json.loads(user[len(prefix):])
                require(sorted(obj)==e['fields'] and digest(body(e,obj))==e['request'],"Payload schema drift")
                private+=1
        if kind=="receive":
            n=Path(e['path']).stem
            require(n in calls and n not in linked,"Orphan or duplicate response")
            reply=load(rec.root/e["path"])
            require(reply['request']==calls[n]["request"],"Request/response mismatch")
            require(reply.get('id') and reply['id'] not in receipts and reply['model'],"Duplicate or empty receipt")
            receipts.add(reply['id'])
            linked[n]=reply
        if kind=="request_error":
            require(e['call'] in calls,"Unexpected provider error")
    failed={e["call"] for e in rec.events if e['action']=='request_error'}
    require(set(calls)==set(linked)|failed,"Incomplete API trail")
    return calls,linked,private


def body(e,content):
    return {"model":e["model"],"temperature":0,"enable_thinking":False,"max_tokens":e["max_tokens"],
            "response_format":{"type":"json_object"},"messages":[
                {"role":"system","content":e["system"]},
                {"role":"user","content":e["task"]+"\n\n"+canonical(content).decode()}]}


def restore(rec,docs,calls,replies):
    """Rebuild every pre-benchmark request from primary materials and prior LLM outputs."""
    job=load(rec.root/"job.json")
    require(manifest(docs)==job["resources"] and job["task"]==task(job["task"]["question"]),
            "Material or task mismatch")
    q=job["task"]
    opened={}
    last={}
    n=0
    previous=None
    error=feedback=None
    slices=slice_plot(docs["implementation"])
    for e in rec.events:
        a=e["action"]
        if a=="benchmark_access":break
        if a=="read":
            k=e['label']
            require(k in last['select']['ids'] and e['content_hash']==digest(docs[k]),"Unrequested read")
            opened[k]=docs[k]
        if a=="receive":
            num=Path(e['path']).stem
            key=calls[num]['label']
            try:
                last[key]=json.loads(replies[num]["text"])
            except json.JSONDecodeError:
                continue
        if a=="structure_error":
            res=last[e["label"]]
            require(digest(res)==e["response"],"Wrong failed response")
            try:
                structure(res,docs,e["label"]=="resolution")
            except (ValueError,TypeError,KeyError) as issue:
                require(str(issue)==e["error"],"Different structure error")
                feedback=guidance(issue,docs)
            else: raise ValueError("Unnecessary schema retry")
        if a=="preflight_failure":
            require(e["proposal"]==digest(previous),"Changed failing program")
            try:
                validate(previous,OUTPUT,docs)
            except (ValueError,TypeError,KeyError) as issue:
                require(str(issue)==e["error"],"Different preflight error")
                error=str(issue)
            else: raise ValueError("Unnecessary preflight retry")
        if a in ("proposed","prelock_revision"):
            previous=load(rec.root/e['path'])
        if a!="send":continue
        key=e["label"]
        require(key in PRE and e["task"] in (PRE[key],instructions(PRE[key],key)),"Unrecognized pre-target instruction")
        data={"task":q,"materials":docs}
        if key=="select":data={"task":q,"catalog":CATALOG,"opened":opened}
        if key=="audit": data["materials"]=opened
        if key=="referee":data.update(plot_traces=slices,draft=last["audit"])
        if key=="resolution":data.update(plot_traces=slices,review_notes=last["referee"])
        if key in ("program","preflight_revision"):
            data.update(assessment=last["resolution"],output_contract=OUTPUT)
        if key=="preflight_revision":data.update(previous=previous,check=error)
        if feedback:data["format_feedback"]=feedback
        require(digest(body(e,data))==e["request"],"Cannot reconstruct pre-target call "+e["call"])
        feedback=None
        n+=1
    return n


def csv_matches(path,rows):
    with path.open(encoding="utf-8",newline='') as f: actual=list(csv.DictReader(f))
    expected=[{k:"" if v is None else str(v) for k,v in row.items()} for row in rows]
    require(actual==expected,"CSV differs from JSON: "+path.name)


def linkage(rec,calls,replies):
    last={}
    candidate=None
    for e in rec.events:
        action=e['action']
        if action=="receive":
            num=Path(e['path']).stem
            last[calls[num]['label']]=replies[num]['text']
        label=RESULTS.get(action)
        if e.get('path')=='tool_choice.json':label="diagnostic_choice"
        if label:
            require(load(rec.root/e["path"])==json.loads(last[label]),"Stored output differs from model: "+label)
        if action in ("proposed","prelock_revision"):candidate=load(rec.root/e['path'])
        if action=="validated":require(candidate==load(rec.root/e["path"]),"Unattributed program change")
    return candidate

def replay(rec,docs,folder,plan,est,comp,diag):
    validate(plan['plan'],OUTPUT,docs,complete=plan["complete"])
    print("Replaying all locked series and interval endpoints from the pinned records ...",flush=True)
    new=calculate(raw(folder),plan['plan'],plan['seed'])
    require(digest(new)==digest(est),"Numerical replay differs, check dependency versions")
    detail,summary=compare(new["points"],targets(folder))
    require({"points":detail,"summary":summary}==comp,"Reference or summary differs")
    if "coverage" in diag:
        # The diagnostic writes a table. Reconstruct the pre-diagnostic state in a disposable
        # directory, so offline verification never overwrites or appends to the original run.
        with TemporaryDirectory() as d:
            temp=Path(d)
            with (temp/"events.jsonl").open("wb") as f:
                for e in rec.events:
                    if e.get("path")=="draw_check.csv":break
                    f.write(canonical(e)+b"\n")
                    if 'path' in e:
                        dest=temp/e["path"]
                        dest.parent.mkdir(parents=True,exist_ok=True)
                        shutil.copyfile(rec.root/e["path"],dest)
            check=random_reference(Record(temp),folder,diag["id"],diag["repeats"])
            require(digest(check)==digest(diag),"Random-reference replay differs")


def verify(directory,head=None,data=None,require_private=False):
    rec=Record(directory)
    files=registered(rec,head)
    stages=["start","intake","discovered","reviewed","resolved","proposed","validated",
            "locked","execute","computed","benchmark_access","compared","diagnosed","written","edited","report"]
    actions=[e["action"] for e in rec.events]
    require([a for a in actions if a in stages]==stages and actions[-1]=="report","Incomplete or disordered run")
    require(rec.events[0]["inputs"]==SOURCE,"Wrong sources")
    for name,sha in rec.events[0]["components"].items():
        require(filehash(Path(__file__).with_name(name))==sha,"Changed component "+name)
    for e in rec.events:
        if e["action"]=="extension":
            name={"review":"review","specification":"spec","preflight":"lock","writing":"writing","editor":"editor"}[e["label"]]
            require(filehash(Path(__file__).with_name(name+".py"))==e["component"],"Changed stage "+name)
    require(rec.events[-1]["renderer"]==filehash(Path(__file__).with_name("report.py")),"Changed renderer")
    calls,replies,private=check_calls(rec,require_private)
    plan=assert_locked(rec)
    require(plan["plan"]==linkage(rec,calls,replies) and plan["task"]==load(rec.root/"job.json")["task"],
            "Plan does not match the agent's last program")
    require(plan["seed"]==int(digest(plan["task"])[:8],16),"Seed differs")
    require(rec.events[actions.index("execute")]["plan_hash"]==digest(plan),"Plan was swapped")
    b=rec.events[actions.index("benchmark_access")]
    require(b["object_sha256"]==BOOK_SHA and b["sheet"]=="a_main" and
            b["component"]==filehash(Path(__file__).with_name("benchmark.py")),"Reference adapter changed")
    for i,e in enumerate(rec.events):
        if e["action"]=="send":
            key=e["label"]
            if i<actions.index("locked"):
                require(key in PRE and e["task"] in (PRE[key],instructions(PRE[key],key)),"Unknown input instruction")
            else:
                require(i>actions.index("compared") and key in ("diagnostic_choice","write","editor"),"Improper live call")
    est=load(rec.root/"estimates.json")
    comp=load(rec.root/"comparison.json")
    diag=load(rec.root/"diagnostics.json")
    validate_text(load(rec.root/"editor.json")["revised"])
    csv_matches(rec.root/"estimates.csv",est["points"])
    csv_matches(rec.root/"point_errors.csv",comp["points"])
    csv_matches(rec.root/"series_errors.csv",comp["summary"])
    if "coverage" in diag:csv_matches(rec.root/"draw_check.csv",diag["points"])
    reference={}
    for p in comp['points']:reference.setdefault(p['team'],{})[p['metric']]=p['source']
    detail,summary=compare(est["points"],reference)
    require(detail==comp["points"] and summary==comp["summary"],"Recalculated point errors differ")
    print(f"PASS  {len(rec.events)} events, {len(files)} files, {len(replies)} responses, {private} local request bodies")
    print("PASS  model output -> locked program -> computed points -> comparison -> report")
    if data:
        docs=packet(data)
        count=restore(rec,docs,calls,replies)
        print("PASS ",count,"pre-target request digests reconstructed from the primary inputs and responses")
        replay(rec,docs,data,plan,est,comp,diag)
        print("PASS  exact offline replay including benchmark and any diagnostic")
    else:print("No external data used. Add --data for independent request and numerical reconstruction.")
    print("Head ",rec.head)
    return rec.head


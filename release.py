"""Distribution CLI v2. The frozen experiment modules remain byte-for-byte unchanged.

An optional compatibility pass handles a redundant null check after the frozen validator
exhausts its attempts. All model messages, receipts, raw programs and failures survive.
"""
import argparse
import ast
import copy
from pathlib import Path
import shutil
import numpy as np
from scope.record import Record,load,save,filehash,digest
from scope.materials import manifest,packet,raw,COLUMNS,QUESTION
from scope.compute import Expression,Runtime,validate
from scope.pipeline import start_new,Structured,components
from scope.spec import OUTPUT
from scope.lock import lock
from scope.execute import run,assert_locked
from scope.benchmark import score,diagnose,compare
from scope.writing import compose
from scope.editor import copyedit
from scope.report import render
from scope.publication import publish,build
from scope.verify import (registered,check_calls,linkage,restore,replay,require,
                          csv_matches,verify,PRE)
from scope.benchmark import BOOK_SHA


def lower(program,arr):
    """Prove each replacement on the complete input. No statistic or source rule is inferred."""
    if not isinstance(program["filter"],str): raise ValueError("Expected a predicate")
    fields={}
    class Simplify(ast.NodeTransformer):
        def visit_Compare(self,node):
            if (len(node.ops)==1 and isinstance(node.ops[0],ast.NotEq)
                and isinstance(node.left,ast.Name) and node.left.id in COLUMNS
                and isinstance(node.comparators[0],ast.Constant) and node.comparators[0].value is None):
                field=node.left.id
                x=arr[:,COLUMNS.index(field)]
                require(len(x)>0 and x.dtype.kind in 'iuf' and bool(np.isfinite(x).all()),"No proof for missing values")
                same=int(np.count_nonzero(np.not_equal(x,None)))
                require(same==len(x),"The predicate is not a tautology on this input")
                fields[field]={"rows":len(x),"dtype":str(x.dtype),"finite":len(x),"predicate_true":same}
                return ast.copy_location(ast.Constant(value=True),node)
            return self.generic_visit(node)
    candidate=copy.deepcopy(program)
    parsed=ast.parse(program['filter'],mode='eval')
    reduced=Simplify().visit(parsed)
    require(fields,"Unsupported predicate. No equivalence proof.")
    candidate['filter']=ast.unparse(reduced.body)
    expr=Expression(candidate['filter'])
    selection=np.asarray(Runtime(arr,0).apply(expr,arr))
    require(selection.dtype.kind=='b' and selection.shape in ((),(len(arr),)),"Predicate type or shape changed")
    mask=np.broadcast_to(selection,(len(arr),))
    import hashlib
    proof={"raw_sha256":digest(program),"compiled_sha256":digest(candidate),
           "from":program["filter"],"to":candidate["filter"],"witnesses":fields,
           "selected":int(mask.sum()),"mask_sha256":hashlib.sha256(mask.tobytes()).hexdigest(),
           "rule":"Only AST predicates COLUMN != None proven true for every element may become True. Keep all other syntax and every series.",
           "compiler":filehash(__file__)}
    return candidate,proof


def stopped(rec):
    require(rec.events[-1]['action']=='preflight_failure' and
            not any(e['action'] in ('benchmark_access','locked','execute','computed') for e in rec.events),
            "Only a pre-lock validation failure can be recovered")
    require(rec.events[0]["components"]==components(),"Different frozen runtime")
    require(rec.events[-1]['error']=="Unsupported operation None","Unrecognized failure. Stopping before lock.")


def restore_parent(source,dest):
    source=Record(source)
    files=registered(source)
    stopped(source)
    check_calls(source)
    dest.mkdir(exist_ok=False)
    for name in files+["events.jsonl"]:
        p=dest/name
        p.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source.root/name,p)
    for e in source.events:
        if e["action"]!="send":continue
        file=source.root/"private"/(e["call"]+".json")
        if file.is_file():
            (dest/"private").mkdir(exist_ok=True)
            shutil.copyfile(file,dest/"private"/file.name)
    rec=Record(dest)
    require(rec.head==source.head,"Parent copy drift")
    return rec


def resume(rec,data):
    stopped(rec)
    registered(rec)
    calls,replies,_=check_calls(rec)
    docs=packet(data)
    restore(rec,docs,calls,replies)
    proposal=linkage(rec,calls,replies)
    meta=load(rec.root/'job.json')
    require(components()==rec.events[0]['components'] and manifest(docs)==meta["resources"],"Evidence drift")
    plan,proof=lower(proposal,raw(data))
    validate(plan,OUTPUT,docs)
    live=Structured(rec,model=calls["01"]["model"],limit=24)
    rec.emit("compatibility",parent=rec.head,version=2,component=filehash(__file__),
             reason="Pre-lock syntax compatibility. Verify a redundant predicate on every input row. No estimate or score has been read.")
    rec.seal("equivalence.json",proof,"verified_predicate")
    rec.seal("compiled.json",plan,"compiled")
    lock(rec,meta["task"],docs,load(rec.root/"assessment.json"),plan)
    run(rec,data)
    score(rec,data)
    diagnose(rec,live,data)
    compose(rec,live)
    copyedit(rec,live)
    render(rec)


def check(source,data=None,private=False):
    rec=Record(source)
    registered(rec)
    actions=[e["action"] for e in rec.events]
    if "compatibility" not in actions:return verify(source,None,data,private)
    stages=["start","intake","discovered","reviewed","resolved","proposed","compatibility",
            "verified_predicate","compiled","locked","execute","computed","benchmark_access",
            "compared","diagnosed","written","edited","report"]
    require([a for a in actions if a in stages]==stages and actions[-1]=='report',"Stage order")
    require(rec.events[0]["components"]==components(),"Runtime drift")
    calls,replies,count=check_calls(rec,private)
    candidate=linkage(rec,calls,replies)
    plan=assert_locked(rec)
    proof=load(rec.root/'equivalence.json')
    compiled=load(rec.root/'compiled.json')
    e=rec.events[actions.index("compatibility")]
    require(e['previous']==e['parent'] and e['component']==proof['compiler']==filehash(__file__),"Wrong compiler")
    require(rec.events[actions.index('compatibility')-1]['action']=='preflight_failure',"No recorded failure")
    require(candidate["filter"]==proof["from"] and {**candidate,"filter":proof["to"]}==compiled==plan['plan'],
            "Unexplained program change")
    require(digest(candidate)==proof['raw_sha256'] and digest(compiled)==proof['compiled_sha256'],"Predicate digests")
    require(rec.events[actions.index("benchmark_access")]["object_sha256"]==BOOK_SHA,"Workbook mismatch")
    require(plan["seed"]==int(digest(plan["task"])[:8],16),"Seed drift")
    require(rec.events[actions.index('execute')]["plan_hash"]==digest(plan),"Execution drift")
    for i,ev in enumerate(rec.events):
        if ev["action"]=='send':
            if i<actions.index('locked'):
                require(ev["label"] in PRE,"Unknown request")
            else:require(i>actions.index("compared") and ev["label"] in ("diagnostic_choice","write","editor"),"Untimely call")
    est=load(rec.root/"estimates.json")
    comp=load(rec.root/"comparison.json")
    diag=load(rec.root/"diagnostics.json")
    truth={}
    for p in comp["points"]:truth.setdefault(p["team"],{})[p["metric"]]=p["source"]
    require(compare(est["points"],truth)==(comp['points'],comp['summary']),"Errors differ")
    for file,rows in (("estimates",est["points"]),("point_errors",comp["points"]),("series_errors",comp["summary"])):
        csv_matches(rec.root/(file+".csv"),rows)
    if 'coverage' in diag:csv_matches(rec.root/"draw_check.csv",diag["points"])
    if data:
        docs=packet(data)
        restore(rec,docs,calls,replies)
        require(lower(candidate,raw(data))==(compiled,proof),"Predicate witness does not replay")
        replay(rec,docs,data,plan,est,comp,diag)
    print(f"PASS  v2 evidence, {len(replies)} provider responses, {count} private bodies")
    print("Head ",rec.head)
    return rec.head


def main():
    p=argparse.ArgumentParser(description="RepliScope | Auditable Fig. 2a reproduction")
    p.add_argument("--data",type=Path,help="Pinned data folder. Live runs default to cache/")
    p.add_argument("--out",type=Path,help="New directory. Must not already exist.")
    p.add_argument("--question",default=QUESTION)
    p.add_argument("--model")
    p.add_argument("--parent",help="Prior evidence directory for a revision")
    p.add_argument("--reason",help="Reason for the revision")
    p.add_argument("--verify",type=Path,help="Offline check of an evidence directory. Add --data for full replay.")
    p.add_argument("--recover",type=Path,help="Copy and continue a pre-lock failure without new planning calls")
    a=p.parse_args()
    if a.verify:
        check(a.verify,a.data)
        return
    if not a.out:p.error("--out is required for a live run")
    if a.recover and (a.parent or a.reason or a.model or a.question!=QUESTION):
        p.error("Recovery preserves the failed run's task, model and lineage")
    data=a.data or Path("cache")
    a.out.mkdir(exist_ok=False,parents=True)
    evidence=a.out/"evidence"
    out=a.out/"report"
    if a.recover:
        rec=restore_parent(a.recover,evidence)
    else:
        try:
            start_new(evidence,data,a.question,a.model,a.parent,a.reason)
        except ValueError as err:
            if str(err)!="Unsupported operation None":raise
            rec=Record(evidence)
        else:
            publish(evidence,out)
            return
    resume(rec,data)
    check(evidence)
    out.mkdir(exist_ok=False)
    pdf=out/"RepliScope-Fig2a.pdf"
    facts=build(rec,pdf)
    save(out/"publication.json",{**facts,"pdf_sha256":filehash(pdf),
                 "renderer":filehash(Path(__file__).parent/"scope"/"publication.py"),
                 "edition":"derived table checks","compatibility":filehash(rec.root/"equivalence.json")})
    print("Verified report:",pdf)


if __name__=="__main__":main()


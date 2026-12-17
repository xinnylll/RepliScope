"""Single-command runtime with separate, paginated publication.

The study modules in scope/ stay pinned. This wrapper uses the same scientific stages, stops
the agent at its editorial receipt, then publishes directly from signed record contents.
No legacy fixed-height draft is required for a new run.
"""
from pathlib import Path
from scope.record import Record,load,filehash,digest
from scope.pipeline import components,versions
from providers import agent_for,verify_transport
from scope.materials import packet,manifest,raw,task,SOURCE
from scope.discovery import discover
from scope.review import review
from scope.spec import settle,propose,OUTPUT
from scope.lock import calibrate,lock
from scope.compute import validate
from scope.execute import run,assert_locked
from scope.benchmark import score,diagnose,compare,BOOK_SHA
from scope.writing import compose,validate_text
from scope.editor import copyedit
from scope.verify import registered,check_calls,linkage,restore,replay,require,csv_matches,PRE
from release import lower,stopped,restore_parent,check as historical
from publish_live import emit


def runtime(archived=False):
    root = Path(__file__).resolve().parent
    paths = {name: root / name for name in ("run.py", "live.py", "release.py", "publish_live.py")}
    if archived:
        paths["live.py"] = root / "history" / "live_v1.py.txt"
    else:
        paths["providers.py"] = root / "providers.py"
    return {name: filehash(path) for name, path in paths.items()}


def live_run(args,evidence):
    docs=packet(args.data)
    if args.recover:
        rec=restore_parent(args.recover,evidence)
        job=load(rec.root/"job.json")['task']
        agent=agent_for(rec,model=next(e['model'] for e in rec.events if e['action']=='send'),limit=24)
        resolved=load(rec.root/'assessment.json')
        plan=None
    else:
        parent=None
        if args.parent:
            old=Record(args.parent)
            registered(old)
            require(args.reason and args.reason.strip(),"Missing reason")
            parent={"head":old.head,"reason":args.reason,"run":old.root.name}
        rec=Record(evidence,create=True)
        rec.emit("start",inputs=SOURCE,components=components(),versions=versions(),parent=parent,distribution=runtime())
        job=task(args.question)
        agent=agent_for(rec,model=args.model,limit=24)
        first=discover(rec,agent,job,docs)
        notes=review(rec,agent,job,docs,first)
        resolved=settle(rec,agent,job,docs,notes)
        proposal=propose(rec,agent,job,docs,resolved)
        try:plan=calibrate(rec,agent,job,docs,resolved,proposal)
        except ValueError as err:
            if str(err)!="Unsupported operation None":raise
            plan=None
    if plan is None:
        stopped(rec)
        calls,replies,_=check_calls(rec)
        restore(rec,docs,calls,replies)
        proposal=linkage(rec,calls,replies)
        plan,proof=lower(proposal,raw(args.data))
        validate(plan,OUTPUT,docs)
        rec.emit("compatibility",parent=rec.head,version=2,component=filehash(Path(__file__).with_name("release.py")),
                 distribution=runtime(),reason="Only an elementwise identity proved on every input row may be simplified.")
        rec.seal("equivalence.json",proof,"verified_predicate")
        rec.seal("compiled.json",plan,"compiled")
    require(components()==rec.events[0]["components"],"Runtime changed")
    require(manifest(docs)==load(rec.root/'job.json')['resources'],"Inputs changed")
    lock(rec,job,docs,resolved,plan)
    run(rec,args.data)
    score(rec,args.data)
    diagnose(rec,agent,args.data)
    compose(rec,agent)
    copyedit(rec,agent)
    return rec


def check(source,data=None,private=False):
    rec=Record(source)
    registered(rec)
    actions=[e["action"] for e in rec.events]
    if actions[-1]=='report':return historical(source,data,private)
    converted="compatibility" in actions
    stages=['start','intake','discovered','reviewed','resolved','proposed']
    stages+=['compatibility','verified_predicate','compiled'] if converted else ['validated']
    stages+=['locked','execute','computed','benchmark_access','compared','diagnosed','written','edited']
    require([a for a in actions if a in stages]==stages and actions[-1]=='edited',"Incomplete live sequence")
    require(rec.events[0]["components"]==components() and rec.events[0]["inputs"]==SOURCE,"Frozen components changed")
    for e in rec.events:
        if 'distribution' in e:
            original = "providers.py" not in e["distribution"]
            require(e["distribution"]==runtime(archived=original),"CLI components changed")
    calls,replies,private_count=check_calls(rec,private)
    verify_transport(rec,calls)
    program=linkage(rec,calls,replies)
    plan=assert_locked(rec)
    require(plan['task']==load(rec.root/'job.json')['task'] and plan['seed']==int(digest(plan['task'])[:8],16),"Specification drift")
    if converted:
        proof=load(rec.root/'equivalence.json')
        r=rec.events[actions.index('compatibility')]
        require(r["parent"]==r["previous"] and r['component']==proof['compiler']==runtime()['release.py'],"Compiler changed")
        require(proof['raw_sha256']==digest(program) and proof['from']==program['filter'] and
                proof['compiled_sha256']==digest(plan['plan']) and
                {**program,'filter':proof['to']}==plan['plan']==load(rec.root/'compiled.json'),"Unattributed edit")
        if data:require(lower(program,raw(data))==(plan['plan'],proof),"Predicate witness drift")
    else:require(plan['plan']==program,"Unexpected change to submitted program")
    require(rec.events[actions.index('execute')]['plan_hash']==digest(plan),"Execution signature")
    require(rec.events[actions.index('benchmark_access')]['object_sha256']==BOOK_SHA,"Unexpected workbook")
    for i,e in enumerate(rec.events):
        if e["action"]=="send":
            if i<actions.index("locked"):require(e['label'] in PRE,"Unknown pre-lock call")
            else:require(i>actions.index("compared") and e['label'] in ("diagnostic_choice","write","editor"),"Untimely request")
    est=load(rec.root/'estimates.json')
    comp=load(rec.root/'comparison.json')
    diag=load(rec.root/'diagnostics.json')
    validate_text(load(rec.root/'editor.json')['revised'])
    refs={}
    for p in comp['points']:refs.setdefault(p['team'],{})[p['metric']]=p['source']
    require(compare(est['points'],refs)==(comp['points'],comp['summary']),"Error summary drift")
    for file,rows in (("estimates",est["points"]),("point_errors",comp["points"]),("series_errors",comp["summary"])):
        csv_matches(rec.root/(file+".csv"),rows)
    if 'coverage' in diag:csv_matches(rec.root/"draw_check.csv",diag["points"])
    if data:
        docs=packet(data)
        n=restore(rec,docs,calls,replies)
        print("PASS ",n,"pre-target requests reconstructed",flush=True)
        replay(rec,docs,data,plan,est,comp,diag)
    print(f"PASS  {len(replies)} provider receipts, {private_count} private bodies, plan and errors")
    print("Head ",rec.head)
    return rec.head


def finish(rec,out):
    check(rec.root)
    return emit(rec,out)


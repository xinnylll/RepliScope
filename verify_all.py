"""Verify the packaged study without provider access. Run from the project directory."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import hashlib
import sys
from scope.record import Record,load,digest,filehash,save
from scope.verify import verify,registered,check_calls,linkage,require,csv_matches,body
from scope.materials import task,packet,manifest,raw
from scope.pipeline import structure,guidance,instructions
from scope.discovery import AUDIT
from scope.review import REVIEW,slice_plot
from scope.spec import SETTLE
from scope.benchmark import compare,targets
from scope.execute import assert_locked,calculate
from scope.publication import build as build_report
from evaluation.controls import frozen,SINGLE
from evaluation.baseline import fixed,analyze
from evaluation.grade import grade


def inspection(rec,docs,calls,replies):
    require(load(rec.root/'job.json')=={"task":task(),"resources":manifest(docs)},"Changed case")
    last={}
    feedback=None
    for e in rec.events:
        if e["action"]=="receive":
            n=Path(e["path"]).stem
            try:last[calls[n]["label"]]=json.loads(replies[n]["text"])
            except json.JSONDecodeError:continue
        if e["action"]=="structure_error":
            res=last[e['label']]
            try:structure(res,docs,e['label']=="resolution")
            except (ValueError,KeyError,TypeError) as err:
                require(str(err)==e["error"] and digest(res)==e['response'],"Incorrect retry")
                feedback=guidance(err,docs)
            else:raise ValueError("Unnecessary retry")
        if e["action"]!="send":continue
        label=e["label"]
        expected={"audit":AUDIT,"referee":REVIEW,"resolution":SETTLE}
        require(label in expected and e["task"]==instructions(expected[label],label),"Unapproved audit instruction")
        obj={"task":task(),"materials":docs}
        if label=="referee":obj.update(draft=last["audit"],plot_traces=slice_plot(docs["implementation"]))
        if label=="resolution":obj.update(review_notes=last["referee"],plot_traces=slice_plot(docs["implementation"]))
        if feedback:obj["format_feedback"]=feedback
        require(digest(body(e,obj))==e["request"],"Unexplained information in challenge prompt")
        feedback=None
    static=analyze(docs)[0]
    require(static==load(rec.root/"static.json"),"Static control drift")


def prior_attempts(private):
    previous=Record("runs/original")
    for name in ('confirmation','unattended','integrated'):
        rec=Record("runs/"+name)
        registered(rec)
        require(rec.events[0]["parent"]["head"]==previous.head,"Wrong parent head")
        if name!="integrated":
            require(not any(e["action"] in ('locked','benchmark_access') for e in rec.events),"Failed run crossed lock")
            calls,replies,_=check_calls(rec,private)
            linkage(rec,calls,replies)
            for key,sha in rec.events[0]['components'].items():
                file=Path('history')/(name+'_pipeline.py.txt') if key=='pipeline.py' else Path('scope')/key
                require(filehash(file)==sha,"Archived component changed")
        previous=rec
    print("PASS  version links and pre-lock failures")


def controls(data,private):
    base=Path("experiments/natural")
    pre=load(base/"protocol.json")
    heads=load(base/"heads.json")
    ref=Record("runs/integrated")
    require(pre['agent']==digest(frozen()) and pre['one_call']==digest(SINGLE) and
            heads["integrated"]==ref.head==pre["full_run"],"Natural protocol changed")
    for name,sha in pre["scripts"].items():
        require(filehash(Path("evaluation")/name)==sha,"Control component changed")
    docs=packet(data) if data else None
    for arm in ('static','single'):
        rec=Record(base/arm)
        registered(rec,heads[arm])
        calls,replies,_=check_calls(rec,private)
        actions=[e['action'] for e in rec.events]
        require(rec.events[0]['protocol']==digest(pre) and
                actions.index('locked')<actions.index('computed')<actions.index('benchmark_access')<actions.index('compared'),
                "Control chronology")
        locked=assert_locked(rec)
        job=load(rec.root/"job.json")
        require(job==load(ref.root/"job.json") and locked['seed']==load(ref.root/'lock.json')['seed'],
                "Question, inputs or seed changed")
        a=load(rec.root/'assessment.json')
        b=load(rec.root/'proposal.json')
        require(b==locked["plan"],"Changed control program")
        if arm=='single':
            e=calls["01"]
            require(len(calls)==1 and e['task']==SINGLE and e['model']==pre['model'],"One-call conditions")
            pair=json.loads(replies["01"]["text"])
            require(pair['assessment']==a and pair['program']==b,"One-shot result edited")
            if docs:
                from scope.spec import OUTPUT
                obj={"task":task(),"materials":docs,"output_contract":OUTPUT}
                require(digest(body(e,obj))==e["request"],"One-shot prompt not reconstructed")
        else:
            require(not calls,"Unexpected model use")
            if docs:require(fixed(docs)==(a,b),"Rule control differs")
        est=load(rec.root/"estimates.json")
        comp=load(rec.root/"comparison.json")
        if data:
            print("Replaying the",arm,"point program ...",flush=True)
            require(digest(calculate(raw(data),b,locked["seed"]))==digest(est),"Control replay differs")
            truth=targets(data)
        else:
            truth={}
            for row in load(ref.root/'comparison.json')['points']:
                truth.setdefault(row['team'],{})[row['metric']]=row['source']
        points,summary=compare(est['points'],truth)
        require(comp=={"points":points,"summary":summary},"Control errors differ")
        for file,rows in (("estimates",est['points']),("point_errors",points),("series_errors",summary)):
            csv_matches(rec.root/(file+".csv"),rows)
    print("PASS  natural controls and all per-point comparisons")

def challenge(data,private,repeat=False):
    base=Path("experiments/wording" if repeat else "experiments/challenge")
    folder=Path("experiments/wording_responses" if repeat else "experiments/responses")
    results=Path("experiments/wording_results" if repeat else "experiments/results")
    reg=load(base/"registration.json")
    with TemporaryDirectory() as folder_tmp:
        tmp=Path(folder_tmp)
        grade(base,folder,tmp/"grade")
        for file in ("judgments.csv","summary.json"):
            require(filehash(tmp/"grade"/file)==filehash(results/file),"Grade drift")
        if data:
            from evaluation.cases import build
            build(tmp/("base" if repeat else "cases"),data,load(base/"answer_key.json")["seed"])
            if repeat:
                from evaluation.wording import create
                require(reg["parent"]==digest(load("experiments/challenge/registration.json")),"Sensitivity parent changed")
                create(tmp/"base",tmp/"cases",reg["shuffle_seed"])
            check=load(tmp/"cases"/"registration.json")
            for k in ("key_commitment","source_hashes","schedule","prior_controls"):
                require(check[k]==reg[k],"Failed to reconstruct "+k)
        count=0
        for name,sha in reg['schedule'].items():
            rec=Record(folder/name)
            calls,replies,_=check_calls(rec,private)
            count+=len(calls)
            if data:
                docs=load(tmp/"cases"/"inbox"/(name+".json"))
                require(digest(docs)==sha,"Challenge input differs")
                inspection(rec,docs,calls,replies)
            else:
                for e in calls.values():
                    key=e["label"]
                    require(e['task']==instructions({"audit":AUDIT,"referee":REVIEW,"resolution":SETTLE}[key],key),
                            "Unknown challenge prompt")
        print("PASS ",len(reg['schedule']),"cases,",count,"audit requests, grading and commitments")
        if data:print("PASS  all challenge requests reconstructed without private prompts")


def publication():
    base=Path("deliverables/fig2a")
    saved=load(base/"publication.json")
    require(saved["renderer"]==filehash("scope/publication.py") and
            saved["pdf_sha256"]==filehash(base/"RepliScope-Fig2a.pdf"),"Report drift")
    with TemporaryDirectory() as tmp:
        file=Path(tmp)/"replay.pdf"
        facts=build_report(Record("runs/integrated"),file)
        require(all(saved[k]==v for k,v in facts.items()),"Derived narrative evidence changed")
        if filehash(file)!=saved["pdf_sha256"]:
            from pypdf import PdfReader
            extract=lambda path:[p.extract_text() for p in PdfReader(path).pages]
            require(extract(file)==extract(base/"RepliScope-Fig2a.pdf"),"Publication text replay differs")
            print("PDF byte encoding differs on this machine. Extracted text matches.")
    print("PASS  publication facts and PDF reproduction")


def review_files(data):
    """Verify reviewer-facing artifacts independently of the scientific runs."""
    from design.study import make
    from pypdf import PdfReader
    root = Path("deliverables")
    with TemporaryDirectory() as folder:
        rebuilt = Path(folder) / "evaluation.pdf"
        make(rebuilt)
        published = root / "RepliScope-Experiments.pdf"
        if filehash(rebuilt) != filehash(published):
            def content(path):
                return [(p.extract_text(), [a.get_object()["/A"]["/URI"]
                         for a in p.get("/Annots", [])]) for p in PdfReader(path).pages]
            require(content(rebuilt) == content(published), "Evaluation text or links changed")
    if data:
        from design.collect import gather
        template = Path("design/reader.html").read_text(encoding="utf-8")
        payload = json.dumps(gather(data),ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
        recorded = (root / "RepliScope-Evidence.html").read_text(encoding="utf-8")
        require(template.replace('@@DATA@@', payload) == recorded, "Offline evidence guide changed")
    print("PASS  evaluation PDF" + (" and reconstructed evidence guide" if data else ""))


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--data",help="also reconstruct model input digests and rerun every numerical program")
    parser.add_argument("--private",action="store_true",help="also require the operator's unpublished local API request bodies")
    p=parser.parse_args()
    frozen()
    prior_attempts(p.private)
    for run in ("original","integrated"):
        verify("runs/"+run,None,p.data,p.private)
    publication()
    controls(p.data,p.private)
    challenge(p.data,p.private)
    challenge(p.data,p.private,True)
    installations(p.data,p.private)
    from evaluation.supplement import verify as verify_supplement
    from design.diagnostic import check as check_draws
    verify_supplement(p.data, p.private)
    for name in ("estimates.json", "comparison.json", "draw_check.csv"):
        require(filehash(Path("runs/integrated") / name) ==
                filehash(Path("runs/release/evidence") / name), "Run crosswalk changed: " + name)
    four = check_draws(cache=p.data)[4]
    print("PASS  original and release tables match. Four-author draws at or below source:",
          len(four["offsets"]), "of", len(four["values"]))
    review_files(p.data)
    print("PASS  complete study verification. No provider access.")


def installations(data,private):
    from release import stopped
    from live import check
    from publish_live import emit
    r=Record("runs/cli/evidence")
    registered(r)
    stopped(r)
    check_calls(r,private)
    for trial,report in [("recovered","checked"),("final_cli","report"),("release","report")]:
        path=Path("runs")/trial
        rec=Record(path/"evidence")
        if trial=="recovered":
            require(rec.events[:len(r.events)]==r.events,"Original failed record altered")
        else:
            old='recovered' if trial=='final_cli' else 'final_cli'
            require(rec.events[0]["parent"]["head"]==Record("runs/"+old+"/evidence").head,"CLI parent drift")
        check(rec.root,data,private)
        with TemporaryDirectory() as tmp:
            emit(rec,Path(tmp)/"report")
            for file in ("publication.json","RepliScope-Fig2a.pdf"):
                actual=path/report/file
                original=load(path/report/"publication.json")
                require(original['pdf_sha256']==filehash(path/report/"RepliScope-Fig2a.pdf"),"Changed live PDF")
                require(original['renderer']==filehash("publish_live.py"),"Changed live report builder")
                if file.endswith('json'):
                    expected=load(Path(tmp)/"report"/file)
                    require({k:v for k,v in expected.items() if k!='pdf_sha256'}==
                            {k:v for k,v in original.items() if k!='pdf_sha256'},"Changed report facts")
                elif filehash(actual)!=filehash(Path(tmp)/"report"/file):
                    from pypdf import PdfReader
                    extract=lambda p:[page.extract_text() for page in PdfReader(p).pages]
                    require(extract(actual)==extract(Path(tmp)/"report"/file),"CLI PDF content drift")
    print("PASS  compatibility evidence and live CLI publication")


if __name__=="__main__":main()


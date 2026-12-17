"""Post-experiment EN appendix, generated from the closed evidence and case-level judgments."""
from pathlib import Path
from datetime import datetime
import csv
import sys
from scope.layout import Page,L,R,B,INK,DIM,TEAL,RED,RULE,SOFT,CORAL,PALE,PAPER
from scope.record import load,digest,Record,filehash

ROOT=Path("experiments")
NAMES=["Rule program","First pass","Reviewed"]
ORDER=["static","first","reviewed"]
FAMILY={"stat":"Citation statistic","order":"Operation order","population":"Article eligibility","coverage":"Interval level"}


def summary(key='results'):
    report=load(ROOT/key/'summary.json')
    return [report["arms"][arm]['all'] for arm in ORDER]


def stats(name):
    r=Record(name)
    responses=[load(r.root/e['path']) for e in r.events if e['action']=='receive']
    comp=load(r.root/'comparison.json')
    sec=(datetime.fromisoformat(r.events[-1]['at'])-datetime.fromisoformat(r.events[0]['at'])).total_seconds()
    return {"calls":len(responses),"tokens":sum(q["usage"]["total_tokens"] for q in responses),
            "time":sec,"series":len(comp["summary"]),
            "mae":{v['metric']:v['mae'] for v in comp["summary"] if v['role']=="primary"},
            "all":{(p['team'],p['metric']):p['estimate'] for p in comp["points"] if p["role"]=="primary"}}


def matrix(p,top,head,body,cols,emphasis=(),step=25,fs=8.5):
    p.rect(L,top,B,23,SOFT)
    for j,(x,k) in enumerate(zip(cols,head)):
        p.txt(L+x,top+15,k,fs-.5,'VB',INK,"right" if j else "left")
    for i,row in enumerate(body):
        y=top+23+step*i
        for j,(x,v) in enumerate(zip(cols,row)):
            p.txt(L+x,y+step*.65,v,fs,'VB' if j==0 or j in emphasis else 'VS',TEAL if j in emphasis else INK,
                  "right" if j else "left")
        p.line(L,y+step,R,y+step)


def table_scores(p,start,met):
    head=['Audit','Located','False alarms','Exact cases','Matched pairs']
    body=[]
    for name,r in zip(NAMES,met):
        body.append([name,f"{r['grounded_hit']} / {r['positive']}",f"{r['false_alarm']} / {r['negative']}",
                     f"{r['exact']} / {r['n']}",f"{r['pairs_passed']} / {r['pairs']}"])
    matrix(p,start,head,body,[7,184,285,387,B-8],(3,))


def paper(p):
    slug="EVALUATION    /    FIG. 2a"
    p.begin("01    /    Original materials","What did the agent add?",
        "The three approaches received the same figure caption, notebook source and record profile. They used the same question, numerical executor, seed and comparison workbook.",slug)
    data=[stats(folder) for folder in ["experiments/natural/static","experiments/natural/single","runs/integrated"]]
    if not data[0]['all']==data[1]['all']==data[2]['all']:raise ValueError('Update interpretation before release')
    p.rect(L,191,B,69,SOFT)
    p.txt(L+12,214,"All three approaches computed the same 20 primary points.",11.5,'VB',TEAL)
    p.block(L+12,235,"The rule program also identified the citation discrepancy. On this panel, the additional model calls did not improve numerical accuracy.",B-24,253,9.7,13.5)
    p.head(L,293,"Numerical accuracy and cost")
    body=[]
    for title,r in zip(["Rule program","One model call","Full agent"],data):
        body.append([title,str(r['calls']),f"{r['tokens']:,}",str(r['series']),
                     f"{r['mae']['citations']:.3f}",f"{r['mae']['disruption']:.3f}"])
    matrix(p,309,["Approach","Calls","Tokens","Series","Citation MAE","Disruption MAE"],body,[7,147,210,272,380,B-8],(4,5))
    p.block(L,428,"Mean absolute error (MAE) uses citations per article and disruption percentile points. Series counts include variants. Provider token totals include prompts and completions. The full run also includes review, diagnostics and drafting.",B,466,8.8,12.7,'VS',DIM)
    p.head(L,499,"Did the system flag the citation rule?")
    matrix(p,515,["Approach","Explained difference","Status","Direct source IDs"],
           [["Rule program","Yes","Conflict","P05, C12L03"],["One model call","Yes","Agrees","P05, C12L03"],
            ["Full agent","Yes","Conflict","P05, C12L03"]],[7,256,352,B-8])
    p.block(L,637,"The caption specifies the median. The plotted variable uses the arithmetic mean. The one-call response explained this discrepancy but labeled the two sources as agreeing. The agent's initial pass made the same labeling error. Its referee corrected the status by tracing the plotted array to its assignment.",B,697,9.55,14)
    p.block(L,713,"The agent also flagged the order of the disruption calculation. The wording permits more than one reading, so we count only the citation issue as unambiguous. Model comments and their structured labels are both retained.",B,762,9.3,13.5)
    p.txt(L,776,"The real-source comparison is a development case. Its full-agent run preceded the two controls.",8.6,"VS",DIM,limit=B)


def cases(p):
    slug="EVALUATION    /    FIG. 2a"
    p.begin("02    /    Hidden cases","Can the system tell when sources agree?",
        "Ten matched pairs of synthetic documents test one change at a time. One member of each pair agrees. The other carries one discrepancy. The model never receives the case key.",slug)
    data=summary()
    p.head(L,205,"Results against the committed labels")
    table_scores(p,222,data)
    p.block(L,341,"Located counts conflicts with the required caption and code IDs in the same finding. A false alarm is any conflict in a clean case. An exact case allows no extra flags. A pair passes only when both cases pass. The first response and the reviewed response share the same initial call.",B,399,9.4,13.6)
    p.head(L,419,"Which pairs passed both checks?")
    rows=list(csv.DictReader((ROOT/"results/judgments.csv").open(encoding="utf8")))
    xx=[L+254,L+351,L+448]
    for x,key in zip(xx,NAMES):p.txt(x,443,key,8.2,'VB',DIM,'center')
    p.txt(L,443,"Pair      Tested rule",8.2,"VB",DIM)
    p.line(L,451,R,451)
    for i in range(1,11):
        y=451+(i-1)*20
        trial=[r for r in rows if int(r['pair'])==i]
        s=FAMILY[trial[0]['family']]+('  (paraphrase)' if i>=9 else '')
        p.txt(L+4,y+14,f"{i:02d}",8.3,"VS",DIM)
        p.txt(L+35,y+14,s,8.4,"VS",INK)
        for x,arm in zip(xx,ORDER):
            lo,hi=sorted((r for r in trial if r["arm"]==arm),key=lambda r:r['different'])
            for offset,tag,r in [(-17,"C",lo),(17,"D",hi)]:
                ok=r['exact']=='True'
                p.rect(x+offset-15,y+2,30,16,SOFT if ok else CORAL)
                p.txt(x+offset,y+13,tag+(' +' if ok else ' -'),7.9,'VB',TEAL if ok else RED,'center')
        p.line(L,y+20,R,y+20)
    p.block(L,671,"C is the consistent case and D the discrepant one. A plus marks an exact pass. A minus includes misses, absent direct evidence or surplus flags.",B,701,8.6,12.5,'VS',DIM)
    a,b,c=data
    p.block(L,723,f"Review reduced false alarms from {b['false_alarm']} to {c['false_alarm']} of ten clean cases. The fixed program still passed {a['exact']} of twenty cases, compared with {c['exact']} for the reviewed model. The model located both paraphrased conflicts that the rule program missed.",B,780,9.8,14.2)


def robustness(p):
    p.begin("03    /    Sensitivity and limits","Where review still failed",
       "Some initial flags cited the phrase about when a reference sample was drawn. We reran the same twenty cases with one sentence clarified. The agent, grading key and tests were held fixed.",
       "EVALUATION    /    FIG. 2a")
    p.head(L,205,"One wording change after the main test")
    p.block(L,230,"The original sentence could suggest a sequence in time. The revised sentence explicitly made all rows eligible for the reference sample, regardless of eligibility for the plotted groups. These are repeated observations of the same cases.",B,278,9.6,14)
    table_scores(p,292,summary("wording_results"))
    p.block(L,413,"Review removed all clean-case flags in this repeat. Provider variation and the wording change are confounded. Adding these cases to the first twenty would double-count the test set.",B,454,9,13,'VS',DIM)
    p.rect(L,469,B,96,CORAL)
    p.txt(L+12,490,"Two missed interval checks in both runs",11,'VB',RED)
    p.block(L+12,512,"Both conflicting packets described a central 95% interval. Their code used the 5th and 95th percentiles, which enclose 90% of the distribution. In the main batch the reviewer reported agreement in both cases. This is the same error direction in two settings.",B-24,555,9.4,13.5)
    p.head(L,598,"How to read the scores")
    p.block(L,622,"Machine scoring checks labels and locations. In pair 8, the first response flagged the required lines but its explanation said the bootstrap settings agreed. That case earns a localization hit only. In pair 3 the reviewed response located the order change and raised an additional interval flag, so it failed the exact criterion.",B,677,9.4,13.6)
    p.block(L,698,"The static parser was written for this notebook family. The challenge reuses its structure and was created by the developers. These examples cannot determine performance on new papers. No case was removed or replaced after scoring.",B,745,9.3,13.7)
    p.txt(L,772,"Protocol and scoring code     evaluation/PROTOCOL.md     /     evaluation/grade.py",8.1,"VB",TEAL,limit=B)


def history(p):
    p.begin("04    /    Execution record","What an independent reviewer can check",
       "This experiment separates model decisions from calculations. Every request has a digest, each response is recorded and the exact program is sealed before reference access.",
       "EVALUATION    /    FIG. 2a")
    p.head(L,203,"Development record")
    runs=["original","confirmation","unattended","integrated","cli/evidence"]
    titles=["Staged prototype","First integration","Identifier retry","Integrated run","Clean install"]
    details=["Completed in successive development steps","Stopped on an unknown source ID","Stopped on an invalid field comparison","First unattended completion, used in the study","Stopped on a redundant null comparison"]
    rows=[]
    for name,title,note in zip(runs,titles,details):
        rec=Record("runs/"+name)
        rows.append([title,str(sum(e["action"]=="receive" for e in rec.events)),note])
    matrix(p,220,["Attempt","Calls","Recorded outcome"],rows,[7,158,B-8],step=23,fs=8.2)
    p.block(L,378,"The model editor in the integrated run incorrectly described a rise between seven and eight authors. Its draft is preserved. The released report computes adjacent changes from the numerical ledger and shows the decrease from 40.24 to 38.99. The clean-install attempt occurred after the original comparison.",B,434,9.3,13.4)
    p.head(L,475,"Inspection cost")
    rows=[]
    for name,k in [("Primary batch","results"),("Wording repeat","wording_results")]:
        cost=load(ROOT/k/"summary.json")['cost'].values()
        rows.append([name,str(len(cost)),str(sum(r['responses'] for r in cost)),f"{sum(r['first'] for r in cost):,}",f"{sum(r['total'] for r in cost):,}"])
    matrix(p,493,["Session","Cases","All calls","First-pass tokens","Total tokens"],rows,[7,157,233,380,B-8])
    p.block(L,590,"Both batches use qwen3.8-flash at temperature zero. Total tokens include the first pass, review, resolution and any format retries. The real-source control uses one combined LLM call. The synthetic tests isolate the audit and share one first response per case.",B,645,9.4,13.7)
    p.head(L,675,"Reproduce the evidence")
    p.block(L,697,"Run python verify_all.py for the evidence chains, original point comparisons and challenge scores. Add --data cache to reconstruct the pre-comparison requests and rerun the numerical work from pinned inputs. No provider key is needed for verification.",B,746,9.4,13.8)
    p.txt(L,771,"The log is locally verifiable. It does not provide an independent timestamp or cryptographic provider attestation.",8,'VS',DIM,limit=B)


def acceptance(p):
    p.begin("05    /    Release checks","Can the run finish without intervention?",
        "After closing the original comparison we tested the command-line distribution in a separate Python environment. These checks preserve the original scores and include the failed attempts.",
        "EVALUATION    /    FIG. 2a")
    ref=stats('runs/integrated')
    out=[]
    for label,run in [("Recovered program","recovered"),("First export attempt","final_cli"),("Fresh release run","release")]:
        r=stats('runs/'+run+'/evidence')
        matches=sum(ref['all'][k]==v for k,v in r['all'].items())
        out.append([label,str(r['calls']),f"{matches} / {len(ref['all'])}",f"{r['mae']['citations']:.3f}",f"{r['mae']['disruption']:.3f}"])
    matrix(p,200,["Attempt","Calls","Same points","Citation MAE","Disruption MAE"],out,[7,170,257,371,B-8],(2,))
    p.block(L,322,"Same points compares full-precision primary values with the earlier integrated run. The recovered program reused seven calls from the stopped clean-install attempt. Its displayed count includes those receipts.",B,365,9.1,13.2,'VS',DIM)
    p.head(L,396,"Changes to the delivery software")
    p.block(L,420,"A model-generated filter compared a numeric field with None. The compatibility step verified the predicate on all 24,174,022 rows before replacing only that test with True. The original and compiled filters, row count and selection hash are preserved. No series formula changed.",B,476,9.6,14)
    p.block(L,497,"Long findings exceeded the old PDF layout. The recovered and first export attempts were republished offline from their recorded results. The fresh release run automatically flowed the evidence over multiple pages, from the initial question to the finished report.",B,547,9.6,14)
    p.head(L,574,"Where the model still needs checking")
    p.block(L,598,"During the first export attempt the model incorrectly claimed that NumPy choice samples without replacement by default. The installed function and its documentation confirm replacement. The execution code used replacement throughout. The fresh release run reported this correctly.",B,655,9.6,14)
    p.link(L,680,"NumPy reference for random.choice","https://numpy.org/doc/stable/reference/random/generated/numpy.random.choice.html",245)
    p.block(L,712,"In the fresh run the model flagged the citation mismatch, treated disruption wording as ambiguous and retained the full-population comparison. Reliability across other models, papers and datasets is unknown.",B,766,9.5,13.7)
    p.txt(L,779,"Fresh run record    "+Record('runs/release/evidence').head,8,'Courier',DIM,limit=B)


def make(path):
    p=Page(path,"RepliScope | Evaluation of an agent-assisted source audit",5)
    p.foot="RepliScope    /    Controlled comparison and counterfactual checks     •     Protocol "+digest(load(ROOT/"challenge/registration.json"))[:12]
    paper(p)
    cases(p)
    robustness(p)
    history(p)
    acceptance(p)
    p.done()


if __name__=='__main__':make(sys.argv[1])


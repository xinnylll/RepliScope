"""Post-experiment EN appendix, generated from the closed evidence and case-level judgments."""
from pathlib import Path
from datetime import datetime
from design.review import timeline, residual, models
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
        "All approaches used the same caption, notebook, data profile, executor and seed. The nine-call comparison below predates the twelve-call release run shown on page 4.",slug)
    data=[stats(folder) for folder in ["experiments/natural/static","experiments/natural/single","runs/integrated"]]
    if not data[0]['all']==data[1]['all']==data[2]['all']:raise ValueError('Update interpretation before release')
    p.rect(L,191,B,69,SOFT)
    p.txt(L+12,214,"All three approaches computed the same 20 primary points.",11.5,'VB',TEAL)
    p.block(L+12,235,"The rule program also found the citation discrepancy. The agent added a source-based interpretation and proposed alternative calculations before it could see any errors.",B-24,253,9.7,13.5)
    p.head(L,293,"Numerical accuracy and model usage")
    body=[]
    for title,r in zip(["Rule program","One model call","Full agent"],data):
        body.append([title,str(r['calls']),f"{r['tokens']:,}",str(r['series']),
                     f"{r['mae']['citations']:.3f}",f"{r['mae']['disruption']:.3f}"])
    matrix(p,309,["Approach","Calls","Tokens","Series","Citation MAE","Disruption MAE"],body,[7,147,210,272,380,B-8],(4,5))
    p.block(L,428,"Mean absolute error (MAE) uses citations per article and disruption percentile points. Series counts include variants. Provider token totals include prompts and completions. The full run also includes review, diagnostics and drafting.",B,466,8.8,12.7,'VS',DIM)
    p.head(L,499,"Who identified the citation conflict?")
    matrix(p,515,["Approach","Explained difference","Status","Direct source IDs"],
           [["Rule program","Yes","Conflict","P05, C12L03"],["One model call","Yes","Agrees","P05, C12L03"],
            ["Full agent","Yes","Conflict","P05, C12L03"]],[7,256,352,B-8])
    a,b,c=summary()
    p.block(L,634,"The developers knew the original result when they built the notebook-specific rules. "
            "An unfamiliar plotting pattern may require new rules. The agent read the original sources without "
            "an answer in the prompt. It traced the plotted mean to C12L03 and tested the caption's median (P05) "
            "as a separate calculation.",B,691,9.35,13.3)
    p.block(L,708,f"Rules passed {a['exact']}/20 hidden cases. The reviewed agent passed {c['exact']}/20. "
            f"The agent caught both paraphrased conflicts the rules missed. Review reduced false alarms "
            f"from {b['false_alarm']} to {c['false_alarm']} of ten clean cases. Both systems were developed on this notebook. "
            "Transfer to new papers remains untested.",B,761,9.35,13.3)
    p.txt(L,779,"Sources    evaluation/baseline.py    /    experiments/natural/protocol.json    /    runs/integrated/assessment.json",
          8.1,"VS",DIM,limit=B)


def cases(p):
    slug="EVALUATION    /    FIG. 2a"
    p.begin("02    /    Hidden cases","Can the system tell when sources agree?",
        "Ten matched pairs of synthetic documents test one change at a time. One member of each pair agrees. The other carries one discrepancy. The model never receives the case key.",slug)
    data=summary()
    p.head(L,205,"Results against the committed labels")
    table_scores(p,222,data)
    p.block(L,341,"Located counts conflicts with the required caption and code IDs in the same finding. A false alarm is any conflict in a clean case. An exact case allows no extra flags. A pair passes only when both cases pass. The first response and the reviewed response share the same initial call.",B,399,9.4,13.6)
    p.head(L,419,"Which pairs passed both checks?")
    with (ROOT/"results/judgments.csv").open(encoding="utf8", newline="") as stream:
        rows=list(csv.DictReader(stream))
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
    p.block(L,723,"Pair 9 described the middle value after sorting without naming the median. Pair 10 "
            "excluded papers with fewer than six citations while the code admitted five. The agent caught both "
            "changes. It also flagged the clean member of pair 9.",B,780,9.8,14.2)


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
    p.block(L,698,"The one-call control on the real paper described the citation mismatch but labeled the sources as agreeing. The initial integrated audit made the same error. Its referee traced the plotted array and corrected the label. Both drafts remain available.",B,745,9.3,13.7)
    p.txt(L,772,"Protocol and scoring code     evaluation/PROTOCOL.md     /     evaluation/grade.py",8.1,"VB",TEAL,limit=B)


def history(p):
    p.begin("07    /    Provenance","Eight runs, one designated CLI output",
        "The first four runs document development and the original comparison. The next four record the CLI checks. "
        "The later model comparison is stored separately under experiments/model_check.",
        "EVALUATION    /    FIG. 2a")
    specs=[
        ("original", "Staged development run"),
        ("confirmation", "Stopped on an invalid source ID"),
        ("unattended", "Stopped on a numeric comparison with None"),
        ("integrated", "First complete unattended run and comparison arm"),
        ("cli", "Stopped on a redundant null check"),
        ("recovered", "Checked all rows and reused seven earlier receipts"),
        ("final_cli", "Reissued the PDF after the draft overflowed"),
        ("release", "Formal end-to-end CLI run and original PDF"),
    ]
    rows=[]
    for i,(name,note) in enumerate(specs):
        rec=Record(Path("runs")/name/("evidence" if i>=4 else ""))
        rows.append([name,str(sum(e["action"]=="receive" for e in rec.events)),note])
    matrix(p,191,["Directory","Calls","Recorded outcome"],rows,[7,143,B-8],step=20.8,fs=8.45)
    p.block(L,404,"The recovered run simplified a redundant predicate only after checking all 24,174,022 rows. "
            "The integrated editor described a rise from seven to eight authors, although the values fell from "
            "40.24 to 38.99. The CLI derives each direction from saved rows.",B,450,9.4,13.3)
    p.head(L,474,"Audit usage")
    rows=[]
    for name,k in [("Primary batch","results"),("Wording repeat","wording_results")]:
        cost=load(ROOT/k/"summary.json")['cost'].values()
        rows.append([name,str(len(cost)),str(sum(r['responses'] for r in cost)),f"{sum(r['first'] for r in cost):,}",f"{sum(r['total'] for r in cost):,}"])
    matrix(p,490,["Session","Cases","All calls","First-pass tokens","Total tokens"],rows,[7,157,233,380,B-8])
    p.block(L,586,"Each case starts with a new context. Both model arms share that first response. The totals include "
            "review, resolution and validation retries. These counts describe usage. They do not establish a bill.",B,632,9.4,13.5)
    p.head(L,658,"Verify the record")
    p.block(L,683,"Run python verify_all.py to verify the ledgers, reports and scores offline. "
            "Add --data cache to reconstruct the planning requests and rerun the numerical programs from pinned inputs. "
            "See STUDY.md and history/ for decisions, failed runs and original CLI source.",B,739,9.5,14)
    p.txt(L,772,"The developers had already inspected the workbook. This is a reproduction with delayed scoring.",8.6,"VS",DIM,limit=B)


def make(path):
    chapters=[("What the agent added",paper),("Hidden pairs",cases),("Failure cases",robustness),
              ("Release timeline",timeline),("Four-author diagnostic",residual),
              ("One model comparison",lambda p:models(p,matrix)),("Run history",history)]
    p=Page(path,"RepliScope | Evaluation of an agent-assisted source audit",len(chapters))
    for i,(title,draw) in enumerate(chapters,1):
        if i<=3:
            p.foot="RepliScope    /    Controlled comparison     •     Protocol "+digest(load(ROOT/"challenge/registration.json"))[:12]
        elif i<=5:
            p.foot="RepliScope    /    Recorded CLI evidence     •     Program "+digest(load("runs/release/evidence/lock.json"))[:12]
        else:
            p.foot="RepliScope    /    Evaluation and provenance     •     Article panel only"
        draw(p)
        key="chapter"+str(i)
        p.c.bookmarkPage(key)
        p.c.addOutlineEntry(title,key,level=0)
    p.done()


if __name__=='__main__':make(sys.argv[1])

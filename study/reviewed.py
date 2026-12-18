"""Evidence-checked publication for the closed Fig. 3a experiment only.

The source, estimator and reviewer clients never import this module. It compares
their archived claims with their own tool results and separate post-run checks.
"""
import math
from pathlib import Path
from scope.layout import Page, B, R, L, INK, TEAL, DIM, SOFT
from scope.materials import SOURCE
from scope.record import digest, filehash, load, save
from scope.verify import require
from .check import ledger, fig3, BASE
from .fig3 import summary_page, table_page, methods_page

RUN = BASE/"runs/fig3a"
INPUT = RUN/"evidence"
DEST = BASE/"deliverables/study"
CURATED_HEAD = "39df929668a8b2a56c236a00b5b3ee4c43b27a9e5edd165b93c3ce736aca5b62"


def assemble():
    rec = ledger(INPUT, CURATED_HEAD)
    comp = fig3(BASE)
    rows = comp["rows"]
    palette = load(DEST/"palette.json")
    require(palette["notebook"]==SOURCE["wu.ipynb"] and
            all(a["luminance"]>b["luminance"] for a,b in zip(palette["entries"],palette["entries"][1:])),
            "Reassess palette statement")
    def tool(num):
        return load(INPUT/f"tools/t{num}_result.json")
    intervals = {r["cell"]:r for r in tool(4)["rows"]}
    alt = {r["cell"]:r for r in tool(7)["rows"]}
    audit = load(DEST/"numerical_audit.json")
    require(audit["parent_event"]==rec.head, "Post-run check addresses a different experiment")
    tests = {r["cell"]:r for r in audit["rows"]}
    require(set(tests) == set(intervals) == set(alt) == {r["cell"] for r in rows}, "Misaligned diagnostic")
    checked = []
    for p in rows:
        key = p["cell"]
        rng, trial, bound = intervals[key], alt[key], tests[key]
        require(rng["inside"] == int(rng["p025"] <= p["source"] <= rng["p975"]),
                "Inconsistent reference interval")
        require(trial["n"] == p["n"] and p["source"] == bound["source"] and
                p["stat"] == bound["stat"], "Auxiliary results concern different observations")
        checked.append(dict(**p, low=rng["p025"], high=rng["p975"], inside=bool(rng["inside"]),
                            diagnostic=trial["value"], family_bound=bound["family_bound"],
                            full_reference=bound["full_reference"]))
    bands = comp["summary"]["bands"]
    scores = dict(head=rec.head, n=len(rows), within_two=sum(abs(r["error"])<=2 for r in rows),
                  covered=sum(p["inside"] for p in checked),
                  both=sum(p["inside"] and abs(p["error"])<=2 for p in checked),
                  down_steps=sum(r["estimate_down_steps"] for r in bands),
                  published_down_steps=sum(r["source_down_steps"] for r in bands),
                  steps=sum(r["points"]-1 for r in bands),
                  median_mae=math.fsum(abs(r["diagnostic"]-r["source"]) for r in checked)/len(checked),
                  main_mae=comp["summary"]["mae"], rows=checked)
    return rec, comp, scores, palette


def diagnostic_page(p, facts):
    p.begin("04    /    Decisions and errors", "What the agent investigated",
            "The first pass checked the size of the decline. A separate review by the same model started "
            "from the source material and point table without seeing that pass. Its first request flagged "
            "the two largest differences.", "AGENT REVIEW   /   FIG. 3a")
    p.head(L,205,"From a question to a test")
    steps=[
        ("01-04","Read the evidence","The model selected 12 notebook cells. Three replies cited profile fields and failed validation. A documented validator revision accepted the last reply unchanged."),
        ("05-06","Write the program","The expression checker rejected an unsupported function. The model submitted a valid filter. The runtime sealed the model's program and the estimates before scoring."),
        ("07-10","Compare endpoints","An invalid SQL query failed. The model switched to the available points table, calculated the change for all six bands and stopped."),
        ("11-12","Check the draw","The reviewer requested 200 reference draws. A boundary query failed because SQL exposes aggregate tables only. It therefore supplied no evidence on cutoffs."),
        ("13-16","Test a different statistic","The reviewer tried group medians and ranked them. The model combined both reviews into an interpretation. Its original text remains in conclusion.json.")
    ]
    for i,(calls,title,detail) in enumerate(steps):
        y=234+56*i
        p.txt(L,y,"CALLS "+calls,8.2,"VB",TEAL)
        p.txt(L+87,y,title,10.1,"VB",INK)
        p.block(L+87,y+15,detail,B-87,y+41,8.9,12.1,"VS",DIM)
        p.line(L,y+47,R,y+47)
    p.head(L,532,"The two cells flagged in call 11")
    fields = [("Cell",6), ("Team",91), ("Band",159), ("Published",235), ("Run",288),
              ("Draw range",417), ("Median run",498)]
    p.rect(L,546,B,23,SOFT)
    for j,(label,dx) in enumerate(fields):
        p.txt(L+dx,561,label,8.4,"VB",INK,"right" if j else "left")
    action = load(INPUT/"tools/t4_decision.json")
    picked = sorted(facts["rows"], key=lambda p:abs(p["error"]),reverse=True)[:2]
    for i,r in enumerate(picked):
        require(r["cell"] in action["purpose"] and not r["inside"], "Check role attribution")
        items = [r["cell"],str(r["team"]),r["band"]+"%",f"{r['source']:.2f}",f"{r['estimate']:.2f}",
                 f"{r['low']:.2f} to {r['high']:.2f}",f"{r['diagnostic']:.2f}"]
        for j,((_,dx),v) in enumerate(zip(fields,items)):
            p.txt(L+dx,588+i*25,v,9.2,"VB" if j in (0,4) else "VS",
                  TEAL if j in (0,4) else INK,"right" if j else "left")
        p.line(L,596+i*25,R,596+i*25)
    p.block(L,645, f"Neither published value falls inside its simulated central 95% range. Replacing all "
            f"group means with medians increases mean absolute error from {facts['main_mae']:.3f} to "
            f"{facts['median_mae']:.3f} points across the full grid. This alternative stayed outside the locked result.",
            B,698,9.8,14.3)
    p.block(L,716, "The diagnostic varies the reference sample alone. The median comparison does not "
            "establish that extreme observations caused either difference. Original sampling records and "
            "the precise publication data snapshot would help distinguish explanations.",B,758,9.3,13.3,"VS",DIM)
    p.txt(L,779,"Evidence    responses/11.json    /    tools/t4_result.json    /    tools/t7_result.json",8.4,"VS",DIM)


def audit_page(p,facts,palette):
    p.begin("05    /    Post-run verification", "Which claims survived review?",
            "These checks followed the final model response. They did not enter the agent's context. "
            "The measured results below take precedence over the original model narrative.",
            "EVIDENCE CHECK   /   FIG. 3a")
    p.head(L,206,"Three corrections to the model's account")
    entries = [
        ("Trend",f"All six fitted lines slope down. Only {facts['down_steps']} of {facts['steps']} reconstructed "
         f"steps and {facts['published_down_steps']} published steps go down. The model overstated the consistency of adjacent changes."),
        ("Counts",f"The model reported 58 matches under two criteria. {facts['within_two']} of {facts['n']} points "
         f"are within two percentile points. {facts['covered']} published values lie inside the simulated ranges. "
         f"{facts['both']} meet both criteria."),
        ("Color","The model read the reversed palette backwards. Evaluating the notebook's color assignment "
         "in Matplotlib "+palette["matplotlib"]+" confirms that the high-impact end is darker, consistent with the caption.")
    ]
    for i,(label,msg) in enumerate(entries):
        y=237+53*i
        p.txt(L,y,label,9.6,"VB",TEAL)
        p.block(L+85,y,msg,B-85,y+31,9.3,13.1)
        if i<2:p.line(L,y+39,R,y+39)
    p.txt(L,397,palette["name"],8.8,"Courier",DIM)
    for j,row in enumerate(palette["entries"]):
        x=L+85+70*j
        p.rect(x,386,68,13,row["hex"])
        p.txt(x+34,412,str(row["index"]),7.9,"VS",DIM,"center")
    p.head(L,452,"Could the reference draw alone explain the gap?")
    p.block(L,475,"We held every group mean fixed and checked all cells against the entire W distribution. "
            "The table lists every cell with a two-sided bound below 0.05 after adjustment across the grid. "
            "The third case emerged during this check.",B,508,9.5,13.6)
    cols = [("Cell",6),("Authors",112),("Band",187),("Published",270),("Full reference",389),("Adj. bound",497)]
    p.rect(L,525,B,22,SOFT)
    for j,(label,x) in enumerate(cols):
        p.txt(L+x,540,label,8.5,"VB",INK,"right" if j else "left")
    flagged = sorted((r for r in facts["rows"] if r["family_bound"]<.05),key=lambda r:r["family_bound"])
    require(len(flagged)==3,"Reassess post-run table")
    for i,r in enumerate(flagged):
        values=[r["cell"],r["team"],r["band"]+"%",f"{r['source']:.2f}",f"{r['full_reference']:.2f}",
                f"{r['family_bound']:.2e}"]
        for j,((_,x),item) in enumerate(zip(cols,values)):
            p.txt(L+x,565+i*22,item,9.3,"VB" if not j else "VS",TEAL if not j else INK,"right" if j else "left")
        p.line(L,572+i*22,R,572+i*22)
    p.block(L,643,"A random draw of 10,000 articles without replacement gives a hypergeometric count below "
            "each fixed mean. We allowed for rounding, doubled the smaller tail and applied a Bonferroni "
            "correction over 60 cells. The calculation is conditional on this dataset and the published procedure.",
            B,697,9.3,13.4)
    p.block(L,716,"Under those assumptions, a change of seed alone is implausible for these three cells. "
            "The calculation cannot identify the underlying cause or establish an error in the paper.",
            B,748,9.4,13.7,"VB",INK)
    p.link(L,778,"Sampling model","https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.hypergeom.html",130)
    p.link(L+155,778,"Colormap documentation",palette["documentation"],155)
    p.txt(R,778,"numerical_audit.json   /   palette.json",8,"VS",DIM,"right")


def publish(out, contents=None):
    rec, comp, facts, palette = contents or assemble()
    lock = load(INPUT/"lock.json")
    out.mkdir(parents=True,exist_ok=False)
    file = out/"RepliScope-Fig3a.pdf"
    p = Page(file,"RepliScope | Fig. 3a with verified diagnostic results",5)
    p.foot = "Fig. 3a    /    Reviewed edition    /    Program "+digest(lock)[:12]+"    /    Record "+rec.head[:12]
    summary_page(p,comp,load(INPUT/"estimates.json"))
    table_page(p,comp)
    methods_page(p,rec,lock,load(INPUT/"selection.json"))
    diagnostic_page(p,facts)
    audit_page(p,facts,palette)
    p.done()
    save(out/"checked.json",facts)
    save(out/"publication.json",dict(plan=digest(lock),head=rec.head,pages=5,renderer=filehash(__file__),
            figures=filehash(Path(__file__).with_name("fig3.py")),report=filehash(file),
            audit=filehash(DEST/"numerical_audit.json"),checked=filehash(out/"checked.json"),
            palette=filehash(DEST/"palette.json")))
    return file

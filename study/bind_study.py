"""Build the reviewed two-panel report from recorded artifacts with no network or key."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from scope.layout import Page, L, R, B, INK, DIM, TEAL, RULE, SOFT
from scope.record import load, save, filehash
from scope.verify import require
from . import reviewed, followup_pages, sign_page, supplement_checks
from .check import BASE, fig2
from .printing import bind


def cover(path, sensitivity, comparison, facts, extra):
    """Use the original locked contrasts and the matched full-reference comparison."""
    signs=extra["groups"]
    matched=followup_pages.matched(extra)
    falling=[r["band"] for r,_ in matched if r["slope"]<0]
    rising=[r["band"]+"%" for _,r in matched if r["slope"]>0]
    bands = comparison["summary"]["bands"]
    require(all(r["estimate_slope"] < 0 and r["source_slope"] < 0 for r in bands)
            and all(a["estimate_gap"]<b["estimate_gap"] and a["source_gap"]<b["source_gap"]
                    for a,b in zip(bands,bands[1:])), "Check the endpoint claim")
    p=Page(path,"RepliScope | Findings",1)
    p.foot="RepliScope    /    Study overview    /    Wu, Wang & Evans (2019)"
    p.begin("Project 2    /    Results at a glance","How does team size relate to disruption?",
        f"Disruption scores are positive for {signs[0]['pct_positive']:.2f}% of one-author papers and "
        f"{signs[-1]['pct_positive']:.2f}% of ten-author papers. When we rank group means, fitted lines slope down "
        f"in {len(falling)} citation bands. When we average paper ranks, they slope up in the {' and '.join(rising)} bands.",
        "WU, WANG & EVANS   /   FIGS. 2a AND 3a")
    p.head(L,205,"The gap widens among highly cited papers")
    p.txt(L,226,"Fig. 3a   /   One-author percentile minus ten-author percentile, in points",9.2,"VS",DIM)
    p.rect(L,245,B,23,SOFT)
    p.txt(L+8,260,"Citation band",8.3,"VB",INK)
    p.txt(R-70,260,"Published",8.3,"VB",INK,"right")
    p.txt(R-8,260,"Run",8.3,"VB",TEAL,"right")
    x0,x1=L+111,R-153
    xx=lambda k:x0+(x1-x0)*k/80
    for k in (0,20,40,60,80):
        p.txt(xx(k),260,k,8,"VS",DIM,"center")
        p.line(xx(k),268,xx(k),427,RULE,.5)
    for j,r in enumerate(bands):
        t=286+25*j
        p.txt(L+8,t,r["band"]+"%",9,"VB",INK)
        p.rect(x0,t-7,xx(r["estimate_gap"])-x0,6.5,TEAL)
        p.dot(xx(r["source_gap"]),t-3.75,INK,3.2,True)
        p.txt(R-70,t,f"{r['source_gap']:.2f}",9.3,"VS",INK,"right")
        p.txt(R-8,t,f"{r['estimate_gap']:.2f}",9.3,"VB",TEAL,"right")
    p.line(L,427,R,427)
    p.block(L,447,f"Bars show the locked reproduction with a reference sample of 10,000. Circles mark the journal's "
            f"values. The {sum(r['articles'] for r in signs):,} cited papers have 1 to 10 authors. The band labels follow the notebook.",
            B,477,8.8,12.8,"VS",DIM)
    p.head(L,503,"What the agent added")
    a,b=sensitivity["mean_then_rank"],sensitivity["rank_then_mean"]
    p.txt(L,529,"Fig. 2a",10,"VB",TEAL)
    p.block(L+70,529,f"The model identified the caption's median and the code's mean for citations. "
            f"It also proposed two ways to rank disruption. With the same reference population, the "
            f"endpoint gap is {a['gap']:.2f} points when ranking group means and {b['gap']:.2f} when averaging individual ranks.",
            B-70,587,9.5,13.6)
    p.line(L,591,R,591)
    p.txt(L,614,"Fig. 3a",10,"VB",TEAL)
    p.block(L+70,614,f"The model wrote the six group definitions. The mean absolute error was {facts['main_mae']:.3f} "
            f"points over {facts['n']} estimates. A later agent reading identified a change of direction in the "
            "lowest band after an initial overstatement. Page 13 separates the two answers.",
            B-70,672,9.5,13.6)
    p.block(L,697,"The developers knew the pilot findings. In both reproductions, the agent locked the plan and "
            "saved its estimates before seeing worksheet values. The follow-up changes what the score "
            "summarizes. It cannot establish causality or show that the paper is wrong.",
            B,742,9,13,"VS",DIM)
    p.link(L,768,"Source article   /   Nature 566 (2019)","https://doi.org/10.1038/s41586-019-0941-9",196)
    p.txt(R,768,"2-6   Fig. 2a      /      7-11   Fig. 3a      /      12-14   Follow-up",
          8.1,"VB",TEAL,"right",limit=306)
    p.done()


def publish(out):
    out=Path(out)
    f=fig2(BASE)
    extra=supplement_checks.complete(BASE)
    records=reviewed.assemble()
    rec, comp, facts, _=records
    original=BASE/"runs/release/report/RepliScope-Fig2a.pdf"
    sensitivity=BASE/"deliverables/study/fig2a/Sensitivity.pdf"
    out.mkdir(parents=True,exist_ok=True)
    main=out/"RepliScope-Report.pdf"
    require(not main.exists() and not (out/"publication.json").exists()
            and not (out/"fig3a").exists(),"Choose a new output folder")
    checked=reviewed.publish(out/"fig3a",records)
    with TemporaryDirectory() as d:
        summary=Path(d)/"finding.pdf"
        cover(summary, f, comp, facts, extra)
        contrast,trace,signs=[Path(d)/name for name in ("comparison.pdf","trace.pdf","signs.pdf")]
        followup_pages.compare(contrast,extra,f["population"])
        followup_pages.evidence(trace,extra)
        sign_page.draw(signs,extra["groups"])
        pages=bind(main,"RepliScope | Reproducing team size and scientific disruption",
                 [("Findings",summary),("Fig. 2a | Reproduction",original),
                  ("Fig. 2a | Sensitivity analysis",sensitivity),
                  ("Fig. 3a | Reproduction and verified findings",checked),
                  ("Fig. 3a | Sensitivity across citation bands",contrast),
                  ("Agent findings and limitations",trace),
                  ("Shares of positive, zero and negative D",signs)],
                 continuous=True)
    require(pages==14,"Check page guide")
    source_files = [original, sensitivity, BASE/"deliverables/study/fig2a/RepliScope-Fig2a.pdf",
                    BASE/"deliverables/study/fig2a/sensitivity.json",
                    BASE/"deliverables/study/fig2a/publication.json",
                    BASE/"deliverables/study/palette.json",BASE/"deliverables/study/numerical_audit.json"]
    source_files += [BASE/"deliverables/study"/file for file in ("balance.csv","strata.csv","trends.csv")]
    source_files += [BASE/"runs"/run/"evidence/events.jsonl"
                     for run in ("sensitivity","claim-audit","stratum-read")]
    source_files += sorted((BASE/"study").glob("*.py"))
    inventory = {p.relative_to(BASE).as_posix():filehash(p) for p in source_files}
    for p in (main,checked,checked.parent/"publication.json",checked.parent/"checked.json"):
        inventory["deliverables/study/"+p.relative_to(out).as_posix()] = filehash(p)
    save(out/"publication.json",dict(edition="RepliScope v1.4.0 | Reproduction and sensitivity",pages=pages,
            parents=[f["parent_event"],rec.head,*extra["heads"]], files=inventory))
    print("Published",main)
    return main


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    publish(parser.parse_args().out)

"""After-run publication only. No model execution imports this module."""
import re

from scope.layout import Page, L, R, B, INK, TEAL, RULE, DIM, SOFT, PALE
from scope.record import load, filehash
from scope.verify import require
from .check import BASE

WEB="https://github.com/xinnylll/RepliScope/blob/v1.4.0/"
SOURCE=BASE/"runs/stratum-read/evidence"


def matched(records):
    # These two alternatives are from the archived model plan. Match them by band.
    fields=load(BASE/"runs/sensitivity/evidence/archive/measurements.json")["fields"]
    require(fields["v2"]=="percentileofscore(all_disruption, np.mean(disruption))" and
            fields["v3"]=="np.mean(percentileofscore(all_disruption, disruption))",
            "Check the definitions before republishing")
    rows=[r for r in records["series"] if r["arm"]=="archive"]
    sides=[{r["band"]:r for r in rows if r["field"]==k} for k in ("v2","v3")]
    require(sides[0].keys()==sides[1].keys() and len(sides[0])==6,"Unpaired series")
    return [(a,sides[1][band]) for band,a in sides[0].items()]


def dots(p,records,labels):
    """A single common axis, with distinct markers and direct labels."""
    left,right,top,bottom=L+64,R-96,503,605
    x=lambda i:left+(right-left)*i/9
    y=lambda v:bottom-(v-54)*(bottom-top)/9
    for tick in (54,57,60,63):
        p.txt(L+14,y(tick)+3,tick,8,"VS",DIM,"right")
        p.line(L+19,y(tick),right+8,y(tick),RULE,.55)
    for i in range(10):
        p.txt(x(i),bottom+16,i+1,8.3,"VS",DIM,"center")
    p.txt((left+right)/2,bottom+31,"Authors per paper",8.5,"VB",INK,"center")
    for mark,(band,color) in enumerate(zip(labels,(TEAL,INK),strict=True)):
        rows=[r for r in records if r["band"]==band]
        require([r["team"] for r in rows]==list(range(1,11)),"Check graphic order")
        vals=[r["full_paper"] for r in rows]
        require(min(vals)>=54 and max(vals)<=63,"Check graph range")
        for i,v in enumerate(vals):
            if i:
                p.line(x(i-1),y(vals[i-1]),x(i),y(v),color,1.6)
        for i,v in enumerate(vals):
            if mark:
                p.rect(x(i)-2.5,y(v)-2.5,5,5,color)
            else:
                p.dot(x(i),y(v),color,2.45)
        p.txt(left-8,y(vals[0])+3,f"{vals[0]:.2f}",8.5,"VB",color,"right")
        p.txt(right+12,y(vals[-1])+3,f"{vals[-1]:.2f}   {band}%",8.5,"VB",color,limit=83)


def compare(path,records,population):
    rows=matched(records)
    grid=records["distribution"]
    p=Page(path,"RepliScope | Sensitivity across citation groups",1)
    p.foot="RepliScope    /    Fig. 3a    /    trends.csv    /    SHA-256  "+filehash(
        BASE/"deliverables/study/trends.csv")[:12]
    p.begin("Sensitivity    /    Matched comparison","What if we rank each paper first?",
            f"Both calculations use the same 60 groups and all {population:,} papers as the reference. "
            "A ranks each group's mean disruption score D. B ranks each paper's D, then averages "
            "those ranks. Tied scores share their average rank.",
            "MEASUREMENT CHOICE   /   FIG. 3a")
    p.head(L,205,"How the two measures change with team size")
    p.txt(L,226,"Change is the value for ten authors minus the value for one, in percentile points.",9.1,"VS",DIM)
    p.rect(L,238,B,26,SOFT)
    p.txt(L+7,255,"Citation band",8.3,"VB",INK)
    keys=[(175,"A change"),(241,"A slope"),(318,"B change"),(382,"B slope"),(496,"B steps up / 9")]
    for i,(x,name) in enumerate(keys):
        p.txt(L+x,255,name,8.3,"VB",INK if i<2 else TEAL,"right")
    for i,(a,b) in enumerate(rows):
        t=280+22*i
        if i%2:
            p.rect(L,t-15,B,22,PALE)
        p.txt(L+7,t,a["band"]+"%",9,"VB",INK)
        values=[f"{r[k]:+.{digits}f}" for r in (a,b) for k,digits in [("last_minus_first",2),("slope",3)]]
        for j,((dx,_),value) in enumerate(zip(keys,values+[str(b["up"])],strict=True)):
            p.txt(L+dx,t,value,9.4,"VB" if j in (0,2) else "VS",INK if j<2 else TEAL,"right")
    p.line(L,399,R,399)
    p.block(L,415,"Slopes give percentile points per additional author. Each fit weights the ten team sizes equally. "
            "Page 1 reports the opposite subtraction order and uses the locked 10,000-paper draw. "
            "Here we use the full reference to isolate the order of operations.",B,445,8.6,12,"VS",DIM)
    p.head(L,469,"Average paper rank in the two lowest citation bands")
    p.txt(L,487,"Measure B, in percentile points. Band labels follow the authors' citation cutoffs.",8.7,"VS",DIM)
    dots(p,grid,[a["band"] for a,b in rows[:2]])
    first,second=[b for a,b in rows[:2]]
    p.block(L,659,f"The first band has {first['up']} upward steps. In the next band, the net change of "
            f"{second['last_minus_first']:+.2f} points spans {second['up']} upward and {second['down']} downward "
            "steps. These are descriptive comparisons. No test of statistical significance was performed.",
            B,691,9.3,13.3)
    group=[r for r in grid if r["band"]==first["band"]]
    a,b=group[0],group[-1]
    p.block(L,714,f"Why can the two measures differ? Among papers cited once, the share with D > 0 went "
            f"from {a['pct_positive']:.2f}% to {b['pct_positive']:.2f}%. Yet papers with D < 0 moved from "
            f"an average rank of {a['rank_negative']:.2f} to {b['rank_negative']:.2f}. The overall mean D "
            f"fell from {a['mean_D']:.6f} to {b['mean_D']:.6f}.",
            B,754,9.2,13.2,"VS",DIM)
    p.link(L,774,"All series and fitted slopes",WEB+"deliverables/study/trends.csv",160)
    p.link(R-177,774,"Article counts and ranks by sign",WEB+"deliverables/study/strata.csv",177)
    p.done()


def evidence(path,records):
    p=Page(path,"RepliScope | Evidence for agent discovery",1)
    jobs=records["readings"]
    audit=records["audit"]
    trial=records["arms"]
    count=sum(z["calls"] for z in (trial,audit,jobs))
    p.foot="RepliScope    /    Follow-up records    /    "+"    /    ".join(h[:12] for h in records["heads"])
    p.begin("Agent behavior    /    Evidence trail","What did the agent discover?",
        "The developers had seen an independent calculation. The model received no result from it. "
        "It took separate readings of the citation groups for the model to explain how the two "
        "calculations could point in different directions.","POST-STUDY AUDIT   /   FIG. 3a")
    p.head(L,205,"How the study unfolded")
    entries=[
        ("Plan",trial,"Both runs received the captions, notebook source, data profile and original design. "
         "Both plans were locked before calculation. Only the model with the earlier Fig. 2a "
         "proposal chose to average paper ranks. Its report noted a rise but claimed a decline everywhere."),
        ("SQL audit",audit,f"The agent ran {audit['queries']} SQL queries to check all {len(audit['trail'])} claims. "
         "It found no downward step for average paper rank in the lowest band. "
         "One check used nonexistent band labels and returned no rows."),
        ("By band",jobs,"Each fresh context received the same question, one band's ten rows and all its formulas. "
         "We kept every reply. The model explicitly recognized the difference in the first band "
         "and described the smaller change in the second as stable.")]
    for i,(name,item,text) in enumerate(entries):
        top=232+i*75
        p.txt(L,top,name,10.2,"VB",TEAL)
        p.txt(L,top+16,str(item["calls"])+" calls",8.5,"VS",DIM)
        p.block(L+78,top,text,B-78,top+56,9.1,13.0)
        if i<2:
            p.line(L,top+58,R,top+58)
    p.head(L,465,"How the agent interpreted the two lowest bands")
    p.txt(L,484,"Verbatim excerpts from the final separate readings, using the plan with the Fig. 2a proposal.",8.6,"VS",DIM)
    for j,(_,row) in enumerate(matched(records)[:2],1):
        ref=f"archive/{j:02}/reading.json"
        result=load(SOURCE/ref)
        # The first excerpt quotes the conclusion, the second quotes the field-level finding.
        quote=(re.split(r"(?<=\.) (?=[A-Z])",result["conclusion"])[2] if j==1 else
               next(v["finding"] for v in result["series"] if v["field"]==row["field"]))
        top=499+(j-1)*76
        p.rect(L,top,B,68,SOFT)
        p.link(L+9,top+20,row["band"]+"% band",WEB+"runs/stratum-read/evidence/"+ref,76)
        p.block(L+90,top+19,'"'+quote+'"',B-101,top+60,9.0,12.5)
    p.head(L,672,"Where the evidence stops")
    p.block(L,694,
        f"The {count} calls used qwen3.8-max-0902. We added the SQL audit and separate readings after seeing "
        "the first reports. The model still called the lowest band's original curve monotone despite two "
        "upward steps. We computed the slopes on page 12 and the counts on page 14 separately. Performance "
        "on a new paper remains unknown.",
        B,750,9.2,13.2,"VS",DIM)
    p.link(L,774,"Protocols, failed checks and original replies",WEB+"SENSITIVITY.md",252)
    p.link(R-133,774,"Original model report",WEB+"runs/sensitivity/evidence/archive/report.json",133)
    p.done()

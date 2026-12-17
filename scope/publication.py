"""Post-run publication layer. Numerical claims follow row operations, never free-text prose."""
import ast
import re
from pathlib import Path
from reportlab.lib.colors import HexColor
from .layout import Page, L, R, B, H, TEAL, RED, INK, DIM, SOFT, PALE, RULE, bounds, panel
from .record import Record, load, digest, filehash, save
from .materials import NOTEBOOK
from .benchmark import BOOK
from .report import plots
from .verify import verify


def movements(rows):
    out=[]
    for a,b in zip(rows,rows[1:]):
        step=b["estimate"]-a["estimate"]
        out.append({"from":a["team"],"to":b["team"],"signed_change":step,
                    "direction":"up" if step>0 else "down" if step<0 else "flat"})
    return out


def describe(label,rows):
    first,last=rows[0]["estimate"],rows[-1]["estimate"]
    moves=movements(rows)
    word="increases" if last>first else "decreases" if last<first else "is unchanged"
    want="up" if last>first else "down" if last<first else "flat"
    other=[r for r in moves if r["direction"]!=want]
    result=f"{label} {word} from {first:.2f} to {last:.2f}"
    if not other:return result+" with no reversals."
    if len(other)==1:
        a=other[0]
        word=dict(up='rise',down='dip',flat='plateau')[a['direction']]
        return result+f", with a {word} between teams of {a['from']} and {a['to']}."
    if len(other)>2:return result+f", with {len(other)} exceptions to the overall direction."
    return result+". "+" ".join(f"It {dict(up='rises',down='falls',flat='stays level')[x['direction']]} from {x['from']} to {x['to']} authors." for x in other)


def references(line):
    return sorted(ast.dump(op.args[0]) for op in ast.walk(ast.parse(line["expr"],mode="eval"))
                  if isinstance(op,ast.Call) and isinstance(op.func,ast.Name) and op.func.id=="percentileofscore")


def twin(p,dis,cit,bs):
    """Two-axis view, separate labelled scales and open source markers."""
    x0,x1=L+39,R-39
    y0,y1=309,502
    for i,q in enumerate(dis):
        x=x0+i*(x1-x0)/(len(dis)-1)
        p.line(x,y0,x,y1,PALE,.75)
        p.txt(x,y1+16,q['team'],8.8,'VS',DIM,'center')
    p.line(x0,y1,x1,y1,INK,.8)
    p.txt((x0+x1)/2,y1+36,"Number of authors",9.5,"VB",INK,"center")
    for index,(label,rows,color,light) in enumerate([
        ("Disruption percentile",dis,TEAL,"#cae9e0"),("Citations per article",cit,RED,"#f7d8c6")]):
        x=x0 if not index else x1
        sign=1 if index else -1
        p.txt(x,288,label,10.3,"VB",color,"right" if index else "left")
        ticks=bounds([q[k] for q in rows for k in ("estimate","source","low","high") if q[k] is not None])
        X=lambda i:x0+i*(x1-x0)/(len(rows)-1)
        Y=lambda y:y1-(y-ticks[0])/(ticks[-1]-ticks[0])*(y1-y0)
        p.line(x,y0,x,y1,color,.85)
        for t in ticks:
            p.line(x,Y(t),x+4*sign,Y(t),color,.85)
            p.txt(x+8*sign,Y(t)+3,f"{t:g}",8.2,'VS',color,'left' if index else 'right')
        if bs:
            path=p.c.beginPath()
            path.moveTo(x0,H-Y(rows[0]['low']))
            for i,row in enumerate(rows):path.lineTo(X(i),H-Y(row['low']))
            for i,row in reversed(list(enumerate(rows))):path.lineTo(X(i),H-Y(row['high']))
            path.close()
            p.c.setFillColor(HexColor(light))
            p.c.drawPath(path,stroke=0,fill=1)
        for i,row in enumerate(rows):
            if i:p.line(X(i-1),Y(rows[i-1]['estimate']),X(i),Y(row['estimate']),color,1.85)
        for i,row in enumerate(rows):
            p.dot(X(i),Y(row['source']),INK,3.1,True)
            p.dot(X(i),Y(row['estimate']),color,1.7)


def table(p,dis,cit):
    p.txt(L,199,'ARTICLE COUNTS',7.8,'VB',DIM)
    p.txt(L+177,199,'DISRUPTION PERCENTILE',7.8,'VB',TEAL)
    p.txt(L+356,199,'CITATIONS',7.8,'VB',RED)
    p.rect(L,209,B,23,PALE)
    heads=['Authors','Articles','Source','Run','Error','Source','Run','Error']
    xx=[L+48,L+125,L+210,L+263,L+312,L+390,L+443,R-5]
    for x,title in zip(xx,heads):p.txt(x,224,title,8.6,'VB',INK,'right')
    for i,(rd,rc) in enumerate(zip(dis,cit)):
        y=249+21*i
        if rd['team']!=rc['team'] or rd['n']!=rc['n']:raise ValueError('Unaligned groups')
        values=[str(rd['team']),f"{rd['n']:,}"]+[format(m[k],'+.3f' if k=='delta' else '.3f') for m in (rd,rc) for k in ('source','estimate','delta')]
        for j,v in enumerate(values):
            p.txt(xx[j],y,v,8.6,'VB' if j in (4,7) else 'VS',TEAL if j==4 else RED if j==7 else INK,'right')
        p.line(L,y+6,R,y+6)


def build(rec,path):
    rec.check()
    read=lambda name:load(rec.root/(name+'.json'))
    locked,est,comp,diag=map(read,('lock','estimates','comparison','diagnostics'))
    plan=locked["plan"]
    notes=read("assessment")["findings"]
    flags=[f for f in notes if f["status"]=="conflict"]
    by={k:plots(comp['points'],metric=k) for k in ('disruption','citations')}
    dis,cit=by.values()
    summary=comp["summary"]
    mains={q["metric"]:q for q in plots(summary)}
    bs=plan["bootstrap"]
    if len(dis)!=10 or len(cit)!=10:raise ValueError("Incomplete publisher domain")
    facts={"parent_event":rec.head,"plan":digest(locked),
           "adjacent_changes":{k:movements(v) for k,v in by.items()},
           "flagged_by_model":[f["evidence"] for f in flags],
           "errors":summary}
    p=Page(path,"RepliScope | What changes with team size?",4)
    p.foot="Wu, Wang & Evans    /    Nature 566, 378-382 (2019)     •     Program "+digest(locked)[:12]
    p.begin("01    /    Scientific reproduction","What changes with team size?",
        "Wu, Wang and Evans relate team size to the ways later research cites a paper. We recompute their article panel from the released records, then compare each point with the publisher's data.")
    formula=next(s['expr'] for s in plan["series"] if s["role"]=="primary" and s["metric"]=="citations")
    term=re.fullmatch(r'np\.(\w+)\(impact\)',formula)
    label="The "+term[1]+" citation count" if term else "The citation statistic"
    p.block(L,199,describe("The disruption percentile",dis)+" "+describe(label,cit),B,245,11.2,16)
    p.line(L,260,R,260)
    twin(p,dis,cit,bs)
    p.dot(L+5,568,INK,3.1,True)
    p.txt(L+15,571,'Published points',8.6,'VS',DIM)
    p.line(L+130,568,L+153,568,TEAL,1.8)
    p.dot(L+141,568,TEAL,2)
    p.txt(L+160,571,'Recomputed curves',8.6,'VS',DIM)
    if bs:
        p.rect(L+296,564,17,8,'#cae9e0')
        p.txt(L+320,571,f"{bs['level']:.0%} reconstructed bootstrap bands",8.6,'VS',DIM)
    p.block(L,598,f"Fig. 2a   The two axes use different units. The curves summarize {est['display_rows']:,} articles published between 1954 and 2014. Each article enters one team-size group. Higher disruption means later work more often cites the article without also citing its predecessors.",B,643,9,13,'VS',DIM)
    p.head(L,677,"How closely do the curves match?")
    for i,(k,color,unit) in enumerate([("disruption",TEAL,"percentile points"),("citations",RED,"citations per article")]):
        x=L+i*(B/2+7)
        p.line(x,697,x+B/2-7,697,color,1)
        p.txt(x,727,f"{mains[k]['mae']:.3f}",20,'VB',color)
        p.txt(x+78,726,unit,9.4,'VS',INK)
        p.txt(x,749,"Mean absolute error across team sizes",8.7,'VS',DIM)
    p.txt(L,777,"The comparison is descriptive. Collaborator counts alone cannot identify the effect of adding an author.",8.7,"VS",DIM,limit=B)

    p.begin("02    /    Source audit","Do the formulas matter?",
        "The model compared the caption with the released notebook before scoring. Its flags can include ambiguous wording. Each flag is linked to the original evidence.")
    p.txt(L,197,"MODEL FLAGS FOR REVIEW",8.3,"VB",TEAL)
    p.txt(R,197,f"{len(flags)} flagged   /   {len(notes)} findings",8.4,"VB",DIM,"right")
    for i,f in enumerate(flags[:2]):
        y=209+i*86
        p.rect(L,y,B,79,SOFT)
        p.txt(L+10,y+16,f["subject"],9.2,"VB",INK,limit=B*.53)
        p.txt(R-10,y+16,"  /  ".join(f['evidence'][:5]),8,"VB",TEAL,"right",B*.39)
        p.block(L+10,y+34," ".join([f["paper"],f["code"]]),B-20,y+70,8.9,11.5)
    if not flags:p.block(L,230,"The model did not flag an explicit conflict. See assessment.json for its full set of observations.",B,284)
    p.head(L,408,"Candidate formulas locked before scoring")
    p.txt(L,429,'ID     ROLE',7.6,'VB',DIM)
    p.txt(L+110,429,'EXECUTED EXPRESSION',7.6,'VB',DIM)
    p.txt(R,429,'MAE',7.6,'VB',DIM,'right')
    p.line(L,435,R,435,INK)
    step=min(31,180/len(summary))
    for i,item in enumerate(summary):
        s=plan['series'][int(item['id'][1:])-1]
        y=435+step*i+step*.61
        color=TEAL if item['metric']=='disruption' else RED
        p.txt(L,y,item['id'],8.6,'VB',color)
        p.txt(L+26,y,s['role'].capitalize(),8.1,'VS',DIM)
        p.txt(L+110,y,re.sub(r",\s*",", ",s["expr"]),8.3,'Courier',INK,limit=B-154)
        p.txt(R,y,f"{item['mae']:.3f}",8.6,'VB',color,'right')
        p.line(L,y+step*.36,R,y+step*.36)
    p.block(L,634,"Green rows report disruption percentile points. Orange rows report citations per article. The all_ prefix accesses a full input column. A reference sample is drawn once without replacement and shared across team sizes. See assessment.json for all flags and their supporting lines.",B,679,8.9,12.5,'VS',DIM)
    p.head(L,699,"What the comparison supports")
    findings=[]
    for k,title in [('citations','citations'),('disruption','disruption')]:
        primary=mains[k]
        alt=[s for s in summary if s['metric']==k and s['role']=='alternative']
        if alt:
            ref=lambda row:references(plan['series'][int(row['id'][1:])-1])
            matched=next((s for s in summary if s["metric"]==k and s["role"]!="alternative" and ref(s)==ref(alt[0])),None)
            if matched:primary=matched
            diff=alt[0]['mae']-primary['mae']
            match=" with the same reference" if matched and ref(matched) else ""
            findings.append(f"For {title}{match}, MAE is {primary['mae']:.3f} for {primary['id']} and {alt[0]['mae']:.3f} for {alt[0]['id']}.")
    p.block(L,722," ".join(findings+["A closer fit supports a numerical interpretation. It cannot establish the authors' intent. The caption alone may leave the order of operations open."]),B,779,9.6,14)
    p.begin("03    /    Pointwise checks","Where do differences remain?",
        "Each signed error equals the recomputed value minus the source value. These are the locked primary curves. Errors and summaries use full precision. Values below are rounded for display.")
    table(p,dis,cit)
    total=sum(q['points'] for q in mains.values())
    matches=sum(q['exact_1e_8'] for q in mains.values())
    p.block(L,470,f"{matches} of {total} primary points match within an absolute tolerance of 0.00000001. Every team size carries equal weight in the summary, regardless of article count.",B,503,9,13,'VS',DIM)
    p.head(L,529,"How much does the reference draw vary?")
    if 'coverage' in diag:
        rows=diag["points"]
        p.block(L,552,f"The agent requested {diag['repeats']} new draws for {diag['id']}, holding every group statistic fixed. {diag['coverage']} of {len(rows)} published values fall inside the middle 95% of the respective simulated ranks. The main curves remain locked.",B,597,9.5,14)
        p.txt(L,611,'Authors',8.3,'VB',INK)
        for i,r in enumerate(rows):
            xx=L+76+i*((B-82)/(len(rows)-1))
            p.txt(xx,611,r['team'],8,'VB',DIM,'center')
        for j,(key,label) in enumerate([('p975','Upper'),('source','Source'),('p025','Lower')]):
            y=632+19*j
            p.txt(L,y,label,8.3,'VS',DIM)
            for i,r in enumerate(rows):
                xx=L+76+i*((B-82)/(len(rows)-1))
                mark=key=='source' and not r['inside']
                p.txt(xx,y,f"{r[key]:.2f}",8,'VB' if key=='source' else 'VS',RED if mark else INK,'center')
        p.line(L,617,R,617)
        p.line(L,679,R,679)
        p.block(L,700,"These ranges describe variation from resampling the reference distribution alone. They cannot determine why any point differs. The analysis does not test statistical significance or adjust for multiple comparisons.",B,736,9.2,13)
    else:
        p.block(L,560,diag['note'],B,595)
    if bs:
        p.block(L,748,f"The bands on page 1 use a separate bootstrap. Each of {bs['repeats']} draws samples {bs['fraction']:.0%} of the group with replacement. The source worksheet supplies no band endpoints for comparison.",B,782,8.9,12.5,'VS',DIM)

    p.begin("04    /    Evidence trail","What the agent could inspect",
        "The development team saw the publisher's data in a pilot. The numerical comparison was delayed within the agent run. This study cannot establish independent blind discovery.")
    count=sum(ev['action']=='receive' for ev in rec.events)
    model=next(ev['model'] for ev in rec.events if ev['action']=='send')
    for x,k,v in [(L,"MODEL",model),(L+184,"PROVIDER RESPONSES",count),(L+341,"LOCKED SEED",locked['seed'])]:
        p.txt(x,193,k,8.1,'VB',DIM)
        p.txt(x,214,v,11.1,'VB',TEAL,limit=165)
    p.line(L,228,R,228)
    stages=[('discovered','Initial reading','Caption, source code and data profile. Notebook outputs removed.'),
      ('resolved','Source review','Plot dependencies, referee notes and a final model assessment.'),
      ('locked','Plan sealed','Expressions, input manifest, seed and numerical engine hashed.'),
      ('computed','Values sealed','All candidates, counts and interval estimates recorded.'),
      ('benchmark_access','Targets released','Publisher worksheet a_main joined by team size and metric.'),
      ('edited','Draft reviewed','Draft narrative retained for inspection. Quantitative claims in this edition are derived from the recorded rows.')]
    for i,(act,ttl,msg) in enumerate(stages):
        y=251+i*33
        ev=next(e for e in rec.events if e["action"]==act)
        p.txt(L,y,ev['at'][11:23]+' UTC',7.5,'VS',DIM)
        p.txt(L+81,y,ttl,8.6,'VB')
        p.block(L+184,y,msg,B-184,y+16,8.5,11.6)
    p.line(L,449,R,449)
    p.head(L,478,"Population and scope")
    p.block(L,501,f"The released article table W has {est['input_rows']:,} rows. {est['passed_filter']:,} pass the program filter. The displayed groups contain {est['display_rows']:,} articles, leaving {est['outside_display']:,} outside the plot. The table contains precomputed disruption scores. It lacks the dated citation network and work IDs required to reconstruct those scores.",B,560,9.4,13.7)
    p.txt(L,578,"Group filter   "+plan['filter'],8.5,"Courier",TEAL,limit=B)
    p.block(L,603,"The study question extends to scientific and technological work. This reproduction is limited to articles with one through ten authors. It does not establish a causal mechanism or measure outcomes for patents, software or larger teams.",B,645,9.3,13.3)
    p.head(L,674,"Sources and traceability")
    p.link(L,697,"Wu, L., Wang, D. & Evans, J. A. (2019). Large teams develop and small teams disrupt science and technology.",
           "https://doi.org/10.1038/s41586-019-0941-9",B)
    p.link(L,719,"Authors' research page","https://lingfeiwu.github.io/smallTeams/",145)
    p.link(L+165,719,"Analysis notebook",NOTEBOOK,140)
    p.link(L+330,719,"Nature source workbook",BOOK,155)
    p.block(L,744,"P marks extracted caption lines on page 380. C and L count notebook cells and lines from one, including Markdown cells. File hashes detect changes relative to the saved record. They have no external timestamp.",B,770,8.7,12.1,'VS',DIM)
    p.txt(L,781,"Plan SHA-256   "+digest(locked),8,'Courier',DIM,limit=B)
    p.done()
    return facts


def publish(source,out):
    verify(source)
    rec=Record(source)
    out=Path(out)
    out.mkdir(parents=True,exist_ok=False)
    pdf=out/"RepliScope-Fig2a.pdf"
    facts=build(rec,pdf)
    save(out/"publication.json",{**facts,"pdf_sha256":filehash(pdf),
                              "renderer":filehash(Path(__file__)),"edition":"derived table checks"})
    print("Verified report:",pdf)
    return pdf


if __name__=="__main__":
    import sys
    publish(sys.argv[1],sys.argv[2])


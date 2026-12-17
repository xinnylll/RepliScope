"""Flowing publication for new runs. Input is a verified ledger, never a model instruction."""
from pathlib import Path
import re
import textwrap
from scope.layout import Page, L, R, B, TEAL, RED, INK, DIM, RULE, PALE, SOFT, lines, width
from scope.record import load, save, filehash, digest
from scope.publication import twin, table, describe, movements
from scope.report import plots
from scope.materials import NOTEBOOK
from scope.benchmark import BOOK


def wrap(value,size=9.5,font="VS"):
    parts=[]
    for token in value.replace('**','').replace(chr(96),'').split():
        while width(token,size,font)>B:
            stop=len(token)
            while width(token[:stop],size,font)>B-2:stop-=1
            parts.append(token[:stop])
            token=token[stop:]
        parts.append(token)
    return lines(' '.join(parts),B,size,font)


def flow(data,findings,plan,diag):
    """Paginate prose by measured line width and leading. No claim is dropped to fit a box."""
    pages=[[]]
    y=200
    def add(text,style='body',keep=0):
        nonlocal y
        size,font,color,leading,space={
            'body':(9.5,'VS',INK,14,8),'hint':(8.6,'VS',DIM,13,9),
            'h':(11.3,'VB',TEAL,16,8),'expr':(9.0,'Courier',INK,13,7)}[style]
        words=wrap(text,size,font)
        if y+keep+leading*min(2,len(words))>785 and pages[-1]:
            pages.append([])
            y=200
        for line in words:
            if y>777:
                pages.append([])
                y=200
            pages[-1].append((L,y,line,size,font,color))
            y+=leading
        y+=space
    add("What the model reported", "h",42)
    add("These judgments were made before scoring. A model flag can reflect an ambiguous reading. P marks the caption lines on page 380. C and L count notebook cells and lines from one, including Markdown cells.","hint")
    for j,f in enumerate(findings,1):
        add(f"{j:02d}   {f['status'].upper()}   /   "+f['subject'],"h",55)
        add("Paper    "+f['paper'])
        add("Code    "+f['code'])
        add("Evidence    "+"    ".join(f["evidence"]),'hint')
    add("All candidate expressions", "h",62)
    add("The model supplied these expressions before seeing point errors. Each group statistic uses its own rows. Fields beginning with all_ use the original population. MAE gives equal weight to each team size.","hint")
    for item in data["summary"]:
        s=plan['series'][int(item["id"][1:])-1]
        unit='citations' if item['metric']=='citations' else 'percentile points'
        add(f"{item['id']}    {s['role'].capitalize()}    /    MAE {item['mae']:.3f} {unit}",'body',25)
        add(s['expr'],'expr')
    if "coverage" in diag:
        add("Reference draw check","h",48)
        add(f"The diagnostic held group statistics fixed and repeated the random reference draw {diag['repeats']} times. {diag['coverage']} of {len(diag['points'])} published points fall inside the middle 95% of the simulated ranks for their team size. These ranges describe reference variability only. They cannot identify the cause of a discrepancy.")
        for r in diag["points"]:
            if not r['inside']:
                add(f"Team size {r['team']}    Published {r['source']:.3f}    Draw range {r['p025']:.3f} to {r['p975']:.3f}",'expr')
    return pages


def emit(rec,out):
    rec.check()
    read=lambda key:load(rec.root/(key+'.json'))
    locked,est,comp,diag=map(read,['lock','estimates','comparison','diagnostics'])
    plan=locked["plan"]
    rows={k:plots(comp["points"],metric=k) for k in ('disruption','citations')}
    dis,cit=rows.values()
    summary={q['metric']:q for q in plots(comp['summary'])}
    audit=read("assessment")
    pages=flow(comp,audit['findings'],plan,diag)
    out=Path(out)
    out.mkdir(exist_ok=False,parents=True)
    file=out/"RepliScope-Fig2a.pdf"
    p=Page(file,"RepliScope | Article-level reproduction",2+len(pages))
    p.foot="Wu, Wang & Evans    /    Nature 566, 378-382 (2019)     •     Program "+digest(locked)[:12]
    p.begin("01    /    Reproduction","Team size and scientific disruption",
        "A source-guided reproduction of the research-article panel in Wu, Wang and Evans. Higher disruption indicates that later papers more often cite a work without also citing its predecessors.")
    p.block(L,196,describe("The disruption percentile",dis)+" "+describe("The citation statistic",cit),B,248,10.7,15.5)
    p.line(L,260,R,260)
    twin(p,dis,cit,plan['bootstrap'])
    p.block(L,567,f"Fig. 2a   Each point represents one group of articles. The two curves use separate axes. Open circles indicate publisher points and filled markers indicate recalculated points. The displayed groups include {est['display_rows']:,} of {est['input_rows']:,} articles.",B,616,9.3,13.5,'VS',DIM)
    bs=plan['bootstrap']
    if bs:
        p.block(L,624,f"Shading shows {bs['level']:.0%} bootstrap bands. Each of the {bs['repeats']} draws samples {bs['fraction']:.0%} of a group with replacement. The publisher's comparison sheet does not supply band endpoints.",B,662,9.2,13,'VS',DIM)
    p.head(L,692,"Mean absolute error across team sizes")
    for i,(k,label,col) in enumerate([('disruption','percentile points',TEAL),('citations','citations per article',RED)]):
        x=L+i*(B/2+6)
        p.txt(x,730,f"{summary[k]['mae']:.3f}",19,'VB',col)
        p.txt(x+77,729,label,9.6,'VS')
    p.block(L,758,"The authors supplied precomputed disruption scores. This descriptive reproduction cannot show what would happen if a team added another collaborator.",B,785,8.9,12.5,'VS',DIM)
    p.begin("02    /    Verification","Pointwise comparison",
          "Signed error is the locked estimate minus the publisher's value. The table rounds only for display. Computation and scoring use the full stored precision.")
    table(p,dis,cit)
    p.head(L,493,"How the result was produced")
    model=next(e['model'] for e in rec.events if e['action']=='send')
    calls=sum(e['action']=='receive' for e in rec.events)
    p.block(L,519,f"The model ({model}, {calls} responses) received a caption, source code with notebook outputs removed and a data profile. It wrote the expressions and proposed checks. A restricted interpreter used seed {locked['seed']} to evaluate the sealed program.",B,566,9.5,14)
    steps=[("locked","Program sealed"),("computed","Estimates sealed"),("benchmark_access","Reference values released")]
    for j,(k,title) in enumerate(steps):
        ev=next(x for x in rec.events if x['action']==k)
        p.txt(L,586+19*j,ev["at"][11:23]+" UTC",8.9,"Courier",TEAL)
        p.txt(L+122,586+19*j,title,9,"VB")
    p.block(L,654,"The development team had prior access to the workbook. Its numerical values are withheld from each live agent until the estimates have been saved. This is a reproduction with a delayed comparison. It does not establish blind discovery.",B,710,9.5,14)
    p.link(L,735,"Wu, L., Wang, D. & Evans, J. A. (2019). Large teams develop and small teams disrupt science and technology.",
           "https://doi.org/10.1038/s41586-019-0941-9",B)
    p.link(L,759,"Project data","https://lingfeiwu.github.io/smallTeams/",115)
    p.link(L+150,759,"Source notebook",NOTEBOOK,146)
    p.link(L+321,759,"Publisher workbook",BOOK,168)
    for i,page in enumerate(pages,3):
        p.begin(f"{i:02d}    /    Audit record","Evidence and candidate formulas",
           "Source claims are quoted from the agent's recorded assessment. The program and all error values are taken from the sealed numerical artifacts.")
        for args in page:p.txt(*args)
    p.done()
    save(out/"publication.json",{"parent_event":rec.head,"plan":digest(locked),
          "adjacent_changes":{k:movements(v) for k,v in rows.items()},"pdf_sha256":filehash(file),
          "renderer":filehash(__file__),"pages":len(pages)+2,"edition":"paginated replay"})
    print("Table-checked report:",file)
    return file


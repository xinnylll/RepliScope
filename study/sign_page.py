"""Render an article-level distribution with explicit denominators."""
from scope.layout import Page, L, R, B, INK, DIM, SOFT, TEAL, RULE
from scope.verify import require
from .balance import DEST
from scope.record import filehash


def draw(path, rows):
    first,last = rows[0],rows[-1]
    pos = last["pct_positive"]-first["pct_positive"]
    neg = last["pct_negative"]-first["pct_negative"]
    require(all(a["pct_positive"]>b["pct_positive"] and a["pct_negative"]<b["pct_negative"]
                for a,b in zip(rows,rows[1:])), "Revisit the wording for the new distribution")
    n = sum(r["articles"] for r in rows)
    pooled=dict(team="All",articles=n)
    for k in ("positive","zero","negative"):
        pooled[k]=sum(r[k] for r in rows)
        pooled["pct_"+k]=100*pooled[k]/n
    p = Page(path,"RepliScope | The distribution of article scores",1)
    p.foot = "RepliScope    /    Article-level check    /    balance.csv    /    SHA-256  "+filehash(DEST)[:12]
    p.begin("Supplement    /    Article-level evidence","How many papers have a positive D?",
            f"Among {n:,} cited papers, the share with a positive disruption score falls at each "
            f"step from one to ten authors. The share with a negative score rises at every step.",
            "SCORE DISTRIBUTION   /   FIG. 2a")
    p.head(L,205,"Share of papers in each team size")
    p.txt(L,226,"Each bar accounts for all papers in its row. The figures at right are percentages.",9,"VS",DIM)
    gray = "#b6cbd0"
    items=[("positive","D > 0",TEAL),("zero","D = 0",gray),("negative","D < 0",INK)]
    left, right = L+110, R-161
    p.rect(L,240,B,24,SOFT)
    p.txt(L+6,256,"Authors",8.1,"VB",INK)
    p.txt(left-12,256,"Articles",8.1,"VB",INK,"right")
    for i,(key,label,color) in enumerate(items):
        x = R-112+53*i
        p.rect(x-36,249,7,7,color)
        p.txt(x,256,label,8,"VB",INK,"right")
    for j,(v,al) in enumerate([(0,"left"),(50,"center"),(100,"right")]):
        x=left+j*(right-left)/2
        p.txt(x,256,str(v)+"%",7.9,"VS",DIM,al)
        p.line(x,265,x,540,RULE,.55)
    for j,r in enumerate([*rows,pooled]):
        y = 280+24*j
        if j==len(rows):
            p.line(L,y-14,R,y-14)
            y+=5
        font="VB" if j in (0,len(rows)-1,len(rows)) else "VS"
        p.txt(L+20,y,r["team"],9.3,font,INK,"center")
        p.txt(left-12,y,f"{r['articles']:,}",8.6,"VS",DIM,"right")
        x=left
        for i,(key,label,color) in enumerate(items):
            w = (right-left)*r[key]/r["articles"]
            p.rect(x,y-10,w,12,color)
            p.txt(R-112+53*i,y,f"{r['pct_'+key]:.2f}",9.3,font,TEAL if i==0 else INK,"right")
            x+=w
        require(abs(x-right)<1e-7,"Check bar width")
    p.line(L,540,R,540)
    p.txt(L,557,"The last row pools all articles. Rounded percentages may sum to 99.99% or 100.01%.",8.2,"VS",DIM)
    p.head(L,590,"What changes between the endpoints?")
    p.block(L,613,
        f"The positive share falls by {abs(pos):.2f} percentage points. The negative share rises by "
        f"{neg:.2f} points. The zero share falls by {first['pct_zero']-last['pct_zero']:.2f} points. "
        f"Even among single-author papers, {first['pct_negative']:.2f}% have D < 0.",
        B,658,9.6,13.8)
    p.head(L,681,"What the sign measures")
    p.block(L,703,
        "Among later papers citing the focal article, D is positive when more omit its references "
        "than cite at least one of them. Negative D means more papers also cite earlier work. "
        "Zero marks a tie. We used the authors' scores. These comparisons cannot establish what "
        "adding an author would do.",
        B,754,9.1,13,"VS",DIM)
    p.link(L,774,"Wu, Wang & Evans (2019)","https://doi.org/10.1038/s41586-019-0941-9",154)
    p.link(R-153,774,"Article counts and percentages",
           "https://github.com/xinnylll/RepliScope/blob/v1.4.0/deliverables/study/balance.csv",153)
    p.done()

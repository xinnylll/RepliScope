"""Publish immutable Fig. 3a observations and attributed agent statements offline."""
import argparse
import math
from pathlib import Path
import re
import unicodedata

from scope.layout import Page, L, R, B, DIM, TEAL, INK, RED, PALE, SOFT, RULE, lines, width
from scope.materials import NOTEBOOK
from scope.record import digest, filehash, load, save
from scope.verify import require
from investigation.engine import verify
from investigation.scoring import BOOK, describe


def text(s):
    s = str(s).translate(str.maketrans({"≤":"<=", "≥":">=", "→":"->", "≈":"~", "−":"-",
        "–":"-", "—":"-", "Δ":"delta", "×":"x", "₂":"2", "³":"^3", "¹":"^1", "’":"'",
        "∼":"~","≠":"!=", "±":"+/-", "“":'"', "”":'"'}))
    return unicodedata.normalize("NFKD", s).encode("ascii","replace").decode()


def small_plot(p,x,t,w,h,points,title):
    x0, x1 = x+20, x+w-7
    y0, y1 = t+18, t+h-18
    p.txt(x, t, title, 9.6, "VB", INK, limit=w)
    xx = lambda i:x0+(x1-x0)*i/(len(points)-1)
    yy = lambda v:y1-v*(y1-y0)/100
    for tick in (0,50,100):
        p.line(x0, yy(tick), x1, yy(tick), RULE, .55)
        p.txt(x0-4, yy(tick)+2.4, tick, 7.1, "VS", DIM, "right")
    for i, row in enumerate(points):
        p.txt(xx(i), y1+12, row["team"], 7.2, "VS", DIM, "center")
        if i:
            p.line(xx(i-1), yy(points[i-1]["estimate"]), xx(i), yy(row["estimate"]), TEAL, 1.5)
    for i, row in enumerate(points):
        p.dot(xx(i), yy(row["source"]), INK, 3, True)
        p.dot(xx(i), yy(row["estimate"]), TEAL, 1.7)


def summary_page(p, values, estimates):
    series = values["summary"]["bands"]
    total = len(series)
    drops = sum(r["estimate_gap"]>0 for r in series)
    steps = sum(r["estimate_down_steps"] for r in series)
    n = sum(r["points"]-1 for r in series)
    p.begin("01    /    Conditional patterns", "Team size within citation groups",
            f"The last point is lower than the first in {drops} of {total} reconstructed curves. "
            f"Across adjacent team sizes, {steps} of {n} steps go down. Each panel uses the same scale.",
            "REPRODUCTION   /   FIG. 3a")
    p.dot(L+3, 199, INK, 3, True)
    p.txt(L+12, 202, "Publisher", 9, "VB")
    p.dot(L+97, 199, TEAL, 2.1)
    p.txt(L+105, 202, "Recalculated", 9, "VB", TEAL)
    p.txt(R,202,"Y   Disruption percentile     /     X   Authors",8.6,"VS",DIM,"right")
    require(1 <= total <= 6, "Unexpected chart count")
    for i, r in enumerate(series):
        seq = sorted((q for q in values["rows"] if q["band"]==r["band"]), key=lambda q:q["team"])
        require(all(0 <= q["estimate"] <= 100 for q in seq), "Curve outside percentile range")
        small_plot(p,L+(i%2)*(B/2+11),234+(i//2)*128,B/2-11,111,seq,
                   r["band"]+"%     /     "+f"{r['n']:,} articles")
    p.line(L,610,R,610)
    p.head(L,637,"How large is the decline?")
    a, b = series[0], series[-1]
    p.block(L,660,f"From the smallest to the largest team, the change is {-a['estimate_gap']:+.2f} "
            f"points in the {a['band']}% citation band and {-b['estimate_gap']:+.2f} in the "
            f"{b['band']}% band. The corresponding published changes are {-a['source_gap']:+.2f} and "
            f"{-b['source_gap']:+.2f}. These contrasts describe groups of different articles.",
            B,703,10,14.6)
    p.block(L,728,f"Band labels follow the authors' legend. Citation ties can make actual shares differ "
            f"from the labels. The plotted cells include {estimates['included']:,} of {estimates['population']:,} "
            "articles. W supplies the disruption scores. This analysis cannot estimate a causal effect of adding an author.",
            B,779,9.2,13.3,"VS",DIM)


def table_page(p, values):
    s = values["summary"]
    bands = s["bands"]
    p.begin("02    /    Numerical comparison", "How close are the plotted points?",
            f"The mean absolute error is {s['mae']:.3f} percentile points across {s['points']} cells. "
            f"The largest absolute difference is {s['max_abs']:.3f} points. Each cell carries equal weight.",
            "REPRODUCTION   /   FIG. 3a")
    p.head(L,205,"Signed error by team size and citation band")
    rows = {(r["band"],r["team"]):r for r in values["rows"]}
    teams = sorted({k[1] for k in rows})
    require(len(teams) <= 10,"Unexpected team domain")
    p.rect(L,220,B,22,SOFT)
    p.txt(L+7,235,"Authors",8.5,"VB",INK)
    col = lambda i:L+128+i*(B-136)/(len(bands)-1)
    for j, band in enumerate(bands):
        p.txt(col(j),235,band["band"]+"%",8.2,"VB",INK,"right")
    for i,k in enumerate(teams):
        y = 259+19*i
        p.txt(L+7,y,k,9,"VB",INK)
        for j,b in enumerate(bands):
            e = rows[b["band"],k]["error"]
            p.txt(col(j),y,f"{e:+.2f}",9,"VS",TEAL if e<0 else INK,"right")
        p.line(L,y+6,R,y+6)
    p.block(L,458,"Each entry is the recalculated value minus the published value, rounded to two decimals. "
            "All calculations use unrounded observations. The full table includes cell IDs and sample counts.",
            B,491,9.1,13.2,"VS",DIM)
    p.head(L,515,"Decline across the full range of team sizes")
    columns = [("Band",7),("MAE",131),("Gap / pub.",219),("Gap / run",303),("Slope / pub.",407),("Slope / run",499)]
    p.rect(L,531,B,22,SOFT)
    for j,(label,x) in enumerate(columns):
        p.txt(L+x,546,label,8.4,"VB",INK,"right" if j else "left")
    for i,r in enumerate(bands):
        y = 570+i*21
        p.txt(L+7,y,r["band"]+"%",9.1,"VB",INK)
        for (label,x),field in zip(columns[1:],("mae","source_gap","estimate_gap","source_slope","estimate_slope")):
            p.txt(L+x,y,f"{r[field]:.3f}",9.1,"VS",TEAL if field.startswith("estimate") else INK,"right")
        p.line(L,y+6,R,y+6)
    p.block(L,707,"Gap is the first percentile minus the last, in points. Slope is a least-squares line fitted to "
            "all displayed team sizes in a band, in points per additional author. More negative slopes indicate "
            "steeper declines. The fit describes the plotted values and does not control for other variables.",
            B,755,9.3,13.8)
    p.txt(L,779,"Source    Nature Figure 3 workbook, sheet a     /     point_errors.csv and series_errors.csv",
          8.4,"VS",DIM)


def methods_page(p, rec, lock, selected):
    events = rec.events
    plan = lock["plan"]
    p.begin("03    /    Reproduction record", "What the model chose",
            "The model selected source cells, interpreted the caption and wrote the executable filter, "
            "series predicates and estimator. The runtime enforced coverage and a fixed computation budget.",
            "REPRODUCTION   /   FIG. 3a")
    model = events[0]["model"]
    received = [e for e in events if e["action"]=="receive"]
    token_count = sum((load(rec.root/e["path"]).get("usage") or {}).get("total_tokens",0) for e in received)
    for xx, title, value in [(L,"MODEL",model),(L+200,"RESPONSES",str(len(received))),
                              (L+312,"REPORTED TOKENS",f"{token_count:,}"), (L+422,"SEED",str(lock["seed"]))]:
        p.txt(xx,202,title,7.8,"VB",DIM)
        p.txt(xx,221,value,10.4,"VB",TEAL,limit=168 if xx==L else 83)
    p.line(L,235,R,235)
    p.head(L,261,"Locked specification")
    p.txt(L,284,"Notebook cells    "+", ".join(str(i) for i in sorted(selected["cells"])),9.1,"VS",DIM,limit=B)
    p.txt(L,305,"Field    "+plan["group"]+"    /    Filter    "+plan["filter"],9.0,"Courier",INK,limit=B)
    p.block(L,327,plan["expr"],B,359,9.2,13,"Courier",TEAL)
    p.rect(L,370,B,21,SOFT)
    for x,label in [(L+6,"Series"),(L+106,"Additional predicate"),(L+352,"Notebook / caption IDs")]:
        p.txt(x,384,label,8.2,"VB",INK)
    for j,b in enumerate(plan["bands"]):
        y=407+21*j
        p.txt(L+6,y,text(b["label"]),9,"VB",INK,limit=90)
        p.txt(L+106,y,b["where"],9.1,"Courier",INK,limit=235)
        p.txt(L+352,y,", ".join(b["basis"]),8.1,"VS",DIM,limit=149)
        p.line(L,y+6,R,y+6)
    p.head(L,550,"When the reference became available")
    for j,(action,label) in enumerate([("locked","Program locked"),("computed","Estimates saved"),
                                      ("benchmark_access","Workbook opened for scoring"),("diagnosed","Review closed")]):
        t=574+j*18
        ev=next(e for e in events if e["action"]==action)
        p.txt(L,t,ev["at"][11:23]+" UTC",8.9,"Courier",TEAL)
        p.txt(L+128,t,label,9.2,"VB")
        p.txt(R,t,"Event "+ev["hash"][:12],8.5,"Courier",DIM,"right")
    p.block(L,658,"Developers saw the published results during pilot work. The live model received the original "
            "caption, output-free notebook and article profile. Published cells became available after the "
            "estimates were saved. This is a delayed comparison. The log has no independent timestamp.",
            B,711,9.4,13.8)
    p.link(L,736,"Wu, Wang & Evans (2019), Nature 566, 378-382. DOI 10.1038/s41586-019-0941-9",
           "https://doi.org/10.1038/s41586-019-0941-9",B)
    p.link(L,763,"Data and methods","https://lingfeiwu.github.io/smallTeams/",141)
    p.link(L+183,763,"Notebook",NOTEBOOK,96)
    p.link(L+335,763,"Figure 3 workbook",BOOK,147)


def prose(rec):
    """Keep agent claims verbatim apart from printable punctuation, labels and whitespace."""
    answer = load(rec.root/"conclusion.json")
    pages = [[]]
    y = 199
    def add(label, body, note=""):
        nonlocal y
        rows = [(label,10,"VB",TEAL,18)]
        for content, size, font, color, height in [(body,9.4,"VS",INK,13.6),(note,8.6,"VS",DIM,12.4)]:
            if not content:
                continue
            words = []
            for word in text(content).split():
                while width(word,size,font)>B:
                    words.append(word[:65])
                    word=word[65:]
                words.append(word)
            rows.extend((s,size,font,color,height) for s in lines(" ".join(words),B,size,font))
        if y+sum(row[4] for row in rows)>790 and pages[-1]:
            pages.append([])
            y=199
        for s,size,font,color,height in rows:
            if y>778:
                pages.append([])
                y=199
            pages[-1].append((L,y,s,size,font,color))
            y+=height
        y+=13
    add("Agent assessment",answer["answer"])
    for i,item in enumerate(answer["findings"],1):
        add("Observation "+str(i), item["claim"], item["scope"]+"    /    "+", ".join(item["support"]))
    for i,note in enumerate(answer["unresolved"],1):
        add("Open question "+str(i),note)
    return pages


def publish(run, out=None):
    rec = verify(run/"evidence")
    require(rec.events[0]["panel"] == "3a", "Expected Fig. 3a")
    comp = load(rec.root/"comparison.json")
    est = load(rec.root/"estimates.json")
    require(describe(comp["rows"]) == comp["summary"], "Inconsistent summaries")
    lock = load(rec.root/"lock.json")
    selected = load(rec.root/"selection.json")
    comments = prose(rec)
    out = out or run/"report"
    out.mkdir(parents=True, exist_ok=False)
    path = out/"RepliScope-Fig3a.pdf"
    p = Page(path, "RepliScope | Article disruption across citation groups", 3+len(comments))
    p.foot = "Wu, Wang & Evans    /    Nature 566, 378-382 (2019)     /     Program "+digest(lock)[:12]
    summary_page(p,comp,est)
    table_page(p,comp)
    methods_page(p,rec,lock,selected)
    for j, block in enumerate(comments,4):
        p.begin(f"{j:02d}    /    Recorded interpretation","What the agent concluded",
                "These are model judgments. Check numerical claims against the tables. G marks a plotted "
                "point, t a tool result, C a notebook line and P a caption line. The full wording and evidence "
                "are in conclusion.json.", "AGENT REVIEW   /   FIG. 3a")
        for row in block:
            p.txt(*row,limit=B)
    p.done()
    save(out/"publication.json",dict(head=rec.head,plan=digest(lock),pdf_sha256=filehash(path),
                                     renderer=filehash(__file__),pages=p.i))
    print("Published", path)
    return path


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run",type=Path,required=True)
    p.add_argument("--out",type=Path)
    args=p.parse_args()
    publish(args.run,args.out)

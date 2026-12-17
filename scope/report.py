"""Generate an English paper-style audit report from a completed evidence bundle."""
from pathlib import Path
from .layout import Page,panel,L,R,B,TEAL,RED,INK,DIM,SOFT,PALE,RULE,PAPER
from .record import Record,load,filehash,save,digest
from .materials import NOTEBOOK
from .benchmark import BOOK
from .writing import validate_text


def plots(data,role='primary',metric=None):
    return [q for q in data if q['role']==role and (not metric or q['metric']==metric)]


def write_report(rec,path):
    rec.check()
    plan=load(rec.root/'lock.json')
    spec=plan['plan']
    diag=load(rec.root/'diagnostics.json')
    assessment=load(rec.root/'assessment.json')
    comp=load(rec.root/'comparison.json')
    text=load(rec.root/'editor.json')['revised']
    validate_text(text)
    measures=load(rec.root/'estimates.json')
    pts=comp["points"]
    summary=comp["summary"]
    c=plots(pts,metric="citations")
    d=plots(pts,metric="disruption")
    sm={v['metric']:v for v in plots(summary)}
    if len(c)!=len(d) or len(c)<2:raise ValueError('Missing curves')
    conflicts=[v for v in assessment['findings'] if v['status']=='conflict']
    bs=spec['bootstrap']
    p=Page(path,"RepliScope | Team size and scientific disruption",4)
    p.foot="Wu, Wang & Evans    /    Nature 566, 378-382 (2019)     •     Run "+digest(plan)[:12]
    p.begin("01    /    Article-level evidence","Team size and scientific disruption",
        "How does team size relate to disruption and citation impact? A reproduction of the article panel in Wu, Wang and Evans using their released research records.")
    p.block(L,195,text['finding'],B,247,11,16,'VS',INK)
    p.line(L,265,R,265)
    panel(p,L,287,B/2-11,193,'A     Disruption percentile',d,TEAL)
    panel(p,L+B/2+10,287,B/2-10,193,'B     Citations per article',c,RED)
    p.dot(L+4,501,INK,3.2,True)
    p.txt(L+13,504,'Publisher points',8.5,'VS',DIM)
    p.line(L+121,501,L+143,501,TEAL,2)
    p.dot(L+132,501,TEAL,1.9)
    p.txt(L+150,504,'Recomputed curves',8.5,'VS',DIM)
    if bs:
        p.rect(L+279,496,17,9,'#bee3d8')
        p.txt(L+303,504,f"{bs['level']:.0%} bootstrap bands",8.5,'VS',DIM)
    a=sm["disruption"]
    b=sm["citations"]
    p.block(L,527,f"Fig. 1   Each point summarizes all eligible articles at a given team size. "
       f"The two panels use separate scales. Source points are drawn as open circles. "
       f"The same {measures['display_rows']:,} articles contribute to both curves.",B,560,8.6,12.5,"VS",DIM)
    p.head(L,591,"How close are the curves?")
    p.rect(L,607,B,25,SOFT)
    columns=[(L+8,"Quantity"),(L+233,"One author"),(L+319,"Ten authors"),(L+407,"Mean |error|"),(R-8,"Max |error|")]
    for j,(xx,title) in enumerate(columns):
        p.txt(xx,623,title,8.3,'VB',INK,'right' if j else 'left')
    for i,(title,r) in enumerate([('Disruption, percentile points',a),('Citations per article',b)]):
        y=649+25*i
        p.txt(L+8,y,title,9,'VS')
        for j,key in enumerate(['first','last','mae','max_abs']):
            p.txt(columns[j+1][0],y,format(r[key],'.2f' if j<2 else '.3f'),9,'VB',INK,'right')
        p.line(L,y+8,R,y+8)
    p.block(L,706,f"Each size receives equal weight in the error summary. {sum(q['exact_1e_8'] for q in (a,b))} of "
        f"{len(c)+len(d)} primary points match their published value to within 0.00000001. "
        "The source workbook was opened only after the estimates had been written and hashed.",B,742,9.4,14)
    p.block(L,759,"The article sample spans 1954 to 2014. Disruption is a precomputed measure of later citation patterns. "
        "This analysis does not reconstruct the citation network or estimate the effect of adding a collaborator.",B,785,8.6,12,'VS',DIM)

    p.begin("02    /    Source audit","Which method fits the published points?",
        "The agent compared the caption with the active assignments that feed the plot. It recorded candidate expressions before seeing the publisher's numerical series.")
    p.block(L,193,text['methods'],B,237,10.5,15)
    p.rect(L,255,B,71,SOFT)
    if conflicts:
        f=conflicts[0]
        refs='  /  '.join(f['evidence'])
        p.txt(L+12,273,'FLAGGED BY THE AGENT     '+refs,8.1,'VB',TEAL,limit=B-24)
        p.block(L+12,292,f["paper"]+" "+f["code"],B-24,318,9.2,12.7)
    else:
        p.block(L+12,279,"The final audit did not identify an explicit incompatibility. Analysis variants below are preserved as submitted.",B-24,317)
    p.txt(L,348,'Candidate expressions and errors',12.3,'VB')
    p.txt(L,368,'ID     ROLE',7.6,'VB',DIM)
    p.txt(L+110,368,'EXPRESSION FROM THE LOCKED PLAN',7.6,'VB',DIM)
    p.txt(R,368,'MAE',7.6,'VB',DIM,'right')
    p.line(L,374,R,374,INK)
    if len(summary)>8:raise ValueError('Too many variants for report')
    step=min(33,192/len(summary))
    for i,item in enumerate(summary):
        s=spec['series'][int(item['id'][1:])-1]
        y=374+step*i+step*.57
        color=TEAL if item['metric']=='disruption' else RED
        p.txt(L,y,item['id'],8.8,'VB',color)
        p.txt(L+26,y,s['role'].capitalize(),8.2,'VS',DIM)
        p.block(L+110,y-3,s['expr'].replace(',',', ').replace('  ',' '),B-159,y+8,8,10,'Courier',INK)
        p.txt(R,y,f"{item['mae']:.3f}",8.8,'VB',color,'right')
        p.line(L,y+step*.40,R,y+step*.40)
    p.block(L,588,"MAE is mean absolute error across team sizes. Green rows use percentile points. Orange rows use citations. "
        "Only primary rows follow the selected implementation. Other rows test different rules, including exploratory ones.",B,621,8.5,12,'VS',DIM)
    p.head(L,653,"How to read the expressions")
    p.block(L,676,"The input W contains a row for each article. Group fields refer to articles with the indicated number of authors. "
       "The all_ prefix selects a complete column before any group filter. A sample is drawn once without replacement and shared by all groups. "
       "Percentile ranks average the positions of ties.",B,729,9.6,14)
    p.block(L,749,"P denotes lines in the extracted figure caption. C and L denote one-based notebook cell and line numbers, "
          f"including Markdown cells. The final audit flagged {len(conflicts)} explicit conflict{'s' if len(conflicts)!=1 else ''}. Full findings are in assessment.json.",B,781,8.5,12,'VS',DIM)

    p.begin("03    /    Point comparison","Where do differences remain?",
        "Each signed error equals the recomputed value minus its published counterpart. The rows below are primary estimates only. Rounding is for display.")
    p.txt(L,197,'ARTICLE COUNTS',7.8,'VB',DIM)
    p.txt(L+177,197,'DISRUPTION PERCENTILE',7.8,'VB',TEAL)
    p.txt(L+356,197,'CITATIONS',7.8,'VB',RED)
    p.rect(L,207,B,23,PALE)
    heads=['Authors','Articles','Source','Run','Error','Source','Run','Error']
    xx=[L+48,L+125,L+210,L+263,L+312,L+390,L+443,R-5]
    for x,title in zip(xx,heads):p.txt(x,222,title,8.6,'VB',INK,'right')
    for i,(rd,rc) in enumerate(zip(d,c)):
        y=247+21*i
        if rd['team']!=rc['team'] or rd['n']!=rc['n']:raise ValueError('Unaligned group')
        items=[str(rd['team']),f"{rd['n']:,}"]+[format(m[k],'+.3f' if k=='delta' else '.3f') for m in (rd,rc) for k in ('source','estimate','delta')]
        for j,value in enumerate(items):
            p.txt(xx[j],y,value,8.6,'VB' if j in (4,7) else 'VS',TEAL if j==4 else RED if j==7 else INK,'right')
        p.line(L,y+6,R,y+6)
    p.head(L,476,"Reference draw diagnostic")
    if 'coverage' in diag:
        p.block(L,498,f"The agent requested {diag['repeats']} fresh reference draws while keeping each group statistic fixed. "
                f"{diag['coverage']} of {len(diag['points'])} published values fall inside the middle 95% of their respective simulated ranks. The locked estimates are unchanged.",B,539,9.6,14)
        sample=diag['points']
        p.txt(L,562,'Authors',8.3,'VB',INK)
        for i,r in enumerate(sample):
            xx=L+76+i*((B-82)/(len(sample)-1))
            p.txt(xx,562,r['team'],8,'VB',DIM,'center')
        for j,(key,label) in enumerate([('p975','Upper'),('source','Source'),('p025','Lower')]):
            y=583+19*j
            p.txt(L,y,label,8.3,'VS',DIM)
            for i,r in enumerate(sample):
                xx=L+76+i*((B-82)/(len(sample)-1))
                mark=key=='source' and not r['inside']
                p.txt(xx,y,f"{r[key]:.2f}",8,'VB' if key=='source' else 'VS',RED if mark else INK,'center')
        p.line(L,568,R,568)
        p.line(L,630,R,630)
    else:
        p.block(L,513,diag['note'],B,563)
    p.block(L,654,text["uncertainty"],B,706,10.1,14.5)
    if bs:
        p.block(L,731,f"The bands on page 1 come from a separate bootstrap procedure. "
            f"Each of {bs['repeats']} bootstrap draws uses {bs['fraction']:.0%} of the original group size, sampled with replacement. "
            "These are reconstructed bands. Their endpoints are not available in the comparison workbook.",B,781,9,13,'VS',DIM)

    p.begin("04    /    Execution record","What the agent could inspect",
        "A source-guided reproduction with a delayed numerical comparison. The development team had already seen the source data. This is not an independent blind trial.")
    count=sum(ev['action']=='receive' for ev in rec.events)
    model=next((ev['model'] for ev in rec.events if ev['action']=='send'),'offline')
    p.txt(L,194,'MODEL',8.2,'VB',DIM)
    p.txt(L+184,194,'PROVIDER RESPONSES',8.2,'VB',DIM)
    p.txt(L+341,194,'LOCKED SEED',8.2,'VB',DIM)
    for x,value in [(L,model),(L+184,count),(L+341,plan['seed'])]:
        p.txt(x,215,value,11.3,'VB',TEAL,limit=170)
    p.line(L,228,R,228)
    stages=[('discovered','Initial reading','Primary documents and data profile. Original notebook outputs excluded.'),
      ('resolved','Source review','Read-only dependency tracing, referee notes and final assessment.'),
      ('locked','Plan sealed','Group rule, formulas, draw settings and executable components hashed.'),
      ('computed','Values sealed','Row counts and all candidate estimates written to the run directory.'),
      ('benchmark_access','Targets released','Publisher workbook, worksheet a_main, joined on team size.'),
      ('edited','Text reviewed','The writing step sees both tables. It cannot change the frozen estimates.')]
    for i,(act,ttl,msg) in enumerate(stages):
        y=252+i*34
        ev=next(e for e in rec.events if e["action"]==act)
        p.txt(L,y,ev['at'][11:19]+' UTC',8,'VS',DIM)
        p.txt(L+81,y,ttl,8.6,'VB')
        p.block(L+184,y,msg,B-184,y+14,8.5,11.6)
    p.line(L,452,R,452)
    p.head(L,481,"Coverage and limitations")
    p.block(L,503,f"The released table contains {measures['input_rows']:,} rows. The displayed groups cover "
          f"{measures['display_rows']:,} rows, leaving {measures['outside_display']:,} outside the plot. "
          "The table does not provide unique work IDs or dated citation edges.",B,540,9.6,14)
    p.block(L,556,text['scope'],B,602,9.6,14)
    p.head(L,635,"Primary sources and reproducibility")
    p.link(L,658,"Wu, L., Wang, D. & Evans, J. A. (2019). Large teams develop and small teams disrupt science and technology.",
           "https://doi.org/10.1038/s41586-019-0941-9",B)
    p.link(L,680,"Authors' research page","https://lingfeiwu.github.io/smallTeams/",145)
    p.link(L+165,680,"Analysis notebook",NOTEBOOK,140)
    p.link(L+330,680,"Nature source workbook",BOOK,155)
    p.block(L,706,"The evidence directory includes machine-readable responses, the locked program, all candidate estimates and pointwise errors. "
        "Hashes detect changes relative to the supplied record. They do not constitute an external timestamp or an independent attestation.",B,745,8.9,13,'VS',DIM)
    p.txt(L,770,"Plan SHA-256   "+digest(plan),8,'Courier',DIM,limit=B)
    p.done()


def render(rec):
    rec.stage('report')
    from .execute import assert_locked
    assert_locked(rec)
    path=rec.root/'RepliScope-Fig2a.pdf'
    if path.exists():raise FileExistsError(path)
    write_report(rec,path)
    rec.emit('report',path=path.name,sha256=filehash(path),renderer=filehash(__file__))
    return path


if __name__=='__main__':
    import sys
    r=Record(sys.argv[1])
    write_report(r,Path(sys.argv[2])) if len(sys.argv)>2 else render(r)


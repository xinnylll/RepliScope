"""Runs only after estimates are sealed. Read source points, never rewrite a fit."""
import ast
import math
from pathlib import Path
import numpy as np
from openpyxl import load_workbook
from .compute import Expression,Runtime
from .execute import assert_locked,tabulate
from .materials import raw,COLUMNS
from .record import Live,Record,digest,filehash,load

BOOK="https://static-content.springer.com/esm/art%3A10.1038%2Fs41586-019-0941-9/MediaObjects/41586_2019_941_MOESM4_ESM.xlsx"
BOOK_SHA="245568dfeff1ee0dbaf04eb25c38ab20d4814b29cc12d38b4f7a65a055f359e6"


def targets(folder):
    path=Path(folder)/"s4.xlsx"
    if filehash(path)!=BOOK_SHA:
        raise ValueError('Unrecognized reference workbook')
    book=load_workbook(path,data_only=True,read_only=True)
    try:
        raw_rows=list(book["a_main"].values)
    finally:
        book.close()
    if raw_rows[0][1:]!=("Citations","Disruption percentile","Team size"):
        raise ValueError('Schema drift')
    values={}
    for _,x,y,k in raw_rows[1:]:
        if k in values or not all(map(math.isfinite,(x,y,k))):
            raise ValueError('Invalid target')
        values[k]={"citations":x,"disruption":y}
    return values


def compare(points,reference):
    joined=[]
    by={}
    for p in points:
        y=reference[p["team"]][p["metric"]]
        delta=p['estimate']-y
        row={**p,"source":y,"delta":delta,"abs_delta":abs(delta)}
        joined.append(row)
        by.setdefault(p['id'],[]).append(row)
    checks=[]
    for key,seq in by.items():
        seq=sorted(seq,key=lambda q:q['team'])
        if [r['team'] for r in seq]!=sorted(reference):
            raise ValueError('Every series must provide exactly one point per source key')
        errors=[r["abs_delta"] for r in seq]
        worst=max(seq,key=lambda q:q['abs_delta'])
        checks.append(dict(id=key,metric=seq[0]['metric'],role=seq[0]['role'],points=len(seq),
           first=seq[0]['estimate'],last=seq[-1]['estimate'],
           mae=math.fsum(errors)/len(errors),max_abs=max(errors),worst_team=worst['team'],
           exact_1e_8=sum(int(x<1e-8) for x in errors)))
    return joined,checks


def score(rec,data):
    rec.stage("compared")
    assert_locked(rec)
    if not any(e["action"]=="computed" for e in rec.events):
        raise ValueError('Estimates required before opening reference')
    measurements=load(rec.root/'estimates.json')
    rec.emit('benchmark_access',sheet='a_main',object_sha256=BOOK_SHA,component=filehash(__file__))
    rows,summary=compare(measurements['points'],targets(data))
    tabulate(rec,"point_errors.csv",rows)
    tabulate(rec,"series_errors.csv",summary)
    return rec.seal("comparison.json",dict(points=rows,summary=summary),'compared')


def random_reference(rec,data,series_id,reps=200):
    """Post-lock diagnostic. Repeat an existing random reference while preserving group values."""
    lock=assert_locked(rec)
    plan=lock["plan"]
    pos=int(series_id[1:])-1
    line=plan['series'][pos]
    expr=Expression(line["expr"])
    if expr.ops[0]!='rank' or expr.ops[1][0]!='sample':
        raise ValueError('Unsupported diagnostic')
    ref=Expression(ast.unparse(expr.tree.args[0]))
    stat=Expression(ast.unparse(expr.tree.args[1]))
    arr=raw(data)
    full=Runtime(arr,lock['seed'])
    x=arr[:,COLUMNS.index(plan['group'])]
    use=full.apply(Expression(plan['filter']),arr)
    vals=[p for p in load(rec.root/'comparison.json')['points'] if p['id']==series_id]
    keys=[r['team'] for r in vals]
    frozen=[full.value(stat,arr[use&(x==k)]) for k in keys]
    ranks=[]
    for j in range(1,reps+1):
        r=Runtime(arr,(lock['seed']+j)%(2**32))
        ranks.append(r.percentileofscore(r.apply(ref,arr),np.asarray(frozen)))
    rng=np.quantile(ranks,[.025,.975],axis=0)
    rows=[dict(team=k,scalar=frozen[i],source=vals[i]['source'],p025=float(rng[0,i]),p975=float(rng[1,i]),
               inside=bool(rng[0,i]<=vals[i]['source']<=rng[1,i])) for i,k in enumerate(keys)]
    tabulate(rec,"draw_check.csv",rows)
    return {"id":series_id,"repeats":reps,"seed_offsets":[1,reps],"points":rows,
            "coverage":sum(r["inside"] for r in rows),
            "meaning":"Uncertainty in the finite reference draw alone; no curve or seed is reselected."}


DIAG="""You have completed a locked scientific reproduction. Assess the discrepancies from the
newly available benchmark. Decide whether an available diagnostic could clarify outstanding
variation. A diagnostic only describes the existing result. No changes to locked curves or
selection by closeness are permitted. If no tool is helpful, select none. Return JSON:
{"tool":"one available name, or none","id":"eligible ID or null","purpose":"short, falsifiable question"}."""


def diagnose(rec,live,data):
    lock=assert_locked(rec)
    result=load(rec.root/'comparison.json')
    eligible=[]
    for i,item in enumerate(lock['plan']['series'],1):
        op=Expression(item['expr']).ops
        if op[0]=='rank' and op[1][0]=='sample' and item['role']=='primary':
            eligible.append(f"S{i}")
    tools={"repeat_reference":{"eligible":eligible,"description":"Repeat a random reference draw while fixing all other calculations. Compare each target to the middle 95% of draws."}} if eligible else {}
    action=live.ask(DIAG,{"task":lock['task'],"spec":lock['plan'],"summary":result['summary'],
                        "tools":tools},"diagnostic_choice",620)
    rec.seal('tool_choice.json',action)
    if action.get('tool')=='repeat_reference' and action.get('id') in eligible:
        outcome=random_reference(rec,data,action['id'])
    else:
        outcome={"note":"No eligible diagnostic selected."}
    return rec.seal('diagnostics.json',outcome,'diagnosed')


if __name__=='__main__':
    import sys
    rec=Record(sys.argv[1])
    data=sys.argv[2]
    score(rec,data)
    diagnose(rec,Live(rec),data)


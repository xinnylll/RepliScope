"""Deterministic grouped computation. This module never reads a benchmark."""
from pathlib import Path
import ast
import csv
import numpy as np
from .materials import COLUMNS,raw
from .compute import Runtime, Expression
from .record import Record, load, digest, filehash


def tabulate(rec,name,rows):
    dest=rec.root/name
    with dest.open('x',encoding='utf-8',newline='') as s:
        w=csv.DictWriter(s,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    rec.emit('table',path=name,sha256=filehash(dest),rows=len(rows))


def interval(rt,expr,subset,bs,rng):
    # Support both a transformed scalar with a fixed reference (transform interval
    # endpoints) and generic statistics (quantiles of the output replicates).
    transform=None
    if expr.ops[0]=='rank':
        _,ref,arg=expr.ops
        names={n.id for n in ast.walk(expr.tree.args[0]) if isinstance(n,ast.Name)}
        if not names.intersection(COLUMNS):
            transform=rt.apply(Expression(ast.unparse(expr.tree.args[0])),subset)
            expr=Expression(ast.unparse(expr.tree.args[1]))
    vals=[]
    size=max(1,int(len(subset)*bs["fraction"]))
    for _ in range(bs["repeats"]):
        draw=rng.integers(0,len(subset),size=size)
        vals.append(rt.value(expr,subset[draw]))
    tail=(1-bs["level"])/2
    endpoints=np.quantile(vals,[tail,1-tail])
    if transform is not None:
        endpoints=rt.percentileofscore(transform,endpoints)
    return list(map(float,endpoints))


def calculate(arr,plan,seed):
    rt=Runtime(arr,seed)
    rng=np.random.default_rng(seed)
    key=arr[:,COLUMNS.index(plan['group'])]
    selection=np.asarray(rt.apply(Expression(plan["filter"]),arr))
    if selection.dtype.kind!='b' or selection.shape not in [(),(len(arr),)]:
        raise ValueError('Filter must be boolean')
    flt=np.broadcast_to(selection,(len(arr),))
    compiled=[Expression(s['expr']) for s in plan['series']]
    points=[]
    for k in range(plan["start"],plan["stop"]+1):
        group=arr[(key==k)&flt]
        if not len(group): raise ValueError('Empty display group')
        for ix,(series,expr) in enumerate(zip(plan['series'],compiled),1):
            estimate=rt.value(expr,group)
            low=high=None
            if series["role"]=="primary" and plan["bootstrap"]:
                low,high=interval(rt,expr,group,plan["bootstrap"],rng)
            points.append(dict(id=f"S{ix}",metric=series['metric'],role=series["role"],team=k,
                               n=len(group),estimate=estimate,low=low,high=high))
    n=sum(p["n"] for p in points if p['id']=='S1')
    return {"input_rows":len(arr),"passed_filter":int(flt.sum()),"display_rows":n,
            "outside_display":len(arr)-n,"points":points}


def assert_locked(rec):
    rec.check()
    locked=load(rec.root/'lock.json')
    seal=[e for e in rec.events if e['action']=='locked']
    if len(seal)!=1 or locked['prior_event']!=seal[0]['previous']:
        raise ValueError("Invalid plan chain")
    if digest(load(rec.root/'assessment.json'))!=locked['assessment']:
        raise ValueError("Assessment changed")
    if load(rec.root/"job.json")['resources']!=locked["inputs"]:
        raise ValueError('Evidence changed')
    for mod,sha in locked['engine'].items():
        if filehash(Path(__file__).with_name(mod))!=sha:
            raise ValueError('Locked engine changed; create a new run and document why')
    return locked


def run(rec,data):
    rec.stage('computed')
    locked=assert_locked(rec)
    arr=raw(data)
    rec.emit('execute',label='locked expression program',plan_hash=digest(locked))
    result=calculate(arr,locked['plan'],locked['seed'])
    tabulate(rec,"estimates.csv",result["points"])
    return rec.seal('estimates.json',result,'computed')


if __name__=="__main__":
    import sys
    from .lock import lock
    from .review import context
    rec,docs,job=context(sys.argv[1],sys.argv[2])
    lock(rec,job,docs,load(rec.root/'assessment.json'),load(rec.root/'validated.json'))
    run(rec,sys.argv[2])


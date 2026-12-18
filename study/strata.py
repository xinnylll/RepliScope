"""Independent article-level check of every frozen cell, separate from model execution.

Ranks are assigned once using contiguous tie runs, without the experiment's per-paper
binary search. The sign decomposition and a shared-draw control are reviewer analyses.
"""
import argparse
import math
import random
from bisect import bisect_left, bisect_right
from pathlib import Path

import numpy as np

from investigation.tools import mask
from scope.materials import COLUMNS, raw
from scope.record import load
from scope.verify import require
from .balance import counts
from .trends import encode

BASE=Path(__file__).resolve().parents[1]


def rank_all(values):
    require(values.ndim==1 and values.size>0 and np.isfinite(values).all(),"Expected finite scores")
    ids=np.argsort(values,kind="stable")
    ordered=values[ids]
    stops=np.r_[0,np.flatnonzero(ordered[1:]!=ordered[:-1])+1,len(values)]
    average=(stops[1:]+stops[:-1]+1)*(50./len(values))
    ranks=np.empty(len(values),dtype=float)
    ranks[ids]=np.repeat(average,np.diff(stops))
    return ordered,ranks


def locate(ordered,q):
    low=bisect_left(ordered,q)
    high=bisect_right(ordered,q)
    return (low+high+(low!=high))*(50./len(ordered))


def classify(values,ranks):
    require(values.shape==ranks.shape and np.isfinite(ranks).all(),"Invalid rank vector")
    result=counts(values)
    parts=[]
    for k,which in (("positive",values>0),("zero",values==0),("negative",values<0)):
        n=result[k]
        avg=float(np.mean(ranks[which])) if n else None
        result["rank_"+k]=avg
        if n:
            parts.append(n*avg)
    require(math.isclose(math.fsum(parts)/len(values),float(ranks.mean()),abs_tol=1e-11),
            "Sign decomposition inconsistent with article ranks")
    return result


def evaluate(data):
    root=BASE/"runs/sensitivity/evidence"
    lock=load(root/"lock.json")
    fixed=lock["fixed"]
    table={arm:{(r["team"],r["band"]):r for r in load(root/arm/"measurements.json")["rows"]}
           for arm in ("source","archive")}
    original=load(BASE/"runs/fig3a/evidence/estimates.json")
    w=raw(data)
    scores=np.ascontiguousarray(w[:,COLUMNS.index("disruption")])
    authors=np.ascontiguousarray(w[:,COLUMNS.index(fixed["group"])])
    eligible=mask(w,fixed["filter"])
    full,ranks=rank_all(scores)
    require(len(w)==original["population"],"Reference population changed")
    selected=random.Random(lock["seed"]).sample(range(len(w)),10000)
    draw=np.sort(scores[selected])
    results=[]
    for band in fixed["bands"]:
        use=eligible & mask(w,band["where"])
        for team in range(fixed["start"],fixed["stop"]+1):
            key=team,band["label"]
            indices=np.flatnonzero(use & (authors==team))
            d,r=scores[indices],ranks[indices]
            mean,median=float(d.mean()),float(np.median(d))
            shared=[locate(draw,mean),locate(draw,median),locate(full,mean)]
            observed={"source":shared+[mean,median,math.log(mean+2)],
                      "archive":shared+[float(r.mean()),float(np.median(r)),locate(full,median)]}
            for arm,values in observed.items():
                old=table[arm][key]
                require(len(d)==old["n"] and
                        all(math.isclose(old[f"v{i}"],z,rel_tol=1e-12,abs_tol=1e-12)
                            for i,z in enumerate(values)),"Independent check failed on "+old["cell"])
            # Score individual papers against exactly the baseline draw for an extra paired control.
            a,b=np.searchsorted(draw,d,side="left"),np.searchsorted(draw,d,side="right")
            drawn=float(np.mean((a+b+(a!=b))*(50./len(draw))))
            results.append(dict(cell=table["archive"][key]["cell"],band=band["label"],team=team,
                                **classify(d,r),mean_D=mean,full_group=shared[2],
                                full_paper=observed["archive"][3],draw_group=shared[0],draw_paper=drawn))
    require(len(results)==len(original["rows"]) and
            sum(row["articles"] for row in results)==original["included"],"Incomplete article coverage")
    return results


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--data",type=Path,required=True)
    a=parser.parse_args()
    rows=evaluate(a.data)
    with a.out.open("xb") as file:
        file.write(encode(rows))
    print("PASS all locked measurements and sign counts in",len(rows),"cells")

"""Post-run numerical audit. This module is never imported by the investigation."""
import argparse
import ast
from decimal import Decimal
from functools import lru_cache
import math
from pathlib import Path
import numpy as np

from scope.materials import raw, COLUMNS
from scope.record import load, save, digest
from scope.verify import require
from .check import BASE, ledger

RUN = BASE/"runs/fig3a"
AUDIT = BASE/"deliverables/study/numerical_audit.json"


@lru_cache(maxsize=16)
def denominator(population, size):
    return math.comb(population, size)


def lower_tail(population, successes, size, cut):
    """P(X <= cut) in uniform sampling without replacement, by adjacent masses."""
    require(0 <= successes <= population and 0 < size <= population, "Invalid counts")
    low = max(0, size-(population-successes))
    high = min(size, successes)
    if cut < low:
        return 0.
    if cut >= high:
        return 1.
    pivot = min(cut, ((size+1)*(successes+1))//(population+2))
    pivot = max(low, min(pivot, high))
    weight = (math.comb(successes,pivot) * math.comb(population-successes,size-pivot)
              / denominator(population,size))
    def terms():
        yield weight
        prob = weight
        for k in range(pivot,low,-1):
            prob *= (k*(population-successes-size+k))/((successes-k+1)*(size-k+1))
            if prob == 0.:
                break
            yield prob
        prob = weight
        for k in range(pivot,cut):
            prob *= ((successes-k)*(size-k))/((k+1)*(population-successes-size+k+1))
            yield prob
    return min(1.,math.fsum(terms()))


def tails(n, size, less, equal, source):
    """Conservative discrete tail bounds with allowance for rounding to hundredths.

    If the rank at q is at most y, the sample count strictly below q is at most
    floor(size*y/100). For a high rank, apply the same argument to observations
    strictly above q. Ties can only make these one-sided bounds conservative.
    """
    value = Decimal(str(source))
    half = Decimal("0.005")
    max_below = int((value+half)*size/100)
    max_above = int((100-value+half)*size/100)
    lo = lower_tail(n,less,size,max_below)
    hi = lower_tail(n,n-less-equal,size,max_above)
    return dict(below=less, equal=equal, max_below=max_below, max_above=max_above,
                lower_tail_bound=lo, upper_tail_bound=hi,
                two_sided_bound=min(1.,2*min(lo,hi)))


def recheck(data):
    rec=ledger(RUN/"evidence")
    require(rec.events[-1]["action"]=="complete","Run must close before publication checks")
    plan=load(rec.root/"lock.json")
    comparison=load(rec.root/"comparison.json")
    points=comparison["rows"]
    expr=ast.parse(plan["plan"]["expr"],mode="eval").body
    require(isinstance(expr,ast.Call) and ast.unparse(expr.func)=="percentileofscore" and
            ast.unparse(expr.args[0].func)=="sample", "Need an empirical reference draw")
    field=ast.unparse(expr.args[0].args[0])
    require(field.startswith("all_"),"Requires an unfiltered reference")
    size=ast.literal_eval(expr.args[0].args[1])
    arr=raw(data)
    reference=np.sort(arr[:,COLUMNS.index(field[4:])])
    n=len(reference)
    rows=[]
    for p in points:
        left,right=[int(np.searchsorted(reference,p["stat"],side=side)) for side in ("left","right")]
        bounds=tails(n,size,left,right-left,p["source"])
        rows.append(dict(cell=p["cell"],full_reference=50*(left+right+int(left<right))/n,
                         source=p["source"],stat=p["stat"], **bounds,
                         family_bound=min(1.,len(points)*bounds["two_sided_bound"])))
    return dict(type="post-run conditional reference-draw check", parent_event=rec.head,
                sample_size=size, population=n, field=field, plan=digest(plan), rows=rows)


def validate_scipy(facts):
    from scipy.stats import hypergeom
    n, size=facts["population"],facts["sample_size"]
    for d in facts["rows"]:
        for count, limit, bound in (
            (d["below"],d["max_below"],d["lower_tail_bound"]),
            (n-d["below"]-d["equal"],d["max_above"],d["upper_tail_bound"])):
            result=float(hypergeom.cdf(limit,n,count,size))
            require(math.isclose(result,bound,rel_tol=2e-7,abs_tol=1e-300), f"Tail check failed {result} / {bound}")
    print("PASS SciPy cross-check of both tails for",len(facts["rows"]),"plotted points")


if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--data", type=Path, required=True)
    a.add_argument("--out", type=Path)
    a.add_argument("--scipy",action="store_true")
    args=a.parse_args()
    value=recheck(args.data)
    if args.scipy:
        validate_scipy(value)
    if args.out:
        save(args.out,value)
    else:
        require(value == load(AUDIT),"Changed numerical audit")
    print("First five by adjusted tail bound")
    for item in sorted(value["rows"], key=lambda x:x["family_bound"])[:5]:
        print(item["cell"], item["full_reference"], item["two_sided_bound"], item["family_bound"])

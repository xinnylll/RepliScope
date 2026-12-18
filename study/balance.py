"""Post-run sign counts for the original Fig. 2a article groups, outside all model inputs."""
import argparse
import csv
from pathlib import Path

import numpy as np

from scope.materials import COLUMNS, raw
from scope.record import load
from scope.verify import require
from investigation.tools import mask

BASE = Path(__file__).resolve().parents[1]
DEST = BASE/"deliverables/study/balance.csv"


def counts(scores):
    require(scores.ndim==1 and len(scores)>0 and np.isfinite(scores).all(), "Need finite article scores")
    result = dict(articles=len(scores), positive=int(np.count_nonzero(scores>0)),
                  zero=int(np.count_nonzero(scores==0)), negative=int(np.count_nonzero(scores<0)))
    require(sum(result[k] for k in ("positive","zero","negative"))==len(scores), "Class totals")
    for k in ("positive","zero","negative"):
        result["pct_"+k] = f"{100*result[k]/len(scores):.8f}"
    return result


def calculate(data):
    w = raw(data)
    plan = load(BASE/"runs/release/evidence/lock.json")["plan"]
    ref = load(BASE/"deliverables/study/fig2a/sensitivity.json")
    eligible = mask(w, plan["filter"])
    teams = w[:,COLUMNS.index(plan["group"])]
    d = w[:,COLUMNS.index("disruption")]
    require([r["team"] for r in ref["points"]]==list(range(plan["start"],plan["stop"]+1)),
            "Unexpected group labels")
    rows = []
    for r in ref["points"]:
        scores = d[eligible & (teams==r["team"])]
        check = counts(scores)
        require(len(scores)==r["n"] and abs(float(scores.mean())-r["raw_mean"]) < 1e-14,
                "Sign counts must refer to the original article groups")
        rows.append(dict(team=r["team"],**check))
    return rows


def publish(data, path):
    rows = calculate(data)
    with path.open("x",encoding="utf-8",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print("Published",path,"from",sum(r["articles"] for r in rows),"articles")
    return rows


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    publish(args.data,args.out)

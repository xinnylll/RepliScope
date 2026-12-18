"""Summarize every measured series, separately for each plan, after both trials."""
import argparse
import csv
from io import StringIO
from pathlib import Path
from statistics import linear_regression

from replay_checks import require
from scope.record import load


def summarize(rows, field):
    ordered=sorted(rows,key=lambda r:r["team"])
    x=[r["team"] for r in ordered]
    y=[r[field] for r in ordered]
    require(len(x)>=2 and len(set(x))==len(x),"Missing or repeated observation")
    delta=[b-a for a,b in zip(y,y[1:])]
    return dict(articles=sum(r["n"] for r in ordered),first_team=x[0],last_team=x[-1],
                first_value=y[0],last_value=y[-1],last_minus_first=y[-1]-y[0],
                slope=linear_regression(x,y).slope,up=sum(d>0 for d in delta),
                flat=delta.count(0),down=sum(d<0 for d in delta))


def all_series(base):
    results=[]
    for arm in ("source","archive"):
        folder=base/"runs/sensitivity/evidence"/arm
        observed=load(folder/"measurements.json")
        rows=observed["rows"]
        bands=list(dict.fromkeys(r["band"] for r in rows))
        for column,expr in observed["fields"].items():
            if column in observed["failures"]:
                continue
            for band in bands:
                group=[r for r in rows if r["band"]==band]
                stat=summarize(group,column)
                results.append(dict(arm=arm,field=column,formula=expr,band=band,**stat))
    return results


def encode(rows):
    file=StringIO(newline="")
    writer=csv.DictWriter(file,fieldnames=list(rows[0]),lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({k:format(v,".11g") if isinstance(v,float) else v
                         for k,v in row.items()})
    return file.getvalue().encode("utf-8")


def verify(base):
    rows=all_series(base)
    require((base/"deliverables/study/trends.csv").read_bytes()==encode(rows),
            "Trend table disagrees with measurements")
    return rows


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    p=parser.parse_args().out
    rows=all_series(Path(__file__).resolve().parents[1])
    with p.open("xb") as f:
        f.write(encode(rows))
    print(len(rows),"series by band")

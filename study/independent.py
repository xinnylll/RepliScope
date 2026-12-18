"""Optional post-run cross-check using SciPy and an independent grouping implementation.

This check reads archived outputs only after forming independent article groups.
It is never imported by the model runner. Use SciPy 1.16.3 in addition to the study pins.
"""
import argparse
import math
from pathlib import Path
import random

from openpyxl import load_workbook
import numpy as np
from scipy.stats import percentileofscore

from scope.record import load, filehash
from .check import BASE, require


def check(folder):
    recorded=BASE/"runs/fig3a/evidence"
    reg=load(BASE/"protocols/fig3a.json")
    data=folder/"papers.npy"
    require(filehash(data)==reg["input_hashes"][data.name],"Wrong input table")
    arr=np.load(data, allow_pickle=False,mmap_mode="r")
    teams,citations,scores = arr[:,0], arr[:,1], arr[:,2]
    levels=[0,10,50,75,90,95,100]
    cut=np.percentile(citations,levels[1:-1])
    # Cell 19 places the first tied boundary in the lower bin and the others in the upper.
    edges=cut.copy()
    edges[0]=np.nextafter(edges[0], np.inf)
    labels=[f"{a}-{b}" for a,b in zip(levels,levels[1:])]
    group={}
    for k in range(1,11):
        ix=np.flatnonzero((teams==k)&(citations>0))
        which=np.digitize(citations[ix],edges,right=False)
        amounts=scores[ix]
        for pos, label in enumerate(labels):
            selected=amounts[which==pos]
            group[k,label]=(len(selected),float(np.mean(selected,dtype=np.longdouble)))
    lock=load(recorded/"lock.json")
    seed=lock["seed"]
    reference=scores[random.Random(seed).sample(range(len(scores)),10000)]
    require(filehash(folder/"s5.xlsx")==reg["reference_sha256"],"Wrong worksheet")
    wb=load_workbook(folder/"s5.xlsx",read_only=True,data_only=True)
    try:
        cells=list(wb["a"].values)
    finally:
        wb.close()
    source={(r[-1],heading.rstrip("%")):v for r in cells[1:]
            for heading,v in zip(cells[0][1:-1],r[1:-1],strict=True)}
    result=load(recorded/"comparison.json")
    records={(r["team"],r["band"]):r for r in result["rows"]}
    require(set(records)==set(group)==set(source),"Group key mismatch")
    observed=[]
    for key,(n,mean) in group.items():
        r=records[key]
        value=float(percentileofscore(reference,mean,kind="rank"))
        require(r["n"]==n and abs(r["stat"]-mean)<1e-14, f"Input mismatch {key}")
        require(abs(r["estimate"]-value)<1e-10 and r["source"]==source[key],f"Point mismatch {key}")
        observed.append(abs(value-source[key]))
    require(abs(math.fsum(observed)/len(observed)-result["summary"]["mae"])<1e-10,"Independent MAE differs")
    print("PASS independent SciPy comparison,",len(records),"keys, counts, means, estimates and publisher values")
    print("Cut points",cut.tolist(),"  Articles",sum(t[0] for t in group.values()))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data",type=Path,required=True)
    check(p.parse_args().data)

"""Keyed, late access to the journal worksheet. No analysis options enter this adapter."""
import math
from pathlib import Path
from openpyxl import load_workbook

from scope.record import load, filehash, digest
from scope.execute import tabulate
from scope.verify import require
from .design import band_key

BOOK = ("https://static-content.springer.com/esm/art%3A10.1038%2Fs41586-019-0941-9/"
        "MediaObjects/41586_2019_941_MOESM5_ESM.xlsx")
SHA = "3dcc5ccff8c0198ff58aa902b1f86d04a9e60b68d57ea3f140909b0ed9b20ef8"


def targets(rows):
    header = rows[0]
    require(header[-1] == "Team size", "Missing team key")
    labels = [band_key(v) for v in header[1:-1]]
    require(labels and len(set(labels)) == len(labels), "Duplicate series label")
    result = {}
    for row in rows[1:]:
        k = row[-1]
        require(len(row) == len(header) and type(k) in (int,float) and math.isfinite(k)
                and k == int(k), "Invalid row key")
        for label, v in zip(labels, row[1:-1], strict=True):
            idx = (int(k), label)
            require(idx not in result and type(v) in (int,float) and math.isfinite(v)
                    and 0 <= v <= 100, "Duplicate or invalid point")
            result[idx] = float(v)
    return result


def join(rows, reference):
    keys = [(p["team"], p["band"]) for p in rows]
    require(len(keys) == len(set(keys)) and set(keys) == set(reference),
            "Locked and published keys do not match exactly. No fitting or partial scoring.")
    return [dict(p, source=reference[k], error=p["estimate"]-reference[k]) for p,k in zip(rows, keys)]


def describe(rows):
    """Fixed descriptive endpoints and OLS slopes, equal weight per plotted point."""
    results = []
    for label in sorted({p["band"] for p in rows}, key=lambda s:int(s.split("-")[0])):
        series = sorted((p for p in rows if p["band"] == label), key=lambda p:p["team"])
        d = dict(band=label, n=sum(r["n"] for r in series), points=len(series),
                 mae=math.fsum(abs(r["error"]) for r in series)/len(series),
                 max_abs=max(abs(r["error"]) for r in series))
        x = [p["team"] for p in series]
        center = math.fsum(x)/len(x)
        denom = math.fsum((v-center)**2 for v in x)
        require(denom > 0, "Insufficient x values")
        for field in ("source", "estimate"):
            y = [p[field] for p in series]
            d[field+"_gap"] = y[0]-y[-1]
            d[field+"_slope"] = math.fsum((k-center)*v for k,v in zip(x,y))/denom
            d[field+"_down_steps"] = sum(a>b for a,b in zip(y,y[1:]))
        results.append(d)
    return dict(points=len(rows), mae=math.fsum(abs(r["error"]) for r in rows)/len(rows),
                max_abs=max(abs(r["error"]) for r in rows), bands=results)


def score(rec, folder, locked, estimates):
    rec.check()
    require(rec.events[-1]["action"] == "computed" and
            [e["action"] for e in rec.events if e["action"] in
             {"locked","computed","benchmark_access"}] == ["locked","computed"],
            "Only fresh, sealed estimates can open the worksheet")
    require(digest(load(rec.root/"lock.json")) == digest(locked) and
            digest(load(rec.root/"estimates.json")) == digest(estimates), "Stale plan or estimates")
    rec.emit("benchmark_access", sheet="a", object_sha256=SHA, estimates=digest(estimates))
    file = Path(folder)/"s5.xlsx"
    require(filehash(file) == SHA, "Unexpected Figure 3 workbook")
    book = load_workbook(file, data_only=True, read_only=True)
    try:
        reference = targets(list(book["a"].values))
    finally:
        book.close()
    rows = join(estimates["rows"], reference)
    result = describe(rows)
    tabulate(rec, "point_errors.csv", rows)
    tabulate(rec, "series_errors.csv", result["bands"])
    return rec.seal("comparison.json", dict(rows=rows, summary=result), "compared")

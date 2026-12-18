"""Publish a reproducible sensitivity addendum to the frozen Fig. 2a CLI report."""
import argparse
import ast
from pathlib import Path

import numpy as np

from live import check
from scope.compute import Expression, Runtime
from scope.layout import Page, L, R, B, TEAL, INK, DIM, SOFT
from scope.materials import raw, SOURCE
from scope.record import load, save, filehash, digest
from scope.verify import require
from .printing import lattice, bind

ROOT = Path(__file__).resolve().parents[1]
RELEASE = ROOT / "runs/release"
DEST = ROOT / "deliverables/study/fig2a"


def calculate(data):
    run = RELEASE/"evidence"
    head = check(run)
    locked = load(run/"lock.json")
    receipt = load(RELEASE/"report/publication.json")
    pdf = RELEASE/"report/RepliScope-Fig2a.pdf"
    require(receipt["plan"] == digest(locked) and receipt["parent_event"] == head and
            receipt["pdf_sha256"] == filehash(pdf), "Unexpected Fig. 2a report")
    series = locked["plan"]["series"]
    summaries = load(run/"comparison.json")["points"]
    # Identify the two estimands by expression, never by their residuals.
    def find(source):
        tree = ast.dump(ast.parse(source, mode="eval"))
        matches = [f"S{i}" for i, s in enumerate(series, 1)
                   if ast.dump(ast.parse(s["expr"], mode="eval")) == tree]
        require(len(matches) == 1, "Need the recorded full-reference expression")
        return matches[0]
    ids = [find(s) for s in ("percentileofscore(all_disruption, np.mean(disruption))",
                             "np.mean(percentileofscore(all_disruption, disruption))")]
    primary = next(r["id"] for r in summaries
                   if r["metric"] == "disruption" and r["role"] == "primary")
    tree = Expression(series[int(primary[1:])-1]["expr"]).tree
    rt = Runtime(raw(data), locked["seed"])
    ref = rt.apply(Expression(ast.unparse(tree.args[0])), None)
    diag = load(run/"diagnostics.json")
    require(diag["id"] == primary, "Incompatible reference check")
    by = {(r["team"], r["id"]): r for r in summaries}
    rows = []
    for item in sorted(diag["points"], key=lambda r: r["team"]):
        team = item["team"]
        a, b, main = [by[team, k] for k in [*ids, primary]]
        require(a["n"] == b["n"] == main["n"], "Group denominators differ")
        require(abs(rt.percentileofscore(ref, item["scalar"]) - main["estimate"]) < 1e-10,
                "Reference draw could not reproduce a primary point")
        rows.append(dict(team=team, n=a["n"], raw_mean=item["scalar"],
                         sampled=main["estimate"], mean_then_rank=a["estimate"],
                         rank_then_mean=b["estimate"]))
    require([r["team"] for r in rows] == list(range(1, 11)), "Unexpected display domain")
    differences = []
    for left, right in zip(rows, rows[1:]):
        lo, hi = sorted([left["raw_mean"], right["raw_mean"]])
        interior = ref[(ref > lo) & (ref < hi)]
        values, freq = np.unique(interior, return_counts=True)
        pos = int(np.argmax(freq)) if len(freq) else None
        count = int(freq[pos]) if len(freq) else 0
        differences.append(dict(start=left["team"], end=right["team"],
                                sampled_drop=left["sampled"]-right["sampled"],
                                interior_count=len(interior), mode=float(values[pos]) if count else None,
                                mode_count=count, contribution_pp=100*count/len(ref)))
    result = dict(parent_event=head, plan=digest(locked), paper_table=SOURCE["papers.npy"],
                  original_pdf_sha256=receipt["pdf_sha256"], seed=locked["seed"], draw_size=len(ref),
                  population=len(rt.base["all_disruption"]),
                  ids=ids, primary=primary, points=rows, adjacent=differences)
    for k in ("mean_then_rank", "rank_then_mean"):
        result[k] = dict(gap=rows[0][k]-rows[-1][k],
                         decreases=sum(a[k] > b[k] for a, b in zip(rows, rows[1:])))
    result["gap_ratio"] = result["mean_then_rank"]["gap"] / result["rank_then_mean"]["gap"]
    return result


def draw(f, file):
    rows = f["points"]
    a, b = f["ids"]
    x, y = "mean_then_rank", "rank_then_mean"
    require(all(f[k]["decreases"] == len(rows)-1 for k in (x, y)),
            "Reassess the direction of the sensitivity results")
    p = Page(file, "RepliScope | Fig. 2a sensitivity analysis", 1)
    p.foot = f"Fig. 2a    /    Post-run analysis of locked program {f['plan'][:12]}    /    sensitivity.json"
    p.begin("Supplement A    /    Measurement sensitivity", "The gap depends on what we rank",
            "Both curves decline as teams grow. The difference between one and ten authors depends on whether we rank a group average or rank each article first.",
            "SENSITIVITY   /   FIG. 2a")
    p.dot(L+3, 196, TEAL, 2.7)
    p.txt(L+12, 199, f"{a}    Rank of the group mean", 9.5, "VB", TEAL)
    p.rect(L+259, 193.4, 5.2, 5.2, INK)
    p.txt(L+271, 199, f"{b}    Mean of article ranks", 9.5, "VB", INK)
    p.txt(L, 225, "Disruption percentile", 8.6, "VS", DIM)
    lattice(p, rows, 239, 407, range(30, 91, 10), [(x, TEAL, "dot"), (y, INK, "square")])
    p.rect(L, 460, B, 23, SOFT)
    for label, offset in [("Calculation", 8), ("1 author", 292), ("10 authors", 385), ("Gap (points)", 496)]:
        p.txt(L+offset, 475, label, 8.8, "VB", DIM, "right" if offset > 8 else "left")
    for i, (label, k, color) in enumerate([(f"{a}    Average D, then rank", x, TEAL),
                                           (f"{b}    Rank each D, then average", y, INK)]):
        t = 501+i*25
        p.txt(L+8, t, label, 9.4, "VB", color)
        for offset, v in [(292, rows[0][k]), (385, rows[-1][k]), (496, f[k]["gap"])]:
            p.txt(L+offset, t, f"{v:.2f}", 10, "VB" if offset == 496 else "VS", color, "right")
        p.line(L, t+8, R, t+8)
    p.block(L, 558, f"Both calculations use all {f['population']:,} articles as the reference distribution. The gap in {a} is {f['gap_ratio']:.1f} times the gap in {b}. The two quantities answer different questions. The ratio does not measure a causal effect of adding authors.",
            B, 606, 9.7, 14.2)
    d = max(f["adjacent"], key=lambda z: z["sampled_drop"])
    p.head(L, 638, "Why is the steepest step so large?")
    p.block(L, 662, f"In the original {f['primary']} curve, the rank drops {d['sampled_drop']:.2f} points between {d['start']} and {d['end']} authors. The two group means straddle {d['interior_count']:,} of {f['draw_size']:,} reference observations. Of these, {d['mode_count']:,} have D = {d['mode']:g}. Crossing that mass alone accounts for {d['contribution_pp']:.2f} points of the drop.",
            B, 707, 9.7, 14.2)
    p.line(L, 725, R, 725)
    p.block(L, 746, "D is the authors' precomputed disruption score. This post-run check describes the shape of the reconstructed curve. It does not explain the remaining error against the publisher. The agent specified the two formulas before scoring.",
            B, 783, 8.7, 12.6, "VS", DIM)
    p.done()


def publish(data, out):
    f = calculate(data)
    out.mkdir(parents=True, exist_ok=False)
    addendum = out/"Sensitivity.pdf"
    draw(f, addendum)
    save(out/"sensitivity.json", f)
    original = RELEASE/"report/RepliScope-Fig2a.pdf"
    output = out/original.name
    n = bind(output, "RepliScope | Fig. 2a with sensitivity analysis",
             [("Fig. 2a | Original CLI report", original), ("Sensitivity analysis", addendum)])
    save(out/"publication.json", dict(pages=n, original=f["original_pdf_sha256"],
         parent_event=f["parent_event"], plan=f["plan"], renderer=filehash(__file__),
         files={k.name:filehash(k) for k in (addendum, output, out/"sensitivity.json")}))
    print("Published", output)
    return f


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--data", type=Path, default=Path("cache"))
    a.add_argument("--out", type=Path, required=True)
    args = a.parse_args()
    publish(args.data, args.out)

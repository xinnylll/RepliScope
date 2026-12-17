"""Replay only the registered reference draws for a post-study tail check.

This module is never imported by the live agent. It reuses the original program,
group statistics and seed offsets, and checks every previously saved quantile.
"""
import argparse
import ast
import csv
from pathlib import Path

import numpy as np

from scope.compute import Expression, Runtime
from scope.materials import raw
from scope.record import Record, load
from scope.verify import require, registered

ROOT = Path("runs/release/evidence")
TABLE = Path("deliverables/reference_draws.csv")


def inputs():
    registered(Record(ROOT))
    plan = load(ROOT / "lock.json")
    diagnostic = load(ROOT / "diagnostics.json")
    rows = diagnostic["points"]
    require(diagnostic["seed_offsets"] == [1, diagnostic["repeats"]], "Unexpected offset sequence")
    return plan, diagnostic, rows


def regenerate(cache):
    plan, diagnostic, rows = inputs()
    series = plan["plan"]["series"][int(diagnostic["id"][1:]) - 1]
    expression = Expression(series["expr"])
    require(expression.ops[0] == "rank" and expression.ops[1][0] == "sample",
            "Expected a sampled reference for the registered diagnostic")
    reference = Expression(ast.unparse(expression.tree.args[0]))
    values = np.asarray([row["scalar"] for row in rows])
    data = raw(cache)
    for offset in range(1, diagnostic["repeats"] + 1):
        engine = Runtime(data, (plan["seed"] + offset) % 2**32)
        ranks = engine.percentileofscore(engine.apply(reference, data), values)
        yield [str(offset), *(repr(float(value)) for value in ranks)]


def check(table=TABLE, cache=None):
    _, diagnostic, rows = inputs()
    with Path(table).open(encoding="utf-8", newline="") as stream:
        header, *entries = csv.reader(stream)
    require(header == ["offset"] + [f"team_{r['team']}" for r in rows], "Unexpected team order")
    require([r[0] for r in entries] == [str(i + 1) for i in range(diagnostic["repeats"])],
            "Missing, extra or reordered reference draws")
    if cache is not None:
        require(entries == list(regenerate(cache)), "Draws differ from locked sampling procedure")
    ranks = np.array([row[1:] for row in entries], dtype=float)
    require(np.isfinite(ranks).all() and ranks.shape == (diagnostic["repeats"], len(rows)),
            "Malformed rank array")
    quantiles = np.quantile(ranks, [0.025, 0.975], axis=0)
    detail = {}
    for i, row in enumerate(rows):
        require(list(quantiles[:, i]) == [row["p025"], row["p975"]],
                "Replay interval disagrees with the sealed diagnostic")
        v = ranks[:, i]
        offsets = [j + 1 for j, value in enumerate(v) if value <= row["source"]]
        detail[row["team"]] = {**row, "offsets": offsets, "values": v.tolist()}
    return detail


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", required=True, help="Pinned cache for the recorded article panel")
    parser.add_argument("--out", type=Path, required=True, help="New CSV file")
    args = parser.parse_args()
    _, _, rows = inputs()
    with args.out.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["offset"] + [f"team_{row['team']}" for row in rows])
        writer.writerows(regenerate(args.data))
    four = check(args.out)[4]
    print("Verified all quantiles. Four-author draws at or below the source:", four["offsets"])


if __name__ == "__main__":
    main()

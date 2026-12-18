"""Bounded, read-only diagnostics. No case-specific tests or expected outcomes."""
import ast
import math
import re
import sqlite3

import numpy as np

from scope.compute import Expression, Runtime, UNARY, BINARY
from scope.materials import COLUMNS
from scope.record import canonical
from scope.verify import require

LIMIT = 100
ALLOWED = set("""abs avg ceil ceiling coalesce count cume_dist dense_rank exp first_value floor
    ifnull lag last_value lead length ln log lower max min nth_value ntile nullif percent_rank
    pow power rank round row_number sign sqrt substr sum total trim upper iif like glob""".split())


def select(tables, query):
    """Only SELECTs over the supplied aggregate tables. Never open a file on behalf of SQL."""
    require(isinstance(query, str) and len(query) <= 2200 and
            re.match(r"(?is)^\s*(SELECT|WITH)\b", query), "Expected a short SQLite SELECT")
    con = sqlite3.connect(":memory:", cached_statements=0)
    try:
        con.execute("PRAGMA temp_store=MEMORY")
        con.execute("PRAGMA trusted_schema=OFF")
        for name, rows in tables.items():
            require(name == "points" or re.fullmatch(r"t[0-9]+", name), "Invalid table")
            keys = list(rows[0])
            require(all(re.fullmatch(r"[a-zA-Z_][a-zA-Z_0-9]{0,39}", k) for k in keys),
                    "Unsafe column label")
            cols = ",".join(f'"{k}"' for k in keys)
            con.execute(f'CREATE TABLE "{name}" ({cols})')
            marks = ",".join("?" for _ in keys)
            con.executemany(f'INSERT INTO "{name}" VALUES ({marks})',
                            ([r[k] for k in keys] for r in rows))
        con.execute("PRAGMA query_only=ON")
        for key, n in [(sqlite3.SQLITE_LIMIT_LENGTH, 8192), (sqlite3.SQLITE_LIMIT_COLUMN, 20),
                       (sqlite3.SQLITE_LIMIT_EXPR_DEPTH, 32), (sqlite3.SQLITE_LIMIT_COMPOUND_SELECT, 6),
                       (sqlite3.SQLITE_LIMIT_ATTACHED, 0), (sqlite3.SQLITE_LIMIT_LIKE_PATTERN_LENGTH, 128),
                       (sqlite3.SQLITE_LIMIT_VDBE_OP, 12000)]:
            con.setlimit(key, n)

        def allow(action, name, column, db, cause):
            ok = (action == sqlite3.SQLITE_SELECT or
                  (action == sqlite3.SQLITE_READ and name in tables and db in (None, "main")) or
                  (action == sqlite3.SQLITE_FUNCTION and (column or "").lower() in ALLOWED))
            return sqlite3.SQLITE_OK if ok else sqlite3.SQLITE_DENY

        budget = 3000
        def cancel():
            nonlocal budget
            budget -= 1
            return int(budget < 0)
        con.set_authorizer(allow)
        con.set_progress_handler(cancel, 1000)
        cursor = con.execute(query)
        keys = [desc[0] for desc in cursor.description]
        require(len(set(k.lower() for k in keys)) == len(keys) and
                all(re.fullmatch(r"[a-zA-Z_][a-zA-Z_0-9]{0,39}", k) for k in keys),
                "Use distinct simple AS aliases for all computed or duplicate columns")
        rows = cursor.fetchmany(LIMIT+1)
        require(all(v is None or (isinstance(v, str) and len(v) <= 180) or
                    (type(v) in (int, float) and math.isfinite(v)) for row in rows for v in row),
                "Use short text, nulls or finite scalar results only")
        return [dict(zip(keys, row)) for row in rows[:LIMIT]], len(rows) > LIMIT
    finally:
        con.close()


def mask(arr, where):
    expression = Expression(where)
    require(expression.names <= set(COLUMNS), "Use local columns only in a predicate")
    require(not any(isinstance(op, ast.Call) for op in ast.walk(expression.tree)),
            "Use comparisons and boolean operators only in a predicate")
    vec = np.asarray(Runtime(arr, 0).apply(expression, arr))
    require(vec.dtype.kind == 'b' and vec.shape in ((), (len(arr),)), "Need a boolean mask")
    return np.broadcast_to(vec, (len(arr),))


def scalar(expression):
    expr = Expression(expression)
    require(expr.names & set(COLUMNS), "Use at least one group field")
    # Keep population vectors confined to read-only reference arguments.
    allowed = set()
    for op in ast.walk(expr.tree):
        if isinstance(op, ast.Call) and isinstance(op.func, ast.Name):
            if op.func.id == "percentileofscore":
                ref = op.args[0]
                if isinstance(ref, ast.Call) and isinstance(ref.func, ast.Name) and ref.func.id == "sample":
                    ref = ref.args[0]
                require(isinstance(ref, ast.Name), "Reference must be a column or sample")
                allowed.add(id(ref))
    for op in ast.walk(expr.tree):
        if isinstance(op, ast.Name) and op.id.startswith("all_"):
            require(id(op) in allowed, "Only use all_ arrays as references")
    return expr


def intermediate(rt, expr, rows):
    """Expose the scalar just before a final transform if it exists."""
    if expr.ops[0] != "rank":
        return None
    value = rt.apply(Expression(ast.unparse(expr.tree.args[1])), rows)
    if np.ndim(value):
        return None
    require(math.isfinite(value), "Nonfinite intermediate")
    return float(value)


def sampled(formula):
    ops = Expression(formula).ops
    return ops[0] == "rank" and ops[1][0] == "sample"


def sampling(arr, formula, seed, points, draws):
    require(sampled(formula) and all(p["stat"] is not None for p in points),
            "No repeatable final draw")
    expr = Expression(formula)
    arg = Expression(ast.unparse(expr.tree.args[0]))
    values = np.asarray([p["stat"] for p in points])
    sims = []
    for i in range(1, draws+1):
        rt = Runtime(arr, (seed+i) % (2**32))
        sims.append(rt.percentileofscore(rt.apply(arg, arr), values))
    low, med, high = np.quantile(sims, [.025, .5, .975], axis=0)
    return [dict(cell=p["cell"], p025=float(low[i]), p50=float(med[i]), p975=float(high[i]),
                 inside=int(low[i] <= p["source"] <= high[i]))
            for i, p in enumerate(points)]


def syntax():
    return ("Each W column is a numeric vector of current group rows. Read a full column with "
            "the all_ prefix as a reference only. Scalar formulas allow arithmetic, "
            + ", ".join("np."+k for k in sorted(UNARY | BINARY)) +
            ", percentileofscore(reference, value_or_vector) using the default rank convention, "
            "and sample(full_column, integer_size) drawing without replacement once per column "
            "and size for the run. Predicates use column comparisons, finite numbers, True, "
            "parentheses, & and |. Write separate comparisons, never chained comparisons. "
            "No imports, statements, indexing, attributes other than listed functions or I/O.")


class Bench:
    """A fresh workspace for each investigation. SQL has no connection to the row cache."""
    def __init__(self, arr, seed, formula, points, groups):
        self.arr = arr
        self.seed = seed
        self.formula = formula
        self.groups = groups
        self.tables = {"points": points}
        self.rt = Runtime(arr, seed)

    def menu(self):
        tools = {
            "query": ("args {sql:string}. One read-only SQLite SELECT over available tables. "
                      "Use unique simple AS aliases for derived fields. Include ORDER BY for "
                      "repeatability. Standard numeric aggregates and windows are available. "
                      f"At most {LIMIT} rows, no file access or recursive queries."),
            "measure": ("args {expr:string, where:string}. Evaluate a new scalar expression on "
                        "each locked cell, optionally restricting its rows with the where predicate "
                        "(use True for all). Returns cell, n and value. " + syntax()),
            "profile": ("args {field:string, where:string}. Choose one W column and a predicate "
                        "(True for all). Get count, mean, spread and quantiles over matching W rows."),
            "stop": "args {}. Stop when further tests would add little or cannot resolve a question."
        }
        if sampled(self.formula) and all(p["stat"] is not None for p in self.tables["points"]):
            tools["repeat"] = ("args {}. Repeat the requested reference draw 200 times with all "
                               "cell inputs fixed. Returns cell, p025, p50, p975, inside (0/1) "
                               "for the published point in the central simulated range.")
        return tools

    def execute(self, label, action):
        tool, args = action["tool"], action["args"]
        require(tool in self.menu() and isinstance(args, dict), "Unknown tool or arguments")
        truncated = False
        if tool == "query":
            require(set(args) == {"sql"}, "Expected only sql")
            rows, truncated = select(self.tables, args["sql"])
        elif tool == "profile":
            require(set(args) == {"field", "where"} and args["field"] in COLUMNS,
                    "Expected field and where")
            x = self.arr[mask(self.arr, args["where"]), COLUMNS.index(args["field"])]
            require(len(x), "No matching rows")
            qs = [0, 10, 25, 50, 75, 90, 100]
            rows = [dict(n=len(x), mean=float(np.mean(x)), std=float(np.std(x)),
                         **{f"p{q}":float(v) for q, v in zip(qs, np.percentile(x, qs))})]
        elif tool == "measure":
            require(set(args) == {"expr","where"}, "Expected expr and where")
            formula = scalar(args["expr"])
            rows = []
            for point, (cell, subset) in zip(self.tables["points"], self.groups(), strict=True):
                require(point["cell"] == cell and len(subset) == point["n"], "Cell alignment failed")
                use = subset[mask(subset, args["where"])]
                value = self.rt.value(formula, use) if len(use) else None
                rows.append(dict(cell=cell, n=len(use), value=value))
        elif tool == "repeat":
            require(not args, "No arguments for repeat")
            rows = sampling(self.arr, self.formula, self.seed, self.tables["points"], 200)
        else:
            require(not args, "No arguments for stop")
            return {"stopped": True}
        require(len(canonical(rows)) <= 32000, "Reduce output with fewer columns or a LIMIT")
        if rows and not truncated:
            self.tables[label] = rows
        return dict(table=label if rows and not truncated else None, rows=rows, truncated=truncated)

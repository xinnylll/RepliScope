"""Read-only checks of published records, using only the Python standard library.

The live system does not import this file. Outcome comparisons are post hoc.
They never alter a score or send feedback to a model.
"""
import csv
import json
import math

from scope.record import Record, digest, filehash, load

ARMS = ("static", "first", "reviewed")
BATCHES = (("challenge", "responses", "results"),
           ("wording", "wording_responses", "wording_results"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def ledger(root, expected=None):
    record = Record(root)
    require(record.events and (expected is None or record.head == expected),
            f"Missing or unexpected ledger head in {root}")
    registered = set()
    for event in record.events:
        if "path" in event:
            path = (root / event["path"]).resolve(strict=True)
            require(path.is_relative_to(root.resolve()) and path not in registered,
                    f"Unsafe or repeated artifact in {root}")
            registered.add(path)
    record.check()
    return record


def table(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def decision(obj, key):
    """Independently recompute the registered label-and-location score."""
    rows = obj.get("findings", []) if isinstance(obj, dict) else []
    valid = bool(rows) and isinstance(rows, list) and all(
        isinstance(row, dict) and row.get("status") in ("agrees", "conflict", "unclear")
        for row in rows)
    def cites(row):
        evidence = row.get("evidence")
        return isinstance(evidence, list) and all(anchor in evidence for anchor in key["anchor"])
    conflicts = [row for row in rows if row["status"] == "conflict"] if valid else []
    located = any(cites(row) for row in conflicts)
    agrees = valid and any(row["status"] == "agrees" and cites(row) for row in rows)
    exact = valid and ((len(conflicts) == 1 and located) if key["different"] else not conflicts)
    return dict(valid=valid, flags=len(conflicts), flag=bool(conflicts),
                located=located, exact=exact, explicit_agreement=agrees,
                strict=exact and (key["different"] or agrees),
                issues=" | ".join(str(row.get("subject", "")) for row in conflicts))


def cases(base, batch=0):
    challenge, replies, results = [base / "experiments" / n for n in BATCHES[batch]]
    registration = load(challenge / "registration.json")
    closure = load(replies / "closed.json")
    answers = load(challenge / "answer_key.json")
    scores = load(results / "summary.json")
    require(digest(answers) == registration["key_commitment"] and
            digest(registration) == closure["protocol"] and digest(closure) == scores["closed"],
            "Challenge commitment mismatch")
    keys = answers["key"]
    require(len(keys) == len(registration["schedule"]) == 20
            and set(keys) == set(closure["heads"]) == set(registration["schedule"])
            and {(key["pair"], key["different"]) for key in keys.values()} ==
            {(i, flag) for i in range(1, 11) for flag in (True, False)},
            "Incomplete batch")
    rows = table(results / "judgments.csv")
    index = {(row["case"], row["arm"]): row for row in rows}
    require(len(index) == len(rows) == len(keys)*len(ARMS), "Missing or duplicate scores")
    records = []
    for case, key in sorted(keys.items(), key=lambda item:(item[1]["pair"], item[1]["different"])):
        require(len(case) == 16 and all(ch in "0123456789abcdef" for ch in case), "Invalid case name")
        directory = replies / case
        rec = ledger(directory, closure["heads"][case])
        require(rec.events[-1]["action"] == "finished", f"Unfinished published case {case}")
        observed = {"static": load(directory/"static.json"),
                    "first": json.loads(load(directory/"responses/01.json")["text"]),
                    "reviewed": load(directory/"assessment.json")}
        comparison = {}
        for arm in ARMS:
            result = decision(observed[arm], key)
            row = index[(case, arm)]
            expected = {**result, "pair":key["pair"], "different":key["different"],
                        "family":key["family"], "anchor":" ".join(key["anchor"])}
            require(all(str(value) == row[field] for field, value in expected.items()),
                    f"Case {case} differs from the published grade for {arm}")
            comparison[arm] = result
        # This comparison uses each side's count before looking at case correctness.
        # It is a descriptive way to inspect disagreements, never an oracle score.
        counts = [comparison[arm]["flags"] for arm in ("static", "reviewed")]
        records.append({"id":case, "pair":key["pair"], "family":key["family"],
                        "different":key["different"], "style":key["style"],
                        "anchor":key["anchor"], "outcomes":comparison,
                        "flag_disagreement":bool(counts[0]) != bool(counts[1]),
                        "count_disagreement":counts[0] != counts[1]})
    summary = {}
    for arm in ARMS:
        def total(field, subset=None):
            return sum(int(case["outcomes"][arm][field]) for case in records
                       if subset is None or case["different"] == subset)
        def paired(field):
            return sum(all(row["outcomes"][arm][field] for row in records if row["pair"] == number)
                       for number in range(1, 11))
        metrics = dict(exact=total("exact"), false_alarm=total("flag", False),
                       grounded_hit=total("located", True), n=len(records), pairs=10,
                       valid=total("valid"), positive=10, negative=10, any_hit=total("flag", True),
                       exact_positive=total("exact", True), clean_pass=total("exact", False),
                       explicit_clean=total("strict", False), pairs_passed=paired("exact"),
                       pairs_strict=paired("strict"))
        require(scores["arms"][arm]["all"] == metrics,
                "Aggregated scores differ")
        summary[arm] = metrics
    overlap = {"both":0, "rules_only":0, "agent_only":0, "neither":0}
    for item in records:
        a = item["outcomes"]["static"]["exact"]
        b = item["outcomes"]["reviewed"]["exact"]
        key = ("both" if b else "rules_only") if a else ("agent_only" if b else "neither")
        item["overlap"] = key
        overlap[key] += 1
    # Describe paired changes without treating the two passes as independent trials.
    def changes(field, before):
        return [c["id"] for c in records if (field == "exact" or c["different"])
                and c["outcomes"]["first"][field] == before
                and c["outcomes"]["reviewed"][field] != before]
    transition = {"gained": changes("exact", False), "lost": changes("exact", True),
                  "new_location": changes("located", False), "lost_location": changes("located", True)}
    return {"scores":summary, "overlap":overlap, "cases":records, "changes":transition}


def check_program(path):
    rec = ledger(path)
    actions = [e["action"] for e in rec.events]
    ordered = ["locked", "execute", "computed", "benchmark_access", "compared"]
    require([a for a in actions if a in ordered] == ordered, "Invalid order of lock and scoring")
    lock = load(path/"lock.json")
    require(lock["assessment"] == digest(load(path/"assessment.json")) and
            lock["prior_event"] == rec.events[actions.index("locked")]["previous"] and
            rec.events[actions.index("execute")]["plan_hash"] == digest(lock),
            "Invalid lock or execution link")
    require(load(path/"proposal.json") == lock["plan"], "A different program was executed")
    estimates = load(path/"estimates.json")["points"]
    comparison = load(path/"comparison.json")
    joined = comparison["points"]
    require(len(estimates) == len(joined) and
            all(all(row[k] == value for k, value in source.items())
                for source, row in zip(estimates, joined)), "Scored different estimates")
    primary, errors = {}, {}
    for row in joined:
        key = (row["metric"], row["team"])
        delta = row["estimate"] - row["source"]
        require(row["delta"] == delta and row["abs_delta"] == abs(delta), "Incorrect point error")
        if row["role"] == "primary":
            require(key not in primary, "Duplicate primary point")
            primary[key] = (row["estimate"], row["source"])
            errors.setdefault(row["metric"], []).append(abs(delta))
    require(set(primary) == {(metric, i) for metric in ("citations", "disruption")
                             for i in range(1,11)}, "Incomplete primary curve")
    means = {k:math.fsum(v)/len(v) for k,v in errors.items()}
    require(means == {row["metric"]:row["mae"] for row in comparison["summary"]
                      if row["role"]=="primary"}, "MAE mismatch")
    return rec, digest(lock), primary, means


def quick_check(base, runs, selected):
    from verify_package import verify
    verify(base)
    baseline = None
    for name in ("release", "integrated", "max", "static", "single"):
        root = base / runs[name] if name in runs else base / "experiments/natural" / name
        record, program, points, means = check_program(root)
        if baseline is None:
            baseline = points
        require(points == baseline, "Published primary points changed across runs")
        if name == selected:
            pub = base / "deliverables/fig2a" if name == "integrated" else root.parent/"report"
            receipt = load(pub/"publication.json")
            require(receipt["parent_event"] == record.head and receipt["plan"] == program and
                    receipt["pdf_sha256"] == filehash(pub/"RepliScope-Fig2a.pdf"), "Wrong PDF")
            print(f"PASS {name} {program[:12]} and PDF. Workbook opened after estimates.")
            print("  MAE " + ", ".join(f"{k} {v:.6f}" for k,v in means.items()))
    print(f"PASS {len(baseline)} primary values and sources match across five stored runs.")
    for index, label in enumerate(("Main", "Wording repeat")):
        batch = cases(base, index)
        x = batch["overlap"]
        print(f"PASS {label} (same 20 cases). Exact scores for rules / first / reviewed:",
              " / ".join(str(batch["scores"][name]["exact"]) for name in ARMS))
        print(f"  Both passed {x['both']}, rules only {x['rules_only']}, "
              f"reviewed agent only {x['agent_only']}, neither {x['neither']}.")
        change = batch["changes"]
        print(f"  First pass to reviewed: {len(change['gained'])} gained exact, "
              f"{len(change['lost'])} lost exact. Target ID hits gained/lost "
              f"{len(change['new_location'])}/{len(change['lost_location'])}.")
    print("Checked stored outputs only. Use --data cache to rerun calculations with recorded responses.")

"""Verify the single post-study run independently of the primary 20 cases."""
from datetime import datetime
from pathlib import Path

from scope.pipeline import components
from scope.record import Record, digest, filehash, load, save
from scope.verify import check_calls, require, registered

FOLDER = Path("experiments/model_check")
PROTOCOL = FOLDER / "protocol.json"
SUMMARY = FOLDER / "comparison.json"


def describe(path):
    record = Record(path)
    registered(record)
    calls, replies, _ = check_calls(record)
    read = lambda name: load(record.root / (name + ".json"))
    plan = read("lock")
    comparison = read("comparison")
    findings = read("assessment")["findings"]

    def label(*ids):
        selected = [dict(status=f["status"], evidence=f["evidence"]) for f in findings
                    if set(ids).issubset(f["evidence"])]
        require(len(selected) == 1, "Ambiguous or missing source label")
        return selected[0]

    points = {(p["metric"], p["team"]): p["estimate"] for p in comparison["points"]
              if p["role"] == "primary"}
    models = {c["model"] for c in calls.values()}
    require(len(models) == 1 and len(points) == 20, "Inconsistent model or data coverage")
    info = {
        "model": models.pop(), "program": digest(plan), "head": record.head,
        "responses": len(replies),
        "provider_tokens": sum(x["usage"]["total_tokens"] for x in replies.values()),
        "structure_errors": sum(e["action"] == "structure_error" for e in record.events),
        "last_stage": record.events[-1]["action"],
        "citation_statistic": label("P05", "C12L03"),
        "disruption_order": label("P06", "C12L02", "C12L08"),
        "diagnostic": read("tool_choice")["tool"],
        "series_count": len(plan["plan"]["series"]),
        "mae": {s["metric"]: s["mae"] for s in comparison["summary"] if s["role"] == "primary"}
    }
    return record, info, points, {x["id"] for x in replies.values()}


def comparison():
    reg = load(PROTOCOL)
    require(reg["attempts"] == 1 and len(list(FOLDER.glob("attempt_*"))) == 1, "Check attempts")
    base, flash, primary, receipt_ids = describe(reg["comparison"])
    other, extra, secondary, more_ids = describe(Path(reg["destination"]) / "evidence")
    start = other.events[0]
    require(reg["comparison_head"] == base.head == start["parent"]["head"] and
            reg["release_program"] == flash["program"] and start["parent"]["reason"] == reg["reason"],
            "Supplement parent or reason changed")
    require(datetime.fromisoformat(base.events[-1]["at"]) < datetime.fromisoformat(reg["registered_utc"])
            < datetime.fromisoformat(start["at"]), "Unexpected registration order")
    require(start["distribution"] == reg["entrypoint"] == base.events[0]["distribution"] and
            start["versions"] == reg["environment"] and
            digest(start["components"]) == reg["components_sha256"] == digest(components()),
            "Distribution or environment differs from the recorded protocol")
    require(reg["baseline_model"] == flash["model"] and reg["new_model"] == extra["model"] and
            extra["responses"] <= reg["max_requests"] and receipt_ids.isdisjoint(more_ids),
            "Model or receipt mismatch")
    require(load(base.root / "job.json") == load(other.root / "job.json"), "Question or sources changed")
    for record in (base, other):
        program = load(record.root / "lock.json")
        require(digest(program["task"]) == reg["task_sha256"] and program["seed"] == reg["seed"] and
                record.events[0]["inputs"] == reg["inputs"], "Task, inputs or seed drift")
        opening = next(e for e in record.events if e["action"] == "benchmark_access")
        require(opening["object_sha256"] == reg["benchmark_sha256"], "Different scoring sheet")
        receipt = load(record.root.parent / "report/publication.json")
        require(receipt["parent_event"] == record.head and receipt["plan"] == digest(program) and
                receipt["renderer"] == reg["entrypoint"]["publish_live.py"] and
                receipt["pdf_sha256"] == filehash(record.root.parent / "report/RepliScope-Fig2a.pdf"),
                "Report provenance mismatch")
    require(primary.keys() == secondary.keys(), "Unmatched primary points")
    return {"protocol_sha256": filehash(PROTOCOL), "baseline": flash, "supplement": extra,
            "same_primary_points": sum(primary[k] == secondary[k] for k in primary),
            "total_primary_points": len(primary)}


def verify(data=None, private=False):
    from live import check
    reg = load(PROTOCOL)
    check(Path(reg["destination"]) / "evidence", data, private)
    require(comparison() == load(SUMMARY), "Model comparison differs from stored evidence")
    print("PASS  single post-study model check, original program, receipts and primary points")


if __name__ == "__main__":
    import sys
    save(Path(sys.argv[1]), comparison())

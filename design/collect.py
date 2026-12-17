"""Package public receipts and verified excerpts as a single offline reader.

Only this presentation layer knows which lines and judgments to spotlight.
No live model entry point imports it.
"""
import base64
import hashlib
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

from evaluation.cases import build
from evaluation.grade import responses
from evaluation.wording import create
from replay import RUNS
from replay_checks import ARMS, BATCHES, cases, check_program
from scope.materials import sources
from scope.record import Record, digest, filehash, load
from scope.verify import check_calls, require
from scope.writing import validate_text
from .diagnostic import check as check_draws
from .study import stats


SOURCE = Path(__file__).parent
OUTPUT = Path("deliverables/RepliScope-Evidence.html")
EVENTS = ("locked", "computed", "benchmark_access", "compared", "diagnosed")


def editorial_check(answer):
    """Explain the separate, post-scoring retry using the frozen editor's constraints."""
    try:
        text = answer["revised"]
        validate_text(text)
    except (KeyError, ValueError) as error:
        return str(error)
    match = re.search(r"bootstrap|confidence interval|significant", text["uncertainty"], re.I)
    if match:
        return (f'The uncertainty field includes “{match.group()}”. The editor reserved this '
                'paragraph for the reference diagnostic and its limits.')
    return ""


def inspect_run(key, path):
    root = Path(path)
    rec, program, primary, _ = check_program(root)
    check_calls(rec)
    publication = Path("deliverables/fig2a") if key == "integrated" else root.parent / "report"
    pdf = publication / "RepliScope-Fig2a.pdf"
    receipt = load(publication / "publication.json")
    require(receipt["parent_event"] == rec.head and receipt["plan"] == program and
            receipt["pdf_sha256"] == filehash(pdf), "Mismatched viewer publication")
    calls, milestones, sequence = [], {}, []
    for i, event in enumerate(rec.events):
        action = event["action"]
        if action == "send":
            item = {k: event[k] for k in ("call", "label", "request", "task", "fields", "max_tokens")}
            item.update(event=i+1, start=event["at"][11:23], correction="", error="")
            calls.append(item)
            sequence.append(event["call"])
        elif action == "receive":
            reply = load(root / event["path"])
            item = calls[-1]
            require(reply["request"] == item["request"], "Mislinked viewer response")
            item.update(end=event["at"][11:23], path=event["path"], sha256=event["sha256"],
                        text=reply["text"], tokens=reply["usage"]["total_tokens"],
                        seconds=reply["seconds"])
            if item["label"] == "editor":
                item["correction"] = editorial_check(json.loads(item["text"]))
        elif action == "structure_error":
            calls[-1]["error"] = event["error"]
        elif action in EVENTS:
            milestones[action] = dict(time=event["at"][11:23], hash=event["hash"], event=i+1,
                                      path=event.get("path", ""), detail=event)
            sequence.append(action)
    for i, item in enumerate(calls):
        rejected = bool(item["error"] or item["correction"])
        following = calls[i+1] if i+1 < len(calls) else None
        retry = following is not None and "format_feedback" in following["fields"]
        require(rejected == retry and (not retry or following["label"] == item["label"]),
                "Retry position differs from the record")
    first = next(e for e in rec.events if e["action"] == "send")
    sample = load(root/"estimates.json")
    figures = stats(root)
    del figures["all"]
    lock = load(root/"lock.json")
    return dict(root=path, program=program, report=pdf.as_posix(), model=first["model"],
                day=first["at"][:10], system=first["system"], head=rec.head, calls=calls,
                marks=milestones, order=sequence, seed=lock["seed"], plan=lock["plan"],
                task=lock["task"], stats=figures, points=load(root/"comparison.json"),
                samples={k:v for k,v in sample.items() if k != "points"},
                diagnostics=load(root/"diagnostics.json")), primary


def control_runs(reference):
    rows = []
    for title, name in (("Notebook rules", "experiments/natural/static"),
                        ("Single call", "experiments/natural/single"),
                        ("Reviewed agent", RUNS["integrated"])):
        path = Path(name)
        _, program, primary, _ = check_program(path)
        require(primary == reference, "Real-source controls no longer agree numerically")
        info = stats(path)
        del info["all"]
        audit = load(path / "assessment.json")
        evidence = next(f for f in audit["findings"] if {"P05","C12L03"} <= set(f["evidence"]))
        rows.append(dict(**info, title=title, program=program, flag=evidence, root=name))
    return rows


def closed_tests(data):
    """Recreate each scheduled input, then keep just the keyed synthetic excerpts."""
    batches = []
    with TemporaryDirectory() as folder:
        main = Path(folder) / "main"
        repeat = Path(folder) / "repeat"
        keys = load("experiments/challenge/answer_key.json")
        build(main, data, keys["seed"])
        wording = load("experiments/wording/registration.json")
        create(main, repeat, wording["shuffle_seed"])
        for index, root in enumerate((main, repeat)):
            challenge, replies, _ = BATCHES[index]
            original = load(Path("experiments")/challenge/"registration.json")
            batch = cases(Path("."), index)
            batch["folder"] = f"experiments/{replies}"
            for case in batch["cases"]:
                name = case["id"]
                docs = load(root/"inbox"/(name+".json"))
                require(digest(docs) == original["schedule"][name], "Wrong case content")
                lines = {**docs["article"], **docs["implementation"]}
                case["excerpts"] = {k:lines[k] for k in case["anchor"]}
                observed = responses(Record(Path(batch["folder"])/name))
                case["findings"] = {arm:observed[arm]["findings"] for arm in ARMS}
            batches.append(batch)
    return batches, wording["intervention"]


def gather(data):
    article, code = sources(data)
    runs = {}
    for key, path in RUNS.items():
        run, primary = inspect_run(key, path)
        if not runs:
            reference = primary
        else:
            require(primary == reference, "Model runs produced different primary points")
            require(run["diagnostics"] == runs["release"]["diagnostics"], "Diagnostic changed")
        runs[key] = run
    tests, wording = closed_tests(data)
    draws = check_draws()
    return dict(runs=runs, tests=tests, wording=wording, controls=control_runs(reference),
                article=article["P05"], code={k:code[k] for k in ("C12L03","C12L06","C13L09")},
                draws={str(k):v["values"] for k,v in draws.items()})


def render(data):
    template = (SOURCE/"reader.html").read_text(encoding="utf-8")
    style = (SOURCE/"reader.css").read_text(encoding="utf-8")
    script = (SOURCE/"reader.js").read_text(encoding="utf-8")
    key = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
    payload = json.dumps(gather(data), ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return (template.replace("@@STYLE@@", style).replace("@@HASH@@", key)
            .replace("@@SCRIPT@@", script).replace("@@DATA@@", payload.replace("<", r"\u003c")))


if __name__ == "__main__":
    OUTPUT.write_text(render(sys.argv[1]), encoding="utf-8", newline="\n")
    print("Built", OUTPUT, filehash(OUTPUT))

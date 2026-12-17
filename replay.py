"""Check the public record or replay a whole recorded run. No model client is called.

With --data, all analysis code is run again from the pinned article table.
A response is decoded only when the outgoing request matches the next archived
digest. Replayed timestamps and answer content come from the original ledger.
"""
import argparse
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from scope.record import Record, SYSTEM, digest, filehash, load, save

BASE = Path(__file__).resolve().parent
RUNS = {"release": "runs/release/evidence", "integrated": "runs/integrated",
        "max": "experiments/model_check/attempt_01/evidence"}


def expect(value, message):
    if not value:
        raise ValueError(message)


class ReplayRecord(Record):
    """Process an archived chain in order, writing new scientific outputs in scratch space."""

    def __init__(self, archived, workspace):
        super().__init__(workspace, create=True)
        self.archived = archived

    def next_event(self, kind):
        index = len(self.events)
        expect(index < len(self.archived.events), f"Unexpected {kind} after the last event")
        event = self.archived.events[index]
        expect(event["action"] == kind and event["previous"] == self.head,
               f"Event {index+1} requires {event['action']}, saw {kind}")
        return event

    def emit(self, kind, **meta):
        event = self.next_event(kind)
        saved = {k: v for k, v in event.items() if k not in {"action", "at", "previous", "hash"}}
        expect(digest(meta) == digest(saved), f"Replay mismatch at {kind} event {len(self.events)+1}")
        self.events.append(event)
        if kind in {"structure_error", "locked", "computed", "benchmark_access", "diagnosed"}:
            print("  ", kind, event.get("error", ""), flush=True)

    def start(self):
        from scope.materials import SOURCE
        from scope.pipeline import components
        from live import runtime
        e = self.next_event("start")
        current = components()
        if "distribution" not in e:
            # The integrated experiment predates both the verifier and the reader PDF.
            # Neither module took part in that experiment's numerical execution.
            for later in ("publication.py", "verify.py"):
                del current[later]
        expect(e["inputs"] == SOURCE and e["components"] == current, "Source or engine mismatch")
        if "distribution" in e:
            expect(e["distribution"] == runtime(archived=True), "Historical entry point changed")
        self.events.append(e)


def recorded_agent(rec, model):
    from scope.pipeline import Structured
    from scope.record import Live
    from scope.verify import body

    class ArchiveTransport(Live):
        """Supplies a recorded answer to the original Structured.ask validation loop."""
        def ask(self, task, contents, label, max_tokens=2800):
            number = f"{self.index + 1:02d}"
            meta = dict(call=number, fields=sorted(contents), label=label, max_tokens=max_tokens,
                        model=self.model, system=SYSTEM, task=task)
            request_hash = digest(body(meta, contents))
            expect(rec.next_event("send")["request"] == request_hash,
                   f"Call {number} ({label}) differs. No answer read.")
            rec.emit("send", request=request_hash, **meta)
            event = rec.next_event("receive")
            filename = f"responses/{number}.json"
            expect(event["path"] == filename, f"Wrong receipt path for {number}")
            source = rec.archived.root / filename
            expect(source.resolve().is_relative_to(rec.archived.root.resolve()) and
                   filehash(source) == event["sha256"], f"Receipt changed for {number}")
            receipt = load(source)
            expect(receipt["request"] == request_hash, f"Wrong request for {number}")
            rec.seal(filename, receipt, "receive")
            self.index += 1
            print(f"  {number} {label:<18} matched {request_hash[:12]}", flush=True)
            return json.loads(receipt["text"])

    class ReplayAgent(Structured, ArchiveTransport):
        pass

    expect(ReplayAgent.mro()[2] is ArchiveTransport, "Unexpected transport resolution")
    return ReplayAgent(rec, model=model, limit=24)


def check_pdf(actual, reference):
    from pypdf import PdfReader
    if filehash(actual) == filehash(reference):
        return "byte-identical"
    def text(path):
        return [p.extract_text() for p in PdfReader(path).pages]
    expect(text(actual) == text(reference), "Published PDF text differs")
    return "page text matches, PDF bytes differ"


def run_again(name, cache, output=None):
    from scope.materials import packet, task
    from scope.discovery import discover
    from scope.review import review
    from scope.spec import settle, propose
    from scope.lock import calibrate, lock
    from scope.execute import run
    from scope.benchmark import score, diagnose
    from scope.writing import compose
    from scope.editor import copyedit
    from scope.publication import build
    from publish_live import emit

    archive = Record(BASE / RUNS[name])
    if output is not None and output.exists():
        raise FileExistsError(f"Choose a new output folder. Already exists: {output}")
    print(f"Replaying {name} with local records. Zero provider calls.", flush=True)
    with TemporaryDirectory() as scratch:
        rec = ReplayRecord(archive, Path(scratch) / "work")
        rec.start()
        model = next(e["model"] for e in archive.events if e["action"] == "send")
        agent = recorded_agent(rec, model)
        docs, question = packet(cache), task()
        draft = discover(rec, agent, question, docs)
        review_notes = review(rec, agent, question, docs, draft)
        assessment = settle(rec, agent, question, docs, review_notes)
        program = propose(rec, agent, question, docs, assessment)
        valid = calibrate(rec, agent, question, docs, assessment, program)
        lock(rec, question, docs, assessment, valid)
        run(rec, cache)
        score(rec, cache)
        diagnose(rec, agent, cache)
        compose(rec, agent)
        copyedit(rec, agent)
        rec.check()
        # The integrated run has a separate historical draft event. Its reader edition
        # is generated from the completed ledger, which includes that original draft.
        if name == "integrated":
            from scope.report import render
            render(rec)
        expect(len(rec.events) == len(archive.events) and rec.head == archive.head,
               "Unconsumed or extra evidence")
        expect(agent.index == sum(e["action"] == "receive" for e in archive.events),
               "Unmatched provider responses")
        report_dir = Path(scratch) / "report"
        if name == "integrated":
            published = BASE / "deliverables/fig2a"
            report_dir.mkdir()
            pdf = report_dir / "RepliScope-Fig2a.pdf"
            facts = build(rec, pdf)
            receipt = load(published / "publication.json")
            expect(all(v == receipt[k] for k, v in facts.items()), "Integrated narrative changed")
        else:
            published = archive.root.parent / "report"
            pdf = emit(rec, report_dir)
            receipt = load(published / "publication.json")
            rebuilt = load(report_dir / "publication.json")
            expect({k:v for k,v in receipt.items() if k != "pdf_sha256"} ==
                   {k:v for k,v in rebuilt.items() if k != "pdf_sha256"}, "Publication differs")
        reference = published / pdf.name
        plan = digest(load(rec.root / "lock.json"))
        expect(receipt["parent_event"] == rec.head and receipt["plan"] == plan and
               receipt["pdf_sha256"] == filehash(reference), "Wrong publication receipt")
        match = check_pdf(pdf, reference)
        calls = [dict(number=e["call"], stage=e["label"], request_sha256=e["request"],
                      response_sha256=rec.events[i+1]["sha256"],
                      feedback="format_feedback" in e["fields"])
                 for i, e in enumerate(rec.events) if e["action"] == "send"]
        manifest = {"mode": "replay of archived responses", "run": name, "model": model,
                    "head": rec.head, "program": plan, "requests_matched": agent.index,
                    "provider_calls": 0, "report_comparison": match, "pdf_sha256": filehash(pdf),
                    "calls": calls}
        if output is not None:
            output.mkdir(parents=True, exist_ok=False)
            for f in (pdf, rec.root/"point_errors.csv", rec.root/"estimates.csv",
                      rec.root/"series_errors.csv", rec.root/"draw_check.csv"):
                shutil.copyfile(f, output/f.name)
            save(output/"replay.json", manifest)
        print(f"PASS {agent.index} request digests, recorded responses, estimates and errors. PDF {match}.")
        return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", choices=RUNS, default="release")
    parser.add_argument("--data", type=Path, help="Pinned cache. Omit for a package-only check.")
    parser.add_argument("--out", type=Path, help="New destination for recomputed report and tables")
    args = parser.parse_args()
    if args.data is None:
        if args.out is not None:
            parser.error("--out requires --data for a numerical replay")
        from replay_checks import quick_check
        quick_check(BASE, RUNS, args.run)
    else:
        from verify_package import verify
        verify(BASE)
        run_again(args.run, args.data, args.out)


if __name__ == "__main__":
    main()

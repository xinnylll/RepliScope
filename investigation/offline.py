"""Rebuild each request before disclosing its old answer. Replay never calls the provider."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from providers import ADAPTER, wire_payload
from replay import ReplayRecord
from scope.record import SYSTEM, load, digest
from scope.verify import require, body
from .engine import verify, perform


def details(event):
    return {k:v for k,v in event.items() if k not in ("hash","previous","at","action")}


class Recorded:
    def __init__(self, rec):
        self.rec = rec
        self.count = 0

    def ask(self, task, contents, label, max_tokens):
        stream = self.rec
        while True:
            event = stream.next_event("send")
            self.count += 1
            num = f"{self.count:02d}"
            meta = dict(task=task, fields=sorted(contents), label=label, model=stream.events[0]["model"],
                        system=SYSTEM, max_tokens=max_tokens, call=num)
            request = body(meta, contents)
            if "adapter" in event:
                meta.update(adapter=ADAPTER, endpoint_hash=event["endpoint_hash"],
                            wire_request=digest(wire_payload(request)))
            stream.emit("send", **meta, request=digest(request))
            reply = None
            if stream.archived.events[len(stream.events)]["action"] == "receive":
                name = f"responses/{num}.json"
                reply = load(stream.archived.root/name)
                require(reply["request"] == digest(request), "Mismatched request")
                stream.seal(name, reply, "receive")
            if stream.archived.events[len(stream.events)]["action"] == "request_error":
                error = stream.next_event("request_error")
                require(error["call"] == num and error["label"] == label, "Invalid transport retry")
                stream.emit("request_error", **details(error))
                continue
            require(reply is not None, "Missing provider receipt")
            obj = json.loads(reply["text"])
            require(isinstance(obj, dict), "Expected a JSON object")
            print("Matched", num, label, digest(request)[:12], flush=True)
            return obj


def replay(root, folder, benchmark):
    archive = verify(root)
    with TemporaryDirectory() as tmp:
        rec = ReplayRecord(archive, Path(tmp)/"evidence")
        rec.emit("registered", **details(archive.events[0]))
        agent = Recorded(rec)
        perform(rec, agent, folder, benchmark)
        require(rec.head == archive.head and len(rec.events) == len(archive.events),
                "Unconsumed events or missing decisions")
        print("PASS", agent.count, "rebuilt requests, all decisions and results, zero API calls")
        return rec.head

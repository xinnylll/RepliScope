"""Resume an interrupted source audit without discarding or regenerating provider responses."""
import argparse
import json
from pathlib import Path

from providers import agent_for
from replay import ReplayRecord
from scope.record import Record, canonical, digest, filehash, load, save
from scope.verify import check_calls, registered, require
from .engine import BASE, BUDGET, code, perform, verify
from .offline import Recorded, details

REASON = ("The source reader used additional field paths present in the supplied data profile. "
          "Allow exact top-level profile keys alongside the required paper and code identifiers. "
          "Keep every original response, request, instruction, model, seed rule and call limit.")


def original():
    files = code()
    del files["investigation/recovery.py"]
    for module in ("design.py","engine.py"):
        files["investigation/"+module] = filehash(BASE/"history/fig3a-registration-01"/(module+".txt"))
    return files


def revision(events):
    start, last = events[0], events[-1]
    require(start["distribution"] == original() and start["panel"] == "3a", "Unknown parent engine")
    require(all(e["action"] in {"registered","intake","send","receive","selected","validation_error"}
                for e in events), "Must resume before any accepted assessment or estimates")
    require(last["action"] == "validation_error" and last["label"] == "reading"
            and events[-2]["action"] == "receive", "No interrupted source reading")
    return dict(reason=REASON, parent=last["hash"], distribution=code(),
                retained_response=last["response"], prior_receipts=sum(e["action"]=="receive" for e in events))


def admit_profile(rec, check):
    info = revision(rec.events)
    obj = json.loads(load(rec.root/rec.events[-2]["path"])["text"])
    require(digest(obj) == info["retained_response"], "Incorrect source reading")
    check(obj, permitted=True)
    rec.emit("revision", **info)
    return obj


def verify_revision(rec):
    changes = [i for i,e in enumerate(rec.events) if e["action"]=="revision"]
    require(len(changes)==1, "Expected one pre-lock revision")
    n = changes[0]
    require(details(rec.events[n]) == revision(rec.events[:n]), "Incorrect revision link")
    require(digest(load(rec.root/"assessment.json")) == rec.events[n]["retained_response"],
            "Assessment differs from the exact previous answer")


class Continuation(ReplayRecord):
    """Validate and copy the original event prefix byte for byte, then append new events."""
    def __init__(self, archive, workspace, revised):
        super().__init__(archive, workspace)
        self.revised = revised

    def emit(self, kind, **meta):
        if len(self.events)<len(self.archived.events):
            super().emit(kind, **meta)
            with self.log.open("ab") as stream:
                stream.write(canonical(self.events[-1])+b"\n")
        else:
            if len(self.events)==len(self.archived.events):
                require(kind=="revision" and meta==self.revised and
                        filehash(self.log)==filehash(self.archived.log), "Changed prior events or registration")
            Record.emit(self, kind, **meta)


class ContinueAgent(Recorded):
    def ask(self, task, contents, label, max_tokens):
        if len(self.rec.events)<len(self.rec.archived.events):
            return super().ask(task, contents, label, max_tokens)
        require(any(e["action"]=="revision" for e in self.rec.events), "Resume failed")
        if not hasattr(self,"client"):
            self.client = agent_for(self.rec, self.rec.events[0]["model"], limit=BUDGET)
        return self.client.ask(task, contents, label, max_tokens)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--parent",type=Path,required=True)
    p.add_argument("--protocol",type=Path,required=True)
    p.add_argument("--register", action="store_true")
    p.add_argument("--out",type=Path)
    p.add_argument("--data",type=Path,default=Path("cache"))
    p.add_argument("--benchmark",type=Path)
    a = p.parse_args()
    old = Record(a.parent/"evidence")
    registered(old)
    check_calls(old)
    config = revision(old.events)
    if a.register:
        save(a.protocol, config)
        print("Frozen revision", digest(config))
        return
    require(a.out and not a.out.exists() and config==load(a.protocol), "Missing or invalid registration or destination")
    rec = Continuation(old, a.out/"evidence", config)
    rec.emit("registered", **details(old.events[0]))
    perform(rec, ContinueAgent(rec), a.data, a.benchmark or a.data)
    verify(rec.root)
    from study.fig3 import publish
    publish(a.out)


if __name__=="__main__":
    main()

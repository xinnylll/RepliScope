"""One fresh invocation. No retrieval, saved answers or prior messages enter model context."""
from pathlib import Path
import platform
import importlib.metadata
from .record import Record, Live, filehash, load, digest
from .materials import task, packet, locate, SOURCE
from .discovery import discover
from .review import review
from .spec import settle, propose
from .lock import calibrate, lock
from .execute import run
from .benchmark import score, diagnose
from .writing import compose
from .editor import copyedit
from .report import render


def components():
    return {x.name:filehash(x) for x in sorted(Path(__file__).parent.glob("*.py"))}


def versions():
    return {"python":platform.python_version(),
            **{x:importlib.metadata.version(x) for x in ("numpy","pypdf","openpyxl","reportlab")}}


def structure(result, materials, final):
    if not isinstance(result.get("findings"),list):
        raise ValueError("Expected findings list")
    for finding in result["findings"]:
        if not isinstance(finding,dict) or not isinstance(finding.get("evidence"),list):
            raise ValueError("Expected object with evidence ID list")
        if not all(isinstance(finding.get(k),str) for k in ("paper","code","subject","consequence")):
            raise ValueError("Use the four requested string fields in each finding.")
        if finding.get("status") not in ("agrees","unclear","conflict"):
            raise ValueError("Use one of the requested status labels.")
        if final and not all(set(finding["evidence"])&set(materials[k])
                             for k in ("article","implementation")):
            raise ValueError("Each final comparison needs valid individual IDs from both documents.")
    locate(result,materials)


def guidance(problem,materials):
    allowed=sorted(set(materials["article"])|set(materials["implementation"]))
    return {"problem":str(problem),"allowed_evidence_ids":allowed,
            "instruction":"Output a new response. Use ONLY literal strings from allowed_evidence_ids in every evidence list. Profile fields and ranges are not line IDs. Put observations without line numbers in limits."}


def instructions(task,label):
    if label in ("program","preflight_revision"):
        task+="""
Expression syntax is strict. Column arrays have numeric dtype. The only permitted literals
inside expressions are finite numbers and booleans. Never use None, null, NaN, strings,
missingness checks or 'is'. Inspect the finite counts in the profile. Do not add speculative
filters. Audit each field including the filter against this syntax before returning JSON.
Evidence lists contain individual document line IDs only, never ranges or profile keys."""
    if label in ("audit","referee","resolution"):
        task+="""
For evidence arrays use only individual keys of article or implementation. Do not use record
field names, ranges, comments about a line, or other free text as IDs. Include observations
that only concern the profile separately in limits."""
    if label=="resolution":
        task+="""
For every alleged conflict, try a reading on which both claims can hold. If it takes an
unstated assumption to make them incompatible, explain the uncertainty instead. Distinguish
your own expectations of conventional practice from what the document explicitly requires.
Do not suggest edits to either original. Your job is to assess the evidence as supplied."""
    return task


class Structured(Live):
    """Retry schema/identifier errors only, with a verifiable reason and a bounded budget."""
    def ask(self, task, contents, label, max_tokens=2800):
        task=instructions(task,label)
        if label not in ("audit","referee","resolution"):
            return super().ask(task,contents,label,max_tokens)
        body=contents.copy()
        for attempt in range(3):
            result=super().ask(task,body,label,max_tokens)
            try:
                structure(result,body["materials"],label=="resolution")
                return result
            except (KeyError,TypeError,ValueError) as problem:
                self.rec.emit("structure_error",label=label,error=str(problem),response=digest(result))
                if attempt==2: raise
                body["format_feedback"]=guidance(problem,body["materials"])


def start_new(out,data,question,model=None,parent=None,reason=None):
    if bool(parent)!=bool(reason) or (reason and not reason.strip()):
        raise ValueError("A revision requires both --parent and a nonempty --reason.")
    previous=None
    if parent:
        old=Record(parent)
        old.check()
        if not old.events: raise ValueError("No parent chain")
        # Only a content address and reason are logged. Neither is in any model input.
        previous={"head":old.head,"reason":reason,"run":old.root.name}
    rec=Record(out,create=True)
    code=components()
    rec.emit("start",inputs=SOURCE,components=code,versions=versions(),parent=previous)
    live=Structured(rec,model,limit=24)
    docs=packet(data)
    job=task(question)
    initial=discover(rec,live,job,docs)
    notes=review(rec,live,job,docs,initial)
    assessment=settle(rec,live,job,docs,notes)
    draft=propose(rec,live,job,docs,assessment)
    plan=calibrate(rec,live,job,docs,assessment,draft)
    if code!=components(): raise ValueError("Code changed during planning")
    lock(rec,job,docs,assessment,plan)
    run(rec,data)
    score(rec,data)
    diagnose(rec,live,data)
    compose(rec,live)
    copyedit(rec,live)
    if code!=components(): raise ValueError("Code changed during execution")
    pdf=render(rec)
    rec.check()
    return pdf


"""Lightweight, independent checks for both studies. No API or third-party packages."""
import argparse
import json
import math
from pathlib import Path
from statistics import fmean, linear_regression

from replay_checks import ledger, require, table
from scope.record import digest, filehash, load

BASE = Path(__file__).resolve().parents[1]


def same(a,b):
    require(math.isclose(a,b,rel_tol=1e-11,abs_tol=1e-11), f"Mismatch {a} / {b}")


def fig2(base):
    parent = base/"runs/release"
    path = base/"deliverables/study/fig2a"
    f = load(path/"sensitivity.json")
    rec = ledger(parent/"evidence",f["parent_event"])
    p = load(path/"publication.json")
    require(f["plan"] == p["plan"] == digest(load(rec.root/"lock.json")) and
            p["original"] == f["original_pdf_sha256"] == filehash(parent/"report/RepliScope-Fig2a.pdf")
            and p["renderer"] == filehash(base/"study/fig2.py") and p["parent_event"]==rec.head,
            "Unlinked Fig. 2a edition")
    require(set(p["files"]) == {"Sensitivity.pdf","sensitivity.json","RepliScope-Fig2a.pdf"},
            "Missing sensitivity artifact")
    for name,sha in p["files"].items():
        require(filehash(path/name)==sha,"Publication changed")
    points=load(rec.root/"estimates.json")["points"]
    for key,series in zip(["mean_then_rank","rank_then_mean","sampled"],[*f["ids"],f["primary"]]):
        original = sorted([r for r in points if r["id"]==series],key=lambda x:x["team"])
        require([(r["team"],r["n"],r["estimate"]) for r in original] ==
                [(r["team"],r["n"],r[key]) for r in f["points"]], "Wrong sensitivity points")
        if key != "sampled":
            same(f[key]["gap"], original[0]["estimate"]-original[-1]["estimate"])
            require(f[key]["decreases"]==sum(a["estimate"]>b["estimate"]
                    for a,b in zip(original,original[1:])), "Trend mismatch")
    same(f["gap_ratio"], f["mean_then_rank"]["gap"]/f["rank_then_mean"]["gap"])
    for d in f["adjacent"]:
        same(d["contribution_pp"], 100*d["mode_count"]/f["draw_size"])
    print("PASS Fig. 2a original receipt and sensitivity gaps",
          *(round(f[k]["gap"],3) for k in ("mean_then_rank","rank_then_mean")))
    return f


def lineage(base, rec):
    initial = ledger(base/"runs/fig3a-initial/evidence")
    require(rec.events[:len(initial.events)]==initial.events,"Unexpected first attempt")
    registered = load(base/"protocols/fig3a.json")
    correction = load(base/"protocols/fig3a-revision.json")
    for stream, target, action in [(rec.events[0],registered,"registered"),
                                   (rec.events[len(initial.events)],correction,"revision")]:
        require(stream["action"]==action and all(stream[k]==v for k,v in target.items()),
                "Protocol and journal disagree")
    require(correction["parent"]==initial.head and correction["retained_response"] ==
            digest(load(rec.root/"assessment.json")), "Unattributed pre-lock revision")
    for cfg,old in [(registered,True),(correction,False)]:
        for name, sha in cfg["distribution"].items():
            item = base/name
            if old and name in ("investigation/engine.py","investigation/design.py"):
                item = base/"history/fig3a-registration-01"/(item.name+".txt")
            require(item.resolve().is_relative_to(base) and filehash(item)==sha, "Source changed "+name)
    sequence = ["registered","intake","selected","revision","assessed","validated","locked","execute",
                "computed","benchmark_access","compared","diagnosed","complete"]
    acts = [e["action"] for e in rec.events]
    require([a for a in acts if a in sequence] == sequence, "Invalid scoring order")
    lock = load(rec.root/"lock.json")
    est = load(rec.root/"estimates.json")
    opening = rec.events[acts.index("benchmark_access")]
    require(lock["engine"]==correction["distribution"] and
            lock["prior_event"]==rec.events[acts.index("locked")]["previous"] and
            lock["plan"] == load(rec.root/"proposal.json") and
            digest(lock) == rec.events[acts.index("execute")]["lock"] and
            opening["object_sha256"] == registered["reference_sha256"] and
            opening["estimates"] == digest(est), "Plan, estimates or worksheet changed")
    sends, ids, decisions = {}, set(), []
    current = None
    for i,e in enumerate(rec.events):
        kind = e["action"]
        if kind=="send":
            require(e["call"] == f"{len(sends)+1:02d}" and e["model"]==registered["model"],"Nonsequential calls")
            early = e["label"] in ("curate","reading","estimator")
            require(i < acts.index("locked") if early else i > acts.index("compared"),"Unexpected request timing")
            sends[e["call"]] = e
        if kind=="receive":
            reply = load(rec.root/e["path"])
            call = sends[Path(e["path"]).stem]
            require(reply["request"]==call["request"] and reply["id"] and reply["id"] not in ids,"Receipt mismatch")
            ids.add(reply["id"])
            current=reply["text"]
        if kind in ("selected","assessed","validated","choice","reviewed","diagnosed"):
            require(json.loads(current)==load(rec.root/e["path"]), "Edited model artifact "+e["path"])
            if kind=="choice":
                decisions.append(json.loads(current)["tool"])
        if kind=="observation":
            require(rec.events[i-1]["action"]=="choice" and
                    rec.events[i-1]["path"].replace("_decision","_result")==e["path"], "Missing tool link")
    require(0 < len(ids) <= len(sends) <= registered["max_requests"],"Invalid call count")
    print(f"PASS Fig. 3a {len(ids)} provider receipts, original stopped prefix, lock and model outputs.")
    print("Tool decisions:",", ".join(decisions))
    return lock, est


def fig3(base):
    run = base/"runs/fig3a"
    rec = ledger(run/"evidence")
    lock, est = lineage(base, rec)
    result = load(rec.root/"comparison.json")
    rows = result["rows"]
    s = result["summary"]
    require(len(rows)==s["points"]==60 and len({p["cell"] for p in rows})==60 and
            len({(p["team"],p["band"]) for p in rows})==60, "Incomplete or duplicated grid")
    require(sum(r["n"] for r in rows)==est["included"],"Total changed")
    require(len(rows)==len(est["rows"]) and len(s["bands"])==6, "Wrong dimensions")
    for r,before in zip(rows,est["rows"],strict=True):
        require(all(r[k]==v for k,v in before.items()),"Estimate changed after comparison")
        same(r["error"], r["estimate"]-r["source"])
    for data,filename in [(rows,"point_errors.csv"),(s["bands"],"series_errors.csv"),(est["rows"],"estimates.csv")]:
        require(table(rec.root/filename)==[{k:str(v) if v is not None else "" for k,v in row.items()}
                                            for row in data], "CSV mismatch "+filename)
    for level in [s]+s["bands"]:
        subset = sorted([r for r in rows if r["band"]==level.get("band",r["band"])],key=lambda r:r["team"])
        same(level["mae"], fmean(abs(r["error"]) for r in subset))
        same(level["max_abs"],max(abs(r["error"]) for r in subset))
        if "band" in level:
            x=[r["team"] for r in subset]
            require(x==list(range(1,11)) and level["n"]==sum(r["n"] for r in subset),"Band key error")
            for field in ["estimate","source"]:
                y=[r[field] for r in subset]
                same(linear_regression(x,y).slope, level[field+"_slope"])
                same(y[0]-y[-1], level[field+"_gap"])
                require(sum(a>b for a,b in zip(y,y[1:]))==level[field+"_down_steps"],"Step mismatch")
    publication=load(run/"report/publication.json")
    require(publication["head"]==rec.head and publication["plan"]==digest(lock)
            and publication["pdf_sha256"]==filehash(run/"report/RepliScope-Fig3a.pdf")
            and publication["renderer"]==filehash(base/"study/fig3.py"), "Fig. 3a PDF mismatch")
    print(f"PASS all {len(rows)} cells, {len(s['bands'])} pairs of slopes and endpoints. MAE {s['mae']:.6f}")
    return result


def validate_review(base, result):
    folder = base/"deliverables/study"
    diagnostic = load(folder/"fig3a/checked.json")
    audit = load(folder/"numerical_audit.json")
    evidence = base/"runs/fig3a/evidence"
    require(diagnostic["head"] == audit["parent_event"] == ledger(evidence).head,
            "The diagnostic summary must follow the closed agent record")
    simulations = {row["cell"]:row for row in load(evidence/"tools/t4_result.json")["rows"]}
    medians = {row["cell"]:row for row in load(evidence/"tools/t7_result.json")["rows"]}
    covered, two, both, alternative = 0, 0, 0, []
    for p, row, check in zip(result["rows"], diagnostic["rows"], audit["rows"], strict=True):
        key = p["cell"]
        interval = simulations[key]
        require(all(row[k]==v for k,v in p.items()) and key==check["cell"],"Review lost its parent")
        require(row["low"]==interval["p025"] and row["high"]==interval["p975"]
                and row["diagnostic"]==medians[key]["value"], "Mismatched diagnostic row")
        ok = interval["p025"]<=p["source"]<=interval["p975"]
        small = abs(p["estimate"]-p["source"])<=2
        require(ok==row["inside"]==bool(interval["inside"]), "Wrong draw indicator")
        covered += ok
        two += small
        both += small and ok
        alternative.append(abs(row["diagnostic"]-p["source"]))
        same(check["family_bound"],min(1,2*len(simulations)*min(check["lower_tail_bound"],check["upper_tail_bound"])))
        require(row["family_bound"]==check["family_bound"], "Changed tail bound")
    require((covered,two,both)==(diagnostic["covered"],diagnostic["within_two"],diagnostic["both"]),
            "Diagnostic counts changed")
    same(diagnostic["median_mae"],fmean(alternative))
    print(f"PASS {covered} in simulated ranges, {two} within two points, {both} satisfy both checks")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data",type=Path,help="Rebuild requests, run both original computations and compare PDFs.")
    a=p.parse_args()
    from verify_package import verify
    verify(BASE)
    fig2(BASE)
    validate_review(BASE, fig3(BASE))
    from .supplement_checks import complete
    extras=complete(BASE)
    combined=BASE/"deliverables/study"
    receipt=load(combined/"publication.json")
    require(receipt["parents"]==[ledger(BASE/"runs/release/evidence").head,
            ledger(BASE/"runs/fig3a/evidence").head,*extras["heads"]] and receipt["pages"]==14,
            "Publication is detached from one or more runs")
    for name,sha in receipt["files"].items():
        require((BASE/name).resolve().is_relative_to(BASE) and filehash(BASE/name)==sha,
                "Combined study changed "+name)
    print("PASS combined report inventory")
    if a.data:
        from tempfile import TemporaryDirectory
        from replay import run_again, check_pdf
        from investigation.offline import replay
        from . import fig2 as f2, fig3 as f3, bind_study, audit
        run_again("release",a.data)
        replay(BASE/"runs/fig3a/evidence",a.data,a.data)
        from finish_sensitivity import replay as replay_sensitivity
        from claim_audit import replay as replay_audit
        from stratum_read import replay as replay_strata
        from . import balance, strata, trends
        replay_sensitivity(BASE/"runs/sensitivity/evidence",a.data)
        replay_audit(BASE/"runs/claim-audit/evidence",load(BASE/"protocols/claim-audit.json"))
        replay_strata(BASE/"runs/stratum-read/evidence",load(BASE/"protocols/stratum-read.json"))
        require(trends.encode(balance.calculate(a.data))==(combined/"balance.csv").read_bytes(),
                "Different sign counts")
        require(trends.encode(strata.evaluate(a.data))==(combined/"strata.csv").read_bytes(),
                "Independent rank or sign check disagrees")
        print("PASS article counts, all sensitivity values and independent tied ranks")
        require(audit.recheck(a.data)==load(audit.AUDIT),"Reference tails changed")
        print("PASS all 60 full-reference and tail checks")
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            f2.publish(a.data,root/"fig2a")
            require(load(root/"fig2a/sensitivity.json")==load(f2.DEST/"sensitivity.json"), "Addendum differs")
            f3.publish(BASE/"runs/fig3a",root/"fig3a")
            for k,folder in [(2, f2.DEST),(3,BASE/"runs/fig3a/report")]:
                name=f"RepliScope-Fig{k}a.pdf"
                print(name,check_pdf(root/f"fig{k}a"/name,folder/name))
            file=bind_study.publish(root/"combined")
            print(file.name,check_pdf(file,combined/file.name))
    else:
        print("Stored evidence only. Add --data cache to replay both panels and all follow-ups offline.")


if __name__=="__main__":
    main()

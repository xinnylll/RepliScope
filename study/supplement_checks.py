"""Checks for the new study that need only the standard library and committed files."""
import hashlib
import json
import math
from pathlib import Path

from replay_checks import ledger, require, table
from scope.record import canonical, digest, filehash, load


def balance(base):
    rows = table(base/"deliverables/study/balance.csv")
    source = load(base/"deliverables/study/fig2a/sensitivity.json")
    out = []
    for raw, ref in zip(rows, source["points"], strict=True):
        row = {k:float(v) if k.startswith("pct_") else int(v) for k,v in raw.items()}
        require(row["articles"] == ref["n"] and row["team"] == ref["team"], "Different sampled group")
        keys = ("positive","zero","negative")
        require(sum(row[k] for k in keys)==ref["n"], "Missing articles in D sign counts")
        for k in keys:
            require(row[k]>=0 and row["pct_"+k]==round(100*row[k]/ref["n"],8),
                    "D sign percentage mismatch")
        out.append(row)
    return out


def continuation(base, rec, cfg):
    change = load(base/"protocols/sensitivity-continuation.json")
    n = change["events"]
    prefix = rec.events[:n]
    content = b"".join(canonical(e)+b"\n" for e in prefix)
    require(rec.log.read_bytes().startswith(content) and
            hashlib.sha256(content).hexdigest()==change["prefix_sha256"] and
            prefix[-1]["hash"]==change["stopped_head"] and
            prefix[-1]["action"]=="validation_error" and
            prefix[-1]["response"]==change["retained_response"] and
            rec.events[n]["action"]=="continuation" and
            all(rec.events[n][k]==v for k,v in change.items()) and
            change["registration"]==digest(cfg) and change["program"]==filehash(base/"finish_sensitivity.py"),
            "Unlinked continuation")
    require(rec.events[n+1]["action"]=="reported" and
            digest(load(rec.root/"source/report.json"))==change["retained_response"],
            "Continuation must retain the unchanged last answer")
    return change


def decisions(base):
    root = base/"runs/sensitivity/evidence"
    cfg = load(base/"protocols/sensitivity.json")
    for name, sha in {**cfg["distribution"], **cfg["prior_files"]}.items():
        p = (base/name).resolve()
        require(p.is_relative_to(base.resolve()) and filehash(p)==sha, "Changed input "+name)
    rec = ledger(root)
    events = rec.events
    continuation(base,rec,cfg)
    require(events[0]["action"]=="registered" and all(events[0][k]==v for k,v in cfg.items()),
            "Wrong protocol")
    phases = ("registered","intake","planned","planned","locked","computed","table",
              "computed","table","reported","reported","complete")
    require(tuple(e["action"] for e in events if e["action"] in phases)==phases and
            events[-1]["action"]=="complete", "Missing or misordered phases")
    lock = load(root/"lock.json")
    original = load(base/"runs/fig3a/evidence/lock.json")
    require(lock["prior"]==next(e["previous"] for e in events if e["action"]=="locked")
            and lock["registration"]==digest(cfg) and lock["seed"]==original["seed"]
            and lock["fixed"]=={k:original["plan"][k] for k in
                                ("group","start","stop","filter","bands","expr")}
            and events[-1]["lock"]==digest(lock), "Lock detached from design or registration")
    require(cfg["arms"]==["source","archive"],"Unexpected comparison")
    calls, answered, errors, ids, decisions = {}, {}, set(), set(), {}
    active = None
    saved = 0
    for i,e in enumerate(events):
        action = e["action"]
        if action=="send":
            num = e["call"]
            require(num==f"{len(calls)+1:02d}" and e["model"]==cfg["model"], "Changed provider sequence")
            calls[num]=e
            if saved < 2:
                role = cfg["arms"][saved]
                require(e["label"]==role+"_plan", "Missing plan")
                fields = {"question","captions","notebook","profile","fixed_design"}
                if role=="archive":
                    fields.add("earlier_proposal")
            else:
                role = cfg["arms"][saved-2]
                require(e["label"] in (role+"_query",role+"_report") and
                        sum(p["action"]=="table" for p in events[:i])==len(cfg["arms"]),
                        "Results shown before both plans and tables closed")
                fields = {"question","captions","plan","measurements","unavailable","points"}
                fields.update(["history","remaining"] if e["label"].endswith("_query") else ["checks"])
            require(set(e["fields"]) in (fields,fields|{"validation"}),"Unexpected prompt inputs")
            active = None
        elif action=="receive":
            num = Path(e["path"]).stem
            reply = load(root/e["path"])
            require(num in calls and num not in answered and reply["request"]==calls[num]["request"]
                    and reply["id"] and reply["id"] not in ids,"Unlinked or duplicate reply")
            ids.add(reply["id"])
            answered[num] = reply
            active = num
        elif action=="request_error":
            errors.add(e["call"])
        elif action in ("planned","choice","reported"):
            require(active is not None and active not in errors,"No accepted reply")
            label = {"planned":"plan","choice":"query","reported":"report"}[action]
            require(calls[active]["label"]==role+"_"+label and e["path"].startswith(role+"/"),
                    "Response attached to wrong decision")
            obj = load(root/e["path"])
            require(json.loads(answered[active]["text"])==obj, "Changed model answer")
            decisions[e["path"]]=active
            if action=="planned":
                require(lock["plans"][role]==obj,"Plan drift")
            if action=="reported":
                require(events[-1]["reports"][role]==digest(obj),"Changed final report")
            if action!="choice":
                saved += 1
            active = None
    require(len(calls)<=cfg["max_requests"] and set(calls)==set(answered)|errors,"Missing receipts")
    prior = {p["cell"]:p for p in load(base/"runs/fig3a/evidence/comparison.json")["rows"]}
    for arm in cfg["arms"]:
        folder = root/arm
        computed = load(folder/"measurements.json")
        tests = lock["plans"][arm]["tests"]
        fields = {"v0":lock["fixed"]["expr"],**{f"v{i}":t["expr"] for i,t in enumerate(tests,1)}}
        require(computed["fields"]==fields and "v0" not in computed["failures"] and
                set(computed["failures"]) <= set(fields), "Estimator changed")
        kept = set(fields) - set(computed["failures"])
        rows = computed["rows"]
        require(len(rows)==len(prior) and {row["cell"] for row in rows}==set(prior),"Wrong cell grid")
        for row in rows:
            p = prior[row["cell"]]
            require(set(row)==kept|{"cell","team","band","n"} and all(math.isfinite(row[k]) for k in kept)
                    and row["v0"]==p["estimate"] and all(p[k]==row[k] for k in ("team","band","n")),
                    "Sensitivity test changed original design")
        require(table(folder/"points.csv")==[{k:str(v) for k,v in row.items()} for row in rows],
                "Point table changed")
        for finding in load(folder/"report.json")["findings"]:
            require(finding["cells"] and set(finding["cells"])<=set(prior)
                    and set(finding["columns"])<=set(rows[0]) and set(finding["columns"]) & kept,
                    "Unknown measurement in model report")
    return dict(head=rec.head, calls=len(calls), receipts=len(answered), decisions=decisions,
                tokens=sum((p.get("usage") or {}).get("total_tokens",0) for p in answered.values()))


def strata(base, groups):
    """Relate all strata back to measured values, ranks and independent sign totals."""
    original=load(base/"runs/fig3a/evidence/estimates.json")
    old={r["cell"]:r for r in original["rows"]}
    observed={r["cell"]:r for r in load(
        base/"runs/sensitivity/evidence/archive/measurements.json")["rows"]}
    keys=("positive","zero","negative")
    records=[]
    for raw in table(base/"deliverables/study/strata.csv"):
        r={k:v if k in ("cell","band") else (int(v) if k in ("team","articles",*keys)
              else (float(v) if v else None)) for k,v in raw.items()}
        obs,ref=observed[r["cell"]],old[r["cell"]]
        require((r["team"],r["band"],r["articles"])==(ref["team"],ref["band"],ref["n"]) and
                sum(r[k] for k in keys)==ref["n"],"Unexpected article group")
        for field,value in [("full_group",obs["v2"]),("full_paper",obs["v3"]),
                            ("draw_group",obs["v0"]),("mean_D",ref["stat"])]:
            require(math.isclose(r[field],value,abs_tol=1e-13,rel_tol=1e-10),"Unlinked "+field)
        for k in keys:
            require(r[k]>=0 and r["pct_"+k]==round(r[k]*100/ref["n"],8) and
                    (r["rank_"+k] is None if not r[k] else 0<=r["rank_"+k]<=100),
                    "Invalid class counts or ranks")
        mean=math.fsum((r["rank_"+k] or 0)*r[k] for k in keys)/ref["n"]
        require(math.isclose(mean,obs["v3"],abs_tol=1e-8) and 0<=r["draw_paper"]<=100,
                "Wrong within-cell decomposition")
        records.append(r)
    require(len(records)==len(old) and {r["cell"] for r in records}==set(old),"Incomplete sign grid")
    for ref in groups:
        subset=[r for r in records if r["team"]==ref["team"]]
        require(all(sum(r[k] for r in subset)==ref[k] for k in ("articles",*keys)),
                "Band totals differ from Fig. 2a sign totals")
    return records


def readings(base):
    """Rebuild each input without its answer or the earlier interpretations."""
    import ast
    from scope.record import SYSTEM
    cfg=load(base/"protocols/stratum-read.json")
    for name,sha in {**cfg["distribution"],**cfg["sources"]}.items():
        p=(base/name).resolve()
        require(p.is_relative_to(base.resolve()) and filehash(p)==sha,"Changed stratum input "+name)
    code=ast.parse((base/"stratum_read.py").read_text(encoding="utf-8"))
    task=next(ast.literal_eval(n.value) for n in code.body if isinstance(n,ast.Assign)
              and isinstance(n.targets[0],ast.Name) and n.targets[0].id=="TASK")
    original=load(base/"protocols/sensitivity.json")
    expected={}
    for arm in original["arms"]:
        data=load(base/"runs/sensitivity/evidence"/arm/"measurements.json")
        for i,band in enumerate(dict.fromkeys(r["band"] for r in data["rows"]),1):
            rows=[r for r in data["rows"] if r["band"]==band]
            require(len(rows)==len({r["team"] for r in rows})==10,"Incomplete stratum")
            fields={k:v for k,v in data["fields"].items() if k in rows[0]}
            expected[f"{arm}/{i:02}"]=dict(question=original["question"],formulas=fields,rows=rows)
    require(list(cfg["jobs"].items())==[(k,digest(ctx)) for k,ctx in expected.items()],
            "Stratum job list changed")
    root=base/"runs/stratum-read/evidence"
    rec=ledger(root)
    require(rec.events[0]["action"]=="registered" and all(rec.events[0][k]==v for k,v in cfg.items()),
            "Wrong reading protocol")
    ids=set()
    pending=None
    calls=tokens=0
    answers={}
    for i,e in enumerate(rec.events[1:-1],1):
        if e["action"]=="case":
            key=list(expected)[len(answers)]
            ctx=expected[key]
            require(pending is None and e["name"]==key and e["packet"]==digest(ctx),
                    "Missing or repeated stratum")
            pending=key
        elif e["action"]=="send":
            calls+=1
            req=dict(model=cfg["model"],temperature=0,enable_thinking=False,max_tokens=2400,
                     response_format=dict(type="json_object"),
                     messages=[dict(role="system",content=SYSTEM),dict(role="user",
                               content=task+"\n\n"+canonical(ctx).decode())])
            require(pending==key and e["call"]==f"{calls:02}" and e["request"]==digest(req)
                    and e["label"]==key.replace("/","_")+"_read" and e["fields"]==sorted(ctx)
                    and e["model"]==cfg["model"] and e["system"]==SYSTEM and e["task"]==task and
                    rec.events[i-1]["action"] in ("case","request_error"),"Different reading input")
        elif e["action"]=="receive":
            obj=load(root/e["path"])
            require(rec.events[i-1]["action"]=="send" and obj["id"] and obj["id"] not in ids and
                    obj["request"]==digest(req) and e["path"]==f"responses/{calls:02}.json",
                    "Wrong receipt for reading")
            ids.add(obj["id"])
            tokens+=(obj.get("usage") or {}).get("total_tokens",0)
        elif e["action"]=="reading":
            require(pending==key and rec.events[i-1]["action"]=="receive" and
                    e["path"]==key+"/reading.json" and load(root/e["path"])==json.loads(obj["text"]),
                    "Unlinked stratum interpretation")
            answers[key]=digest(json.loads(obj["text"]))
            pending=None
        else:
            require(e["action"]=="request_error" and e["call"]==f"{calls:02}","Unexpected reading event")
    require(rec.events[-1]["action"]=="complete" and rec.events[-1]["readings"]==answers
            and calls<=cfg["max_requests"] and list(answers)==list(expected),"Incomplete stratum run")
    return dict(head=rec.head,calls=calls,receipts=len(ids),tokens=tokens,answers=answers)


def complete(base):
    from .check_claims import recorded
    from .trends import verify
    methods=decisions(base)
    reviews=recorded(base)
    local=readings(base)
    groups=balance(base)
    series=verify(base)
    distribution=strata(base,groups)
    runs=(methods,reviews,local)
    print("PASS sensitivity, SQL audit and per-stratum readings",
          [record["receipts"] for record in runs],"receipts and",reviews["queries"],"queries")
    print("PASS",len(series),"series by band,",len(distribution),"sign decompositions and",
          sum(r["articles"] for r in groups),"papers")
    return dict(heads=[r["head"] for r in runs],arms=methods,audit=reviews,readings=local,
                groups=groups,series=series,distribution=distribution)

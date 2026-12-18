"""Reconstruct the post-study audit from public inputs without running archived SQL.

The full replay additionally executes each query inside the restricted SQLite tool.
This module is never imported by the model runner.
"""
import ast
import json

from replay_checks import ledger, require
from scope.record import SYSTEM, canonical, digest, filehash, load


def cases(base):
    source=base/"runs/sensitivity/evidence"
    for arm in ("source","archive"):
        data=load(source/arm/"measurements.json")
        labels=dict(cell="record identifier",band="citation percentile band label",
                    team="number of authors",n="article count")
        names=list(data["rows"][0])
        schema=dict(table="points",columns=names,labels=labels,
                    measurements={k:v for k,v in data["fields"].items() if k in names})
        for i,f in enumerate(load(source/arm/"report.json")["findings"],1):
            yield f"{arm}/{i:02}",dict(claim=f["claim"],schema=schema),data["rows"]


def request(model, instruction, contents):
    return dict(model=model,temperature=0,enable_thinking=False,max_tokens=2600,
                response_format={"type":"json_object"},
                messages=[dict(role="system",content=SYSTEM),
                          dict(role="user",content=instruction+"\n\n"+canonical(contents).decode())])


def recorded(base):
    cfg=load(base/"protocols/claim-audit.json")
    for name,sha in {**cfg["distribution"],**cfg["sources"]}.items():
        p=(base/name).resolve()
        require(p.is_relative_to(base.resolve()) and filehash(p)==sha,"Changed audit input "+name)
    instructions={node.targets[0].id.lower():ast.literal_eval(node.value)
                  for node in ast.parse((base/"claim_audit.py").read_text(encoding="utf-8")).body
                  if isinstance(node,ast.Assign) and isinstance(node.targets[0],ast.Name)
                  and node.targets[0].id in ("DESIGN","JUDGE")}
    root=base/"runs/claim-audit/evidence"
    rec=ledger(root)
    cursor=0
    def take(kind,**match):
        nonlocal cursor
        e=rec.events[cursor] if cursor<len(rec.events) else None
        cursor+=1
        require(e is not None and e["action"]==kind and all(e.get(k)==v for k,v in match.items()),
                "Expected audit event "+kind)
        return e
    take("registered",**cfg)
    tasks=list(cases(base))
    require([(k,digest(ctx)) for k,ctx,_ in tasks]==list(cfg["jobs"].items()),
            "Expected every sealed assertion in order")
    receipts=set()
    tokens=calls=query_count=0
    decisions={}
    trail=[]
    def phase(role,context):
        nonlocal calls,tokens
        instruction=instructions[role]
        label=key.replace("/","_")+"_"+role
        for attempt in (1,2):
            payload=request(cfg["model"],instruction,context)
            while True:
                calls+=1
                number=f"{calls:02}"
                require(calls<=cfg["max_requests"],"Audit budget exceeded")
                take("send",call=number,label=label,model=cfg["model"],task=instruction,system=SYSTEM,
                     fields=sorted(context),max_tokens=2600,request=digest(payload))
                obj=None
                if rec.events[cursor]["action"]=="receive":
                    name="responses/"+number+".json"
                    take("receive",path=name)
                    obj=load(root/name)
                    require(obj["request"]==digest(payload) and obj["id"] and obj["id"] not in receipts,
                            "Mismatched or reused audit reply")
                    receipts.add(obj["id"])
                    tokens+=(obj.get("usage") or {}).get("total_tokens",0)
                if rec.events[cursor]["action"]!="request_error":
                    break
                take("request_error",call=number,label=label)
            require(obj is not None,"No audit response")
            name=f"{key}/{role}{attempt}.json"
            take("model_output",path=name)
            answer=load(root/name)
            require(json.loads(obj["text"])==answer,"Edited audit output")
            if rec.events[cursor]["action"]!="format_error":
                return answer,number
            err=take("format_error",job=key,role=role,attempt=attempt)["error"]
            context=dict(context,validation=dict(previous=answer,error=err))
        return None,None

    for key,context,rows in tasks:
        take("case",name=key,context=digest(context),measurements=digest(rows))
        plan,planner=phase("design",context)
        take("execution",path=key+"/results.json")
        tests=load(root/key/"results.json")
        if plan is None:
            require(tests is None,"Executed an invalid plan")
        else:
            require([q["sql"] for q in tests]==plan["queries"],"Audit SQL was edited")
            query_count+=len(tests)
        outcome,judge=phase("judge",dict(context,tests=tests)) if tests else (None,None)
        take("decision",path=key+"/decision.json")
        require(load(root/key/"decision.json")==outcome,"Changed verdict")
        decisions[key]=outcome
        trail.append(dict(case=key,claim=context["claim"],design_call=planner,queries=len(tests or []),
                          verdict_call=judge,**(outcome or dict(verdict="no decision",
                                                              statement="",limits="",evidence=""))))
    take("complete",outcomes=digest(decisions))
    require(cursor==len(rec.events),"Unexpected extra audit records")
    return dict(head=rec.head,calls=calls,receipts=len(receipts),tokens=tokens,queries=query_count,trail=trail)

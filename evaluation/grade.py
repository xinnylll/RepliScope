"""Open the external challenge key only after verifying the complete closed batch."""
import csv
import json
from pathlib import Path
import sys
from scope.record import Record,load,save,digest
from scope.verify import registered,check_calls,linkage
from .runner import check_protocol

ARMS=("static","first","reviewed")


def responses(rec):
    def read(name):
        path=rec.root/(name+".json")
        return load(path) if path.exists() else {}
    first=rec.root/"responses"/"01.json"
    try:single=json.loads(load(first)['text']) if first.exists() else {}
    except (KeyError,TypeError,ValueError):single={}
    return {"static":read("static"),"first":single,"reviewed":read("assessment")}


def judge(obj,case):
    rows=obj.get("findings") if isinstance(obj,dict) else None
    valid=bool(isinstance(rows,list) and rows and all(isinstance(f,dict) and
                           f.get('status') in ('agrees','unclear','conflict') for f in rows))
    def cites(row):
        evidence=row.get("evidence",[])
        return isinstance(evidence,list) and all(x in evidence for x in case['anchor'])
    rows=rows if valid else []
    hits=[f for f in rows if f["status"]=='conflict']
    found=[f for f in hits if cites(f)]
    affirmative=any(cites(f) and f["status"]=='agrees' for f in rows)
    if case["different"]:
        exact=valid and len(found)==len(hits)==1
    else:
        exact=valid and not hits
    return dict(valid=valid,flag=bool(hits),flags=len(hits),located=bool(found),explicit_agreement=affirmative,
                exact=exact,strict=exact and (case["different"] or affirmative),
                issues=" | ".join(str(f.get("subject","")) for f in hits))


def totals(rows):
    pos=[r for r in rows if r["different"]]
    neg=[r for r in rows if not r["different"]]
    pairs=sorted(set(r["pair"] for r in rows))
    def count(rs,key):return sum(int(r[key]) for r in rs)
    pairpass=lambda key:sum(all(r[key] for r in rows if r["pair"]==i) for i in pairs)
    return dict(n=len(rows),valid=count(rows,'valid'),positive=len(pos),negative=len(neg),
                any_hit=count(pos,'flag'),grounded_hit=count(pos,'located'),false_alarm=count(neg,'flag'),
                clean_pass=count(neg,'exact'),exact_positive=count(pos,'exact'),exact=count(rows,'exact'),
                explicit_clean=count(neg,'strict'),pairs=len(pairs),pairs_passed=pairpass('exact'),
                pairs_strict=pairpass('strict'))


def grade(trials,folder,out):
    trials,folder,out=map(Path,(trials,folder,out))
    reg=load(trials/'registration.json')
    check_protocol(reg)
    close=load(folder/"closed.json")
    if digest(reg)!=close["protocol"] or set(close["heads"])!=set(reg["schedule"]):
        raise ValueError("Incomplete or changed schedule")
    outputs={}
    cost={}
    for name,head in close["heads"].items():
        rec=Record(folder/name)
        registered(rec,head)
        calls,answers,_=check_calls(rec)
        linkage(rec,calls,answers)
        if rec.events[-1]["action"] not in ("failed","finished"):
            raise ValueError("Open trial")
        outputs[name]=responses(rec)
        cost[name]={"responses":len(answers),"first":answers.get("01",{}).get("usage",{}).get('total_tokens',0),
                    "total":sum(a['usage']['total_tokens'] for a in answers.values()),
                    "seconds":rec.events[-1]['seconds']}
    truth=load(trials/"answer_key.json")
    if digest(truth)!=reg['key_commitment'] or set(truth['key'])!=set(outputs):
        raise ValueError("Uncommitted answer key")
    rows=[]
    for name,case in sorted(truth["key"].items(),key=lambda e:(e[1]['pair'],e[1]['different'])):
        for arm in ARMS:
            row=judge(outputs[name][arm],case)
            rows.append({"case":name,"arm":arm,"pair":case["pair"],"family":case["family"],
                         "different":case["different"],"anchor":" ".join(case["anchor"]),**row})
    result={}
    for arm in ARMS:
        sub=[r for r in rows if r["arm"]==arm]
        result[arm]={"all":totals(sub),"by_family":{k:totals([r for r in sub if r['family']==k])
                      for k in sorted(set(r["family"] for r in sub))}}
    out.mkdir(exist_ok=False,parents=True)
    with (out/"judgments.csv").open("x",encoding='utf-8',newline="") as dest:
        w=csv.DictWriter(dest,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    save(out/"summary.json",{"closed":digest(close),"arms":result,"cost":cost})
    for arm in ARMS:print(arm,result[arm]['all'])
    return result


if __name__=="__main__":grade(*sys.argv[1:4])


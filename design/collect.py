"""Build the offline evidence guide after the original-science and challenge logs are closed."""
import json
import csv
from pathlib import Path
from scope.record import Record,load,digest
from scope.materials import sources
from .study import stats
from .diagnostic import check as check_draws
from evaluation.supplement import comparison
import sys


def release_trace():
    rec=Record("runs/release/evidence")
    rec.check()
    calls=[]
    milestones={}
    for e in rec.events:
        action=e['action']
        if action=='send':
            calls.append(dict(number=e['call'],label=e['label'],time=e['at'][11:19],
                              feedback='format_feedback' in e['fields'],error=''))
        elif action=='receive':
            calls[-1]['time']=e['at'][11:19]
        elif action=='structure_error':
            calls[-1]['error']=e['error']
        elif action in ('locked','computed','benchmark_access'):
            milestones[action]=e['at'][11:23]
    return dict(calls=calls,times=milestones,models=comparison())


def gather(data):
    r=Record("runs/integrated")
    r.check()
    doc,impl=sources(data)
    read=lambda name:load(r.root/(name+".json"))
    audits=[read(n) for n in ('discovery','review','assessment')]
    lock=read('lock')
    comp=read("comparison")
    rows=[]
    labels={"start":"Create a fresh run","intake":"Register inputs","discovered":"Record initial audit",
            "reviewed":"Check plot dependencies","resolved":"Resolve source claims",
            "proposed":"Write the candidate program","locked":"Seal program and seed","computed":"Seal all estimates",
            "benchmark_access":"Read the reference worksheet","compared":"Score every point",
            "diagnosed":"Repeat the reference draw","edited":"Check draft prose","report":"Save the draft report"}
    descriptions={"start":"No previous dialogue or saved results enter the provider request.",
            "intake":"The input catalog contains the article caption, notebook code and a profile of table W.",
            "discovered":"Initial observations include status labels and individual source IDs. They can disagree with each other.",
            "reviewed":"A second model call checks the claims against the code paths feeding the plotted arrays.",
            "resolved":"The source editor adjudicates the earlier notes. The workbook remains unavailable.",
            "proposed":"The model writes actual expressions in a constrained subset of Python and NumPy.",
            "locked":"The group rule, candidate formulas, seed and numerical code hashes are now fixed.",
            "computed":"All candidate estimates have been written and hashed. The benchmark is still closed.",
            "benchmark_access":"The comparison adapter opens the publisher’s a_main worksheet for the first time in this run.",
            "compared":"Signed and absolute errors are computed from the recorded estimates and source points.",
            "diagnosed":"The agent requests fresh reference draws. Earlier scores and estimates stay unchanged.",
            "edited":"The editor still misstated one trend. The published edition computes directions from the numerical rows.",
            "report":"The original draft stays in the run folder. The separate, table-checked edition is the report for readers."}
    for e in r.events:
        if e["action"] in labels:
            rows.append({"key":e["action"],"title":labels[e["action"]],"text":descriptions[e["action"]],
                        "time":e['at'][11:23],"hash":e["hash"],"file":e.get("path","")})
    audit=next(e for e in r.events if e.get('label')=="audit" and e["action"]=="send")
    request={"system":audit['system'],"instruction":audit["task"],"fields":audit["fields"],
             "hash":audit['request'],"model":audit['model'],"question":read('job')["task"]}
    controls=[]
    for label,name in [("Rule program","experiments/natural/static"),("One model call","experiments/natural/single"),
                       ("Full agent","runs/integrated")]:
        sc=stats(name)
        del sc['all']
        q=load(Path(name)/"assessment.json")
        flag=next(f for f in q['findings'] if 'P05' in f['evidence'] and 'C12L03' in f['evidence'])
        controls.append({**sc,"title":label,"flag":flag})
    sets=[]
    for base,replies in [('results','responses'),('wording_results','wording_responses')]:
        home=Path('experiments')/base
        cases=[]
        with (home/'judgments.csv').open(encoding="utf-8") as s:
            for line in csv.DictReader(s):
                if line['arm']=='reviewed':
                    a=load(Path('experiments')/replies/line['case']/"assessment.json")
                    line["findings"]=[{k:f[k] for k in ("subject","evidence","paper","code","status")}
                       for f in a['findings'] if f['status']=='conflict' or
                                      any(e in f['evidence'] for e in line['anchor'].split())]
                cases.append(line)
        sets.append({"rows":cases,"summary":load(home/'summary.json')['arms']})
    return {"events":rows,"model":audit['model'],"head":r.head,"controls":controls,
            "release":release_trace(), "fourLow":len(check_draws()[4]['offsets']),
            "samples":read("estimates")['display_rows'],"diagnostic":read("diagnostics"),
            "article":doc["P05"],"source":{k:impl[k] for k in ('C12L03','C12L06','C13L09')},
            "stages":[next(f for f in v["findings"] if 'P05' in f['evidence'] and 'C12L03' in f['evidence']) for v in audits],
            "question":read("job")['task']['question'],"request":request,"seed":lock['seed'],
            "plan":lock['plan'],"digest":digest(lock),"points":comp,'tests':sets}


if __name__=="__main__":
    items=gather(sys.argv[1])
    template=Path(__file__).with_name('reader.html').read_text(encoding='utf8')
    payload=json.dumps(items,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    Path("deliverables/RepliScope-Evidence.html").write_text(template.replace('@@DATA@@',payload),encoding='utf8')


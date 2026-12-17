"""Non-LLM control. A restricted static notebook translator and literal caption checker.

Only used after freezing the agent. Recognizes plotting data flow, grouped reductions,
a single rank transform, numeric thresholds and percentile interval endpoints. It does
not execute the supplied code. Unsupported constructs are grounds for abstention.
"""
import ast
import re
from collections import defaultdict
from scope.review import slice_plot

LEXICON={"mean":"mean","average":"mean","median":"median","minimum":"min","maximum":"max",
         "sum":"sum","total":"sum","variance":"var","standard deviation":"std"}
AGG="|".join(LEXICON)


def parse(lines):
    cells=defaultdict(dict)
    for key,line in lines.items():
        cell,row=key.split('L')
        if not line.startswith('%'):cells[cell][int(row)]=line
    for cell,parts in sorted(cells.items()):
        body=ast.parse("\n".join(parts.get(i,'') for i in range(1,max(parts)+1)))
        for stmt in body.body:yield stmt,lambda node,c=cell:f"{c}L{node.lineno:02d}"


def calls(node):
    return [n for n in ast.walk(node) if isinstance(n,ast.Call)]


def numeric(node):
    return ast.literal_eval(node)


def operator(fn):
    return ast.unparse(fn.func).split(".")[-1]


def inspect_source(docs):
    lines=docs["implementation"]
    profile=docs["records"]
    names=profile["fields_in_order"]
    traces=slice_plot(lines)
    active=set().union(*(t['dependency_lines'] for t in traces))
    fields={}
    transforms={}
    vectors={}
    timing={}
    reference={}
    gates=[]
    ci=[]
    predicates=[]
    def inclusive(test):
        return numeric(test.comparators[0])+(1 if isinstance(test.ops[0],ast.Gt) else 0)
    for st,at in parse(lines):
        if isinstance(st,ast.FunctionDef):
            for c in calls(st):
                if operator(c)=='percentile' and isinstance(c.args[1],ast.Constant):ci.append((numeric(c.args[1]),at(c)))
        if at(st) not in active:continue
        if isinstance(st,ast.For) and isinstance(st.target,ast.Tuple):
            mapping={k.id:name for k,name in zip(st.target.elts,names)}
            for n in ast.walk(st):
                if isinstance(n,ast.If):
                    terms=n.test.values if isinstance(n.test,ast.BoolOp) else [n.test]
                    for test in terms:
                        if not isinstance(test,ast.Compare):continue
                        if len(test.ops)==2 and all(isinstance(x,ast.LtE) for x in test.ops):
                            group=mapping[test.comparators[0].id]
                            start=numeric(test.left)
                            stop=numeric(test.comparators[1])
                            gates.append(at(n))
                        elif len(test.ops)==1 and isinstance(test.ops[0],(ast.Gt,ast.GtE)):
                            field=mapping[test.left.id]
                            predicates.append((field,inclusive(test),at(n)))
            for c in calls(st):
                if operator(c)=='append' and isinstance(c.func.value,ast.Subscript):
                    fields[ast.unparse(c.func.value.value)]=(mapping[c.args[0].id],at(c))
        if not isinstance(st,ast.Assign):continue
        target=st.targets[0]
        if isinstance(target,ast.Name) and isinstance(st.value,ast.Call) and operator(st.value)=='sample':
            ref=next(x.id for x in ast.walk(st.value.args[0]) if isinstance(x,ast.Name) and x.id in names)
            reference[target.id]=(f"sample(all_{ref}, {numeric(st.value.args[1])})",at(st))
        if isinstance(target,ast.Tuple) and len(target.elts)==2:
            for seq in ast.walk(st.value):
                if not isinstance(seq,ast.ListComp) or not isinstance(seq.elt,ast.Tuple):continue
                container=seq.generators[0].iter
                if not isinstance(container,ast.Call) or operator(container)!='items':continue
                source=ast.unparse(container.func.value)
                if source not in fields:continue
                field,line=fields[source]
                reduce=seq.elt.elts[1]
                if not isinstance(reduce,ast.Call):continue
                op=operator(reduce)
                if op not in LEXICON.values():continue
                name=target.elts[1].id
                ids=[line,at(st)]
                inner=field
                order=None
                for f in calls(reduce):
                    if operator(f)=="percentileofscore":
                        sample,refline=reference[ast.unparse(f.args[0])]
                        inner=f"percentileofscore({sample}, {field})"
                        ids.append(refline)
                        order="rank_first"
                vectors[name]={"field":field,"agg":op,"expr":f"np.{op}({inner})","line":at(st),
                               "basis":ids,"order":order,"rank_line":at(st) if order else None}
        if isinstance(target,ast.Name) and target.id in vectors:
            item=vectors[target.id]
            for c in calls(st):
                if operator(c)=="percentileofscore":
                    sample,refline=reference[ast.unparse(c.args[0])]
                    item.update(expr=f"percentileofscore({sample}, {item['expr']})",order="reduce_first",rank_line=at(st))
                    item["basis"].extend([refline,at(st)])
    by_field={v['field']:v for v in vectors.values()}
    if len(by_field)!=len(traces):raise ValueError('Static translator abstains on unfamiliar plot')
    return dict(group=group,start=start,stop=stop,filters=predicates,range_ids=gates,ci=ci,metrics=by_field)


def caption_rules(docs):
    text=docs["article"]
    def find(pattern):
        for k,line in text.items():
            m=re.search(pattern,line.lower())
            if m:return m,k
        return None,None
    result={}
    m,k=find(r"\b("+AGG+r")\s+(?:number of |of (?:the )?)?(?:received )?citation(?:s| count)?\b")
    if m:result['impact']=(LEXICON[m[1]],k)
    m,k=find(r"(?:average|mean|median) (?:of )?(?:the )?(?:individual |article.level |per.article )+(?:disruption )?percentile")
    if m:result['order']=("rank_first",k)
    m,k=find(r"percentile(?: rank)? of (?:the )?(?:group |team.size )?(?:mean|average|median) (?:raw )?disruption")
    if m:result['order']=("reduce_first",k)
    m,k=find(r"(?:bootstrap\w* )(\d+(?:\.\d+)?)\s*%")
    if m:result['ci']=(float(m[1]),k)
    m,k=find(r"\b(at least|more than|over|>=|>)\s*(\d+)\s+(?:received )?citations?\b")
    if m:result['population']=(int(m[2])+int(m[1] in ['more than','over','>']),k)
    m,k=find(r"\b(\d+|one) or more citations?\b")
    if m:result['population']=(1 if m[1]=='one' else int(m[1]),k)
    return result


def analyze(docs):
    observed=inspect_source(docs)
    claims=caption_rules(docs)
    metrics=observed['metrics']
    result=[]
    def record(key,value,lines):
        if key not in claims:return
        text,paper=claims[key]
        status="agrees" if text==value else "conflict"
        result.append({"subject":key,"status":status,"paper":str(text),"code":str(value),
                       "evidence":[paper]+list(dict.fromkeys(lines)),"consequence":"Literal comparison."})
    if "impact" in metrics:
        item=metrics["impact"]
        record("impact",item["agg"],[item["line"]])
    if "disruption" in metrics:
        item=metrics["disruption"]
        if item["order"]:record("order",item["order"],[item["line"],item["rank_line"]])
    if len(observed["ci"])==2:
        (a,i),(b,j)=observed["ci"]
        record("ci",b-a,[i,j])
    low=docs['records']['columns']['impact']['low']
    ids=observed['range_ids']
    for name,n,k in observed['filters']:
        if name=='impact': low=max(low,n);ids=[k]
    record("population",low,ids)
    return {"findings":result,"limits":["Abstains on unrecognized phrasing. Profile minimum is treated as an eligibility floor."]},observed,claims


def fixed(docs):
    audit,observed,claims=analyze(docs)
    series=[]
    for key,s in observed["metrics"].items():
        metric={"impact":"citations","disruption":"disruption"}[key]
        series.append(dict(metric=metric,role="primary",label="Static translation",expr=s["expr"],basis=s["basis"]))
        if key in claims and claims[key][0]!=s["agg"] and not s["order"]:
            op,line=claims[key]
            series.append(dict(metric=metric,role="alternative",label="Explicit caption aggregation",
                               expr=f"np.{op}({key})",basis=[line]))
    program={k:observed[k] for k in ("group","start","stop")}
    filt=" & ".join(f"({field} >= {n})" for field,n,_ in observed['filters'])
    program.update(bootstrap=None,filter=filt or "True",series=series,
                   decisions=["Static translation of point estimates. No interval estimation."])
    return audit,program


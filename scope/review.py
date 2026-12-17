"""Read-only program slicing and evidence review. No scoring key or target values."""
import ast
from collections import defaultdict
from pathlib import Path
from .record import filehash, load, Live, Record
from .materials import packet, manifest, locate


def slice_plot(lines):
    """Lexical backward slices for simple Python plotting notebooks, never execute source."""
    cells=defaultdict(dict)
    for key,line in lines.items():
        name,num=key.split('L')
        cells[name][int(num)]=line
    provenance={}
    result=[]
    def deps(node):
        out=set()
        for n in ast.walk(node):
            if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Load):
                out.update(provenance.get(n.id,set()))
        return out
    for cell,src in sorted(cells.items()):
        txt='\n'.join(src.get(i,'') if not src.get(i,'').startswith('%') else ''
                      for i in range(1,max(src)+1))
        root=ast.parse(txt)
        for st in root.body:
            loc={f"{cell}L{i:02d}" for i in range(st.lineno,st.end_lineno+1)
                 if src.get(i,'').strip() and not src[i].lstrip().startswith('#')}
            if isinstance(st,ast.Assign):
                inputs=deps(st.value)|loc
                for t in st.targets:
                    for n in ast.walk(t):
                        if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Store):
                            provenance[n.id]=inputs
            elif isinstance(st,ast.For):
                # Attach the full enclosing loop to each mutated container.
                for n in ast.walk(st):
                    if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute):
                        for obj in ast.walk(n.func.value):
                            if isinstance(obj,ast.Name) and obj.id in provenance:
                                provenance[obj.id]=provenance[obj.id]|loc|deps(st.iter)
            elif isinstance(st,ast.FunctionDef):
                provenance[st.name]=loc
            elif isinstance(st,ast.Expr) and isinstance(st.value,ast.Call):
                call=st.value
                if isinstance(call.func,ast.Attribute) and call.func.attr in ('plot','bar','scatter','step'):
                    ids=sorted(loc|set().union(*(deps(arg) for arg in call.args)))
                    result.append({'sink':sorted(loc),'dependency_lines':{i:lines[i] for i in ids}})
    return result


REVIEW="""You are a separate technical referee. Check the draft against the primary sources.
A static source tracer provides approximate dependencies of drawing calls. Validate them against
the document. Trace each plotted vector back through its actual assignments and transformations;
distinguish executable data flow from helper definitions, dead paths and comments. Retain only
assertions supported by the literal evidence. Identify all meaningful agreements, ambiguities and
contradictions. Do not force any contradictions. Unspecified details are not contradictions.
An unsupported draft claim should be explicitly rejected. A reproduction must follow the supplied
record-level data. Use English. Return only JSON matching this shape:
{"findings":[{"status":"agrees|conflict|unclear","subject":"specific topic",
"paper":"caption rule","code":"executed rule","evidence":["precise individual IDs for the paper and active code lines"],
"consequence":"why it matters"}],"recipe":"steps suitable for reimplementation",
"limits":["limitations"],"corrections":["concrete amendments to draft, if needed"]}.
Include the population and each series. For conflicts include the direct paper and assignment IDs.
Do not decide which source is closer to published points at this stage."""


def review(rec,live,job,docs,initial):
    rec.stage("reviewed")
    slices=slice_plot(docs['implementation'])
    rec.seal("dependencies.json",[{k:v if k=='sink' else list(v) for k,v in row.items()} for row in slices])
    reply=live.ask(REVIEW,{"task":job,"materials":docs,"plot_traces":slices,"draft":initial},"referee",3600)
    locate(reply,docs)
    return rec.seal('review.json',reply,'reviewed')


def context(root,data):
    rec=Record(root)
    rec.check()
    docs=packet(data)
    meta=load(rec.root/'job.json')
    if manifest(docs)!=meta['resources']:
        raise ValueError("Evidence changed")
    return rec,docs,meta['task']


if __name__=="__main__":
    import sys
    rec,docs,job=context(sys.argv[1],sys.argv[2])
    rec.emit('extension',label='review',component=filehash(__file__))
    review(rec,Live(rec),job,docs,load(rec.root/'discovery.json'))


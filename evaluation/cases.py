"""External challenge authoring only. Never imported by the model runner or scope.

Produce matched synthetic edits after freezing the agent and the non-LLM baseline.
No numeric targets, prior judgments, mutation descriptions or labels enter a task.
"""
from copy import deepcopy
from pathlib import Path
import random
import secrets
import sys
from scope.materials import packet,manifest
from scope.record import now,digest,save,load,filehash,Record
from .controls import frozen,HERE,HOME


def base():
    return {"stat":"mean","order":"reduce_first","population":3,"coverage":95}


def settings():
    # Each pair changes one documented or implemented quantity. Include both directions,
    # numerical boundary conditions, a changed operation order and free paraphrases.
    return [
        ("stat","median","mean","code","literal"),
        ("stat","mean","median","code","literal"),
        ("order","reduce_first","rank_first","paper","literal"),
        ("order","rank_first","reduce_first","paper","literal"),
        ("population",3,4,"code","inclusive"),
        ("population",5,4,"code","exclusive"),
        ("coverage",95,90,"code","literal"),
        ("coverage",90,95,"paper","literal"),
        ("stat","median","mean","code","paraphrase"),
        ("population",6,5,"code","paraphrase"),
    ]


def make_docs(original,text,impl,style,offset):
    code=deepcopy(original["implementation"])
    # Let the synthetic axes autoscale when the estimand or record set changes.
    for line in range(14,18):del code[f"C13L{line:02d}"]
    stat=impl["stat"]
    code["C12L01"]="# group summaries"
    code["C12L03"]=code["C12L03"].replace('np.mean(v)',f'np.{stat}(v)')
    code["C12L06"]=code["C12L06"].replace("'mean'",repr(stat))
    if impl["order"]=="rank_first":
        code['C12L02']=code['C12L02'].replace('np.mean(v)','np.mean([stats.percentileofscore(DisruptionPaper, d) for d in v])')
        code["C12L05"]="ydisPaperCIa,ydisPaperCIb=calculateCI({k:[stats.percentileofscore(DisruptionPaper,d) for d in v] for k,v in disPaper.items()},'mean',50)"
        for i in (7,8,9,10):del code[f"C12L{i:02d}"]
    code["C09L07"]=f"    if 1<=ts<=10 and imp >= {impl['population']}:"
    tail=(100-impl["coverage"])/2
    code["C11L20"]=f"        a,b=[np.percentile(ms,{tail:g}),np.percentile(ms,{100-tail:g})]"
    red=f"The red line gives the {text['stat']} citation count for each team size."
    green={"reduce_first":"The green line is the percentile rank of the group mean raw disruption score.",
           "rank_first":"The green line is the mean of the individual disruption percentile ranks within each group."}[text['order']]
    pop=f"Articles enter the plotted groups if and only if they received at least {text['population']} citations."
    if style=="exclusive":
        pop=f"An article enters the plotted groups if and only if it received more than {text['population']-1} citations."
    if style=="paraphrase" and text["stat"]=="median":
        red="The red line takes the middle citation count after sorting the articles in each group. When two counts occupy the middle, it averages the two."
    if style=="paraphrase" and text["population"]==6:
        pop="Within the displayed sizes, articles with fewer than six citations are left out of both curves. All others are included."
    article={"P01":"Fig. 2a. Research articles in W. Each point summarizes one team size from one to ten authors.",
             "P02":pop,"P03":red,"P04":green,
             "P05":"The reference for ranking is one shared sample of 10,000 raw disruption scores from all of W, before the plotted groups are selected.",
             "P06":f"Shading denotes central bootstrapped {text['coverage']}% intervals for the plotted statistics.",
             "P07":"Each interval uses fifty draws with replacement. Each draw size is one tenth of the available group, rounded down."}
    def move(i):
        return i[0]+f"{int(i[1:3])+offset:02d}"+i[3:]
    docs={"article":{move(k):v for k,v in article.items()},
          "implementation":{move(k):v for k,v in code.items()},"records":original["records"]}
    paths={"stat":["P03","C12L03"],"order":["P04","C12L02"]+([] if impl["order"]=="rank_first" else ["C12L08"]),
           "population":["P02","C09L07"],"coverage":["P06","C11L20"]}
    return docs,{k:list(map(move,v)) for k,v in paths.items()}


def build(folder,data,seed=None):
    agent=frozen()
    natural=HOME/"experiments"/"natural"
    for path in ("baseline.py","controls.py"):
        if filehash(HERE/path)!=load(natural/"protocol.json")["scripts"][path]:
            raise ValueError("Controls changed")
    prior=load(natural/"heads.json")
    if not all(Record(natural/x).head==prior[x] for x in ("static","single")):
        raise ValueError("Controls missing")
    original=packet(data)
    seed=seed or secrets.token_hex(24)
    rng=random.Random(seed)
    folder=Path(folder)
    folder.mkdir(exist_ok=False,parents=True)
    inbox=folder/"inbox"
    inbox.mkdir()
    key={}
    documents={}
    offsets=rng.sample(range(4,78),len(settings()))
    for i,(field,value,change,side,style) in enumerate(settings()):
        for positive in (False,True):
            background=base()
            background.update(population=2+i,coverage=90 if i%2 else 95,
                              order="rank_first" if i in (1,5,6,8) else "reduce_first",
                              stat="median" if i in (3,4,6) else "mean")
            caption,program=background.copy(),background.copy()
            caption[field]=program[field]=value
            if positive:
                (caption if side=="paper" else program)[field]=change
            docs,ids=make_docs(original,caption,program,style,offsets[i])
            ident=f"{rng.getrandbits(64):016x}"
            documents[ident]=docs
            key[ident]={"pair":i+1,"family":field,"different":positive,
                        "anchor":ids[field],"style":style,"source":caption[field],"implemented":program[field]}
    names=list(documents)
    rng.shuffle(names)
    for ident in names:save(inbox/(ident+".json"),documents[ident])
    if len(set(digest(d) for d in documents.values()))!=len(names):raise ValueError("Repeated case")
    truth={"seed":seed,"key":key}
    save(folder/"answer_key.json",truth)
    registered={"at":now(),"prior_controls":prior,"frozen_agent":digest(agent),"key_commitment":digest(truth),
                "schedule":{k:digest(documents[k]) for k in names},"model":agent["model"],
                "source_hashes":manifest(original),
                "protocol":filehash(HERE/"PROTOCOL.md"),
                "scripts":{f.name:filehash(f) for f in sorted(HERE.glob("*.py"))}}
    save(folder/"registration.json",registered)
    print("Prepared",len(names),"cases. Registration:",digest(registered))


if __name__=="__main__":build(sys.argv[1],sys.argv[2],sys.argv[3] if len(sys.argv)>3 else None)


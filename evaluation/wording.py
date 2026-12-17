"""Registered after the first results. Repeat the same cases with one wording change."""
from pathlib import Path
import secrets
import random
import sys
from scope.record import filehash,load,save,digest,now
from .runner import check_protocol

OLD="The reference for ranking is one shared sample of 10,000 raw disruption scores from all of W, before the plotted groups are selected."
NEW="The reference for ranking is one shared random sample of 10,000 raw disruption scores drawn from all rows of W. Every row is eligible for the reference sample regardless of its eligibility for the curves."


def create(source,out,seed=None):
    source,out=Path(source),Path(out)
    prior=load(source/"registration.json")
    check_protocol(prior)
    seed=seed or secrets.token_hex(24)
    rng=random.Random(seed)
    truth=load(source/"answer_key.json")
    if digest(truth)!=prior["key_commitment"]:raise ValueError("Case key drift")
    names=list(prior["schedule"])
    rng.shuffle(names)
    (out/"inbox").mkdir(exist_ok=False,parents=True)
    schedule={}
    for name in names:
        docs=load(source/"inbox"/(name+".json"))
        if digest(docs)!=prior['schedule'][name]:raise ValueError('Case changed')
        keys=[k for k,v in docs["article"].items() if v==OLD]
        if len(keys)!=1:raise ValueError('Unexpected caption')
        docs["article"][keys[0]]=NEW
        schedule[name]=digest(docs)
        save(out/"inbox"/(name+'.json'),docs)
    save(out/"answer_key.json",truth)
    save(out/"registration.json",{**prior,"at":now(),"parent":digest(prior),
         "purpose":"Follow-up sensitivity to ambiguous temporal wording. Post hoc. Paired, no new independent cases.",
         "intervention":{"before":OLD,"after":NEW},"shuffle_seed":seed,"schedule":schedule,
         "scripts":{**prior["scripts"],"wording.py":filehash(__file__)}})
    print("Wording trial registration",digest(load(out/"registration.json")))


if __name__=="__main__":create(*sys.argv[1:])


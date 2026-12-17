"""Source adapters. Expose only public originals, stripped of notebook results."""
import json
import logging
from pathlib import Path
import re
import numpy as np
import pypdf
from .record import filehash, digest

PAPER="https://gwern.net/doc/statistics/bias/2019-wu.pdf"
NOTEBOOK="https://dl.dropboxusercontent.com/s/2k9sqq9nhnxstjy/SmallTeam_CodeForMainFigures.ipynb"
DATA="https://dl.dropboxusercontent.com/s/tb8ofxji7wr1pdy/SmallTeam_DataForMainFigures.zip"
SOURCE={"wu.pdf":"8476df250699d11a961c4fe3ea8e876fed48e175f470d567e8403d573da0a89e",
        "wu.ipynb":"35246f748b8daa56069e3d854a9d107a9b723a8154785faf554aef98ec4bedf7",
        "papers.npy":"336195fc817c7fcb24ab2e2f48fec409c5cd46b500242bd8d74b390c0360520f"}
QUESTION="How does team size influence the balance between disruptive innovation and developmental research in science and technology?"
FOCUS="Wu et al., Nature 2019, Fig. 2a, articles only. Reproduce the central plotted series from the supplied records."
CATALOG={"article":"Fig. 2, corresponding caption section, publisher pagination 380",
         "implementation":"Released notebook, dependencies and Fig. 2a source cells, outputs removed",
         "records":"Schema and a data profile of the released article table W"}
COLUMNS=['teamsize','impact','disruption','referenceAge','referencePopularity']


def check_source(root, name):
    file=Path(root)/name
    if filehash(file)!=SOURCE[name]:
        raise ValueError("Unexpected input, check pinned sources: "+name)
    return file


def sources(root):
    logging.getLogger('pypdf').setLevel(logging.ERROR)
    reader=pypdf.PdfReader(check_source(root,"wu.pdf"))
    article=reader.pages[2].extract_text()
    text=article[article.index('Fig. 2 |'):].split('d–f,')[0].strip()
    doc={f"P{i:02d}":s.strip() for i,s in enumerate(text.splitlines(),1)}
    book=json.loads(check_source(root,"wu.ipynb").read_text(encoding="utf-8"))
    impl={}
    use=True
    for i,c in enumerate(book['cells'],1):
        src=''.join(c['source'])
        if c['cell_type']=='markdown' and src.startswith('# Figure'):
            use=src.strip()=='# Figure 2a'
        if use:
            for j,s in enumerate(src.splitlines(),1):
                if s.strip():
                    impl[f"C{i:02d}L{j:02d}"]=s.rstrip()
    return doc,impl


def raw(root):
    arr=np.load(check_source(root,'papers.npy'),mmap_mode='r',allow_pickle=False)
    if arr.ndim!=2 or arr.shape[1]!=len(COLUMNS):
        raise ValueError('Wrong record layout')
    return arr


def packet(root):
    doc,code=sources(root)
    arr=raw(root)
    fields={k:{"low":float(x.min()),"high":float(x.max()),"finite":int(np.isfinite(x).sum())}
            for k,x in zip(COLUMNS,arr.T)}
    profile={"table":"W","n":len(arr),"type":str(arr.dtype),"fields_in_order":COLUMNS,
        "columns":fields,"unit":"one article per row",
        "notes":"impact is received citation count; disruption is a supplied network score. No graph or unique IDs."}
    return {"article":doc,"implementation":code,"records":profile}


def task(question=QUESTION):
    return {"question":question,"scope":FOCUS}


def locate(audit, docs):
    universe=set(docs["article"])|set(docs["implementation"])
    missing=set()
    for item in audit["findings"]:
        for key in item["evidence"]:
            if key not in universe:
                missing.add(key)
    if missing:
        raise ValueError("Unknown evidence IDs: "+str(sorted(missing)))


def manifest(docs):
    return {k:digest(v) for k,v in docs.items()}


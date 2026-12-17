"""Evidence-constrained prose. Every quantitative cell is typeset from the ledger."""
from .execute import assert_locked
from .record import Live,Record,load,filehash

WRITE="""Write the qualitative findings of this reproduction for a methods report in English.
Use only the attached records. Do not repeat earlier notes unless supported. Follow the actual
expressions rather than shorthand labels. Treat a sensitivity as an exploratory variant unless
explicitly specified in a primary source. A better fit is evidence of consistency, not proof
of intent or a causal mechanism. Numerical results are printed directly beside your text.
Return exactly four plain strings as JSON. Omit all numerals, formulae, headings, markdown,
figure IDs, list labels and source IDs. Avoid jargon. Use one or two concrete sentences each.
{"finding":"what the primary curves say about the question, including any nonmonotonicity, up to 300 characters",
"methods":"most important supported finding of the source comparison and which interpretation is better supported, up to 320 characters",
"uncertainty":"what the diagnostic establishes and what remains unresolved; avoid a confident causal explanation, up to 310 characters",
"scope":"what this dataset cannot establish, up to 235 characters"}."""

LIMITS={"finding":300,"methods":320,"uncertainty":310,"scope":235}


def validate_text(obj):
    if set(obj)!=set(LIMITS):
        raise ValueError('Output keys differ from contract')
    for k,n in LIMITS.items():
        t=obj[k]
        if not isinstance(t,str) or not (12<=len(t)<=n) or any(c.isdigit() for c in t):
            raise ValueError("Length or numeric restriction failed in "+k)


def compose(rec,live):
    lock=assert_locked(rec)
    rec.stage('written')
    details=load(rec.root/'comparison.json')
    packet={"task":lock['task'],"plan":lock["plan"],
            "findings":load(rec.root/'assessment.json')['findings'],
            "summary":details["summary"],
            "primary":[{k:p[k] for k in ('team','n','metric','estimate','source')} for p in details['points'] if p['role']=='primary'],
            "diagnostic":load(rec.root/'diagnostics.json')}
    for attempt in range(3):
        text=live.ask(WRITE,packet,"write",970)
        try:
            validate_text(text)
            return rec.seal("prose.json",text,"written")
        except ValueError as e:
            packet['format_feedback']=str(e)
            if attempt==2: raise


if __name__=='__main__':
    import sys
    r=Record(sys.argv[1])
    r.emit("extension",label="writing",component=filehash(__file__))
    compose(r,Live(r))


"""The only document-selection and evidence-audit instructions used during discovery."""
from .materials import CATALOG, manifest, locate
from .record import Live, Record, load

DECIDE="""You are preparing to reproduce a scientific result. Use the available tools to gather
enough primary evidence to reconstruct the analysis and check the support for each claim.
Return {"action":"read","ids":["one or more unopened catalog keys"],"purpose":"short objective"}
or {"action":"audit"} once ready. The listed resources are the entire library.
No user-written interpretation of the sources is available."""

AUDIT="""Read the supplied materials as a replication scientist. Reconstruct the target panel.
Compare the documented and implemented procedures from inputs to outputs. Trace variables through
the actual computation. Report material differences only when justified. Silence about a detail
does not by itself contradict an implementation. No difference is a valid result. Use the IDs
in the supplied documents, one ID per source line, without invented ranges. Return this JSON:
{"findings":[{"status":"agrees|conflict|unclear","subject":"what is being compared",
"paper":"short description","code":"short description","evidence":["line IDs from both sources"],
"consequence":"testable implication or limit"}],
"recipe":"what an analyst would have to compute","limits":["specific limitations"]}.
Cover the plotted quantities and the analytic population. State limitations separately.
You cannot consult or infer unpublished targets. Do not provide point estimates."""

def discover(rec, live, job, docs):
    rec.stage('discovered')
    rec.seal('job.json',{'task':job,'resources':manifest(docs)},'intake')
    opened={}
    for _ in range(len(CATALOG)):
        if len(opened)==len(CATALOG):
            break
        a=live.ask(DECIDE,{'task':job,'catalog':CATALOG,'opened':opened},'select',520)
        if a.get("action")=="audit":
            break
        if a.get("action")!="read" or not a.get('ids'):
            raise ValueError("Invalid tool choice")
        for k in a["ids"]:
            if k not in CATALOG or k in opened:
                raise ValueError("Unexpected tool input: "+str(k))
            opened[k]=docs[k]
            rec.emit('read',label=k,content_hash=manifest(docs)[k],purpose=a.get("purpose"))
    if 'article' not in opened or 'implementation' not in opened:
        rec.emit('incomplete',label='primary evidence missing')
        raise RuntimeError("Auditor omitted required evidence")
    answer=live.ask(AUDIT,{'task':job,'materials':opened},'audit',3300)
    if not isinstance(answer.get('findings'),list):
        raise ValueError('Invalid findings')
    locate(answer,docs)
    return rec.seal('discovery.json',answer,'discovered')


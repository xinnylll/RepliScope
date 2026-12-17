"""Pre-target contract checks and versioning. Refuse silent changes after sealing."""
from pathlib import Path
from .record import load,digest,filehash
from .spec import PROGRAM,OUTPUT
from .compute import validate


def calibrate(rec,live,job,docs,assessment,program):
    for attempt in range(3):
        try:
            validate(program,OUTPUT,docs)
            return rec.seal("validated.json",program,"validated")
        except (KeyError,TypeError,ValueError) as problem:
            rec.emit("preflight_failure",error=str(problem),proposal=digest(program))
            if attempt==2: raise
            prompt=PROGRAM+"""
The last program failed preflight. Rewrite the complete program, addressing the check without
altering valid primary formulas. Review the distinct interpretations of every compound operation
in the source; only include defensible variants. Give each expression an unambiguous short label.
Record the revision in decisions. No score or reference points are available."""
            next_program=live.ask(prompt,{'task':job,'materials':docs,'assessment':assessment,
                               'previous':program,'check':str(problem),'output_contract':OUTPUT},
                               'preflight_revision',3600)
            program=rec.seal(f"revision_{attempt+1}.json",next_program,"prelock_revision")


def lock(rec,job,docs,assessment,program,complete=True):
    rec.stage("locked")
    rec.check()
    if any(e["action"]=="benchmark_access" for e in rec.events):
        raise ValueError("This run already opened comparison data")
    validate(program,OUTPUT,docs,complete=complete)
    return rec.seal('lock.json',{'task':job,'assessment':digest(assessment),'plan':program,
       'seed':int(digest(job)[:8],16),'random_policy':'stable hash of input task, one draw per field and size',
       'version':1,'inputs':load(rec.root/'job.json')['resources'],
       'engine':{name+'.py':filehash(Path(__file__).with_name(name+'.py'))
                 for name in ('materials','compute','lock','execute')},
       'complete':complete,'prior_event':rec.head},'locked')


if __name__=='__main__':
    from .review import context
    from .record import Live
    import sys
    rec,docs,job=context(sys.argv[1],sys.argv[2])
    rec.emit("extension",label="preflight",component=filehash(__file__))
    calibrate(rec,Live(rec),job,docs,load(rec.root/'assessment.json'),load(rec.root/'proposal.json'))


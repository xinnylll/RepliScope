"""A distinct, post-comparison review. No authority to alter data or specifications."""
import re
from .record import Live, Record, load, filehash
from .writing import WRITE,validate_text
from .execute import assert_locked

EDIT="""You are the scientific copy editor. Independently verify the draft against the attached
numeric rows, expression definitions and source assessment. Correct inaccurate interpretations.
Differentiate plotted uncertainty from a separate post-fit diagnostic. The diagnostic resamples
only a reference distribution and its empirical range is not an inferential test. Never attribute
a difference to an untested cause. Mention any local reversals in otherwise trending series.
Keep findings descriptive, specific, and economical. Do not call a higher score better science.
Return {"issues":["concrete defects in the draft, if any"],"revised":{...}}. Apply the following
rules to the inside of 'revised' only. If the draft passes, reuse it unchanged.
"""

def copyedit(rec,live):
    rec.stage("edited")
    lock=assert_locked(rec)
    results=load(rec.root/'comparison.json')
    content={"task":lock["task"],"plan":lock['plan'],"summary":results["summary"],
             "evidence":load(rec.root/"assessment.json")["findings"],
             "primary":[p for p in results['points'] if p['role']=='primary'],
             "diagnostic":load(rec.root/'diagnostics.json'),"draft":load(rec.root/'prose.json')}
    for attempt in range(3):
        reply=live.ask(EDIT+WRITE,content,"editor",1300)
        try:
            final=reply["revised"]
            validate_text(final)
            if re.search(r'bootstrap|confidence interval|significant',final['uncertainty'],re.I):
                raise ValueError('Keep the uncertainty paragraph exclusively about the diagnostic and its descriptive limits.')
            return rec.seal('editor.json',reply,'edited')
        except (KeyError,ValueError) as e:
            content['format_feedback']=str(e)
            if attempt==2:raise


if __name__=='__main__':
    import sys
    r=Record(sys.argv[1])
    r.emit("extension",label="editor",component=filehash(__file__))
    copyedit(r,Live(r))


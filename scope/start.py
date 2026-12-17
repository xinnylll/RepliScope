"""Start and seal a discovery run, without access to comparison values."""
import argparse
from pathlib import Path
from .record import Record, Live, filehash
from .materials import packet, task, QUESTION, SOURCE
from .discovery import discover


def start(data, out, question=QUESTION):
    rec=Record(out,create=True)
    rec.emit('start',inputs=SOURCE,components={k.name:filehash(k) for k in Path(__file__).parent.glob("*.py")})
    docs=packet(data)
    return discover(rec,Live(rec),task(question),docs)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--data',default='cache')
    p.add_argument('--out',required=True)
    p.add_argument('--question',default=QUESTION)
    a=p.parse_args()
    start(a.data,a.out,a.question)


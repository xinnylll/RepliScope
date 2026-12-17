"""Supported CLI for new experiments. Never uses previous responses as planning context."""
import argparse
from pathlib import Path
from scope.materials import QUESTION
from scope.record import Record
from live import check,live_run,finish


def main():
    p=argparse.ArgumentParser(description="RepliScope | Reproduce Wu et al. Fig. 2a")
    p.add_argument('--data',type=Path,help="Live runs default to cache/. Include with --verify for a full replay.")
    p.add_argument('--out',type=Path,help="New output directory")
    p.add_argument('--question',default=QUESTION,help="Research question about the selected article panel")
    p.add_argument('--model')
    p.add_argument('--parent',help="Evidence folder of an earlier version")
    p.add_argument('--reason')
    group=p.add_mutually_exclusive_group()
    group.add_argument('--recover',help="Continue a recorded pre-lock null-check failure in a new directory")
    group.add_argument('--report-only',help="Verify and republish an existing completed run, offline")
    group.add_argument('--verify',help="Verify a live evidence directory offline")
    a=p.parse_args()
    if a.verify:return check(a.verify,a.data)
    if not a.out:p.error("--out is required")
    a.data=a.data or Path("cache")
    if (a.recover or a.report_only) and (a.parent or a.reason or a.model or a.question!=QUESTION):
        p.error("Recovery or replay preserves the task, model and lineage")
    if bool(a.parent)!=bool(a.reason):p.error("Use --parent and --reason together")
    if a.report_only:
        return finish(Record(a.report_only),a.out)
    a.out.mkdir(parents=True,exist_ok=False)
    evidence=a.out/'evidence'
    return finish(live_run(a,evidence),a.out/"report")


if __name__=="__main__":main()


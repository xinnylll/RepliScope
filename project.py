"""Primary CLI. Keep provider drafts in evidence/ and the table-checked report in report/."""
import argparse
from pathlib import Path
from scope.materials import QUESTION
from scope.pipeline import start_new
from scope.publication import publish


def main():
    parser=argparse.ArgumentParser(description="RepliScope | Article panel reproduction")
    parser.add_argument("--out",type=Path,required=True,help="New run directory. Existing paths are refused.")
    parser.add_argument("--data",type=Path,default=Path("cache"))
    parser.add_argument("--question",default=QUESTION)
    parser.add_argument("--model")
    parser.add_argument("--parent",help="Existing evidence directory for a versioned revision")
    parser.add_argument("--reason",help="Revision reason, stored only in the event log")
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    evidence=args.out/"evidence"
    start_new(evidence,args.data,args.question,args.model,args.parent,args.reason)
    publish(evidence,args.out/"report")


if __name__=="__main__":
    main()


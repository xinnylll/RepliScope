"""Command-line entry point, including a network-free verification mode."""
import argparse
from .materials import QUESTION


def main():
    parser=argparse.ArgumentParser(prog="python -m scope",description="RepliScope | Evidence-led reproduction of Wu et al. Fig. 2a")
    sub=parser.add_subparsers(dest="sub",required=True)
    p=sub.add_parser("run",help="run the live agent in a new directory")
    p.add_argument("--data",default="cache")
    p.add_argument("--out",required=True)
    p.add_argument("--question",default=QUESTION,help="research question for the fixed article panel")
    p.add_argument("--model")
    p.add_argument("--parent",help="prior run, if this is a revision")
    p.add_argument("--reason",help="why a new version is necessary")
    v=sub.add_parser("verify",help="check recorded evidence without a model call")
    v.add_argument("directory")
    v.add_argument("--head",help="optional expected terminal event digest")
    v.add_argument("--data",help="also reconstruct inputs and offline results using these pinned sources")
    v.add_argument("--require-private",action="store_true",help="require local copies of all API request bodies")
    f=sub.add_parser("fetch",help="prepare the pinned public inputs")
    f.add_argument("--data",default="cache")
    f.add_argument("--archive",help="path to an already downloaded author ZIP")
    f.add_argument("--local-only",action="store_true",help="require local sources, no network")
    args=parser.parse_args()
    if args.sub=="run":
        from .pipeline import start_new
        print(start_new(args.out,args.data,args.question,args.model,args.parent,args.reason))
    elif args.sub=="verify":
        from .verify import verify
        verify(args.directory,args.head,args.data,args.require_private)
    else:
        from .fetch import prepare
        prepare(args.data,args.archive,args.local_only)


if __name__=="__main__":
    main()


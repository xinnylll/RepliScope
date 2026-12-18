"""Register, run, inspect or exactly replay a sensitivity study."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from scope.record import save, load, digest
from scope.verify import require
from .experiment import DEFAULT, register, live, verify, perform


def replay(root, data, cfg):
    from investigation.offline import Recorded, details
    from replay import ReplayRecord

    original = verify(root, cfg)
    with TemporaryDirectory() as work:
        rec = ReplayRecord(original, Path(work)/"evidence")
        rec.emit("registered",**details(original.events[0]))
        client = Recorded(rec)
        perform(rec,client,data)
        require(len(rec.events)==len(original.events) and rec.head==original.head, "Incomplete replay")
        print("PASS",client.count,"rebuilt sensitivity requests, all tables and tool results, zero API calls")
        return rec.head


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["register","run","verify","replay"])
    parser.add_argument("--data",type=Path,default=Path("cache"))
    parser.add_argument("--protocol",type=Path,required=True)
    parser.add_argument("--out",type=Path,help="Run directory")
    parser.add_argument("--model",help="Set model at registration only")
    args = parser.parse_args()
    if args.command=="register":
        cfg = register(args.model or DEFAULT)
        save(args.protocol,cfg)
        print("Registration",digest(cfg))
        return
    if not args.out or args.model:
        parser.error("Supply --out, and set the model only at registration")
    cfg = load(args.protocol)
    root = args.out/"evidence"
    if args.command=="run":
        require(not args.out.exists(),"Run needs an unused output directory")
        live(root,args.data,cfg)
    if args.command=="replay":
        replay(root,args.data,cfg)
    else:
        print("Event head",verify(root,cfg).head)


if __name__=="__main__":
    main()

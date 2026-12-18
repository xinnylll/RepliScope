"""Run or replay the extended RepliScope experiments."""
import argparse
from pathlib import Path
from scope.record import save, load, Record, digest
from scope.verify import require, registered
from .engine import protocol, live, verify, DEFAULT


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=["fetch", "register", "run", "verify", "replay"])
    p.add_argument("--data", type=Path, default=Path("cache"))
    p.add_argument("--benchmark", type=Path, help="Directory containing s5.xlsx, opened only for scoring")
    p.add_argument("--out", type=Path, help="New run directory, or existing run for verification")
    p.add_argument("--protocol", type=Path, help="Write or require a frozen protocol JSON file")
    p.add_argument("--series", help="Instead of a new panel, inspect a scored Fig. 2a primary series")
    p.add_argument("--model")
    p.add_argument("--parent", type=Path, help="Earlier run directory, only for a documented revision")
    p.add_argument("--reason")
    p.add_argument("--archive", type=Path)
    p.add_argument("--local-only", action="store_true")
    a = p.parse_args()
    bench = a.benchmark or a.data
    if a.command == "fetch":
        from scope.fetch import obtain, prepare
        from .scoring import BOOK, SHA
        prepare(a.data, a.archive, a.local_only)
        bench.mkdir(parents=True, exist_ok=True)
        obtain(bench/"s5.xlsx", BOOK, SHA, a.local_only)
        print("Verified Figure 3 source workbook")
        return
    if a.command == "register":
        if not a.protocol:
            p.error("--protocol required")
        if bool(a.parent) != bool(a.reason and a.reason.strip()):
            p.error("Use both --parent and --reason")
        lineage = None
        if a.parent:
            earlier = Record(a.parent/"evidence")
            registered(earlier)
            lineage = {"head":earlier.head, "reason":a.reason}
        config = protocol("2a" if a.series else "3a", a.model or DEFAULT, a.series, lineage)
        save(a.protocol, config)
        print("Frozen protocol digest", digest(config))
        return
    if not a.out:
        p.error("--out required")
    evidence = a.out/"evidence"
    if a.command == "run":
        if not a.protocol or a.parent or a.model or a.series or a.reason:
            p.error("Run with --protocol. Set model, panel or lineage at registration only.")
        config = load(a.protocol)
        require(not a.out.exists(), "Use an unused output directory")
        live(evidence, a.data, bench, config)
        verify(evidence)
        if config["panel"] == "3a":
            from study.fig3 import publish
            publish(a.out)
    elif a.command == "verify":
        verify(evidence)
    else:
        from .offline import replay
        replay(evidence, a.data, bench)


if __name__ == "__main__":
    main()

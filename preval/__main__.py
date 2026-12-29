"""Run the benchmark or open its local review workspace."""
import argparse
import sys

from .bank import build, load


def main():
    ap = argparse.ArgumentParser(prog="preval")
    ap.add_argument("cmd", choices=["build","run","report","all","turns","insights","experiment"])
    ap.add_argument("--system")
    ap.add_argument("--limit", type=int, help="Score a preview in a separate directory")
    ap.add_argument("--refresh", action="store_true", help="Generate new audio after changing a voice")
    ap.add_argument("--reviews")
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.cmd in ("turns","insights"):
        from .turns import build as turns
        turns(system=a.system, reviews=a.reviews, out=a.out)
    elif a.cmd == "experiment":
        from .experiment import experiment
        experiment()
    else:
        from .systems import SYSTEMS, scored
        if a.system and a.system not in SYSTEMS:
            ap.error("Unknown system. Choose " + ", ".join(SYSTEMS))
        if a.limit is not None and a.limit < 1:
            ap.error("--limit must be positive")
        if a.cmd in ("build", "all"):
            items, problems = build()
            print(f"built {len(items)} items; {len(problems)} problems", flush=True)
            if problems:
                sys.exit("\n".join(problems))
        else:
            items = load()
        if a.cmd in ("run", "all"):
            from .runner import run
            folder = run(a.system or "kokoro", items, a.limit, refresh=a.refresh)
        if a.cmd in ("report", "all"):
            from .report import show
            if a.cmd == "all":
                show(a.system or "kokoro", folder=folder)
            else:
                for system in ([a.system] if a.system else scored()):
                    show(system)


if __name__ == "__main__":
    main()

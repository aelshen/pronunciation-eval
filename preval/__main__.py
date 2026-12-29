"""Offline pronunciation evaluation and review."""
import argparse
from pathlib import Path
import re

from .bank import build, load


def main():
    from .systems import SYSTEMS, scored

    ap = argparse.ArgumentParser(prog="preval", description=__doc__)
    ap.add_argument("cmd", choices=["evaluate", "build", "run", "report", "all", "turns", "insights", "experiment"])
    ap.add_argument("--system", help="Voice name, or comma-separated names for evaluate, turns and insights")
    ap.add_argument("--audio-dir", type=Path, help="Use existing replies named <script ID>.wav under a new system name")
    ap.add_argument("--limit", type=int, help="Preview the word screen with all or run, separately from complete runs")
    ap.add_argument("--refresh", action="store_true", help="Resynthesize after changing a model or voice")
    ap.add_argument("--reviews", help="A downloaded JSONL file containing complete reviews")
    ap.add_argument("--out", help="Directory for the evaluation report and offline annotation page")
    args = ap.parse_args()
    system = args.system or "kokoro"

    if args.limit is not None and (args.cmd not in ("run", "all") or args.limit < 1):
        ap.error("Use a positive --limit with run or all. Reports require complete runs.")
    if args.audio_dir is not None:
        if args.cmd != "evaluate" or not args.system or system in SYSTEMS or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", system):
            ap.error("Use evaluate --system NEW-NAME --audio-dir FOLDER. Choose a new lowercase system name.")
        if not args.audio_dir.is_dir():
            ap.error("Missing audio directory")
    if args.cmd in ("turns", "insights"):
        from .turns import build as turns
        return turns(system=args.system, reviews=args.reviews, out=args.out)
    if args.cmd == "experiment":
        from .experiment import experiment
        return experiment(system)
    if args.cmd == "report":
        from .report import show
        for name in ([system] if args.system else scored()):
            if name not in scored():
                ap.error("No complete run for "+name)
            show(name)
        return
    systems = list(dict.fromkeys(system.split(","))) if args.cmd == "evaluate" else [system]
    if not args.audio_dir and any(name not in SYSTEMS for name in systems):
        ap.error("Choose " + ", ".join(SYSTEMS) + " or supply a new system with --audio-dir")
    if args.cmd in ("build", "all", "evaluate"):
        items, problems = build()
        print(f"built {len(items)} items; {len(problems)} problems", flush=True)
        if problems:
            raise SystemExit("\n".join(problems))
        if args.cmd == "build":
            return
    else:
        items = load()
    from .runner import run
    for name in systems:
        folder = run(name, items, args.limit, refresh=args.refresh, audio_dir=args.audio_dir)
        if args.cmd == "all":
            from .report import show
            show(name, folder=folder)
    if args.cmd == "evaluate":
        from .turns import build as turns
        return turns(system=",".join(systems), reviews=args.reviews, out=args.out)


if __name__ == "__main__":
    main()

"""CLI: python -m second_sight_lab {run,verify,cache-check,register}"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .errors import ManifestError, ScoringError, SplitViolation
from .manifest import RESULTS_DIR, verify_run


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="second_sight_lab")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="Run an experiment config")
    run.add_argument("config", type=Path)
    run.add_argument("--results-dir", type=Path, default=RESULTS_DIR)
    ver = sub.add_parser("verify", help="Re-hash a run directory against its manifest")
    ver.add_argument("run_dir", type=Path)
    cc = sub.add_parser("cache-check", help="Live vs cached inference equivalence on a local video")
    cc.add_argument("--video", type=Path, required=True)
    cc.add_argument("--model", type=Path, default=Path("yolo11n.pt"))
    cc.add_argument("--frames", type=int, default=900)
    cc.add_argument("--results-dir", type=Path, default=RESULTS_DIR)
    sub.add_parser("register", help="Show datasets needing licence/privacy review")
    args = parser.parse_args(argv)

    try:
        if args.command == "run":
            from .runner import run_experiment
            path = run_experiment(args.config, args.results_dir)
            print(f"Run complete: {path}")
            print(json.dumps(verify_run(path)))
        elif args.command == "verify":
            print(json.dumps(verify_run(args.run_dir)))
        elif args.command == "cache-check":
            from .runner import run_cache_check
            path = run_cache_check(args.video, args.model, args.frames, args.results_dir)
            print(f"Run complete: {path}")
            print((path / "report.md").read_text())
        elif args.command == "register":
            from .registry import review_flags
            for name, flags in review_flags().items():
                print(f"{name}: review required; restrictions: {', '.join(flags) or 'none'}")
    except (ScoringError, SplitViolation, ManifestError) as error:
        print(f"EXPERIMENT FAILED: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

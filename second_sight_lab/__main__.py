"""CLI: python -m second_sight_lab {run,verify,cache-check,register,coco-*,ss004-cache,ss004-e1,ss004-e2,ss005-e3,x1-run,x1-gate,x1-verify,x3-infer,x3-evaluate,x3-per-class,x2a-run,x2a-score,x4-setup,x4-run,x4-preflight,x4-fetch,x4-embed,x4-infer,x4-calibrate,x4-score}"""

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
    for name, text in (("coco-prepare", "Verify COCO archives, extract read-only, hash images"),
                       ("coco-infer", "Detector cache + live-setting equivalence on COCO val2017"),
                       ("coco-reference", "Ultralytics validator replication of the published mAP"),
                       ("coco-evaluate", "Official metrics, cross-check, household analysis")):
        c = sub.add_parser(name, help=text)
        c.add_argument("--results-dir", type=Path, default=RESULTS_DIR)
        if name in ("coco-infer", "coco-reference"):
            c.add_argument("--limit", type=int, default=None, help="first N images (smoke tests only)")
        if name == "coco-reference":
            c.add_argument("--batch", type=int, default=32)
            c.add_argument("--single-label-nms", action="store_true", help="diagnostic: predict-style NMS")
        if name == "coco-evaluate":
            c.add_argument("infer_run", type=Path)
    sc = sub.add_parser("ss004-cache", help="SS-004 E1: S1 detection cache + direct-inference checks at 0.55 and 0.10")
    sc.add_argument("--results-dir", type=Path, default=RESULTS_DIR)
    sc.add_argument("--limit", type=int, default=None, help="first N frames per recording (smoke tests only)")
    se = sub.add_parser("ss004-e1", help="SS-004 E1: A/B/C replay on a verified ss004-cache run")
    se.add_argument("cache_run", type=Path)
    se.add_argument("--results-dir", type=Path, default=RESULTS_DIR)
    se.add_argument("--repeats", type=int, default=2)
    s2 = sub.add_parser("ss004-e2", help="SS-004 E2: A/B/B' replay; A and B must reproduce the E1 run")
    s2.add_argument("cache_run", type=Path)
    s2.add_argument("e1_run", type=Path)
    s2.add_argument("--results-dir", type=Path, default=RESULTS_DIR)
    s2.add_argument("--repeats", type=int, default=2)
    s3 = sub.add_parser("ss005-e3", help="SS-005 E3: local Moondream verifier feasibility on S1 claims (loopback only)")
    s3.add_argument("--results-dir", type=Path, default=RESULTS_DIR)
    xr = sub.add_parser("x1-run", help="SS-PERCEPTION-001 X1: run a lab stage under the X1 Linux memory rule")
    xr.add_argument("stage", help="coco-prepare | coco-infer | coco-evaluate | x1-verify | x3-infer | x3-evaluate | x3-per-class")
    xr.add_argument("stage_args", nargs=argparse.REMAINDER)
    xr.add_argument("--results-dir", type=Path, default=RESULTS_DIR)
    xg = sub.add_parser("x1-gate", help="SS-PERCEPTION-001 X1 Stage A: Linux reproduction of the Phase 1 detector path")
    xg.add_argument("infer_supervisor_run", type=Path)
    xg.add_argument("evaluate_supervisor_run", type=Path)
    xg.add_argument("--results-dir", type=Path, default=RESULTS_DIR)
    xv = sub.add_parser("x1-verify", help="SS-PERCEPTION-001 X1 Stage B: OpenCLIP crop verifier (supervised only)")
    xv.add_argument("gate_run", type=Path)
    xv.add_argument("--results-dir", type=Path, default=RESULTS_DIR)
    x3i = sub.add_parser("x3-infer", help="SS-PERCEPTION-001 X3: one detector arm on COCO val2017 (supervised only)")
    x3i.add_argument("arm", choices=("A0", "A1", "A2", "A3"))
    x3i.add_argument("--reference-infer", type=Path, default=None, help="A0 only: the X1 Stage A coco-infer run")
    x3i.add_argument("--results-dir", type=Path, default=RESULTS_DIR)
    x3e = sub.add_parser("x3-evaluate", help="SS-PERCEPTION-001 X3: gates G0-G3 over four supervised x3-infer runs")
    x3e.add_argument("supervisor_runs", type=Path, nargs=4, help="x1-supervisor runs of x3-infer A0, A1, A2, A3")
    x3e.add_argument("--results-dir", type=Path, default=RESULTS_DIR)
    x3p = sub.add_parser("x3-per-class", help="SS-PERCEPTION-001 X3 post hoc (not pre-registered): per-class breakdown")
    x3p.add_argument("evaluate_run", type=Path)
    x3p.add_argument("--results-dir", type=Path, default=RESULTS_DIR)
    x2r = sub.add_parser("x2a-run", help="SS-PERCEPTION-001 X2a: run x2a-score under the X2a memory rule and 60 min limit")
    x2r.add_argument("stage", help="x2a-score")
    x2r.add_argument("stage_args", nargs=argparse.REMAINDER)
    x2r.add_argument("--results-dir", type=Path, default=RESULTS_DIR)
    x2s = sub.add_parser("x2a-score", help="SS-PERCEPTION-001 X2a: archived YOLO11n claims against LVIS v1 (supervised only)")
    x2s.add_argument("--results-dir", type=Path, default=RESULTS_DIR)
    x4s = sub.add_parser("x4-setup", help="SS-PERCEPTION-001 X4: pinned venv, tokenizer and file downloads (approval required)")
    x4s.add_argument("kind", choices=("preflight", "full"))
    x4r = sub.add_parser("x4-run", help="SS-PERCEPTION-001 X4: run an X4 stage under the X4 rule (runs .venv-x4)")
    x4r.add_argument("kind", choices=("preflight", "full"))
    x4r.add_argument("stage", choices=("x4-preflight", "x4-fetch", "x4-embed", "x4-infer", "x4-calibrate", "x4-score"))
    x4r.add_argument("stage_args", nargs="*", help="dev | holdout (fetch, infer); an infer run (calibrate, score)")
    x4r.add_argument("--results-dir", type=Path, default=RESULTS_DIR)
    x4p = sub.add_parser("x4-preflight", help="SS-PERCEPTION-001 X4: technical preflight on 20 DEV images (supervised only)")
    x4p.add_argument("--results-dir", type=Path, default=RESULTS_DIR)
    for name in ("x4-fetch", "x4-embed", "x4-infer", "x4-calibrate", "x4-score"):
        xp = sub.add_parser(name, help=f"SS-PERCEPTION-001 X4 full evaluation: {name} (supervised only)")
        xp.add_argument("stage_args", nargs="*")
        xp.add_argument("--results-dir", type=Path, default=RESULTS_DIR)
    p2r = sub.add_parser("p2a-run", help="SS-PERCEPTION-002 P2-A: run a P2-A stage under the memory rule and the 60 min ledger")
    p2r.add_argument("stage", choices=("p2a-setup", "p2a-infer", "p2a-score"))
    p2r.add_argument("stage_args", nargs="*", help="p2a-infer: B1 | C1 | C2 | C3")
    for name in ("p2a-setup", "p2a-infer", "p2a-score"):
        pp = sub.add_parser(name, help=f"SS-PERCEPTION-002 P2-A: {name} (supervised only)")
        pp.add_argument("stage_args", nargs="*")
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
        elif args.command.startswith("coco-"):
            from . import phase1
            if args.command == "coco-prepare":
                path = phase1.stage_prepare(results_dir=args.results_dir)
            elif args.command == "coco-infer":
                path = phase1.stage_infer(results_dir=args.results_dir, limit=args.limit)
            elif args.command == "coco-reference":
                path = phase1.stage_reference(results_dir=args.results_dir, batch=args.batch, limit=args.limit,
                                              multi_label=not args.single_label_nms)
            else:
                path = phase1.stage_evaluate(args.infer_run, results_dir=args.results_dir)
            print(f"Run complete: {path}")
            print(json.dumps(verify_run(path)))
        elif args.command == "x1-run":
            from . import x1, x3, x3_posthoc
            allowed = x1.SUPERVISED_STAGES + x3.SUPERVISED_STAGES + x3_posthoc.SUPERVISED_STAGES
            if args.stage not in allowed:
                raise ScoringError(f"x1-run supervises only {', '.join(allowed)}")
            command = [sys.executable, "-m", "second_sight_lab", args.stage, *args.stage_args]
            path, summary = x1.supervise(command, label=args.stage, results_dir=args.results_dir)
            print(f"Supervisor run: {path}")
            print(json.dumps({k: summary[k] for k in ("exit_code", "aborted", "abort_reason", "child_run",
                                                      "duration_s", "min_free_percent", "max_child_peak_rss_mb")}))
            if summary["aborted"] or summary["exit_code"] != 0:
                return 1
        elif args.command == "x1-gate":
            from . import x1
            path = x1.stage_gate(args.infer_supervisor_run, args.evaluate_supervisor_run, results_dir=args.results_dir)
            print(f"Run complete: {path}")
            print((path / "report.md").read_text())
        elif args.command == "x1-verify":
            from . import x1
            path = x1.stage_verify(args.gate_run, results_dir=args.results_dir)
            print(f"Run complete: {path}")
            print(json.dumps(verify_run(path)))
        elif args.command == "x3-per-class":
            from . import x3_posthoc
            path = x3_posthoc.stage_per_class(args.evaluate_run, results_dir=args.results_dir)
            print(f"Run complete: {path}")
            print(json.dumps(verify_run(path)))
        elif args.command in ("x3-infer", "x3-evaluate"):
            from . import x3
            if args.command == "x3-infer":
                path = x3.stage_infer(args.arm, results_dir=args.results_dir, reference_infer=args.reference_infer)
            else:
                path = x3.stage_evaluate(args.supervisor_runs, results_dir=args.results_dir)
            print(f"Run complete: {path}")
            print(json.dumps(verify_run(path)))
        elif args.command == "x2a-run":
            from . import x2a
            if args.stage not in x2a.SUPERVISED_STAGES:
                raise ScoringError(f"x2a-run supervises only {', '.join(x2a.SUPERVISED_STAGES)}")
            command = [sys.executable, "-m", "second_sight_lab", args.stage, *args.stage_args]
            path, summary = x2a.supervise(command, label=args.stage, results_dir=args.results_dir)
            print(f"Supervisor run: {path}")
            print(json.dumps({k: summary[k] for k in ("exit_code", "aborted", "abort_reason", "child_run",
                                                      "duration_s", "min_free_percent", "max_child_peak_rss_mb")}))
            if summary["aborted"] or summary["exit_code"] != 0:
                return 1
        elif args.command == "x2a-score":
            from . import x2a
            path = x2a.stage_score(results_dir=args.results_dir)
            print(f"Run complete: {path}")
            print(json.dumps(verify_run(path)))
        elif args.command == "x4-setup":
            import os
            from . import x4
            os.environ[x4.SETUP_CONFIRM_ENV] = "1"
            print(json.dumps(x4.stage_setup(args.kind), indent=1, default=str))
        elif args.command == "x4-run":
            from . import x4
            command = [str(x4.PROJECT_DIR / ".venv-x4" / "bin" / "python"), "-m", "second_sight_lab", args.stage,
                       *args.stage_args]
            limit = None
            if args.kind == "full":
                from . import x4_stages
                limit = x4_stages.remaining_time_s(args.results_dir)
            path, summary = x4.supervise(command, label=args.stage, kind=args.kind, results_dir=args.results_dir,
                                         time_limit_s=limit)
            print(f"Supervisor run: {path}")
            print(json.dumps({k: summary[k] for k in ("exit_code", "aborted", "abort_reason", "child_run",
                                                      "duration_s", "min_free_percent", "max_child_peak_rss_mb")}))
            if summary["aborted"] or summary["exit_code"] != 0:
                return 1
        elif args.command == "x4-preflight":
            from . import x4
            path = x4.stage_preflight(results_dir=args.results_dir)
            print(f"Run complete: {path}")
            print(json.dumps(verify_run(path)))
        elif args.command in ("x4-fetch", "x4-embed", "x4-infer", "x4-calibrate", "x4-score"):
            from . import x4_stages as xs
            a = args.stage_args
            if args.command == "x4-fetch":
                path = xs.stage_fetch(a[0], results_dir=args.results_dir)
            elif args.command == "x4-embed":
                path = xs.stage_embed(results_dir=args.results_dir)
            elif args.command == "x4-infer":
                path = xs.stage_infer(a[0], results_dir=args.results_dir)
            elif args.command == "x4-calibrate":
                path = xs.stage_calibrate(Path(a[0]), results_dir=args.results_dir)
            else:
                path = xs.stage_score(Path(a[0]), results_dir=args.results_dir)
            print(f"Run complete: {path}")
            print(json.dumps(verify_run(path)))
        elif args.command == "p2a-run":
            from . import p2a, x4
            command = [str(x4.PROJECT_DIR / ".venv-x4" / "bin" / "python"), "-m", "second_sight_lab", args.stage,
                       *args.stage_args]
            p2a.RESULTS.mkdir(parents=True, exist_ok=True)
            path, summary = x4.supervise(command, label=" ".join([args.stage, *args.stage_args]), kind="p2a",
                                         results_dir=p2a.RESULTS, time_limit_s=p2a.remaining_time_s())
            print(f"Supervisor run: {path}")
            print(json.dumps({k: summary[k] for k in ("exit_code", "aborted", "abort_reason", "child_run",
                                                      "duration_s", "min_free_percent", "max_child_peak_rss_mb")}))
            if summary["aborted"] or summary["exit_code"] != 0:
                return 1
        elif args.command in ("p2a-setup", "p2a-infer", "p2a-score"):
            from . import p2a
            if args.command == "p2a-setup":
                path = p2a.stage_setup()
            elif args.command == "p2a-infer":
                path = p2a.stage_infer(args.stage_args[0])
            else:
                path = p2a.stage_score()
            print(f"Run complete: {path}")
            print(json.dumps(verify_run(path)))
        elif args.command == "ss005-e3":
            from . import ss005_e3
            path = ss005_e3.stage_e3(results_dir=args.results_dir)
            print(f"Run complete: {path}")
            print(json.dumps(verify_run(path)))
        elif args.command.startswith("ss004-"):
            from . import ss004
            if args.command == "ss004-cache":
                path = ss004.stage_cache(results_dir=args.results_dir, limit=args.limit)
            elif args.command == "ss004-e2":
                from . import ss004_e2
                path = ss004_e2.stage_e2(args.cache_run, args.e1_run, results_dir=args.results_dir,
                                         repeats=args.repeats)
            else:
                path = ss004.stage_e1(args.cache_run, results_dir=args.results_dir, repeats=args.repeats)
            print(f"Run complete: {path}")
            print(json.dumps(verify_run(path)))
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

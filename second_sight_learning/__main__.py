"""Command line: python -m second_sight_learning <command> ...

Engine home: --home, else $SS_LEARNING_HOME, else ~/Second-Sight-data/learning.
Owner actions (register, approve, promote, rollback, sealed) ask for the typed
phrase "I APPROVE" (or --confirm "I APPROVE" when scripted by the owner).
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

from .config import load_config

DEFAULT_HOME = Path.home() / "Second-Sight-data" / "learning"
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".npy"}


def _home(args) -> Path:
    return Path(args.home or os.environ.get("SS_LEARNING_HOME") or DEFAULT_HOME).expanduser()


def _store(args):
    from .store import Store
    home = _home(args)
    home.mkdir(parents=True, exist_ok=True)
    return Store(home / "engine.sqlite"), load_config(home / "config.yaml" if (home / "config.yaml").exists() else None), home


def _confirm(args) -> str:
    if args.confirm:
        return args.confirm
    if not sys.stdin.isatty():
        raise SystemExit("owner actions need an interactive terminal or --confirm \"I APPROVE\"")
    return input('Type "I APPROVE" to confirm: ').strip()


def _print(value) -> None:
    print(json.dumps(value, indent=2, sort_keys=True, default=str))


def _teachers(home: Path) -> dict:
    """Real teachers from <home>/teachers.json: [{"id": catalogue id, "weights": path}]."""
    from .teachers.catalogue import CATALOGUE
    from .teachers.ultralytics_teacher import UltralyticsTeacher
    path = home / "teachers.json"
    if not path.exists():
        return {}
    out = {}
    for entry in json.loads(path.read_text()):
        spec = CATALOGUE[entry["id"]]["spec"]
        out[spec.teacher_id] = UltralyticsTeacher(spec, Path(entry["weights"]), CATALOGUE[entry["id"]]["loader"])
    return out


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="second_sight_learning", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--home")
    p.add_argument("--confirm", help='owner confirmation phrase ("I APPROVE")')
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("demo", help="synthetic end-to-end dry run in a temporary home (no real data)")
    d.add_argument("--sessions", type=int, default=60)
    d.add_argument("--cycles", type=int, default=6)
    d.add_argument("--keep", action="store_true")
    sub.add_parser("status")
    r = sub.add_parser("register", help="register a pseudonymous reviewer (owner action)")
    r.add_argument("reviewer_id")
    r.add_argument("--roles", default="annotator")
    r.add_argument("--by", required=True)
    a = sub.add_parser("approve", help="record an owner approval")
    a.add_argument("kind")
    a.add_argument("subject")
    a.add_argument("--approver", required=True)
    a.add_argument("--reason", required=True)
    s = sub.add_parser("source", help="register an approved data source")
    s.add_argument("source_id")
    s.add_argument("--kind", required=True)
    s.add_argument("--title", required=True)
    s.add_argument("--licence", required=True)
    s.add_argument("--privacy", required=True)
    s.add_argument("--approval")
    s.add_argument("--sealed", action="store_true")
    i = sub.add_parser("ingest", help="ingest one recording session folder")
    i.add_argument("folder")
    i.add_argument("--source", required=True)
    i.add_argument("--session", required=True)
    i.add_argument("--room", default="unknown")
    o = sub.add_parser("orchestrator")
    o.add_argument("action", choices=["tick", "serve", "pause", "resume", "cancel"])
    o.add_argument("--kind")
    o.add_argument("--job")
    o.add_argument("--interval", type=float, default=300.0)
    v = sub.add_parser("review")
    v.add_argument("action", choices=["export", "blind", "import", "tool"])
    v.add_argument("file", nargs="?")
    c = sub.add_parser("certificate")
    c.add_argument("action", choices=["list", "approve"])
    c.add_argument("cert_id", nargs="?")
    m = sub.add_parser("model")
    m.add_argument("action", choices=["list", "promote", "rollback"])
    m.add_argument("model_id", nargs="?")
    q = sub.add_parser("sealed", help="open the sealed set once for an approved decision (owner)")
    q.add_argument("decision_id")
    q.add_argument("--reason", required=True)
    b = sub.add_parser("dashboard")
    b.add_argument("--out")
    args = p.parse_args(argv)

    if args.cmd == "demo":
        from .demo import run_demo
        home = Path(tempfile.mkdtemp(prefix="ss-learning-demo-"))
        try:
            summary = run_demo(home, sessions=args.sessions, cycles=args.cycles)
            print("\nSYNTHETIC dry run: engineering evidence only, not real-world performance.")
            _print({"approved": summary["approved"], "contaminated_candidate": summary["contaminated"],
                    "dashboard": summary["dashboard"] if args.keep else "(deleted; use --keep)"})
        finally:
            if not args.keep:
                shutil.rmtree(home, ignore_errors=True)
        return 0

    store, cfg, home = _store(args)
    try:
        if args.cmd == "status":
            from .monitoring.metrics import collect
            _print({"home": str(home), "activity": collect(store)["activity"]})
        elif args.cmd == "register":
            from .governance.approvals import register_reviewer
            _print(register_reviewer(store, reviewer_id=args.reviewer_id, roles=args.roles.split(","),
                                     registered_by=args.by, confirmation=_confirm(args)))
        elif args.cmd == "approve":
            from .governance.approvals import record_approval
            _print(record_approval(store, kind=args.kind, subject=args.subject, approver_id=args.approver,
                                   reason=args.reason, confirmation=_confirm(args)))
        elif args.cmd == "source":
            from .data.ingest import Ingestor
            from .protected import ProtectedGuard
            _print(Ingestor(store, ProtectedGuard.from_home(home), cfg).register_source(
                source_id=args.source_id, kind=args.kind, title=args.title, licence=args.licence,
                privacy=args.privacy, approval_id=args.approval, sealed=args.sealed))
        elif args.cmd == "ingest":
            from .data.ingest import Ingestor
            from .protected import ProtectedGuard
            ing = Ingestor(store, ProtectedGuard.from_home(home), cfg)
            files = sorted(f for f in Path(args.folder).iterdir() if f.suffix.lower() in IMAGE_SUFFIXES)
            rows = [ing.ingest(source_id=args.source, path=f, session_id=args.session, frame_index=k,
                               environment={"room": args.room}) for k, f in enumerate(files)]
            _print({"ingested": len(rows), "roles": sorted({r["role"] for r in rows})})
        elif args.cmd == "orchestrator":
            from .orchestrator.jobs import Context
            from .orchestrator.service import Orchestrator
            orch = Orchestrator(Context(store, cfg, home, teachers=_teachers(home)))
            if args.action == "tick":
                _print(orch.tick())
            elif args.action == "serve":
                orch.serve(args.interval)
            elif args.action == "pause":
                orch.pause()
            elif args.action == "resume":
                orch.resume(args.kind)
            elif args.action == "cancel":
                orch.cancel(args.job)
        elif args.cmd == "review":
            from .review import queue
            if args.action == "export":
                _print(queue.export_assisted(store, cfg, home))
            elif args.action == "blind":
                _print(queue.export_blind(store, home))
            elif args.action == "import":
                _print(queue.import_decisions(store, Path(args.file).read_bytes()))
            else:
                print(Path(__file__).resolve().parent / "review" / "review.html")
        elif args.cmd == "certificate":
            from .analysis import reliability
            if args.action == "list":
                _print([{**c, "state": reliability.state(store, c["cert_id"])} for c in store.all("SELECT * FROM certificates")])
            else:
                from .governance.approvals import require_approval
                approval = require_approval(store, "enable_auto_pseudolabel", args.cert_id)
                reliability.approve(store, args.cert_id, approval["approval_id"])
                print(f"certificate {args.cert_id} approved")
        elif args.cmd == "model":
            from .governance import registry
            if args.action == "list":
                _print(registry.history(store))
            elif args.action == "promote":
                _print(registry.promote(store, args.model_id))
            else:
                _print(registry.rollback(store))
        elif args.cmd == "sealed":
            from .governance import registry
            _print(registry.open_sealed(store, home, args.decision_id, args.reason))
        elif args.cmd == "dashboard":
            from .monitoring.dashboard import write_dashboard
            from .monitoring.metrics import collect
            print(write_dashboard(collect(store), Path(args.out) if args.out else home / "dashboard.html"))
    finally:
        store.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

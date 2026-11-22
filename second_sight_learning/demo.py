"""Synthetic end-to-end dry run of the continuous learning cycle.

SYNTHETIC ONLY: the world, the teachers and the reviewers are simulated.
The simulated reviewers answer through the real review-file path (export,
decisions file bound to the batch SHA-256, fail-closed import). Owner steps
(registration, approval) are made explicit and labelled as simulated: in real
use only the owner performs them, at the CLI.

The run shows: teachers analyse new data, uncertainty is routed to review,
humans verify, verified data enters snapshots, a student trains, independent
evaluation and gates decide, a human approves, and a candidate trained on
contaminated labels is rejected.
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Optional

from second_sight_lab.schema import iou

from .config import load_config
from .data.ingest import Ingestor
from .governance import approvals, registry
from .monitoring.dashboard import write_dashboard
from .monitoring.metrics import collect
from .orchestrator.jobs import Context
from .orchestrator.service import Orchestrator
from .protected import ProtectedGuard
from .review import queue
from .store import Store
from .teachers.synthetic import SyntheticWorld, default_teachers
from .training.runs import run_training, training_manifest
from .dataset.snapshot import build_snapshot
from .util import Clock, sha256_bytes

OWNER, REVIEWER, CARELESS = "SSR-PWNR42", "SSR-K7M4QR", "SSR-W9T3HC"
DEMO_OVERRIDE = {  # synthetic-world scale; documented as demo-only
    "selection": {"batch_size": 40},
    "training": {"min_new_verified_labels": 60},
    "calibration": {"min_samples_pooled": 30, "min_samples_per_class": 30},
    "gates": {"min_eval_units": 5, "bootstrap_resamples": 500, "latency_ratio_max": 50.0, "memory_ratio_max": 50.0},
}


class SimulatedReviewer:
    """Answers review batches from the synthetic ground truth, with an optional error rate (SYNTHETIC)."""

    def __init__(self, world: SyntheticWorld, reviewer_id: str, error_rate: float = 0.0, seed: int = 0) -> None:
        self.world, self.reviewer_id, self.error_rate = world, reviewer_id, error_rate
        self.rng = random.Random(seed)

    def _truth(self, path: str):
        return self.world.by_path.get(str(Path(path).resolve()))

    def _label(self, label: str) -> str:
        if self.rng.random() < self.error_rate:
            return self.rng.choice([k for k in self.world.known + self.world.novel if k != label])
        return label

    def answer(self, batch_path: str, store: Store) -> bytes:
        raw = Path(batch_path).read_bytes()
        batch = json.loads(raw)
        decisions = []
        for task in batch["tasks"]:
            item = store.one("SELECT path FROM items WHERE item_id = ?", (task["item_id"],))
            frame = self._truth(item["path"])
            objects = [o for o in frame.objects if o.box[2] - o.box[0] >= 4 and o.box[3] - o.box[1] >= 4]
            if batch["mode"] == "blind":
                decisions.append({"task_id": task["task_id"], "action": "annotate", "exhaustive": True,
                                  "objects": [{"label": self._label(o.label), "box": list(o.box),
                                               "flags": {"occluded": o.occluded}} for o in objects]})
                continue
            box = task["region"]["box"]
            match = max(objects, key=lambda o: iou(tuple(o.box), tuple(box)), default=None)
            if match is None or iou(tuple(match.box), tuple(box)) < 0.5:
                decisions.append({"task_id": task["task_id"], "action": "reject"})
            elif task["region"]["proposed_label"] == match.label and self.rng.random() >= self.error_rate:
                decisions.append({"task_id": task["task_id"], "action": "confirm"})
            else:
                decisions.append({"task_id": task["task_id"], "action": "correct_class", "label": self._label(match.label)})
        return json.dumps({"schema": "ss-review-decisions-v1", "batch_id": batch["batch_id"],
                           "batch_sha256": sha256_bytes(raw), "reviewer_id": self.reviewer_id,
                           "tool": "simulated-reviewer (SYNTHETIC)", "decisions": decisions}).encode()


def run_demo(home: Path, sessions: int = 60, frames: int = 3, cycles: int = 6, seed: int = 0,
             clock: Optional[Clock] = None, log=print) -> dict:
    home = Path(home)
    cfg = load_config(override=DEMO_OVERRIDE)
    store = Store(home / "engine.sqlite", clock=clock)
    world = SyntheticWorld(home / "world", seed=seed, sessions=sessions, frames=frames).render()
    ingestor = Ingestor(store, ProtectedGuard.from_home(home), cfg)
    ingestor.register_source(source_id="synthetic-demo", kind="synthetic", title="Synthetic demo world",
                             licence="generated", privacy="none")
    for fr in world.frames:
        ingestor.ingest(source_id="synthetic-demo", path=fr.path, session_id=fr.session_id, frame_index=fr.frame_index,
                        environment={"room": fr.environment})
    log(f"ingested {len(world.frames)} synthetic images in {sessions} sessions")
    # Owner steps: in real use the owner types these at the CLI. SIMULATED here.
    approvals.register_reviewer(store, reviewer_id=OWNER, roles=["owner"], registered_by=OWNER, confirmation="I APPROVE")
    for rid in (REVIEWER, CARELESS):
        approvals.register_reviewer(store, reviewer_id=rid, roles=["annotator"], registered_by=OWNER,
                                    confirmation="I APPROVE")
    reviewer = SimulatedReviewer(world, REVIEWER, error_rate=0.0, seed=seed)
    teachers = {t.spec.teacher_id: t for t in default_teachers(world)}
    ctx = Context(store, cfg, home, teachers=teachers)
    orch = Orchestrator(ctx, memory_probe=lambda: 100.0)
    # Blind ground truth for validation (evaluation) and calibration items: a human task, simulated.
    held = [r["item_id"] for r in store.all("SELECT item_id FROM items WHERE role IN ('validation','calibration')")]
    queue.create_blind_tasks(store, held)
    while (batch := queue.export_blind(store, home, limit=100)):
        queue.import_decisions(store, reviewer.answer(batch["path"], store))
    log(f"blind ground truth: {len(held)} validation and calibration images annotated (simulated reviewer)")
    history = []
    for cycle in range(1, cycles + 1):
        result = orch.tick()
        ran = [f"{k}:{o}" for k, o in result.get("ran", [])]
        exported = store.all("SELECT batch_id FROM review_tasks WHERE state = 'exported' GROUP BY batch_id")
        for row in exported:
            path = store.one("SELECT tasks FROM review_batches WHERE batch_id = ?", (row["batch_id"],))["tasks"]["path"]
            queue.import_decisions(store, reviewer.answer(path, store))
        awaiting = [m for m in registry.history(store) if m["state"] == "awaiting_approval"]
        for m in awaiting:  # SIMULATED owner approval of a gated candidate
            approvals.record_approval(store, kind="promote_model", subject=m["model_id"], approver_id=OWNER,
                                      reason="demo: candidate passed every gate (simulated owner)",
                                      confirmation="I APPROVE")
            registry.promote(store, m["model_id"])
        history.append({"cycle": cycle, "ran": ran, "reviewed_batches": len(exported),
                        "approved": registry.approved_model(store)})
        log(f"cycle {cycle}: {', '.join(ran) or 'nothing to do'}; reviewed {len(exported)} batch(es); "
            f"approved model: {registry.approved_model(store)}")
    contaminated = contamination_check(store, cfg, home, world) if registry.approved_model(store) else None
    if contaminated:
        log(f"contaminated candidate {contaminated['model_id']}: {contaminated['verdict']} "
            f"(failed: {', '.join(contaminated['failed']) or 'none'})")
    metrics = collect(store)
    dash = write_dashboard(metrics, home / "dashboard.html")
    log(f"dashboard: {dash}")
    summary = {"history": history, "contaminated": contaminated, "approved": registry.approved_model(store),
               "dashboard": str(dash), "models": registry.history(store)}
    store.close()
    return summary


def contamination_check(store: Store, cfg: dict, home: Path, world: SyntheticWorld) -> dict:
    """Add labels from a careless reviewer (60% wrong classes), train on them, and let the gates judge."""
    from . import provenance as pv
    from .dataset.labels import add_label
    careless = SimulatedReviewer(world, CARELESS, error_rate=0.6, seed=99)
    train = [r for r in store.all("SELECT item_id, path FROM items WHERE role = 'train'")
             if not store.one("SELECT 1 FROM image_flags WHERE item_id = ? AND kind = 'exhaustive'", (r["item_id"],))]
    for row in train:
        frame = careless._truth(row["path"])
        for o in frame.objects:
            add_label(store, item_id=row["item_id"], authority=pv.HUMAN_BLIND, source_kind="human_blind",
                      label=careless._label(o.label), box=list(o.box), producer=pv.Producer("human", CARELESS))
        store.insert("image_flags", {"flag_id": f"flag-c-{row['item_id']}", "item_id": row["item_id"],
                                     "kind": "exhaustive", "reviewer_id": CARELESS, "task_id": None,
                                     "import_id": None, "created_utc": store.clock.iso()})
    snap = build_snapshot(store, cfg, home, "training", lineage="student-main")
    model = run_training(store, cfg, home, training_manifest(snapshot_id=snap["snapshot_id"], backend="reference",
                                                             mode="full", seed=cfg["training"]["seed"],
                                                             lineage="student-main"))
    val = build_snapshot(store, cfg, home, "validation")
    result = registry.evaluate_candidate(store, cfg, home, model["model_id"], val["snapshot_id"])
    return {"model_id": model["model_id"], "verdict": result["verdict"],
            "failed": [c["check"] for c in result["checks"] if not c["passed"]],
            "candidate_recall": result["candidate"]["overall"]["recall"],
            "approved_recall": result["baseline"]["overall"]["recall"] if result["baseline"] else None}

"""SS-LEARNING-001 Stages 4-5: approvals, review queue, selection, imports, snapshots (synthetic only)."""

from __future__ import annotations

import json
import os
import unittest
from pathlib import Path

from second_sight_learning.analysis.pipeline import analyse_items
from second_sight_learning.dataset.export import export_yolo
from second_sight_learning.dataset.labels import resolve
from second_sight_learning.dataset.snapshot import build_snapshot, load_manifest
from second_sight_learning.governance import approvals as ap
from second_sight_learning.review import queue
from second_sight_learning.review.selection import select
from second_sight_learning.util import EngineError, GovernanceError, sha256_bytes

from tests.test_learning_support import REVIEWER, REVIEWER_2, Env

OWNER = "SSR-PWNR42"


def decisions_for(batch_path: str, reviewer: str, make) -> bytes:
    raw = Path(batch_path).read_bytes()
    batch = json.loads(raw)
    return json.dumps({"schema": "ss-review-decisions-v1", "batch_id": batch["batch_id"],
                       "batch_sha256": sha256_bytes(raw), "reviewer_id": reviewer, "tool": "test",
                       "decisions": [d for d in (make(t) for t in batch["tasks"]) if d]}).encode()


class ApprovalTests(unittest.TestCase):
    def setUp(self) -> None:
        self.env = Env(sessions=4, frames=1)

    def tearDown(self) -> None:
        self.env.close()

    def test_first_registration_is_owner_then_owner_registers_others(self) -> None:
        s = self.env.store
        with self.assertRaises(GovernanceError):
            ap.register_reviewer(s, reviewer_id=REVIEWER, roles=["annotator"], registered_by=OWNER, confirmation="I APPROVE")
        ap.register_reviewer(s, reviewer_id=OWNER, roles=["owner"], registered_by=OWNER, confirmation="I APPROVE")
        ap.register_reviewer(s, reviewer_id=REVIEWER, roles=["annotator"], registered_by=OWNER, confirmation="I APPROVE")
        with self.assertRaises(GovernanceError):  # annotators cannot register people
            ap.register_reviewer(s, reviewer_id=REVIEWER_2, roles=["annotator"], registered_by=REVIEWER,
                                 confirmation="I APPROVE")

    def test_approvals_need_owner_confirmation_reason_and_no_orchestrator(self) -> None:
        s = self.env.store
        ap.register_reviewer(s, reviewer_id=OWNER, roles=["owner"], registered_by=OWNER, confirmation="I APPROVE")
        ok = dict(kind="promote_model", subject="model-1", approver_id=OWNER, reason="beats baseline on all gates")
        with self.assertRaises(GovernanceError):
            ap.record_approval(s, **ok, confirmation="yes")
        with self.assertRaises(GovernanceError):
            ap.record_approval(s, **{**ok, "reason": "ok"}, confirmation="I APPROVE")
        with self.assertRaises(GovernanceError):
            ap.record_approval(s, **{**ok, "kind": "deploy_now"}, confirmation="I APPROVE")
        os.environ[ap.ORCHESTRATOR_ENV] = "1"
        try:
            with self.assertRaises(GovernanceError):
                ap.record_approval(s, **ok, confirmation="I APPROVE")
        finally:
            del os.environ[ap.ORCHESTRATOR_ENV]
        row = ap.record_approval(s, **ok, confirmation="I APPROVE")
        self.assertEqual(ap.require_approval(s, "promote_model", "model-1")["approval_id"], row["approval_id"])
        with self.assertRaises(GovernanceError):
            ap.require_approval(s, "promote_model", "model-2")


class ReviewTests(unittest.TestCase):
    def setUp(self) -> None:
        self.env = Env(sessions=24, frames=3)
        self.env.run_teachers()
        analyse_items(self.env.store, self.env.cfg, self.env.ids("train", "calibration"))
        self.env.register_reviewers()

    def tearDown(self) -> None:
        self.env.close()

    def export(self, limit=10):
        return queue.export_assisted(self.env.store, self.env.cfg, self.env.root, limit)

    def test_selection_is_prioritised_and_diverse(self) -> None:
        chosen = select(self.env.store, self.env.cfg, 30)
        self.assertTrue(chosen)
        priorities = [c["priority"] for c in chosen]
        self.assertEqual(priorities, sorted(priorities, reverse=True))
        from collections import Counter
        sessions = Counter(self.env.store.one("SELECT session_id FROM items WHERE item_id = ?", (c["item_id"],))
                           ["session_id"] for c in chosen)
        self.assertLessEqual(max(sessions.values()), self.env.cfg["selection"]["max_per_session"])
        # near-identical questions (same label, near-duplicate frame, overlapping box) are not repeated
        from second_sight_lab.schema import iou
        from second_sight_learning.data.imagehash import hamming
        phash = {i["item_id"]: i["phash"] for i in self.env.items}
        limit = self.env.cfg["selection"]["near_duplicate_hamming"]
        for i, a in enumerate(chosen):
            for b in chosen[i + 1:]:
                same = (a["hypothesis"]["top_label"] == b["hypothesis"]["top_label"]
                        and hamming(phash[a["item_id"]], phash[b["item_id"]]) <= limit
                        and iou(tuple(a["hypothesis"]["box"]), tuple(b["hypothesis"]["box"])) >= 0.5)
                self.assertFalse(same, (a["task_id"], b["task_id"]))

    def test_every_assisted_action_round_trips_with_provenance(self) -> None:
        batch = self.export(limit=12)
        tasks = json.loads(Path(batch["path"]).read_text())["tasks"]
        self.assertNotIn("score", json.dumps(tasks))
        acts = ["confirm", "correct_class", "adjust_box", "reject", "mark_unknown", "ambiguous", "poor_quality", "skip"]

        def make(t):
            i = tasks.index(t)
            action = acts[i % len(acts)]
            if action == "confirm" and not t["region"]["proposed_label"]:
                action = "mark_unknown"
            d = {"task_id": t["task_id"], "action": action}
            b = t["region"]["box"]
            if action == "correct_class":
                d["label"] = "bowl"
            if action == "adjust_box":
                d["box"] = [b[0], b[1], b[0] + max(5, b[2] - b[0]), b[1] + max(5, b[3] - b[1])]
            if i == 0:
                d["missed"] = [{"label": "keys", "box": [1, 1, 12, 12]}]
            return d

        raw = decisions_for(batch["path"], REVIEWER, make)
        result = queue.import_decisions(self.env.store, raw)
        self.assertFalse(result["duplicate"])
        again = queue.import_decisions(self.env.store, raw)
        self.assertTrue(again["duplicate"])
        labels = self.env.store.all("SELECT * FROM labels WHERE import_id = ?", (result["import_id"],))
        self.assertTrue(labels)
        self.assertTrue(all(l["producer"]["id"] == REVIEWER and l["authority"] == "human_verified" for l in labels))
        kinds = {l["source_kind"] for l in labels}
        self.assertIn("human_missed", kinds)
        self.assertTrue({"human_rejected", "human_corrected"} & kinds)
        skipped = [t for t in tasks if acts[tasks.index(t) % len(acts)] == "skip"]
        for t in skipped:
            self.assertEqual(self.env.store.one("SELECT state FROM review_tasks WHERE task_id = ?",
                                                (t["task_id"],))["state"], "pending")

    def test_imports_fail_closed(self) -> None:
        batch = self.export(limit=3)
        good = lambda t: {"task_id": t["task_id"], "action": "reject"}  # noqa: E731
        raw = json.loads(decisions_for(batch["path"], REVIEWER, good))
        bad_cases = {
            "wrong sha": {**raw, "batch_sha256": "0" * 64},
            "unregistered": {**raw, "reviewer_id": "SSR-ZZZZZ2"},
            "automated": {**raw, "reviewer_id": "SSR-CLAUDE"},
            "extra field": {**raw, "decisions": [{**raw["decisions"][0], "score": 0.9}]},
            "duplicate": {**raw, "decisions": raw["decisions"] * 2},
            "unknown task": {**raw, "decisions": [{"task_id": "task-nope", "action": "reject"}]},
            "bad box": {**raw, "decisions": [{"task_id": raw["decisions"][0]["task_id"], "action": "adjust_box",
                                              "box": [0, 0, 99999, 5]}]},
            "blind field in assisted": {**raw, "decisions": [{**raw["decisions"][0], "exhaustive": True}]},
        }
        for name, doc in bad_cases.items():
            with self.assertRaises((EngineError, GovernanceError), msg=name):
                queue.import_decisions(self.env.store, json.dumps(doc).encode())
        with self.assertRaises(EngineError):
            queue.import_decisions(self.env.store, b"not json")
        self.assertEqual(self.env.store.scalar("SELECT COUNT(*) FROM review_imports"), 0)
        self.assertEqual(self.env.store.scalar("SELECT COUNT(*) FROM labels"), 0)

    def test_second_opinion_disagreement_opens_adjudication(self) -> None:
        batch = self.export(limit=4)
        queue.import_decisions(self.env.store, decisions_for(batch["path"], REVIEWER,
                                                             lambda t: {"task_id": t["task_id"], "action": "reject"}))
        second = queue.export_second_opinion(self.env.store, self.env.root, batch["batch_id"])
        result = queue.import_decisions(self.env.store, decisions_for(
            second["path"], REVIEWER_2, lambda t: {"task_id": t["task_id"], "action": "mark_unknown"}))
        self.assertEqual(result["agreement"]["compared"], 4)
        self.assertEqual(result["agreement"]["adjudications"], 4)
        self.assertEqual(self.env.store.scalar("SELECT COUNT(*) FROM review_tasks WHERE kind = 'adjudicate'"), 4)

    def test_blind_batches_reveal_no_model_output_and_create_ground_truth(self) -> None:
        held = self.env.ids("validation")
        queue.create_blind_tasks(self.env.store, held)
        batch = queue.export_blind(self.env.store, self.env.root, limit=100)
        text = Path(batch["path"]).read_text()
        for leak in ("proposed_label", "region", "score", "teacher"):
            self.assertNotIn(f'"{leak}"', text)
        frames = self.env.frames_by_item

        def make(t):
            objs = [{"label": o.label, "box": list(o.box)} for o in frames[t["item_id"]].objects
                    if o.box[2] - o.box[0] >= 4 and o.box[3] - o.box[1] >= 4]
            return {"task_id": t["task_id"], "action": "annotate", "objects": objs, "exhaustive": True}

        queue.import_decisions(self.env.store, decisions_for(batch["path"], REVIEWER, make))
        rows = self.env.store.all("SELECT authority FROM labels WHERE item_id IN (%s)" % ",".join("?" * len(held)), held)
        self.assertTrue(rows)
        self.assertEqual({r["authority"] for r in rows}, {"human_blind"})


class SnapshotTests(unittest.TestCase):
    def setUp(self) -> None:
        self.env = Env(sessions=24, frames=3)

    def tearDown(self) -> None:
        self.env.close()

    def test_training_snapshot_admits_only_exhaustive_train_images_and_is_reproducible(self) -> None:
        train = self.env.ids("train")
        self.env.annotate(train[:6])
        self.env.annotate(train[6:9], exhaustive=False)
        snap = build_snapshot(self.env.store, self.env.cfg, self.env.root, "training")
        ids = {it["item_id"] for it in snap["items"]}
        self.assertTrue(ids <= set(train[:6]))
        self.assertGreater(snap["exclusions"]["incomplete_annotation"], 0)
        again = build_snapshot(self.env.store, self.env.cfg, self.env.root, "training")
        self.assertEqual(again["snapshot_id"], snap["snapshot_id"])
        self.assertTrue(again["reused"])
        self.assertEqual(load_manifest(self.env.store, snap["snapshot_id"])["items"], snap["items"])

    def test_near_duplicate_cluster_cap(self) -> None:
        import numpy as np
        from second_sight_learning.data.imagehash import load_gray
        first = self.env.items[[i["role"] for i in self.env.items].index("train")]
        gray = load_gray(Path(first["path"]))
        copies = []
        for k in range(4):  # four near-identical copies of one view, same session
            path = self.env.root / "dups" / f"d{k}.npy"
            path.parent.mkdir(exist_ok=True)
            np.save(path, np.clip(gray + 0.002 * (k + 1), 0, 1))
            copies.append(self.env.ingestor.ingest(source_id="syn", path=path, session_id=first["session_id"]))
        ids = [first["item_id"]] + [c["item_id"] for c in copies]
        self.env.frames_by_item.update({c["item_id"]: self.env.frames_by_item[first["item_id"]] for c in copies})
        self.env.annotate(ids)
        snap = build_snapshot(self.env.store, self.env.cfg, self.env.root, "training")
        admitted = [it for it in snap["items"] if it["item_id"] in ids]
        self.assertEqual(len(admitted), self.env.cfg["training"]["max_per_cluster"])
        self.assertEqual(snap["exclusions"].get("near_duplicate_cluster_cap", 0), len(ids) - len(admitted))

    def test_evaluation_snapshots_need_blind_exhaustive_labels_and_sealed_needs_access(self) -> None:
        val = self.env.ids("validation")
        self.env.annotate(val)
        snap = build_snapshot(self.env.store, self.env.cfg, self.env.root, "validation")
        self.assertEqual(len(snap["items"]), len(val))
        self.assertEqual(set(snap["source_counts"]), {"human_blind"})
        with self.assertRaises(GovernanceError):
            build_snapshot(self.env.store, self.env.cfg, self.env.root, "sealed")

    def test_manifest_tampering_detected(self) -> None:
        self.env.annotate(self.env.ids("train")[:3])
        snap = build_snapshot(self.env.store, self.env.cfg, self.env.root, "training")
        Path(snap["path"]).write_text(Path(snap["path"]).read_text().replace("cup", "cap"))
        with self.assertRaises(EngineError):
            load_manifest(self.env.store, snap["snapshot_id"])

    def test_yolo_export(self) -> None:
        self.env.annotate(self.env.ids("train")[:6])
        snap = build_snapshot(self.env.store, self.env.cfg, self.env.root, "training")
        info = export_yolo(snap, self.env.root / "yolo", seed=1)
        self.assertEqual(info["images"], len(snap["items"]))
        label_file = next((self.env.root / "yolo" / "labels").glob("*.txt"))
        cls, cx, cy, w, h = label_file.read_text().splitlines()[0].split()
        self.assertTrue(all(0 < float(v) <= 1 for v in (cx, cy, w, h)))

    def test_human_labels_resolve_over_pseudo(self) -> None:
        item = self.env.ids("train")[0]
        self.env.annotate([item])
        self.assertTrue(all(o["authority"] == "human_blind" for o in resolve(self.env.store, [item])[item]["objects"]))


if __name__ == "__main__":
    unittest.main()

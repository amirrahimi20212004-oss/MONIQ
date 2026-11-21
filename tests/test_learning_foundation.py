"""SS-LEARNING-001 foundation: configuration, store guarantees, protected guard, provenance rules."""

from __future__ import annotations

import sqlite3
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from second_sight_learning import config as cfgmod
from second_sight_learning import provenance as pv
from second_sight_learning.protected import ProtectedGuard
from second_sight_learning.store import Store, new_id
from second_sight_learning.util import Clock, EngineError, GovernanceError, ProtectedDataViolation

T0 = datetime(2026, 11, 21, 12, 0, tzinfo=timezone.utc)


def make_store(tmp: Path) -> Store:
    return Store(tmp / "engine.sqlite", clock=Clock(T0))


def add_item(store: Store, role: str, item_id: str = None) -> str:
    item_id = item_id or new_id("item")
    if not store.one("SELECT source_id FROM sources WHERE source_id = 'src'"):
        store.insert("sources", {"source_id": "src", "kind": "synthetic", "title": "t", "licence": "generated",
                                 "privacy": "none", "register_name": None, "approval_id": None, "details": {},
                                 "created_utc": store.clock.iso()})
    store.insert("items", {"item_id": item_id, "source_id": "src", "path": f"/x/{item_id}.png", "sha256": item_id * 2,
                           "phash": None, "session_id": "s1", "sequence_id": None, "frame_index": None,
                           "timestamp": None, "width": 10, "height": 10, "role": role, "environment": {},
                           "quality": {}, "ingested_utc": store.clock.iso()})
    return item_id


def label_row(item_id: str, authority: str) -> dict:
    return {"label_id": new_id("lab"), "item_id": item_id, "authority": authority, "source_kind": "test",
            "label": "cup", "box": [0, 0, 5, 5], "flags": {}, "producer": {}, "supersedes": None, "retracted": 0,
            "task_id": None, "decision_id": None, "import_id": None, "record_sha256": "0" * 64,
            "created_utc": "2026-11-21T12:00:00Z"}


class ConfigTests(unittest.TestCase):
    def test_defaults_valid_and_marked_experimental(self) -> None:
        cfg = cfgmod.load_config()
        self.assertTrue(cfg["experimental"])
        self.assertEqual(len(cfgmod.config_sha256(cfg)), 64)

    def test_unknown_key_and_bad_values_refused(self) -> None:
        with self.assertRaises(EngineError):
            cfgmod.load_config(override={"nonsense": 1})
        with self.assertRaises(EngineError):
            cfgmod.load_config(override={"training": {"pseudo_weight": 1.0}})  # pseudo may never equal human
        with self.assertRaises(EngineError):
            cfgmod.load_config(override={"orchestrator": {"max_attempts": 0}})
        with self.assertRaises(EngineError):
            cfgmod.load_config(override={"split": {"fractions": {"sealed": 0.5, "validation": 0.3, "calibration": 0.3}}})

    def test_safety_critical_changes_detected(self) -> None:
        a = cfgmod.load_config()
        b = cfgmod.load_config(override={"decision": {"high_min_calibrated": 0.8}})
        c = cfgmod.load_config(override={"selection": {"batch_size": 10}})
        self.assertEqual(cfgmod.safety_critical_changes(a, b), ["decision"])
        self.assertEqual(cfgmod.safety_critical_changes(a, c), [])


class StoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.store = make_store(Path(self.tmp.name))

    def tearDown(self) -> None:
        self.store.close()
        self.tmp.cleanup()

    def test_append_only_tables_refuse_update_and_delete(self) -> None:
        item = add_item(self.store, "train")
        row = self.store.insert("labels", label_row(item, "human_verified"))
        with self.assertRaisesRegex(sqlite3.DatabaseError, "append-only"):
            self.store.conn.execute("UPDATE labels SET label = 'bowl' WHERE label_id = ?", (row["label_id"],))
        with self.assertRaisesRegex(sqlite3.DatabaseError, "append-only"):
            self.store.conn.execute("DELETE FROM labels")
        with self.assertRaisesRegex(sqlite3.DatabaseError, "append-only"):
            self.store.conn.execute("UPDATE items SET role = 'train'")

    def test_teachers_never_run_on_validation_or_sealed(self) -> None:
        self.store.insert("teacher_runs", {"run_id": "r1", "teacher_id": "t", "teacher_version": "1", "family": "f",
                                           "config_sha256": "c", "weights_sha256": None, "details": {},
                                           "created_utc": self.store.clock.iso()})
        for role in ("validation", "sealed"):
            item = add_item(self.store, role)
            with self.assertRaisesRegex(sqlite3.DatabaseError, "never run on validation or sealed"):
                self.store.insert("proposals", {"proposal_id": new_id("p"), "item_id": item, "run_id": "r1",
                                                "teacher_id": "t", "teacher_version": "1", "family": "f",
                                                "label": "cup", "box": [0, 0, 1, 1], "mask": None, "raw_score": 0.9,
                                                "inference_utc": "x", "config_sha256": "c", "provenance": {}})

    def test_evaluation_items_accept_only_blind_human_labels(self) -> None:
        for role in ("validation", "sealed"):
            item = add_item(self.store, role)
            for authority in ("pseudo", "human_verified", "synthetic"):
                with self.assertRaises(sqlite3.DatabaseError):
                    self.store.insert("labels", label_row(item, authority))
            self.store.insert("labels", label_row(item, "human_blind"))

    def test_pseudo_labels_only_on_train_items(self) -> None:
        cal = add_item(self.store, "calibration")
        with self.assertRaisesRegex(sqlite3.DatabaseError, "only on train"):
            self.store.insert("labels", label_row(cal, "pseudo"))
        self.store.insert("labels", label_row(add_item(self.store, "train"), "pseudo"))

    def test_review_of_evaluation_items_must_be_blind(self) -> None:
        item = add_item(self.store, "sealed")
        row = {"task_id": new_id("task"), "item_id": item, "hyp_id": None, "kind": "annotate", "mode": "assisted",
               "priority": 1.0, "priority_terms": {}, "state": "pending", "batch_id": None,
               "created_utc": "x", "updated_utc": "x"}
        with self.assertRaisesRegex(sqlite3.DatabaseError, "must be blind"):
            self.store.insert("review_tasks", row)
        self.store.insert("review_tasks", {**row, "mode": "blind"})

    def test_transaction_rolls_back_on_error(self) -> None:
        with self.assertRaises(RuntimeError):
            with self.store.tx():
                add_item(self.store, "train", "item-rollback")
                raise RuntimeError("boom")
        self.assertIsNone(self.store.one("SELECT * FROM items WHERE item_id = 'item-rollback'"))

    def test_reopen_checks_schema_version(self) -> None:
        path = self.store.path
        self.store.close()
        again = Store(path)
        self.assertEqual(again.meta_get("schema_version"), "1")
        again.close()
        self.store = Store(path)


class ProtectedGuardTests(unittest.TestCase):
    def test_protected_datasets_refused_by_name_and_alias(self) -> None:
        guard = ProtectedGuard()
        for name in ("coco_val2017", "COCO-val2017", "coco_test2017", "LVIS v1 val", "p2_test", "x4_holdout",
                     "p2b_pilot_selection", "ss_d1_holdout", "my_coco_val2017_copy"):
            with self.assertRaises(ProtectedDataViolation, msg=name):
                guard.check_dataset(name)
        guard.check_dataset("owner_kitchen_2026_12")  # ordinary approved sources pass

    def test_protected_paths_and_coco_names_refused(self) -> None:
        guard = ProtectedGuard()
        for path in ("~/Second-Sight-data/coco/val2017/000000000139.jpg", "/data/test2017/x.jpg",
                     "/repo/research_evidence/ss-perception-002/p2a-v1/a.jpg", "/repo/lab_cache/x4/c.npz",
                     "/tmp/p2b-pilot/workspace/img.png", "/data/x4_holdout/a.png", "/any/000000123456.jpg"):
            with self.assertRaises(ProtectedDataViolation, msg=path):
                guard.check_path(Path(path))
        guard.check_path(Path("/home/owner/Second-Sight-data/learning/sessions/S11/f0001.png"))
        guard.check_path(Path("/any/000000123456.jpg"), allow_coco_file_names=True)

    def test_sha256_deny_lists_loaded_from_home(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "protected"
            folder.mkdir()
            digest = "ab" * 32
            (folder / "owner.sha256").write_text(f"{digest}  image.jpg\n# comment\n")
            guard = ProtectedGuard.from_home(Path(tmp))
            with self.assertRaises(ProtectedDataViolation):
                guard.check_sha256(digest.upper())
            guard.check_sha256("cd" * 32)
            self.assertEqual(guard.deny_lists, ["owner.sha256"])


class ProvenanceTests(unittest.TestCase):
    def test_reviewer_ids_must_be_human_pseudonyms(self) -> None:
        pv.require_valid_reviewer_id("SSR-K7M4QR")
        for bad in ("SSR-CLAUDE", "SSR-XXXXXX", "SSR-AAAAAA", "alice@example.com", "P2B-K7M4QR", "SSR-K7M4Q0"):
            with self.assertRaises(GovernanceError, msg=bad):
                pv.require_valid_reviewer_id(bad)

    def test_models_cannot_verify(self) -> None:
        with self.assertRaises(GovernanceError):
            pv.require_human_verifier(pv.Producer("model", "yolo11n", "8.4.192"))
        pv.require_human_verifier(pv.Producer("human", "SSR-K7M4QR"))

    def test_uses_by_authority(self) -> None:
        pv.require_use("human_blind", "evaluation")
        pv.require_use("human_verified", "calibration")
        for authority, use in (("pseudo", "calibration"), ("pseudo", "evaluation"), ("human_verified", "evaluation"),
                               ("proposal", "train"), ("synthetic", "calibration")):
            with self.assertRaises(GovernanceError, msg=(authority, use)):
                pv.require_use(authority, use)

    def test_authority_rises_only_through_humans(self) -> None:
        pv.require_supersede_allowed("pseudo", "human_verified")
        pv.require_supersede_allowed("human_verified", "human_blind")
        with self.assertRaises(GovernanceError):
            pv.require_supersede_allowed("human_verified", "pseudo")
        with self.assertRaises(GovernanceError):
            pv.require_supersede_allowed("pseudo", "proposal")

    def test_no_recursive_ground_truth(self) -> None:
        pv.require_independent_pseudo_source({"teacher-ensemble"}, "student-A")
        with self.assertRaises(GovernanceError):
            pv.require_independent_pseudo_source({"student-A", "teacher-ensemble"}, "student-A")


if __name__ == "__main__":
    unittest.main()

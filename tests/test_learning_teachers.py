"""SS-LEARNING-001 Stage 2: ingestion and the teacher interface (synthetic fixtures only)."""

from __future__ import annotations

import socket
import sys
import tempfile
import types
import unittest
from pathlib import Path

import numpy as np

from second_sight_learning.data.imagehash import dhash, hamming, load_gray
from second_sight_learning.data.ingest import role_for
from second_sight_learning.teachers.base import RawPrediction, TeacherSpec, image_refs, run_teacher
from second_sight_learning.teachers.catalogue import CATALOGUE, loadable
from second_sight_learning.teachers.guards import NetworkBlocked, no_network, verify_weights
from second_sight_learning.teachers.synthetic import SyntheticWorld, default_teachers
from second_sight_learning.teachers.ultralytics_teacher import UltralyticsTeacher
from second_sight_learning.util import EngineError, GovernanceError, ProtectedDataViolation

from tests.test_learning_support import Env


class IngestTests(unittest.TestCase):
    def setUp(self) -> None:
        self.env = Env()

    def tearDown(self) -> None:
        self.env.close()

    def test_roles_follow_sessions_never_frames(self) -> None:
        by_session = {}
        for item in self.env.items:
            by_session.setdefault(item["session_id"], set()).add(item["role"])
        self.assertTrue(all(len(roles) == 1 for roles in by_session.values()), by_session)
        self.assertGreater(len({r for roles in by_session.values() for r in roles}), 1)

    def test_role_assignment_is_deterministic(self) -> None:
        fr = self.env.cfg["split"]["fractions"]
        self.assertEqual(role_for("syn:S00-001", "salt", fr), role_for("syn:S00-001", "salt", fr))

    def test_ingest_is_idempotent_by_sha256(self) -> None:
        frame = self.env.world.frames[0]
        again = self.env.ingestor.ingest(source_id="syn", path=frame.path, session_id="other-session")
        self.assertEqual(again["item_id"], self.env.items[0]["item_id"])
        self.assertEqual(self.env.store.scalar("SELECT COUNT(*) FROM items"), len(self.env.items))

    def test_near_duplicate_inherits_the_earliest_role(self) -> None:
        frame = self.env.world.frames[0]
        gray = load_gray(frame.path)
        copy_path = self.env.root / "copies" / "near_dup.npy"
        copy_path.parent.mkdir()
        np.save(copy_path, np.clip(gray + 0.004, 0, 1))
        self.assertLessEqual(hamming(dhash(gray), dhash(load_gray(copy_path))), 6)
        for session in ("dup-a", "dup-b", "dup-c", "dup-d", "dup-e"):
            if role_for(f"syn:{session}", self.env.cfg["split"]["salt"], self.env.cfg["split"]["fractions"]) \
                    != self.env.items[0]["role"]:
                break
        row = self.env.ingestor.ingest(source_id="syn", path=copy_path, session_id=session)
        self.assertEqual(row["role"], self.env.items[0]["role"])
        self.assertTrue(row["environment"]["role_reason"].startswith("near_duplicate_of:"))

    def test_quality_tags_mark_low_light(self) -> None:
        dark = [i for i, fr in zip(self.env.items, self.env.world.frames) if fr.lighting == "low_light"]
        if dark:
            self.assertIn("low_light", dark[0]["environment"]["quality_tags"])

    def test_non_synthetic_source_needs_approval(self) -> None:
        with self.assertRaises(GovernanceError):
            self.env.ingestor.register_source(source_id="kitchen-2026-12", kind="local_recording", title="t",
                                              licence="private", privacy="home")

    def test_protected_sources_and_paths_refused(self) -> None:
        with self.assertRaises(ProtectedDataViolation):
            self.env.ingestor.register_source(source_id="coco_val2017", kind="synthetic", title="t",
                                              licence="x", privacy="x")
        bad = self.env.root / "val2017" / "a.npy"
        bad.parent.mkdir()
        np.save(bad, np.zeros((8, 8)))
        with self.assertRaises(ProtectedDataViolation):
            self.env.ingestor.ingest(source_id="syn", path=bad, session_id="x")
        self.assertEqual(self.env.store.scalar("SELECT COUNT(*) FROM items WHERE path LIKE '%val2017%'"), 0)

    def test_sealed_source_puts_everything_in_sealed(self) -> None:
        self.env.ingestor.register_source(source_id="syn-sealed", kind="synthetic", title="t", licence="generated",
                                          privacy="none", sealed=True)
        world = SyntheticWorld(self.env.root / "w2", seed=7, sessions=3, frames=1, prefix="Z").render()
        rows = [self.env.ingestor.ingest(source_id="syn-sealed", path=f.path, session_id=f.session_id)
                for f in world.frames]
        self.assertTrue(all(r["role"] == "sealed" or r["environment"]["role_reason"].startswith("near_duplicate")
                            for r in rows))


class TeacherRunTests(unittest.TestCase):
    def setUp(self) -> None:
        self.env = Env()
        self.teachers = default_teachers(self.env.world)

    def tearDown(self) -> None:
        self.env.close()

    def eligible(self) -> list[str]:
        return [i["item_id"] for i in self.env.items if i["role"] in ("train", "calibration")]

    def test_proposals_carry_full_provenance(self) -> None:
        result = run_teacher(self.env.store, self.teachers[0], image_refs(self.env.store, self.eligible()))
        self.assertGreater(result["proposals"], 0)
        row = self.env.store.one("SELECT * FROM proposals LIMIT 1")
        for key in ("item_id", "teacher_id", "teacher_version", "family", "label", "box", "raw_score",
                    "inference_utc", "config_sha256", "provenance", "run_id"):
            self.assertIsNotNone(row[key], key)
        self.assertEqual(set(row["provenance"]) >= {"image_sha256", "software", "task"}, True)

    def test_agnostic_teacher_stores_no_labels(self) -> None:
        run_teacher(self.env.store, self.teachers[3], image_refs(self.env.store, self.eligible()))
        labels = {r["label"] for r in self.env.store.all("SELECT label FROM proposals WHERE teacher_id='syn-agnostic'")}
        self.assertEqual(labels, {None})

    def test_teachers_refused_on_validation_and_sealed(self) -> None:
        held = [i["item_id"] for i in self.env.items if i["role"] in ("validation", "sealed")]
        self.assertTrue(held)
        with self.assertRaises(GovernanceError):
            run_teacher(self.env.store, self.teachers[0], image_refs(self.env.store, held[:1]))
        self.assertEqual(self.env.store.scalar("SELECT COUNT(*) FROM teacher_runs"), 0)

    def test_students_are_never_teachers(self) -> None:
        student = types.SimpleNamespace(spec=TeacherSpec("student-1", "1", "student", "detect", "AGPL-3.0",
                                                         lineage="lineage-A"))
        with self.assertRaises(GovernanceError):
            run_teacher(self.env.store, student, image_refs(self.env.store, self.eligible()[:1]))

    def test_malformed_outputs_refused_and_nothing_recorded(self) -> None:
        spec = TeacherSpec("bad", "1", "f", "detect", "x", vocabulary=("cup",))
        for raw in (RawPrediction("cup", (0, 0, 5, 5), 1.5), RawPrediction("chair", (0, 0, 5, 5), 0.5),
                    RawPrediction("cup", (5, 5, 1, 1), 0.5), RawPrediction(None, (0, 0, 5, 5), 0.5)):
            teacher = types.SimpleNamespace(spec=spec, predict=lambda image, raw=raw: [raw])
            with self.assertRaises(EngineError, msg=raw):
                run_teacher(self.env.store, teacher, image_refs(self.env.store, self.eligible()[:1]))
        self.assertEqual(self.env.store.scalar("SELECT COUNT(*) FROM proposals"), 0)

    def test_adding_a_teacher_needs_no_pipeline_change(self) -> None:
        class Constant:
            spec = TeacherSpec("constant", "1", "constant-family", "detect", "x", vocabulary=None)

            def predict(self, image):
                return [RawPrediction("anything", (1, 1, 6, 6), 0.4)]

        result = run_teacher(self.env.store, Constant(), image_refs(self.env.store, self.eligible()[:2]))
        self.assertEqual(result["proposals"], 2)


class GuardAndAdapterTests(unittest.TestCase):
    def test_network_is_blocked(self) -> None:
        with no_network():
            with self.assertRaises(NetworkBlocked):
                socket.create_connection(("example.com", 80), timeout=1)
            with self.assertRaises(NetworkBlocked):
                socket.getaddrinfo("example.com", 80)

    def test_weights_need_pinned_digest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "w.pt"
            path.write_bytes(b"weights")
            with self.assertRaises(GovernanceError):
                verify_weights(path, {"name": "w.pt", "bytes": None, "sha256": None})
            with self.assertRaises(EngineError):
                verify_weights(path, {"name": "w.pt", "bytes": 7, "sha256": "0" * 64})
            import hashlib
            good = {"name": "w.pt", "bytes": 7, "sha256": hashlib.sha256(b"weights").hexdigest()}
            self.assertEqual(verify_weights(path, good), good["sha256"])

    def test_catalogue_loadable_entries_are_pinned(self) -> None:
        specs = loadable()
        self.assertIn("yolo11n-coco", specs)
        for spec in specs.values():
            self.assertEqual(len(spec.weights["sha256"]), 64)
            self.assertGreater(spec.weights["bytes"], 0)
        self.assertEqual(CATALOGUE["clip-verifier"]["recommendation"], "not a correctness teacher")

    def test_ultralytics_adapter_converts_and_stays_offline(self) -> None:
        import hashlib
        calls = {}

        class FakeBoxes:
            xyxy = np.array([[1.0, 2.0, 30.0, 40.0], [5.0, 5.0, 5.0, 9.0]])
            conf = np.array([0.91, 0.4])
            cls = np.array([41, 56])

        class FakeResult:
            names = {41: "cup", 56: "chair"}
            boxes = FakeBoxes()
            masks = None

        class FakeYOLO:
            task = "detect"

            def __init__(self, path):
                calls["path"] = path
                with self_test.assertRaises(NetworkBlocked):
                    socket.getaddrinfo("example.com", 80)

            def predict(self, **kwargs):
                calls["kwargs"] = kwargs
                return [FakeResult()]

        self_test = self
        fake = types.ModuleType("ultralytics")
        fake.YOLO = FakeYOLO
        sys.modules["ultralytics"] = fake
        try:
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "fake.pt"
                path.write_bytes(b"fake weights")
                spec = TeacherSpec("fake", "1", "ultralytics-coco", "detect", "AGPL-3.0", vocabulary=("cup", "chair"),
                                   weights={"name": "fake.pt", "bytes": 12,
                                            "sha256": hashlib.sha256(b"fake weights").hexdigest()},
                                   config={"imgsz": 640, "conf": 0.05})
                teacher = UltralyticsTeacher(spec, path)
                teacher.load()
                from second_sight_learning.teachers.base import ImageRef
                preds = teacher.predict(ImageRef("i", str(path), "s", 64, 64))
        finally:
            del sys.modules["ultralytics"]
        self.assertEqual([p.label for p in preds], ["cup", "chair"])
        self.assertEqual(calls["kwargs"]["device"], "cpu")
        self.assertEqual(calls["kwargs"]["imgsz"], 640)

    def test_adapter_refuses_wrong_digest_before_import(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "x.pt"
            path.write_bytes(b"tampered")
            spec = TeacherSpec("x", "1", "f", "detect", "x", weights={"name": "x.pt", "bytes": 8, "sha256": "1" * 64})
            with self.assertRaises(EngineError):
                UltralyticsTeacher(spec, path).load()


if __name__ == "__main__":
    unittest.main()

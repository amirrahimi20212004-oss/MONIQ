"""Shared SYNTHETIC fixtures for the SS-LEARNING-001 tests (no test cases here).

The simulated annotator labels from the synthetic world's ground truth. It
stands in for a registered human only inside tests; nothing here is evidence
of real-world performance.
"""

from __future__ import annotations

import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from second_sight_learning import provenance as pv
from second_sight_learning.config import load_config
from second_sight_learning.data.ingest import Ingestor
from second_sight_learning.dataset.labels import add_label
from second_sight_learning.protected import ProtectedGuard
from second_sight_learning.store import Store, new_id
from second_sight_learning.teachers.base import image_refs, run_teacher
from second_sight_learning.teachers.synthetic import SyntheticWorld, default_teachers
from second_sight_learning.util import Clock

T0 = datetime(2026, 11, 21, 12, 0, tzinfo=timezone.utc)
REVIEWER = "SSR-K7M4QR"
REVIEWER_2 = "SSR-W9T3HC"


class Env:
    """Temporary engine home with a rendered synthetic world, ingested."""

    def __init__(self, sessions: int = 16, frames: int = 3, seed: int = 0, override: Optional[dict] = None) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.cfg = load_config(override=override)
        self.store = Store(self.root / "engine.sqlite", clock=Clock(T0))
        self.ingestor = Ingestor(self.store, ProtectedGuard(), self.cfg)
        self.world = SyntheticWorld(self.root / "world", seed=seed, sessions=sessions, frames=frames).render()
        self.ingestor.register_source(source_id="syn", kind="synthetic", title="synthetic world", licence="generated",
                                      privacy="none")
        self.items = [self.ingestor.ingest(source_id="syn", path=fr.path, session_id=fr.session_id,
                                           frame_index=fr.frame_index,
                                           environment={"room": fr.environment, "lighting": fr.lighting})
                      for fr in self.world.frames]
        self.frames_by_item = {i["item_id"]: fr for i, fr in zip(self.items, self.world.frames)}
        self.teachers = default_teachers(self.world)

    def ids(self, *roles: str) -> list:
        return [i["item_id"] for i in self.items if i["role"] in roles]

    def run_teachers(self, roles: tuple = ("train", "calibration")) -> None:
        refs = image_refs(self.store, self.ids(*roles))
        for teacher in self.teachers:
            run_teacher(self.store, teacher, refs)

    def register_reviewers(self) -> None:
        for rid in (REVIEWER, REVIEWER_2):
            if not self.store.one("SELECT 1 FROM reviewers WHERE reviewer_id = ?", (rid,)):
                self.store.insert("reviewers", {"reviewer_id": rid, "kind": "human", "roles": ["annotator"],
                                                "registered_by": "owner", "created_utc": self.store.clock.iso()})

    def annotate(self, item_ids: list, authority: str = "human_blind", reviewer: str = REVIEWER,
                 exhaustive: bool = True) -> int:
        """Simulated exhaustive annotation from synthetic ground truth."""
        self.register_reviewers()
        producer = pv.Producer("human", reviewer)
        n = 0
        for item_id in item_ids:
            frame = self.frames_by_item[item_id]
            for obj in frame.objects:
                add_label(self.store, item_id=item_id, authority=authority,
                          source_kind="human_blind" if authority == "human_blind" else "human_missed",
                          label=obj.label, box=list(obj.box), producer=producer,
                          flags={"occluded": obj.occluded})
                n += 1
            if exhaustive:
                self.store.insert("image_flags", {"flag_id": new_id("flag"), "item_id": item_id, "kind": "exhaustive",
                                                  "reviewer_id": reviewer, "task_id": None, "import_id": None,
                                                  "created_utc": self.store.clock.iso()})
        return n

    def approve(self, kind: str, subject: str, approver: str = "SSR-PWNR42") -> str:
        approval_id = new_id("appr")
        self.store.insert("approvals", {"approval_id": approval_id, "kind": kind, "subject": subject,
                                        "approver_id": approver, "reason": "test approval", "details": {},
                                        "created_utc": self.store.clock.iso()})
        return approval_id

    def close(self) -> None:
        self.store.close()
        self.tmp.cleanup()

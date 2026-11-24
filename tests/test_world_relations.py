"""SS-SPATIAL-001 (C): image-frame spatial relationships, only where supported (synthetic)."""

from __future__ import annotations

import unittest

from second_sight_world import CoordinateFrameError, FrameSize, ImageBox, RelationConfig
from second_sight_world.relations import pair_relations

from tests.world_support import det, perception, run

SIZE = FrameSize(640, 480)
CFG = RelationConfig()


def kinds(a, b):
    return {r.kind for r in pair_relations("a", ImageBox(*a, SIZE), "b", ImageBox(*b, SIZE), CFG)}


class PairTests(unittest.TestCase):
    def test_left_right(self) -> None:
        self.assertEqual(kinds((10, 100, 60, 150), (300, 100, 350, 150)), {"left_of"})
        self.assertEqual(kinds((300, 100, 350, 150), (10, 100, 60, 150)), {"right_of"})

    def test_above_below_use_image_y_down(self) -> None:
        self.assertEqual(kinds((100, 10, 150, 60), (100, 300, 150, 350)), {"above"})
        self.assertEqual(kinds((100, 300, 150, 350), (100, 10, 150, 60)), {"below"})

    def test_diagonal_gives_both_axes(self) -> None:
        self.assertEqual(kinds((10, 10, 60, 60), (300, 300, 350, 350)), {"left_of", "above"})

    def test_overlap_and_containment(self) -> None:
        self.assertEqual(kinds((100, 100, 200, 200), (150, 150, 250, 250)), {"overlapping"})
        self.assertEqual(kinds((120, 120, 140, 140), (100, 100, 200, 200)), {"overlapping", "contained_in"})
        rel = pair_relations("a", ImageBox(100, 100, 200, 200, SIZE), "b", ImageBox(150, 150, 250, 250, SIZE), CFG)
        self.assertAlmostEqual(dict(rel[0].evidence)["iou"], 2500 / 17500, places=6)

    def test_adjacent_only_when_close_and_aligned(self) -> None:
        self.assertEqual(kinds((100, 100, 200, 200), (210, 120, 300, 180)), {"left_of", "adjacent_to"})
        self.assertEqual(kinds((100, 100, 200, 200), (260, 120, 350, 180)), {"left_of"})  # gap too large
        self.assertNotIn("adjacent_to", kinds((100, 100, 200, 200), (205, 300, 300, 380)))  # not aligned

    def test_comparing_boxes_from_different_frames_is_refused(self) -> None:
        with self.assertRaises(CoordinateFrameError):
            pair_relations("a", ImageBox(1, 1, 5, 5, SIZE), "b", ImageBox(1, 1, 5, 5, FrameSize(1280, 960)), CFG)


class SnapshotRelationTests(unittest.TestCase):
    def test_between_and_depth_relations_unassessed(self) -> None:
        snap = run(perception(), [[det(80, tid=1), det(320, tid=2, label="cup"), det(560, tid=3, label="bag")]] * 4)[-1]
        between = [r for r in snap.relations if r.kind == "between"]
        self.assertEqual([(r.subject_id, r.object_id, r.third_id) for r in between], [("bt:2", "bt:1", "bt:3")])
        unassessed = dict(snap.unassessed_relations)
        for kind in ("in_front_of", "behind", "inside", "near", "far"):
            self.assertIn(kind, unassessed)
            self.assertIn("requires depth", unassessed[kind])
        self.assertTrue(all(r.frame == "image" for r in snap.relations))

    def test_single_object_has_no_relations(self) -> None:
        snap = run(perception(), [[det(320)]] * 4)[-1]
        self.assertEqual(snap.relations, ())
        self.assertEqual(snap.unassessed_relations, ())

    def test_lost_objects_are_not_related_to_current_ones(self) -> None:
        frames = [[det(100, tid=1), det(500, tid=2)]] * 4 + [[det(500, tid=2)]] * 5  # LOST needs 2 frames AND 0.4 s
        snap = run(perception(), frames)[-1]
        self.assertEqual(snap.object("bt:1").lifecycle, "lost")
        self.assertEqual(snap.relations, ())
        self.assertIn("*", dict(snap.unassessed_relations))

    def test_between_skipped_and_reported_for_large_scenes(self) -> None:
        dets = [det(25 + 45 * k, tid=k, w=30, h=30) for k in range(14)]
        snap = run(perception(), [dets] * 4)[-1]
        self.assertFalse(any(r.kind == "between" for r in snap.relations))
        self.assertIn("between", dict(snap.unassessed_relations))

    def test_relations_are_deterministically_ordered(self) -> None:
        a = run(perception(), [[det(80, tid=1), det(320, tid=2), det(560, tid=3)]] * 4)[-1]
        b = run(perception(), [[det(560, tid=3), det(80, tid=1), det(320, tid=2)]] * 4)[-1]
        self.assertEqual([r.as_dict() for r in a.relations], [r.as_dict() for r in b.relations])


if __name__ == "__main__":
    unittest.main()

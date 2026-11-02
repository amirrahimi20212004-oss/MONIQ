"""SS-003A: our scorers against independent reference implementations.

Detection vs pycocotools 2.0.11; tracking vs TrackEval 1.3.0 (MOTChallenge
pipeline). Skipped when the pinned lab packages are not installed.
"""

from __future__ import annotations

import importlib.util
import random
import unittest

from second_sight_lab import fixtures
from second_sight_lab.detection import evaluate_detection
from second_sight_lab.schema import Frame, GroundTruth as G, Prediction as P
from second_sight_lab.tracking import evaluate_tracking

HAVE_REFS = all(importlib.util.find_spec(m) for m in ("pycocotools", "trackeval", "scipy"))
TOL = 1e-12


def det_frames(*frames):
    """frames: (gts, preds); gts (label, box[, ignore]); preds (label, box, score)."""
    out = []
    for i, (gts, preds) in enumerate(frames):
        out.append(Frame(f"f{i}", tuple(G(g[0], g[1], ignore=len(g) > 2 and g[2]) for g in gts),
                         tuple(P(*p) for p in preds)))
    return out


A, B = (0, 0, 10, 10), (20, 0, 30, 10)


@unittest.skipUnless(HAVE_REFS, "needs requirements-lab.txt")
class DetectionReferenceTests(unittest.TestCase):
    def assert_same(self, frames, **ref_kwargs):
        from second_sight_lab.reference import coco_reference
        ours = evaluate_detection(frames, operating_threshold=0.5)
        ref = coco_reference(frames, **ref_kwargs)["all"]
        for label, c in ours["per_class"].items():
            rc = ref["per_class"].get(label, {"ap50": None, "ap50_95": None})
            for key in ("ap50", "ap50_95"):
                with self.subTest(label=label, key=key):
                    if c[key] is None or rc[key] is None:
                        self.assertEqual(c[key], rc[key])
                    else:
                        self.assertAlmostEqual(c[key], rc[key], delta=TOL)
        for key in ("map50", "map50_95"):
            if ours["summary"][key] is None:
                self.assertIsNone(ref[key])
            else:
                self.assertAlmostEqual(ours["summary"][key], ref[key], delta=TOL)
        return ours, ref

    def test_toy_detection_fixture(self) -> None:
        self.assert_same(fixtures.TOY_DETECTION_V1)

    def test_ap50_and_ap50_95_partial_localisation(self) -> None:
        # IoU 0.8 and 0.6 predictions: AP falls off across the 0.5:0.95 range.
        self.assert_same(det_frames(([("cup", A), ("cup", B)],
                                     [("cup", (0, 0, 10, 8), 0.9), ("cup", (20, 0, 30, 6), 0.8)])))

    def test_confidence_ordering(self) -> None:
        for fp_score in (0.95, 0.5):  # false positive ranked above / below the hit
            self.assert_same(det_frames(([("cup", A)], [("cup", A, 0.7), ("cup", B, fp_score)])))

    def test_duplicate_predictions(self) -> None:
        ours, _ = self.assert_same(det_frames(([("cup", A)], [("cup", A, 0.9), ("cup", A, 0.8)])))
        self.assertEqual(1, ours["per_class"]["cup"]["operating_point"]["fp"])

    def test_class_matching(self) -> None:
        self.assert_same(det_frames(([("cup", A)], [("phone", A, 0.9), ("cup", A, 0.4)])))

    def test_empty_predictions(self) -> None:
        ours, ref = self.assert_same(det_frames(([("cup", A)], []), ([("cup", B)], [])))
        self.assertEqual(0.0, ours["per_class"]["cup"]["ap50"])

    def test_missing_ground_truth(self) -> None:
        # Class with predictions but no ground truth: no AP in either; an
        # image with no ground truth contributes false positives.
        ours, _ = self.assert_same(det_frames(([("cup", A)], [("cup", A, 0.9), ("phone", B, 0.9)]),
                                              ([], [("cup", B, 0.95)])))
        self.assertIsNone(ours["per_class"]["phone"]["ap50"])

    def test_ignore_regions_as_crowd(self) -> None:
        crowd = (0, 0, 40, 40)
        self.assert_same(det_frames(
            ([("cup", A), ("cup", crowd, True)],
             [("cup", A, 0.9), ("cup", (25, 25, 35, 35), 0.8), ("cup", (5, 25, 15, 35), 0.7),
              ("cup", (60, 60, 70, 70), 0.6)]),
        ))

    def test_any_class_ignore_region(self) -> None:
        self.assert_same(det_frames(
            ([("cup", A), ("phone", B), ("*", (50, 50, 90, 90), True)],
             [("cup", A, 0.9), ("phone", (55, 55, 65, 65), 0.95), ("cup", (60, 60, 70, 70), 0.6)]),
        ))

    def test_real_object_beats_overlapping_crowd(self) -> None:
        self.assert_same(det_frames(([("cup", A), ("cup", (0, 0, 12, 12), True)],
                                     [("cup", A, 0.9), ("cup", (1, 1, 11, 11), 0.8)])))

    def test_equal_iou_tie_goes_to_later_ground_truth(self) -> None:
        # D1: prediction 0 has IoU 0.5 with both objects; COCO gives it the
        # later one, leaving the first for prediction 1 (IoU 1.0).
        g0, g1 = (5, 4, 7, 8), (4, 5, 8, 10)
        ours, _ = self.assert_same(det_frames(([("a", g0), ("a", g1)],
                                               [("a", (5, 5, 7, 10), 0.9), ("a", g0, 0.3)])))
        self.assertEqual(1.0, ours["per_class"]["a"]["ap50"])  # both predictions are hits

    def test_iou_exactly_at_thresholds(self) -> None:
        # IoU exactly 0.5 and 0.75 (inclusive in both implementations).
        self.assert_same(det_frames(([("a", (0, 0, 10, 10)), ("a", (20, 0, 30, 10))],
                                     [("a", (0, 0, 10, 5), 0.9), ("a", (20, 0, 30, 7.5), 0.8)])))

    def test_coco_090_threshold_is_just_below_090(self) -> None:
        # D2: COCO's 0.90 threshold is np.linspace's 0.8999999999999999. This
        # pair has exactly that IoU in both implementations, so it is a hit at
        # COCO's 0.90 and would be a miss at a rounded 0.9.
        from second_sight_lab.detection import IOU_THRESHOLDS
        from second_sight_lab.schema import iou
        gt, pred = (0.3, 0.0, 5.3, 1.7), (0.8, 0.0, 5.3, 1.7)
        self.assertEqual(IOU_THRESHOLDS[8], iou(gt, pred))
        self.assert_same(det_frames(([("a", gt)], [("a", pred, 0.9)])))

    def test_zero_area_predictions_overlap_nothing(self) -> None:
        # YOLO emits zero-width boxes clipped at the image edge (seen on COCO).
        crowd = (0, 0, 40, 40)
        self.assert_same(det_frames(([("a", A), ("a", crowd, True)],
                                     [("a", (5, 0, 5, 10), 0.95), ("a", (20, 20, 20, 20), 0.9), ("a", A, 0.5)])))

    def test_score_ties_across_frames(self) -> None:
        self.assert_same(det_frames(([("a", A)], [("a", B, 0.5)]), ([("a", A)], [("a", A, 0.5)]),
                                    ([("a", B)], [("a", B, 0.5), ("a", A, 0.5)])))

    def test_unannotated_frames_excluded(self) -> None:
        frames = det_frames(([("a", A)], [("a", A, 0.9)]))
        frames.append(Frame("u", (), (P("a", B, 0.99),), annotated=False))
        ours, _ = self.assert_same(frames)
        self.assertEqual(1.0, ours["per_class"]["a"]["ap50"])

    def test_max_dets_is_per_image_per_category_in_coco(self) -> None:
        # Convention check, not a comparison of equal metrics: our scorer has
        # no detection limit. COCO's maxDets truncates per image AND category,
        # unlike Ultralytics' max_det (per image across classes). Truncating
        # our input per (frame, class) reproduces COCO exactly.
        from second_sight_lab.reference import coco_reference
        preds = [("a", A, 0.9), ("a", (40, 0, 50, 10), 0.8), ("a", B, 0.7),
                 ("b", (60, 0, 70, 10), 0.95), ("b", (80, 0, 90, 10), 0.85)]
        gts = [("a", A), ("a", B), ("b", (80, 0, 90, 10))]
        ref = coco_reference(det_frames((gts, preds)), max_dets=2)["all"]["per_class"]
        top2 = [p for lab in "ab" for p in sorted((q for q in preds if q[0] == lab), key=lambda q: -q[2])[:2]]
        ours = evaluate_detection(det_frames((gts, top2)), operating_threshold=0.5)["per_class"]
        for lab in "ab":
            self.assertAlmostEqual(ours[lab]["ap50"], ref[lab]["ap50"], delta=TOL)
        # Per-image top-2 would keep only b@0.95 (a miss) and a@0.9, giving b AP 0;
        # COCO keeps b's hit at 0.85, so b AP is 0.5.
        self.assertAlmostEqual(0.5, ref["b"]["ap50"], delta=TOL)

    def test_area_ranges_are_not_implemented_by_our_scorer(self) -> None:
        # COCO small/medium/large AP must come from pycocotools. When every
        # object falls in one band, that band equals "all" (adapter check).
        from second_sight_lab.reference import coco_reference
        frames = det_frames(([("a", A), ("a", B)], [("a", A, 0.9), ("a", (20, 0, 30, 6), 0.8)]))
        ranges = {"all": (0, 1e10), "small": (0, 32 ** 2), "large": (96 ** 2, 1e10)}
        ref = coco_reference(frames, area_ranges=ranges)
        self.assertAlmostEqual(ref["all"]["map50_95"], ref["small"]["map50_95"], delta=TOL)
        self.assertIsNone(ref["large"]["map50"])

    def test_randomised_against_pycocotools(self) -> None:
        rng = random.Random(2026)

        def box():
            x, y = rng.randint(0, 8), rng.randint(0, 8)
            return (x, y, x + rng.randint(2, 5), y + rng.randint(2, 5))

        checked = 0
        while checked < 300:
            frames = []
            for i in range(rng.randint(1, 4)):
                gts = [G(rng.choice("ab"), box()) for _ in range(rng.randint(0, 4))]
                if rng.random() < 0.3:
                    gts.append(G(rng.choice("ab*"), box(), ignore=True))
                preds = []
                for _ in range(rng.randint(0, 6)):
                    b = box()
                    if gts and rng.random() < 0.5:
                        b = tuple(v + rng.choice([-1, 0, 0, 1]) for v in rng.choice(gts).box)
                        if b[2] <= b[0] or b[3] <= b[1]:
                            b = box()
                    score = rng.choice([0.3, 0.5, 0.9]) if rng.random() < 0.5 else rng.random()
                    preds.append(P(rng.choice("ab"), b, score))
                frames.append(Frame(f"f{i}", tuple(gts), tuple(preds)))
            if any(not g.ignore for f in frames for g in f.ground_truth):
                self.assert_same(frames)
                checked += 1


def trk_seq(*frames, label="o"):
    """frames: (gts, preds) with (id, box) items; id None + ignore via ('!', box)."""
    out = []
    for i, (gts, preds) in enumerate(frames):
        out.append(Frame(f"t{i}",
                         tuple(G(label, b, ignore=True) if t == "!" else G(label, b, track_id=t) for t, b in gts),
                         tuple(P(label, b, 0.9, track_id=t) for t, b in preds)))
    return out


CLEAR_KEYS = ("TP", "FN", "FP", "IDSW", "Frag", "MT", "PT", "ML", "MOTA")
ID_KEYS = ("IDTP", "IDFN", "IDFP", "IDF1", "IDP", "IDR")


@unittest.skipUnless(HAVE_REFS, "needs requirements-lab.txt")
class TrackingReferenceTests(unittest.TestCase):
    def assert_same(self, frames, **kw):
        from second_sight_lab.reference import trackeval_reference
        ours, ref = evaluate_tracking(frames, **kw), trackeval_reference(frames, **kw)
        for section, keys in (("clear", CLEAR_KEYS), ("identity", ID_KEYS)):
            for key in keys:
                with self.subTest(metric=key):
                    a, b = ours[section][key], ref[section][key]
                    if a is None:  # undefined in ours; TrackEval reports 0
                        self.assertEqual(0.0, b)
                    elif key == "MOTA":
                        self.assertAlmostEqual(a, ref["clear"]["MOTA_combined"], delta=1e-9)
                        if ours["clear"]["TP"] + ours["clear"]["FN"] and ours["tracker_detections"]:
                            self.assertAlmostEqual(a, b, delta=1e-9)
                    else:
                        self.assertAlmostEqual(a, b, delta=1e-9)
        if ours["clear"]["TP"]:
            self.assertAlmostEqual(ours["clear"]["MOTP"], ref["clear"]["MOTP"], delta=1e-9)
        return ours, ref

    def test_toy_tracking_fixture(self) -> None:
        self.assert_same(fixtures.TOY_TRACKING_V1)

    def test_crossing_tracks(self) -> None:
        # Two objects cross; the tracker swaps ids at the crossing.
        frames = []
        for t in range(7):
            a, b = (t * 10, 0, t * 10 + 10, 10), (60 - t * 10, 0, 70 - t * 10, 10)
            ids = ("1", "2") if t < 4 else ("2", "1")
            frames.append(([("A", a), ("B", b)], [(ids[0], a), (ids[1], b)]))
        ours, _ = self.assert_same(trk_seq(*frames))
        self.assertGreaterEqual(ours["clear"]["IDSW"], 1)

    def test_disappearance_and_reappearance(self) -> None:
        self.assert_same(trk_seq(*([([("A", A)], [("1", A)])] * 3 + [([], [])] * 3
                                   + [([("A", A)], [("1", A)])] * 2 + [([("A", A)], [("5", A)])])))

    def test_reassigned_ids(self) -> None:
        ours, _ = self.assert_same(trk_seq(([("A", A)], [("1", A)]), ([("A", A)], [("2", A)]),
                                           ([("A", A)], [("1", A)]), ([("A", A)], [("3", A)])))
        self.assertEqual(3, ours["clear"]["IDSW"])

    def test_missing_frames_tracker_silent(self) -> None:
        ours, _ = self.assert_same(trk_seq(([("A", A), ("B", B)], [("1", A), ("2", B)]),
                                           ([("A", A), ("B", B)], []),
                                           ([("A", A), ("B", B)], [("1", A)]),
                                           ([("A", A), ("B", B)], [("1", A), ("2", B)])))
        self.assertEqual((1, 2), (ours["clear"]["Frag"], ours["clear"]["Frag_strict"]))

    def test_false_tracks(self) -> None:
        far = (300, 300, 310, 310)
        self.assert_same(trk_seq(([("A", A)], [("1", A), ("9", far)]), ([("A", A)], [("1", A), ("9", far)]),
                                 ([], [("9", far)])))

    def test_equal_iou_matching_ties(self) -> None:
        # Two identical GT boxes and two trackers with equal IoU to both:
        # the choice among equally optimal assignments must match TrackEval.
        same = (1, 5, 4, 8)
        self.assert_same(trk_seq(([("A", (2, 3, 5, 6))], [("1", (1, 3, 4, 6))]),
                                 ([("A", same), ("B", (3, 3, 6, 6)), ("C", same)], [("1", (0, 5, 3, 8)), ("7", same)]),
                                 ([("A", same), ("B", (3, 3, 6, 6)), ("C", (0, 5, 3, 8))], [("7", same), ("2", (-1, 5, 2, 8))])))

    def test_one_tracker_id_shared_by_two_objects(self) -> None:
        # Tracker id 1 jumps between A and B; id 2 covers whichever is left.
        frames = []
        for t in range(6):
            frames.append(([("A", A), ("B", B)], [("1", A if t % 2 == 0 else B), ("2", B if t % 2 == 0 else A)]))
        ours, _ = self.assert_same(trk_seq(*frames))
        self.assertEqual(5 * 2, ours["clear"]["IDSW"])

    def test_ignore_regions_as_distractors(self) -> None:
        zone = (100, 100, 140, 140)
        self.assert_same(trk_seq(([("A", A), ("!", zone)], [("1", A), ("8", zone), ("9", (100, 100, 138, 140))]),
                                 ([("A", A), ("!", zone)], [("1", A), ("8", zone)])))

    def test_tracker_never_outputs(self) -> None:
        self.assert_same(trk_seq(([("A", A)], []), ([("A", A)], [])))

    def test_no_ground_truth_mota_follows_trackeval_combination(self) -> None:
        # D5: TrackEval's per-sequence early return leaves MOTA at 0; its
        # combination step (and our scorer) give (TP - FP - IDSW) / max(1, TP + FN).
        from second_sight_lab.reference import trackeval_reference
        frames = trk_seq(([], [("1", A)]), ([], [("1", A)]))
        ours, ref = evaluate_tracking(frames), trackeval_reference(frames)
        self.assertEqual(0.0, ref["clear"]["MOTA"])
        self.assertEqual(-2.0, ref["clear"]["MOTA_combined"])
        self.assertEqual(-2.0, ours["clear"]["MOTA"])
        self.assertTrue(ours["no_ground_truth"])
        for key in ("TP", "FN", "FP", "IDSW", "Frag", "MT", "PT", "ML"):
            self.assertEqual(ref["clear"][key], ours["clear"][key])

    def test_label_filter(self) -> None:
        frames = [Frame("t0", (G("cup", A, track_id="A"), G("box", B, track_id="B")),
                        (P("cup", A, 0.9, track_id="1"), P("box", A, 0.9, track_id="2")))]
        self.assert_same(frames, label="cup")

    def test_randomised_against_trackeval(self) -> None:
        rng = random.Random(2027)
        checked = 0
        while checked < 300:
            frames = []
            pos = {g: [rng.randint(0, 6), rng.randint(0, 6)] for g in range(rng.randint(1, 3))}
            for t in range(rng.randint(2, 9)):
                gts, preds, used = [], [], set()
                for g, p in pos.items():
                    p[0] += rng.choice([-1, 0, 1])
                    if rng.random() < 0.8:
                        b = (p[0], p[1], p[0] + 3, p[1] + 3)
                        gts.append((g, b))
                        tid = rng.choice([g, g, g, (g + 1) % 4, 7])
                        if rng.random() < 0.8 and tid not in used:
                            used.add(tid)
                            d = rng.choice([0, 0, 1, -1])
                            preds.append((tid, (b[0] + d, b[1], b[2] + d, b[3])))
                if rng.random() < 0.3 and 5 not in used:
                    x, y = rng.randint(0, 8), rng.randint(0, 8)
                    preds.append((5, (x, y, x + 3, y + 3)))
                if rng.random() < 0.3:
                    x, y = rng.randint(0, 8), rng.randint(0, 8)
                    gts.append(("!", (x, y, x + 3, y + 3)))
                frames.append((gts, preds))
            seq = trk_seq(*frames)
            if any(not g.ignore for f in seq for g in f.ground_truth):
                self.assert_same(seq)
                checked += 1


if __name__ == "__main__":
    unittest.main()

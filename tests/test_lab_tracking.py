"""Tracking scoring: hand-computed sequences plus exhaustive oracles."""

from __future__ import annotations

import itertools
import random
import unittest

import numpy as np

from second_sight_lab import fixtures
from second_sight_lab.assignment import brute_force_maximise
from second_sight_lab.errors import ScoringError
from second_sight_lab.schema import Frame, GroundTruth as G, Prediction as P, iou
from second_sight_lab.tracking import evaluate_tracking

A = (0, 0, 10, 10)


def seq(*frames):
    return [Frame(f"t{i}", tuple(G(l, b, track_id=t) for t, b, l in gts),
                  tuple(P(l, b, 0.9, track_id=t) for t, b, l in preds))
            for i, (gts, preds) in enumerate(frames)]


def g(t, b=A, label="obj"):
    return (t, b, label)


class HandComputedTests(unittest.TestCase):
    def test_toy_sequence_all_values(self) -> None:
        r = evaluate_tracking(fixtures.TOY_TRACKING_V1)
        for key, expected in fixtures.TOY_TRACKING_V1_EXPECTED.items():
            with self.subTest(key=key):
                self.assertAlmostEqual(expected, fixtures.lookup(r, key), places=9)

    def test_continuity_beats_higher_iou(self) -> None:
        # Frame 1: id1 overlaps 0.6, id2 overlaps 0.9; continuity keeps id1.
        r = evaluate_tracking(seq(([g("A")], [g("1")]),
                                  ([g("A")], [g("1", (0, 0, 10, 6)), g("2", (0, 0, 10, 9))])))
        self.assertEqual((2, 1, 0), (r["clear"]["TP"], r["clear"]["FP"], r["clear"]["IDSW"]))
        self.assertAlmostEqual(0.5, r["clear"]["MOTA"])

    def test_switch_counted_against_last_ever_id_even_after_gap(self) -> None:
        r = evaluate_tracking(seq(([g("A")], [g("1")]), ([g("A")], []), ([g("A")], [g("2")])))
        self.assertEqual(1, r["clear"]["IDSW"])
        # TrackEval keeps continuity through a frame with no tracker output
        # (SS-003A D3); the lab's strict count breaks the segment there.
        self.assertEqual((0, 1), (r["clear"]["Frag"], r["clear"]["Frag_strict"]))

    def test_returning_to_old_id_is_also_a_switch(self) -> None:
        r = evaluate_tracking(seq(([g("A")], [g("1")]), ([g("A")], [g("2")]), ([g("A")], [g("1")])))
        self.assertEqual(2, r["clear"]["IDSW"])
        self.assertEqual(0, r["clear"]["Frag"])

    def test_empty_frame_keeps_trackeval_continuity(self) -> None:
        # Phase 0 asserted Frag 1 here "like TrackEval"; TrackEval 1.3.0 gives 0
        # because a frame with no GT and no tracker boxes is skipped (D3).
        r = evaluate_tracking(seq(([g("A")], [g("1")]), ([], []), ([g("A")], [g("1")])))
        self.assertEqual((0, 0, 1), (r["clear"]["IDSW"], r["clear"]["Frag"], r["clear"]["Frag_strict"]))

    def test_gt_absent_while_other_objects_tracked_breaks_segment(self) -> None:
        B = (100, 0, 110, 10)
        r = evaluate_tracking(seq(([g("A"), g("B", B)], [g("1"), g("2", B)]),
                                  ([g("B", B)], [g("2", B)]),
                                  ([g("A"), g("B", B)], [g("1"), g("2", B)])))
        self.assertEqual((1, 1), (r["clear"]["Frag"], r["clear"]["Frag_strict"]))

    def test_iou_threshold_inclusive(self) -> None:
        r = evaluate_tracking(seq(([g("A")], [g("1", (0, 0, 10, 5))]),))  # IoU 0.5
        self.assertEqual(1, r["clear"]["TP"])

    def test_mt_pt_ml_boundaries(self) -> None:
        # A tracked 4/5 (=0.8, not > 0.8 -> PT), B 1/5 (=0.2 -> PT), C 0/5 (ML)
        B, C = (100, 0, 110, 10), (200, 0, 210, 10)
        frames = []
        for t in range(5):
            gts = [g("A"), g("B", B), g("C", C)]
            preds = ([g("1")] if t < 4 else []) + ([g("2", B)] if t == 0 else [])
            frames.append((gts, preds))
        r = evaluate_tracking(seq(*frames))
        self.assertEqual((0, 2, 1), (r["clear"]["MT"], r["clear"]["PT"], r["clear"]["ML"]))

    def test_ignore_region_removes_tracker_box(self) -> None:
        f = [Frame("t0", (G("obj", (0, 0, 100, 100), ignore=True),),
                   (P("obj", (0, 0, 100, 100), 0.9, track_id="9"),))]
        r = evaluate_tracking(f)
        self.assertEqual((0, 0), (r["clear"]["FP"], r["tracker_detections"]))

    def test_label_filter(self) -> None:
        r = evaluate_tracking(seq(([g("A"), ("B", (50, 0, 60, 10), "cup")],
                                   [g("1"), ("2", (50, 0, 60, 10), "cup")]),), label="cup")
        self.assertEqual((1, 1), (r["gt_tracks"], r["clear"]["TP"]))

    def test_no_ground_truth_is_flagged(self) -> None:
        r = evaluate_tracking(seq(([], [g("1")]),))
        self.assertTrue(r["no_ground_truth"])
        self.assertEqual(-1.0, r["clear"]["MOTA"])

    def test_malformed_sequences_fail(self) -> None:
        with self.assertRaises(ScoringError):
            evaluate_tracking([Frame("t", (G("obj", A),), ())])  # GT without id
        with self.assertRaises(ScoringError):
            evaluate_tracking(seq(([g("A"), g("A", (50, 0, 60, 10))], []),))  # duplicate GT id
        with self.assertRaises(ScoringError):
            evaluate_tracking(seq(([], [g("1"), g("1", (50, 0, 60, 10))]),))  # duplicate tracker id
        with self.assertRaises(ScoringError):
            evaluate_tracking([Frame("t", annotated=False)])


def random_sequence(rng: random.Random, frames=6, gts=3, trks=4):
    slots = [(x, 0, x + 10, 10) for x in range(0, 200, 25)]
    out = []
    for t in range(frames):
        g_here = [(f"G{k}", rng.choice(slots[:5])) for k in range(gts) if rng.random() < 0.8]
        g_here = list({b: (gid, b) for gid, b in g_here}.values())  # one GT per slot
        preds = []
        used = set()
        for k in range(trks):
            if rng.random() < 0.7:
                b = rng.choice(slots[:6])
                if b not in used:
                    used.add(b)
                    preds.append((f"T{k}", b))
        out.append(Frame(f"t{t}", tuple(G("o", b, track_id=i) for i, b in g_here),
                         tuple(P("o", b, 0.9, track_id=i) for i, b in preds)))
    return out


class OracleTests(unittest.TestCase):
    def test_idtp_equals_exhaustive_global_assignment(self) -> None:
        rng = random.Random(11)
        for _ in range(150):
            frames = random_sequence(rng)
            r = evaluate_tracking(frames)
            gt_ids = sorted({x.track_id for f in frames for x in f.ground_truth})
            trk_ids = sorted({x.track_id for f in frames for x in f.predictions})
            counts = np.zeros((len(gt_ids), len(trk_ids)))
            for f in frames:  # independent recount of overlaps
                for x in f.ground_truth:
                    for y in f.predictions:
                        if iou(x.box, y.box) >= 0.5:
                            counts[gt_ids.index(x.track_id), trk_ids.index(y.track_id)] += 1
            best = brute_force_maximise(counts) if gt_ids and trk_ids else 0
            self.assertEqual(int(best), r["identity"]["IDTP"])

    def test_clear_matches_exhaustive_per_frame_procedure(self) -> None:
        rng = random.Random(12)
        for _ in range(150):
            frames = random_sequence(rng)
            r = evaluate_tracking(frames)
            # Independent reimplementation using exhaustive search per frame.
            prev_step, prev_ever, tp, idsw = {}, {}, 0, 0
            for f in frames:
                gts, trks = list(f.ground_truth), list(f.predictions)
                best, best_pairs = 0.0, []
                for k in range(min(len(gts), len(trks)) + 1):
                    for gs in itertools.combinations(range(len(gts)), k):
                        for ts in itertools.permutations(range(len(trks)), k):
                            pairs, total, ok = [], 0.0, True
                            for a, b in zip(gs, ts):
                                o = iou(gts[a].box, trks[b].box)
                                if o < 0.5:
                                    ok = False
                                    break
                                total += o + 1000 * (prev_step.get(gts[a].track_id) == trks[b].track_id)
                                pairs.append((a, b))
                            if ok and total > best + 1e-9:
                                best, best_pairs = total, pairs
                new_step = {}
                for a, b in best_pairs:
                    gid, tid = gts[a].track_id, trks[b].track_id
                    if gid in prev_ever and prev_ever[gid] != tid:
                        idsw += 1
                    prev_ever[gid] = tid
                    new_step[gid] = tid
                prev_step = new_step
                tp += len(best_pairs)
            self.assertEqual(tp, r["clear"]["TP"])
            self.assertEqual(idsw, r["clear"]["IDSW"])


if __name__ == "__main__":
    unittest.main()

"""SS-004 E1 harness: admission policies, scorer and negative cases.

Synthetic expected outcomes only: hand-built detection streams through the
real ByteTrack replay and the unchanged V0.3 core. These check the harness
logic, never real-world accuracy.
"""

from __future__ import annotations

import unittest
from collections import deque

import numpy as np

from second_sight_lab import ss004
from second_sight_lab.errors import ScoringError

NAMES = {0: "person", 41: "cup", 61: "toilet", 65: "remote", 67: "cell phone"}
SHAPE = (1080, 1920)
PHONE = (100.0, 100.0, 200.0, 300.0)
FPS = 30.0


def frames_from(per_frame):
    """per_frame: list of lists of (box, score, cls) -> cached arrays in NMS order."""
    out = []
    for dets in per_frame:
        rows = sorted(([*box, score, cls] for box, score, cls in dets), key=lambda r: -r[4])
        out.append(np.asarray(rows, dtype=np.float32).reshape(-1, 6))
    return out


def timestamps(n):
    return [i / FPS for i in range(n)]


def run(config, frames, gt=None):
    return ss004.run_config(config, frames, timestamps(len(frames)), SHAPE, NAMES, gt)


def per_frame_gt(n, box=PHONE, visible=None):
    frames = {i: (box if visible is None or visible(i) else None) for i in range(n)}
    return {"kind": "per_frame", "basis": "synthetic", "object": "cell phone", "frames": frames, "sha256": "-"}


def events(result, kind):
    return [e for log in result["frames"] for e in log["events"] if e[0] == kind]


class FakeRecord:
    def __init__(self, state):
        self.state = state


class FakeMemory:
    def __init__(self, records):
        self.records = records


class AdmissionGateTests(unittest.TestCase):
    def test_baseline_rejects_weak_input(self):
        gate = ss004.AdmissionGate("baseline")
        with self.assertRaises(ScoringError):
            gate.filter(0, [(67, 0.55, PHONE, 1)])  # 0.55 is not > 0.55

    def test_strong_policy_never_admits_weak_only_track(self):
        gate = ss004.AdmissionGate("strong")
        for frame in range(30):
            admitted, flags = gate.filter(frame, [(41, 0.54, PHONE, 1)])
            self.assertEqual(admitted, [])
            self.assertEqual(flags, [False])

    def test_strong_admission_is_permanent_and_lets_weak_outputs_continue(self):
        gate = ss004.AdmissionGate("strong")
        self.assertEqual(gate.filter(0, [(67, 0.30, PHONE, 1)])[1], [False])
        self.assertEqual(gate.filter(1, [(67, 0.60, PHONE, 1)])[1], [True])
        for frame in range(2, 40):
            self.assertEqual(gate.filter(frame, [(67, 0.12, PHONE, 1)])[1], [True])
        self.assertEqual(gate.tracks[1].admissions[0][:2], (1, "strong"))

    def test_untracked_outputs_need_a_strong_score(self):
        gate = ss004.AdmissionGate("strong_or_temporal")
        self.assertEqual(gate.filter(0, [(67, 0.50, PHONE, None)])[1], [False])
        self.assertEqual(gate.filter(1, [(67, 0.56, PHONE, None)])[1], [True])

    def test_temporal_rule_needs_eight_of_ten(self):
        gate = ss004.AdmissionGate("strong_or_temporal")
        flags = [gate.filter(f, [(41, 0.40, PHONE, 1)])[1][0] for f in range(8)]
        self.assertEqual(flags, [False] * 7 + [True])
        gate = ss004.AdmissionGate("strong_or_temporal")
        flags = []
        for f in range(10):  # present in 7 of every 10 frames only
            outputs = [(41, 0.40, PHONE, 1)] if f % 10 not in (2, 5, 8) else []
            flags += gate.filter(f, outputs)[1]
        self.assertFalse(any(flags))

    def test_temporal_rule_rejects_class_flips(self):
        gate = ss004.AdmissionGate("strong_or_temporal")
        flags = [gate.filter(f, [((67 if f % 2 else 65), 0.50, PHONE, 1)])[1][0] for f in range(20)]
        self.assertFalse(any(flags))  # 50% agreement < 80%

    def test_temporal_rule_rejects_low_median(self):
        gate = ss004.AdmissionGate("strong_or_temporal")
        flags = [gate.filter(f, [(41, 0.34, PHONE, 1)])[1][0] for f in range(20)]
        self.assertFalse(any(flags))

    def test_temporal_admission_is_revoked_by_lost_and_must_be_re_earned(self):
        from second_sight_core import TrackState

        gate = ss004.AdmissionGate("strong_or_temporal")
        for f in range(8):
            gate.filter(f, [(41, 0.40, PHONE, 1)])
        self.assertEqual(gate.tracks[1].status, "temporal")
        # V0.3 marks a record LOST only after >= 2 missed frames and >= 0.4 s (12 frames at 30 fps).
        for f in range(8, 20):
            gate.filter(f, [])
        gate.after_update(19, FakeMemory({"bt:1": FakeRecord(TrackState.LOST)}))
        self.assertIsNone(gate.tracks[1].status)
        self.assertEqual(gate.tracks[1].revocations, [19])
        flags = [gate.filter(f, [(41, 0.40, PHONE, 1)])[1][0] for f in range(20, 28)]
        self.assertEqual(flags, [False] * 7 + [True])  # eight fresh outputs needed again

    def test_strong_admission_survives_lost(self):
        from second_sight_core import TrackState

        gate = ss004.AdmissionGate("strong_or_temporal")
        gate.filter(0, [(67, 0.70, PHONE, 1)])
        gate.after_update(1, FakeMemory({"bt:1": FakeRecord(TrackState.LOST)}))
        self.assertEqual(gate.tracks[1].status, "strong")


class ReplayTests(unittest.TestCase):
    def test_weak_evidence_keeps_an_admitted_track_through_a_dip(self):
        dets = [[(PHONE, 0.8 if not 20 <= i < 40 else 0.3, 67)] for i in range(60)]
        frames = frames_from(dets)
        a, b = run("A", frames), run("B", frames)
        self.assertEqual(len(events(a, "lost")), 1)
        self.assertEqual(len(events(a, "reappeared")), 1)
        self.assertEqual(events(b, "lost"), [])
        self.assertEqual([x["message"] for x in a["announcements"]], ["cell phone on your left"])
        self.assertEqual([x["message"] for x in b["announcements"]], ["cell phone on your left"])

    def test_persistent_wrong_class_is_announced_by_c_and_scored_as_failure(self):
        dets = [[(PHONE, 0.40, 41)] for _ in range(40)]  # a phone seen as "cup", never > 0.55
        frames = frames_from(dets)
        gt = per_frame_gt(40)
        results = {cfg: run(cfg, frames, gt) for cfg in ("A", "B", "C")}
        self.assertEqual(results["A"]["announcements"], [])
        self.assertEqual(results["B"]["announcements"], [])
        self.assertEqual([x["label"] for x in results["C"]["announcements"]], ["cup"])
        summaries = {cfg: ss004.summarise_run(r, gt, 40 / FPS)[0] for cfg, r in results.items()}
        self.assertEqual(summaries["C"]["object"]["wrong_label_announcements_on_object"], 1)
        failed = {(g["guard"], g["config"]) for g in ss004.evaluate_guards(summaries) if g["failed"]}
        self.assertIn(("G1", "C"), failed)
        self.assertIn(("G1b", "C"), failed)
        self.assertNotIn(("G1", "B"), failed)

    def test_label_without_strong_support_is_flagged(self):
        # Admitted by one 0.56 "cell phone"; then "remote" at 0.54 outvotes it before confirmation.
        dets = [[(PHONE, 0.56 if i == 0 else 0.54, 67 if i == 0 else 65)] for i in range(10)]
        b = run("B", frames_from(dets))
        self.assertEqual([x["label"] for x in b["announcements"]], ["remote"])
        self.assertFalse(b["announcements"][0]["label_strong_support"])
        self.assertEqual(b["announcements"][0]["label_max_score"], 0.54)

    def test_weak_untracked_boxes_never_reach_memory(self):
        dets = [[(PHONE, 0.20, 67)] for _ in range(20)]
        for cfg in ("B", "C"):
            result = run(cfg, frames_from(dets))
            self.assertTrue(all(o[0] is None and o[4] is False for log in result["frames"] for o in log["outputs"]))
            self.assertTrue(all(log["records"] == [] for log in result["frames"]))
            self.assertEqual(result["announcements"], [])

    def test_two_objects_are_not_merged(self):
        other = (1500.0, 100.0, 1600.0, 300.0)
        dets = [[(PHONE, 0.9, 67), (other, 0.9, 67)] for _ in range(20)]
        result = run("B", frames_from(dets))
        self.assertEqual(len({r["id"] for log in result["frames"] for r in log["records"]}), 2)
        self.assertEqual(sorted(x["message"] for x in result["announcements"]),
                         ["cell phone on your left", "cell phone on your right"])

    def test_announcements_are_traceable(self):
        dets = [[(PHONE, 0.40, 41)] for _ in range(40)]
        c = run("C", frames_from(dets))
        trace = c["announcements"][0]
        self.assertEqual(trace["admissions"][0][1], "temporal")
        self.assertEqual(trace["admissions"][0][2]["modal_class"], 41)
        self.assertGreaterEqual(len(trace["tracker_observations"]), 8)
        self.assertEqual(trace["first_tracker_output_frame"], 0)
        self.assertGreater(trace["delay_from_first_output_s"], 0)

    def test_runs_are_reproducible_and_b_c_share_tracker_outputs(self):
        dets = [[(PHONE, 0.8 if i % 7 else 0.3, 67), ((800.0, 400.0, 900.0, 600.0), 0.4, 41)] for i in range(50)]
        frames = frames_from(dets)
        self.assertEqual(ss004.canonical(run("C", frames)), ss004.canonical(run("C", frames)))
        b, c = run("B", frames), run("C", frames)
        self.assertEqual([[o[:4] for o in log["outputs"]] for log in b["frames"]],
                         [[o[:4] for o in log["outputs"]] for log in c["frames"]])

    def test_baseline_path_matches_the_v03_pipeline(self):
        from second_sight_core import RawDetection, TemporalConfig
        from second_sight_lab.detcache import ByteTrackReplay, CacheSpec, posthoc_filter
        from second_sight_v03 import Pipeline

        dets = []
        for i in range(90):
            x = 1500 - 15 * i
            frame = [(PHONE, 0.9 if not 30 <= i < 50 else 0.2, 67), ((x, 500.0, x + 120, 800.0), 0.85, 0)]
            dets.append(frame)
        frames = frames_from(dets)
        lab = run("A", frames)
        pipeline = Pipeline(TemporalConfig(), print_events=False)
        replay = ByteTrackReplay()
        got_events = []
        for i, cached in enumerate(frames):
            rows, _, _ = posthoc_filter(cached, CacheSpec(), live_conf=0.55, live_max_det=10)
            raw = [RawDetection(NAMES[c], s, box, tid) for c, s, box, tid in replay.step(rows, SHAPE)]
            got_events.append([[e.type.value, e.track_id, e.label]
                               for e in pipeline.process(raw, i / FPS, i, SHAPE[1], SHAPE[0])])
        self.assertEqual([log["events"] for log in lab["frames"]], got_events)
        self.assertEqual([x["message"] for x in lab["announcements"]], pipeline.spoken)
        self.assertGreater(len(pipeline.spoken), 1)


class ScorerTests(unittest.TestCase):
    def log(self, frame, records, events=(), outputs=(), hit=True):
        return {"frame": frame, "t": frame / FPS, "inputs": 1, "outputs": list(outputs), "records": records,
                "events": list(events), "gt_input_hit": hit}

    def rec(self, rid, box=PHONE, label="cell phone", state="active"):
        return {"id": rid, "state": state, "label": label, "bbox": list(box), "conf": 0.9}

    def test_identity_switch_duplicate_and_drift(self):
        far = (1500.0, 800.0, 1600.0, 900.0)
        frames = [self.log(0, [self.rec("bt:1")]),
                  self.log(1, [self.rec("bt:2"), self.rec("bt:3")]),
                  self.log(2, [self.rec("bt:2"), self.rec("bt:1", box=far)])]
        result = {"frames": frames, "announcements": []}
        score = ss004.score_object(result, per_frame_gt(3))
        self.assertEqual(score["identity_switches"], 1)
        self.assertEqual(score["duplicate_frames"], 1)
        self.assertEqual(score["records_drifting_off_object"], 1)
        self.assertEqual(score["confirmed_coverage"], 1.0)

    def test_false_lost_only_while_annotated_visible(self):
        frames = [self.log(0, [self.rec("bt:1")]), self.log(1, [], events=[["lost", "bt:1", "cell phone"]]),
                  self.log(2, [], events=[["lost", "bt:1", "cell phone"]])]
        gt = per_frame_gt(3, visible=lambda i: i != 2)  # occluded at frame 2: that LOST is correct
        score = ss004.score_object({"frames": frames}, gt)
        self.assertEqual(score["lost_events_on_object_records"], 2)
        self.assertEqual(score["false_lost_while_annotated_visible"], 1)

    def test_miss_attribution_layers(self):
        frames = [self.log(0, [], hit=False),
                  self.log(1, [], hit=True),
                  self.log(2, [], outputs=[[1, "cup", 0.3, list(PHONE), False]]),
                  self.log(3, [self.rec("bt:1", state="tentative")], outputs=[[1, "cup", 0.6, list(PHONE), True]])]
        attribution = ss004.score_object({"frames": frames}, per_frame_gt(4))["miss_attribution"]
        self.assertEqual(attribution, {"detection: no tracker-input box on object": 1,
                                       "tracker: input box but no tracker output": 1,
                                       "admission policy: output not admitted": 1,
                                       "memory: admitted but not confirmed (tentative)": 1})

    def test_announcement_verdicts_respect_keyframe_tolerance(self):
        gt = {"kind": "keyframes", "basis": "synthetic", "object": "cell phone",
              "frames": {15: PHONE, 75: PHONE}, "sha256": "-"}
        anns = [{"frame": f, "bbox": list(PHONE), "label": label}
                for f, label in ((20, "cup"), (30, "cell phone"), (45, "cup"))]
        verdicts = [a["verdict"] for a in ss004.verify_announcements({"announcements": anns}, gt)]
        self.assertEqual(verdicts, ["WRONG LABEL on annotated object", "correct label", "unverifiable"])

    def test_temporal_rule_values(self):
        ok, stats = ss004.temporal_rule(deque([(41, 0.4)] * 8 + [None, None], maxlen=10))
        self.assertTrue(ok)
        self.assertEqual(stats["class_agreement"], 1.0)


if __name__ == "__main__":
    unittest.main()

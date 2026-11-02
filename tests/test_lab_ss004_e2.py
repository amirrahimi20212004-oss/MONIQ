"""SS-004 E2: B′ (strong-evidence-preserving) mechanism tests.

Synthetic expected outcomes only. Streams go through either the real
ByteTrack replay or a scripted tracker (to force ID swaps exactly), then the
unchanged V0.3 memory, events and speech policy. They check the mechanism,
never real-world accuracy.
"""

from __future__ import annotations

import unittest
from unittest import mock

import numpy as np

from second_sight_lab import ss004, ss004_e2

NAMES = {0: "person", 41: "cup", 61: "toilet", 65: "remote", 67: "cell phone"}
SHAPE = (1080, 1920)
PHONE = (100.0, 100.0, 200.0, 300.0)
OTHER = (1500.0, 100.0, 1600.0, 300.0)
FPS = 30.0
SECOND = ss004.EPOCH_STRIDE


def frames_from(per_frame):
    out = []
    for dets in per_frame:
        rows = sorted(([*box, score, cls] for box, score, cls in dets), key=lambda r: -r[4])
        out.append(np.asarray(rows, dtype=np.float32).reshape(-1, 6))
    return out


def ts(n):
    return [i / FPS for i in range(n)]


def run(config, frames, gt=None):
    return ss004.run_config(config, frames, ts(len(frames)), SHAPE, NAMES, gt)


class Scripted:
    """Stands in for ByteTrackReplay: returns exactly the scripted tracker outputs."""

    def __init__(self, script):
        self.script, self.i, self.config = script, 0, {}

    def step(self, rows, shape):
        out = self.script[self.i]
        self.i += 1
        return out


def run_scripted(config, script, gt=None):
    empty = [np.zeros((0, 6), dtype=np.float32) for _ in script]
    with mock.patch.object(ss004, "ByteTrackReplay", lambda: Scripted(script)):
        return run(config, empty, gt)


def events(result, kind, track=None):
    return [e for log in result["frames"] for e in log["events"]
            if e[0] == kind and (track is None or e[1] == track)]


def record_ids(result):
    return {r["id"] for log in result["frames"] for r in log["records"]}


def messages(result):
    return [a["message"] for a in result["announcements"]]


class FakeMemory:
    records: dict = {}


def feed(gate, outputs_per_frame, start=0):
    for k, outputs in enumerate(outputs_per_frame):
        f = start + k
        gate.filter(f, outputs, f / FPS)


class GatePolicyTests(unittest.TestCase):
    def test_new_track_with_only_weak_detections_is_never_admitted(self):
        gate = ss004.StrongEvidenceGate(NAMES)
        for f in range(300):
            admitted, flags = gate.filter(f, [(41, 0.55, PHONE, 1)], f / FPS)  # 0.55 is not > 0.55
            self.assertEqual((admitted, flags), ([], [False]))
        self.assertIsNone(gate.tracks[1].status)

    def test_one_strong_among_weak_is_not_enough(self):
        gate = ss004.StrongEvidenceGate(NAMES)
        flags = [gate.filter(f, [(67, 0.9 if f == 10 else 0.4, PHONE, 1)], f / FPS)[1][0] for f in range(60)]
        self.assertFalse(any(flags))

    def test_three_strong_in_window_admits_and_weak_outputs_then_carry_location_only(self):
        gate = ss004.StrongEvidenceGate(NAMES)
        flags = [gate.filter(f, [(67, 0.6, PHONE, 1)], f / FPS)[1][0] for f in range(3)]
        self.assertEqual(flags, [False, False, True])
        admitted, _ = gate.filter(3, [(65, 0.30, PHONE, 1)], 3 / FPS)  # weak "remote"
        self.assertEqual(admitted, [(67, 0.30, PHONE, 1)])  # enters memory as the established class
        self.assertEqual(gate.tracks[1].observations[-1], (3, 65, 0.30))  # original class kept in the log

    def test_stale_strong_observations_do_not_admit(self):
        gate = ss004.StrongEvidenceGate(NAMES)
        for f in range(70):  # strong at 0, 31 and 62: each pair > 1.0 s apart in 30 fps time
            score = 0.9 if f in (0, 31, 62) else 0.3
            self.assertEqual(gate.filter(f, [(67, score, PHONE, 1)], f / FPS)[1], [False])

    def test_window_uses_recorded_timestamps_not_frame_counts(self):
        gate = ss004.StrongEvidenceGate(NAMES)
        # Three consecutive frames, but a 0.6 s stall between each: outside 1.0 s.
        times = [0.0, 0.6, 1.2]
        flags = [gate.filter(f, [(67, 0.9, PHONE, 1)], t)[1][0] for f, t in enumerate(times)]
        self.assertEqual(flags, [False, False, False])

    def test_strong_observations_on_different_objects_never_combine(self):
        gate = ss004.StrongEvidenceGate(NAMES)
        boxes = [PHONE, OTHER, (800.0, 700.0, 900.0, 900.0)] * 4
        flags = [gate.filter(f, [(67, 0.9, box, 1)], f / FPS)[1][0] for f, box in enumerate(boxes)]
        self.assertFalse(any(flags))  # same tracker ID, but every output jumps: a new epoch each time
        self.assertEqual(len(gate.breaks), len(boxes) - 1)
        gate = ss004.StrongEvidenceGate(NAMES)  # three IDs, one strong output each
        admitted, flags = gate.filter(0, [(67, 0.9, PHONE, 1), (67, 0.9, OTHER, 2), (67, 0.9, PHONE, 3)], 0.0)
        self.assertEqual(flags, [False, False, False])

    def test_id_swap_does_not_transfer_eligibility(self):
        gate = ss004.StrongEvidenceGate(NAMES)
        feed(gate, [[(67, 0.9, PHONE, 1)]] * 5)
        self.assertEqual(gate.tracks[1].status, "strong3")
        admitted, flags = gate.filter(5, [(67, 0.9, OTHER, 1)], 5 / FPS)  # ID 1 now on another object
        self.assertEqual(flags, [False])
        self.assertEqual(gate.breaks[0][:3], (5, 1, 1))
        self.assertIsNone(gate.tracks[1 + SECOND].status)
        feed(gate, [[(67, 0.9, OTHER, 1)]] * 2, start=6)
        self.assertEqual(gate.tracks[1 + SECOND].status, "strong3")  # re-earned under a fresh memory ID
        self.assertEqual(gate.routing, [(1 + SECOND, 67)])

    def test_class_change_needs_three_strong_of_the_new_class(self):
        gate = ss004.StrongEvidenceGate(NAMES)
        feed(gate, [[(67, 0.9, PHONE, 1)]] * 3)
        feed(gate, [[(65, 0.45, PHONE, 1)]] * 40, start=3)  # persistent weak "remote"
        self.assertEqual(gate.tracks[1].established, 67)
        self.assertEqual(gate.routing, [(1, 67)])
        feed(gate, [[(65, 0.7, PHONE, 1)], [(65, 0.7, PHONE, 1)]], start=43)
        self.assertEqual(gate.tracks[1].established, 67)  # two strong "remote" are not enough
        feed(gate, [[(65, 0.7, PHONE, 1)]], start=45)
        self.assertEqual(gate.tracks[1].established, 65)
        self.assertEqual(gate.tracks[1].class_changes, [(45, 67, 65)])

    def test_speech_permission_expires_and_is_per_label(self):
        from second_sight_core.events import Event, EventType

        gate = ss004.StrongEvidenceGate(NAMES)
        feed(gate, [[(67, 0.9, PHONE, 1)]] * 3 + [[(67, 0.3, PHONE, 1)]] * 60)
        moving = Event(EventType.STARTED_MOVING, 62 / FPS, 62, "bt:1", "cell phone", "left", "supported",
                       {"direction": "moving_left"})
        self.assertFalse(gate.permit(moving, FakeMemory(), 62, 62 / FPS))  # strong evidence is 2 s old
        fresh = Event(EventType.APPEARED, 2 / FPS, 2, "bt:1", "cell phone", "left")
        self.assertTrue(gate.permit(fresh, FakeMemory(), 2, 2 / FPS))
        other_label = Event(EventType.APPEARED, 2 / FPS, 2, "bt:1", "remote", "left")
        self.assertFalse(gate.permit(other_label, FakeMemory(), 2, 2 / FPS))
        self.assertEqual([d["permitted"] for d in gate.decisions], [False, True, False])
        self.assertEqual(gate.decisions[1]["support"], [[0, 0.9], [1, 0.9], [2, 0.9]])

    def test_untracked_outputs_need_a_strong_score(self):
        gate = ss004.StrongEvidenceGate(NAMES)
        self.assertEqual(gate.filter(0, [(67, 0.5, PHONE, None)], 0.0)[1], [False])
        self.assertEqual(gate.filter(1, [(67, 0.6, PHONE, None)], 1 / FPS)[1], [True])


class MemoryInteractionTests(unittest.TestCase):
    """B′ with the real ByteTrack replay (or a scripted tracker) and unchanged V0.3."""

    def test_weak_observations_keep_a_correct_track_alive(self):
        dets = [[(PHONE, 0.8 if not 20 <= i < 40 else 0.3, 67)] for i in range(60)]
        a, bp = run("A", frames_from(dets)), run("Bp", frames_from(dets))
        self.assertEqual(len(events(a, "lost")), 1)
        self.assertEqual(events(bp, "lost"), [])
        self.assertEqual(messages(bp), ["cell phone on your left"])
        self.assertEqual({r["label"] for log in bp["frames"] for r in log["records"]}, {"cell phone"})

    def test_weak_only_new_track_never_reaches_memory(self):
        dets = [[(PHONE, 0.40, 41)] for _ in range(100)]  # a persistent weak wrong label
        for cfg in ("A", "Bp"):
            result = run(cfg, frames_from(dets))
            self.assertEqual(record_ids(result), set())
            self.assertEqual(result["announcements"], [])
        self.assertEqual([x["label"] for x in run("C", frames_from(dets))["announcements"]], ["cup"])

    def test_one_strong_among_weak_is_announced_by_b_but_not_b_prime(self):
        dets = [[(PHONE, 0.56 if i == 5 else 0.40, 0)] for i in range(40)]
        self.assertEqual(messages(run("B", frames_from(dets))), ["person on your left"])
        bp = run("Bp", frames_from(dets))
        self.assertEqual(bp["announcements"], [])
        self.assertEqual(record_ids(bp), set())

    def test_persistent_weak_wrong_label_never_reaches_speech_on_an_admitted_track(self):
        dets = [[(PHONE, 0.9 if i < 3 else 0.45, 67 if i < 3 else 41)] for i in range(120)]
        bp = run("Bp", frames_from(dets))
        self.assertEqual([x["label"] for x in bp["announcements"]], ["cell phone"])
        self.assertNotIn("cup", {r["label"] for log in bp["frames"] for r in log["records"]})
        b = run("B", frames_from(dets))
        self.assertIn("cup", {r["label"] for log in b["frames"] for r in log["records"]})  # B's memory flips

    def test_persistent_strong_wrong_label_is_a_detector_error_b_prime_cannot_fix(self):
        dets = [[(PHONE, 0.7, 41)] for _ in range(40)]  # a phone strongly called "cup"
        gt = {"kind": "per_frame", "basis": "synthetic", "object": "cell phone",
              "frames": {i: PHONE for i in range(40)}, "sha256": "-"}
        for cfg in ("A", "Bp"):
            result = run(cfg, frames_from(dets), gt)
            summary, anns = ss004_e2.summarise(result, gt, 40 / FPS)
            self.assertEqual([a["verdict"] for a in anns], ["WRONG LABEL on annotated object"])

    def test_id_swap_starts_a_new_record_instead_of_reappearing(self):
        script = [[(67, 0.9, PHONE, 1)] for _ in range(10)] + [[(67, 0.9, OTHER, 1)] for _ in range(10)]
        bp = run_scripted("Bp", script)
        self.assertEqual(record_ids(bp), {"bt:1", f"bt:{1 + SECOND}"})
        self.assertEqual(events(bp, "reappeared"), [])
        self.assertEqual(messages(bp), ["cell phone on your left", "cell phone on your right"])
        second = bp["announcements"][1]
        # admitted at frame 12 (third strong output on OTHER), confirmed by V0.3 at its third hit (14)
        self.assertEqual(second["frame"], 14)
        self.assertEqual(second["admissions"][0][0], 12)
        self.assertEqual([f for f, _ in second["speech_permission"]["support"]], [10, 11, 12, 13, 14])
        self.assertEqual((second["bytetrack_id"], second["epoch"]), (1, 1))
        b = run_scripted("B", script)  # B keeps one record across the jump: one physical object assumed
        self.assertEqual(record_ids(b), {"bt:1"})
        self.assertEqual(messages(b), ["cell phone on your left"])

    def test_id_swap_onto_weak_object_is_not_announced(self):
        script = [[(67, 0.9, PHONE, 1)] for _ in range(10)] + [[(67, 0.3, OTHER, 1)] for _ in range(30)]
        bp = run_scripted("Bp", script)
        self.assertEqual(record_ids(bp), {"bt:1"})
        self.assertEqual(messages(bp), ["cell phone on your left"])
        self.assertEqual(events(bp, "lost", "bt:1")[0][0], "lost")  # old record ends; nothing inherits it

    def test_tracker_id_switch_on_one_object_gives_no_duplicate_announcement(self):
        script = [[(67, 0.9, PHONE, 1)] for _ in range(20)] + [[(67, 0.9, PHONE, 2)] for _ in range(20)]
        bp = run_scripted("Bp", script)
        self.assertEqual(record_ids(bp), {"bt:1", "bt:2"})
        self.assertEqual(messages(bp), ["cell phone on your left"])  # V0.3 10 s (label, region) suppression
        appeared = [d for d in bp["speech_decisions"] if d["event"] == "appeared"]
        self.assertEqual([d["permitted"] for d in appeared], [True, True])
        weak_switch = [[(67, 0.9, PHONE, 1)] for _ in range(20)] + [[(67, 0.3, PHONE, 2)] for _ in range(20)]
        self.assertEqual(record_ids(run_scripted("Bp", weak_switch)), {"bt:1"})  # weak new ID: nothing inherited

    def test_two_crossing_objects_stay_separate_records(self):
        dets = []
        for i in range(60):
            x = 200 + 25 * i
            dets.append([((x, 400.0, x + 120, 700.0), 0.9, 67), ((1700 - x, 450.0, 1820 - x, 750.0), 0.9, 41)])
        bp = run("Bp", frames_from(dets))
        labels = {}
        for log in bp["frames"]:
            for r in log["records"]:
                labels.setdefault(r["id"], set()).add(r["label"])
        self.assertTrue(all(len(v) == 1 for v in labels.values()), labels)  # no record carries both objects
        self.assertEqual(sorted(x["label"] for x in bp["announcements"]), ["cell phone", "cup"])

    def test_overlapping_swap_is_not_detectable_documented_blocker(self):
        # IDs swap while the boxes overlap (IoU >= 0.1 with the previous box): not visible in tracker output.
        a, b = (500.0, 400.0, 620.0, 700.0), (540.0, 400.0, 660.0, 700.0)
        script = ([[(67, 0.9, a, 1), (41, 0.9, b, 2)] for _ in range(10)] +
                  [[(67, 0.9, a, 2), (41, 0.9, b, 1)] for _ in range(10)])
        bp = run_scripted("Bp", script)
        self.assertEqual(bp["epoch_breaks"], [])
        self.assertEqual(record_ids(bp), {"bt:1", "bt:2"})

    def test_camera_pan_keeps_one_record_and_no_epoch_break(self):
        dets = [[((300 + 20 * i, 400.0, 420 + 20 * i, 700.0), 0.9, 67),
                 ((900 + 20 * i, 300.0, 1000 + 20 * i, 500.0), 0.9, 41)] for i in range(40)]
        bp = run("Bp", frames_from(dets))
        self.assertEqual(bp["epoch_breaks"], [])
        self.assertEqual(len(record_ids(bp)), 2)
        self.assertEqual(sorted(x["label"] for x in bp["announcements"]), ["cell phone", "cup"])

    def test_disappearance_and_reappearance(self):
        # Gone for 10 frames: ByteTrack keeps the ID; V0.3 LOST then REAPPEARED; silent; weak return is enough.
        short = [[(PHONE, 0.9, 67)] if i < 10 else [] if i < 30 else [(PHONE, 0.3, 67)] for i in range(50)]
        bp = run("Bp", frames_from(short))
        self.assertEqual(len(events(bp, "reappeared")), 1)
        self.assertEqual(messages(bp), ["cell phone on your left"])
        # Gone for 2 s: ByteTrack drops the ID. A weak-only return is a new, unadmitted track.
        long_weak = [[(PHONE, 0.9, 67)] if i < 10 else [] if i < 70 else [(PHONE, 0.3, 67)] for i in range(110)]
        bp = run("Bp", frames_from(long_weak))
        self.assertEqual(len(record_ids(bp)), 1)
        self.assertEqual(messages(bp), ["cell phone on your left"])
        # A strong return 12 s later is a new claim and is announced again (suppression has lapsed).
        long_strong = [[(PHONE, 0.9, 67)] if i < 10 or i >= 370 else [] for i in range(400)]
        bp = run("Bp", frames_from(long_strong))
        self.assertEqual(messages(bp), ["cell phone on your left"] * 2)
        self.assertTrue(all(len(a["speech_permission"]["support"]) >= 3 for a in bp["announcements"]))

    def test_tracker_outputs_match_b_reproducible_and_support_recomputed(self):
        dets = [[(PHONE, 0.8 if i % 7 else 0.3, 67), ((800.0, 400.0, 900.0, 600.0), 0.4, 41)] for i in range(80)]
        frames = frames_from(dets)
        b, bp = run("B", frames), run("Bp", frames)
        self.assertEqual([[o[:4] for o in log["outputs"]] for log in b["frames"]],
                         [[[o[5], *o[1:4]] for o in log["outputs"]] for log in bp["frames"]])
        self.assertEqual(ss004.canonical(bp), ss004.canonical(run("Bp", frames)))
        for a in bp["announcements"]:
            recomputed = ss004_e2.strong_support(bp["frames"], a)
            self.assertEqual([f for f, _ in recomputed["window_frames"]],
                             [f for f, _ in a["speech_permission"]["support"]])
            self.assertTrue(recomputed["supported"])

    def test_unsupported_counter_flags_b_single_strong_announcements(self):
        dets = [[(PHONE, 0.56 if i == 5 else 0.40, 0)] for i in range(40)]
        b = run("B", frames_from(dets))
        summary, anns = ss004_e2.summarise(b, {"kind": "per_frame", "basis": "synthetic", "object": "cell phone",
                                               "frames": {}, "sha256": "-"}, 40 / FPS)
        self.assertEqual(summary["unsupported_announcements"], 1)
        self.assertEqual(anns[0]["strong_support"]["in_window"], 1)


if __name__ == "__main__":
    unittest.main()

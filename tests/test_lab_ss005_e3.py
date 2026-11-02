"""SS-005 E3 harness: parser, crops, sample freezing, privacy and memory guards, permission isolation.

Synthetic expected outcomes only. Ollama is never contacted: the verifier's
HTTP, socket and memory functions are stubbed.
"""

from __future__ import annotations

import unittest

import numpy as np

from second_sight_lab import ss004, ss005_e3 as e3
from second_sight_lab.errors import ScoringError

NAMES = {0: "person", 41: "cup", 45: "bowl", 67: "cell phone"}
SHAPE = (1080, 1920)
BOX = (100.0, 100.0, 200.0, 300.0)
FPS = 30.0


def frames_from(per_frame):
    out = []
    for dets in per_frame:
        rows = sorted(([*box, score, cls] for box, score, cls in dets), key=lambda r: -r[4])
        out.append(np.asarray(rows, dtype=np.float32).reshape(-1, 6))
    return out


def replay(frames, permission=None):
    return ss004.run_config("A", frames, [i / FPS for i in range(len(frames))], SHAPE, NAMES, None,
                            permission=permission)


GOOD_SOCKETS = {"server": [{"pid": 2, "name": "127.0.0.1:11434 (LISTEN)"},
                           {"pid": 2, "name": "127.0.0.1:11434->127.0.0.1:50000 (ESTABLISHED)"}],
                "gui": [{"pid": 1, "name": "192.168.0.15:5->34.36.133.15:443 (ESTABLISHED)"}]}
MEM = {"swap_used_mb": 4000.0, "free_percent": 45, "ollama_rss_mb": 1800.0, "lab_peak_rss_mb": 300.0, "time": 0}


def stub_verifier(answer="yes", sockets=GOOD_SOCKETS, monitor=None):
    calls = []

    def post(path, payload):
        calls.append(payload)
        return {"response": answer, "total_duration": 1e9}

    v = e3.OllamaVerifier(monitor, post=post, sockets=lambda: sockets, memory=lambda: dict(MEM))
    return v, calls


class ParserTests(unittest.TestCase):
    def test_three_outcomes_and_unparseable(self):
        cases = {"Yes": "SUPPORTED", " yes, it is a cup.": "SUPPORTED", "No.": "REJECTED", "no": "REJECTED",
                 "Unsure": "UNCERTAIN", "Not sure": "UNCERTAIN", "I'm not sure.": "UNCERTAIN",
                 "maybe": "UNCERTAIN", "": "UNPARSEABLE", "A cup on a table": "UNPARSEABLE",
                 "Nope": "UNPARSEABLE", "not a cup": "UNPARSEABLE", "yesterday": "UNPARSEABLE"}
        for text, expected in cases.items():
            self.assertEqual(e3.parse_decision(text), expected, text)


class CropTests(unittest.TestCase):
    def test_padding_clipping_and_minimum_side(self):
        self.assertEqual(e3.crop_box((100, 100, 200, 300), 1920, 1080), (80, 60, 220, 340))
        self.assertEqual(e3.crop_box((0, 0, 1920, 1080), 1920, 1080), (0, 0, 1920, 1080))
        x1, y1, x2, y2 = e3.crop_box((500, 500, 510, 505), 1920, 1080)
        self.assertEqual((x2 - x1, y2 - y1), (64, 64))

    def test_encoded_crop_is_capped(self):
        import cv2

        frame = np.zeros((1080, 1920, 3), np.uint8)
        img = cv2.imdecode(np.frombuffer(e3.encode_crop(frame, (0, 0, 1920, 1080)), np.uint8), cv2.IMREAD_COLOR)
        self.assertEqual(max(img.shape[:2]), e3.MAX_SIDE)


class SampleTests(unittest.TestCase):
    def ann(self, frame, label, track="bt:1"):
        return {"frame": frame, "t": frame / FPS, "track_id": track, "label": label, "bbox": list(BOX),
                "message": f"{label} ahead", "label_max_score": 0.9}

    def test_dedup_keeps_first_occurrence_and_joins_reference(self):
        sources = [("E1", "A", {"r": [self.ann(10, "cup")]}),
                   ("E1", "B", {"r": [self.ann(14, "cup", "bt:9"), self.ann(14, "tie"), self.ann(30, "cup")]})]
        ref = {("E1", "r", "A", 10, "bt:1", "cup"): "correct", ("E1", "r", "B", 14, "bt:1", "tie"): "wrong",
               ("E1", "r", "B", 30, "bt:1", "cup"): "false", ("E1", "r", "B", 14, "bt:9", "cup"): "correct"}
        sample = e3.build_sample(sources, ref)
        self.assertEqual([(s["id"], s["config"], s["frame"], s["label"], s["reference"]) for s in sample],
                         [("S001", "A", 10, "cup", "correct"), ("S002", "B", 14, "tie", "wrong"),
                          ("S003", "B", 30, "cup", "false")])

    def test_missing_reference_is_an_error(self):
        with self.assertRaises(ScoringError):
            e3.build_sample([("E1", "A", {"r": [self.ann(10, "cup")]})], {})


class PrivacyAndResourceTests(unittest.TestCase):
    def test_socket_rules(self):
        self.assertEqual(e3.socket_violations(GOOD_SOCKETS), [])  # the GUI's own traffic is logged, not ours
        for name in ("*:11434 (LISTEN)", "0.0.0.0:11434 (LISTEN)", "10.0.0.2:9->8.8.8.8:443 (ESTABLISHED)"):
            self.assertTrue(e3.socket_violations({"server": [{"pid": 2, "name": name}], "gui": []}), name)
        self.assertEqual(e3.socket_violations({"server": [{"pid": 2, "name": "[::1]:11434 (LISTEN)"}], "gui": []}), [])

    def test_privacy_violation_aborts_before_sending(self):
        bad = {"server": [{"pid": 2, "name": "10.0.0.2:9->8.8.8.8:443 (ESTABLISHED)"}], "gui": []}
        v, calls = stub_verifier(sockets=bad)
        with self.assertRaises(ScoringError):
            v.ask("decision", "cup", b"jpeg", "t")
        self.assertEqual(calls, [])

    def test_request_is_local_deterministic_and_parsed(self):
        v, calls = stub_verifier("No.")
        entry = v.ask("decision", "toilet", b"jpeg", "t")
        self.assertEqual(entry["decision"], "REJECTED")
        self.assertEqual(calls[0]["prompt"], "Is there a toilet in this image? Answer with one word: yes, no, or unsure.")
        self.assertEqual(calls[0]["options"], {"temperature": 0, "top_k": 1, "seed": 0, "num_predict": 8})
        self.assertFalse(calls[0]["stream"])
        self.assertEqual(e3.urlparse(e3.OLLAMA_URL).hostname, "127.0.0.1")

    def test_every_query_is_saved_incrementally_even_when_aborting(self):
        import json
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            monitor = e3.ResourceMonitor(dict(MEM, swap_used_mb=0.0))  # every sample is a strike
            v, _ = stub_verifier("yes", monitor=monitor)
            v.progress = Path(tmp) / "progress.jsonl"
            v.ask("decision", "cup", b"a", "q1")
            v.ask("decision", "cup", b"b", "q2")
            with self.assertRaises(ScoringError):
                v.ask("decision", "cup", b"c", "q3")
            lines = [json.loads(l) for l in v.progress.read_text().splitlines()]
            self.assertEqual([l["tag"] for l in lines], ["q1", "q2", "q3"])

    def test_memory_abort_needs_sustained_pressure(self):
        m = e3.ResourceMonitor(dict(MEM))
        high = dict(MEM, swap_used_mb=MEM["swap_used_mb"] + 2000)
        self.assertIsNone(m.check(high))
        self.assertIsNone(m.check(dict(MEM)))  # recovered: strikes reset
        self.assertIsNone(m.check(high))
        self.assertIsNone(m.check(dict(MEM, free_percent=5)))
        self.assertIsNotNone(m.check(high))


class FakeFrames:
    def get(self, index):
        return np.zeros((1080, 1920, 3), np.uint8)


class PermissionIsolationTests(unittest.TestCase):
    def stream(self):
        # one phone throughout; a cup track whose vote label lacks 3 recent "cup" observations
        mixed = [(BOX, 0.9, 41), (BOX, 0.9, 41), (BOX, 0.95, 45)]
        dets = [[((1500.0, 100.0, 1600.0, 300.0), 0.9, 67)] + ([mixed[i]] if i < 3 else []) for i in range(30)]
        return frames_from(dets)

    def test_p1_changes_only_speech(self):
        frames = self.stream()
        a = replay(frames)
        perm = e3.StrongHistoryPermission()
        p1 = replay(frames, perm)
        self.assertTrue(e3.frames_identical_except_speech(a, p1))
        self.assertEqual(sorted(x["label"] for x in a["announcements"]), ["cell phone", "cup"])
        self.assertEqual([x["label"] for x in p1["announcements"]], ["cell phone"])
        withheld = [d for d in perm.decisions if not d["permitted"]]
        self.assertEqual([(d["label"], len(d["support_frames"])) for d in withheld], [("cup", 2)])

    def test_v1_changes_only_speech_and_uses_the_cache(self):
        frames = self.stream()
        a = replay(frames)
        for answer, expected in (("yes", 2), ("no", 0), ("unsure", 0)):
            v, calls = stub_verifier(answer)
            perm = e3.VerifierPermission("r", FakeFrames(), v, {})
            v1 = replay(frames, perm)
            self.assertTrue(e3.frames_identical_except_speech(a, v1))
            self.assertEqual(len(v1["announcements"]), expected)
            self.assertTrue(all(d["source"] == "replay_extra" for d in perm.decisions))
        v, calls = stub_verifier("no")
        key = next(("r", d["frame"], d["track_id"], d["label"], tuple(d["bbox"])) for d in perm.decisions)
        cached = e3.VerifierPermission("r", FakeFrames(), v, {key: {"decision": "SUPPORTED", "response": "yes"}})
        replay(frames, cached)
        self.assertEqual(cached.decisions[0]["source"], "sample")

    def test_permission_none_keeps_a_identical(self):
        frames = self.stream()
        self.assertEqual(ss004.canonical(replay(frames)), ss004.canonical(ss004.run_config(
            "A", frames, [i / FPS for i in range(len(frames))], SHAPE, NAMES, None)))


class ReviewSheetTests(unittest.TestCase):
    def test_sheet_is_blind_and_listed_in_the_run_manifest(self):
        import json
        import tempfile
        from pathlib import Path

        from second_sight_lab.manifest import RunDirectory

        with tempfile.TemporaryDirectory() as tmp:
            crops = Path(tmp) / "crops"
            crops.mkdir()
            sample = []
            for i, label in enumerate(("toilet", "cell phone"), 1):
                (crops / f"S00{i}.jpg").write_bytes(e3.encode_crop(np.zeros((100, 100, 3), np.uint8), BOX))
                sample.append({"id": f"S00{i}", "label": label, "reference": "wrong", "decision": "REJECTED"})
            run = RunDirectory("test", {}, Path(tmp) / "results")
            e3.write_review_sheet(run, sample, crops)
            self.assertEqual(set(run.outputs), {"review_sheet.html", "review_sheet.csv", "review_key.json"})
            page = (run.path / "review_sheet.html").read_text() + (run.path / "review_sheet.csv").read_text()
            for leak in ("toilet", "cell phone", "wrong", "REJECTED", "S001", "S002"):
                self.assertNotIn(leak, page)
            self.assertEqual(sorted(json.loads((run.path / "review_key.json").read_text()).values()), ["S001", "S002"])


class MetricTests(unittest.TestCase):
    def sample(self):
        rows = [("correct", "SUPPORTED", 0.9, 3), ("correct", "SUPPORTED", 0.6, 3), ("person_poor_box", "UNCERTAIN", 0.7, 3),
                ("wrong", "REJECTED", 0.95, 3), ("wrong", "SUPPORTED", 0.8, 3), ("false", "REJECTED", 0.6, 2),
                ("roll_as_toilet", "UNPARSEABLE", 0.9, 3)]
        return [{"reference": r, "decision": d, "label_max_score": c, "strong_in_window": k} for r, d, c, k in rows]

    def test_confusion_rates_and_oracles(self):
        m = e3.evaluate(self.sample())
        self.assertEqual(m["confusion"]["correct"], {"SUPPORTED": 2, "REJECTED": 0, "UNCERTAIN": 1, "UNPARSEABLE": 0})
        self.assertEqual(m["wrong_claim_acceptance"]["k"], 1)
        self.assertEqual(m["p1_passing_incorrect_rejected"], e3.rate(1, 3))
        self.assertEqual(m["verifier_balanced_accuracy"], round((2 / 3 + 3 / 4) / 2, 4))
        self.assertEqual(m["coverage_definitive"]["k"], 5)
        verdict = e3.feasibility(m, 1.0, False)
        self.assertFalse(verdict["criteria"]["F1"])  # 1 rejected < 10 required
        self.assertFalse(verdict["promising"])

    def test_oracle_threshold_favours_the_baseline(self):
        best = e3.best_threshold_balanced_accuracy([0.9, 0.8, 0.3, 0.2], [True, True, False, False])
        self.assertEqual(best, {"balanced_accuracy": 1.0, "tau": 0.8})


if __name__ == "__main__":
    unittest.main()

"""SS-PERCEPTION-001 X4 lab: synthetic tests only (no model, image, torch or ultralytics needed)."""

from __future__ import annotations

import json
import socket
import sys
import tempfile
import re
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from second_sight_lab import x4
from second_sight_lab import x4_design as d
from second_sight_lab import x2a_taxonomy as xt
from second_sight_lab.errors import ScoringError

READY = lambda: {"ready": True, "problems": []}  # noqa: E731


def categories():
    cats, seen = [], set()

    def add(name, syn):
        if name not in seen:
            seen.add(name)
            cats.append({"id": len(cats) + 1, "name": name, "synset": syn})

    for k, syn in xt.EXACT_SYNSET.items():
        if k not in xt.UNMAPPED:
            add(k.replace(" ", "_"), syn)
    for group in (xt.SUBTYPE, xt.AMBIGUOUS, xt.HOUSEHOLD_OOV, d.UNFAMILIAR_AMBIGUOUS):
        for names in group.values():
            for n in names:
                add(n, n + ".n.99")
    add("lamp", "lamp.n.99")
    return cats


CATS = categories()
V = x4.Vocab(CATS)
CID = {c["name"]: c["id"] for c in CATS}
P = V.index
BOX, PART, FAR = (0, 0, 100, 100), (0, 0, 100, 40), (300, 300, 400, 400)


def ann(aid, name, box, image_id=1):
    return {"id": aid, "image_id": image_id, "category_id": CID[name], "area": (box[2] - box[0]) * (box[3] - box[1]),
            "bbox": [box[0], box[1], box[2] - box[0], box[3] - box[1]], "xyxy": tuple(map(float, box))}


def image(neg=(), not_exh=()):
    return {"id": 1, "neg_category_ids": [CID[n] for n in neg], "not_exhaustive_category_ids": [CID[n] for n in not_exh]}


class VocabTests(unittest.TestCase):
    def test_entries(self):
        self.assertEqual(len(V.entries), 96)
        self.assertEqual(sum(e["kind"] == "F" for e in V.entries), 80)
        self.assertEqual([e["prompt"] for e in V.entries], list(d.PROMPTS))
        glasses = V.entries[P["spectacles"]]
        self.assertEqual(glasses["group"], "glasses")
        self.assertEqual(glasses["accept"], frozenset({CID["spectacles"], CID["sunglasses"]}))
        self.assertEqual(glasses["exact"], CID["spectacles"])
        self.assertIn(CID["shoe"], V.entries[P["boot"]]["accept"])
        hot = V.entries[P["hot dog"]]
        self.assertIsNone(hot["exact"])
        self.assertIn(CID["sausage"], hot["ambiguous"])

    def test_audit(self):
        rows = V.audit_rows()
        self.assertEqual(len(rows), 96)
        md = x4.taxonomy_audit_markdown(CATS)
        self.assertEqual(md.count("\n"), 98)


class StatusTests(unittest.TestCase):
    def st(self, prompt, anns, im, box=BOX):
        return x4.classify_detection(box, P[prompt], anns, im, V)["status"]

    def test_all_statuses(self):
        self.assertEqual(self.st("boot", [ann(1, "shoe", BOX)], image()), x4.CORRECT)
        self.assertEqual(self.st("pen", [ann(1, "pencil", BOX)], image(neg=["pen"])), x4.AMBIGUOUS)
        self.assertEqual(self.st("pen", [ann(1, "lamp", BOX)], image(neg=["pen"])), x4.WRONG_NAME)
        self.assertEqual(self.st("pen", [ann(1, "lamp", BOX)], image()), x4.UNRESOLVED)
        self.assertEqual(self.st("pen", [ann(1, "pen", PART)], image()), x4.LOCALISATION)
        self.assertEqual(self.st("pen", [], image(neg=["pen"])), x4.FALSE_PRESENCE)
        self.assertEqual(self.st("pen", [], image()), x4.UNRESOLVED)

    def test_exhaustive_positive_confirms_and_not_exhaustive_blocks(self):
        anns = [ann(1, "lamp", BOX), ann(2, "pen", FAR)]
        self.assertEqual(self.st("pen", anns, image()), x4.WRONG_NAME)
        self.assertEqual(self.st("pen", anns, image(not_exh=["pen"])), x4.UNRESOLVED)

    def test_unverified_is_never_correct(self):
        # an unannotated real pen: no evidence either way -> unresolved, not correct
        self.assertEqual(self.st("pen", [ann(1, "lamp", FAR)], image()), x4.UNRESOLVED)

    def test_coco_prompt_uses_x2a_sets(self):
        self.assertEqual(self.st("cup", [ann(1, "mug", BOX)], image()), x4.CORRECT)
        self.assertEqual(self.st("dining table", [ann(1, "table", BOX)], image()), x4.AMBIGUOUS)
        self.assertEqual(self.st("hot dog", [ann(1, "lamp", BOX)], image()), x4.UNRESOLVED)


class LiveTests(unittest.TestCase):
    def rows(self, *spec):
        return np.array([[0, 0, 10, 10, s, P[p]] for s, p in spec], float)

    def test_named_and_abstained(self):
        out = x4.live_emulate(self.rows((0.9, "cup"), (0.5, "cup"), (0.6, "pen"), (0.2, "cup")), 0.6, 0.7, V)
        self.assertEqual([(o["score"], o["named"]) for o in out], [(0.9, True), (0.6, False), (0.5, False)])

    def test_max_ten_and_no_t_u(self):
        out = x4.live_emulate(self.rows(*[(0.9 - i / 100, "pen") for i in range(15)]), 0.5, None, V)
        self.assertEqual(len(out), 10)
        self.assertFalse(any(o["named"] for o in out))

    def test_counts_and_recall(self):
        anns = [ann(1, "shoe", BOX), ann(2, "mug", FAR)]
        outs = [{"box": BOX, "score": 0.9, "prompt": P["boot"], "named": True},
                {"box": FAR, "score": 0.4, "prompt": P["cup"], "named": False}]
        v, _ = x4.image_counts(outs, anns, image(), V)
        self.assertEqual(v[x4.COL["U:recalled"]], 1)
        self.assertEqual(v[x4.COL["F:objects"]], 1)
        self.assertEqual(v[x4.COL["F:recalled"]], 0)          # abstentions never recall
        self.assertEqual(v[x4.COL["U:correct"]], 1)

    def test_b0_outputs(self):
        o = x4.b0_outputs([{"box": [0, 0, 1, 1], "score": 0.7, "label": "cell phone"}], V)
        self.assertEqual((o[0]["prompt"], o[0]["named"]), (P["cell phone"], True))


def vec(**kw):
    v = np.zeros(len(x4.COLS))
    for k, val in kw.items():
        v[x4.COL[k.replace("__", ":")]] = val
    return v


class CalibrationTests(unittest.TestCase):
    def test_lowest_threshold_reaching_target(self):
        per = {t: vec(F__correct=80 if t >= 0.4 else 60, F__unresolved=20, U__correct=40 if t >= 0.6 else 10,
                      U__wrong_name_confirmed=10) for t in d.THRESHOLD_GRID}
        c = x4.calibrate(per, 0.78)
        self.assertEqual(c["t_F"], 0.4)
        self.assertEqual(c["t_U"], 0.6)
        self.assertTrue(c["u_calibratable"])

    def test_unresolved_lowers_the_verified_share(self):
        per = {t: vec(F__correct=90, F__unresolved=30) for t in d.THRESHOLD_GRID}
        self.assertIsNone(x4.calibrate(per, 0.8)["t_F"])     # 90/120 = 0.75 < 0.8

    def test_futility(self):
        self.assertIn("NOT PROMISING", x4.dev_futility({"t_F": None, "u_calibratable": True, "t_U": 0.5}, 0.2))
        self.assertIn("INCONCLUSIVE", x4.dev_futility({"t_F": 0.5, "u_calibratable": False, "t_U": None}, None))
        self.assertIn("NOT PROMISING", x4.dev_futility({"t_F": 0.5, "u_calibratable": True, "t_U": 0.5}, 0.04))
        self.assertIsNone(x4.dev_futility({"t_F": 0.5, "u_calibratable": True, "t_U": 0.5}, 0.12))


def stats(**over):
    s = {"H1": {"lower": 0.12, "recall_u_without_top10": 0.13},
         "H2": {"ci": [-0.01, 0.02]},
         "H3_verified": {"ci": [-0.01, 0.01], "b0": 0.80}, "H3_resolved": {"ci": [-0.01, 0.01]},
         "H3u": {"e1_u_verified": 0.78},
         "H4_confirmed": {"ci": [0.7, 1.05], "b0_events": 200}, "H4_possible": {"ci": [0.8, 1.08]},
         "resolved_share_e1": 0.6, "resolved_share_b0": 0.62, "resolved_u_e1": 150}
    for k, v in over.items():
        a, b = k.split("__") if "__" in k else (k, None)
        if b:
            s[a] = {**s[a], b: v}
        else:
            s[a] = v
    return s


class GateTests(unittest.TestCase):
    def dec(self, **over):
        return x4.gates(stats(**over), [])["decision"]

    def test_decisions(self):
        self.assertEqual(self.dec(), "PROMISING")
        self.assertEqual(x4.gates(stats(), ["hash"])["decision"], "INVALID")
        self.assertEqual(self.dec(H1__lower=0.08), "NOT PROMISING")
        self.assertEqual(self.dec(H1__recall_u_without_top10=0.09), "NOT PROMISING")
        self.assertEqual(self.dec(H2__ci=[-0.03, 0.0]), "NOT PROMISING")

    def test_h3(self):
        self.assertEqual(self.dec(H3_verified__ci=[-0.03, 0.0]), "INCONCLUSIVE")
        self.assertEqual(self.dec(H3_verified__ci=[-0.03, 0.0], H3_resolved__ci=[-0.04, 0.0]), "NOT PROMISING")
        self.assertEqual(self.dec(H3u__e1_u_verified=0.70), "INCONCLUSIVE")

    def test_h4(self):
        self.assertEqual(self.dec(H4_possible__ci=[0.9, 1.3]), "INCONCLUSIVE")
        self.assertEqual(self.dec(H4_confirmed__ci=[0.9, 1.3]), "NOT PROMISING")

    def test_h5_makes_it_inconclusive(self):
        self.assertEqual(self.dec(resolved_share_e1=0.45), "INCONCLUSIVE")
        self.assertEqual(self.dec(resolved_share_e1=0.75, resolved_share_b0=0.6), "INCONCLUSIVE")   # differential
        self.assertEqual(self.dec(resolved_u_e1=80), "INCONCLUSIVE")
        self.assertEqual(self.dec(H4_confirmed__b0_events=40), "INCONCLUSIVE")
        # a recall failure is not rescued by unresolvability
        self.assertEqual(self.dec(resolved_share_e1=0.45, H1__lower=0.05), "NOT PROMISING")

    def test_paired_stats_identical_arms(self):
        rng = np.random.default_rng(0)
        m = np.zeros((60, len(x4.COLS)))
        m[:, x4.COL["F:objects"]] = rng.integers(1, 5, 60)
        m[:, x4.COL["F:recalled"]] = np.minimum(m[:, x4.COL["F:objects"]], rng.integers(0, 3, 60))
        m[:, x4.COL["U:objects"]] = rng.integers(0, 4, 60)
        m[:, x4.COL["U:recalled"]] = np.minimum(m[:, x4.COL["U:objects"]], 1)
        m[:, x4.COL["F:correct"]] = rng.integers(0, 4, 60)
        m[:, x4.COL["F:wrong_name_confirmed"]] = rng.integers(0, 2, 60)
        m[0, x4.COL["F:wrong_name_confirmed"]] += 1
        s = x4.paired_stats(m, m.copy(), np.arange(10), resamples=200)
        self.assertEqual(s["H2"]["diff"], 0.0)
        self.assertEqual(s["H2"]["ci"], [0.0, 0.0])
        self.assertEqual(s["H4_confirmed"]["ratio"], 1.0)


class GuardTests(unittest.TestCase):
    def test_network_is_blocked(self):
        with x4.no_network():
            with self.assertRaises(x4.NetworkBlocked):
                socket.create_connection(("example.com", 443), timeout=1)
            with self.assertRaises(x4.NetworkBlocked):
                socket.getaddrinfo("pypi.org", 443)
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            with self.assertRaises(x4.NetworkBlocked):
                s.connect(("127.0.0.1", 9))
            s.close()
            a, b = socket.socketpair()                   # local Unix sockets still work
            a.sendall(b"ok"); self.assertEqual(b.recv(2), b"ok"); a.close(); b.close()
        self.assertIsNot(socket.create_connection, None)

    def test_verify_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "f.bin"; p.write_bytes(b"abc")
            spec = {"name": "f.bin", "bytes": 3, "sha256": None}
            with self.assertRaises(ScoringError):
                x4.verify_file(p, spec)
            good = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
            self.assertEqual(x4.verify_file(p, {**spec, "sha256": good}), good)
            with self.assertRaises(ScoringError):
                x4.verify_file(p, {**spec, "sha256": "0" * 64})
            with self.assertRaises(ScoringError):
                x4.verify_file(p, {**spec, "bytes": 4, "sha256": good})

    def test_requirements_are_cpu_only_and_hash_pinned(self):
        req = x4.parse_requirements()
        self.assertEqual(len(req), 39)
        self.assertEqual(req["torch"][0], "2.15.0+cpu")
        self.assertEqual(req["torchvision"][0], "0.29.2+cpu")
        self.assertEqual(req["ultralytics"][0], "8.4.192")
        self.assertFalse([n for n in req if x4.BANNED_DISTRIBUTIONS.search(n)])
        self.assertNotIn("nvidia-ml-py", req)
        self.assertNotIn("ultralytics-platform", req)

    def test_environment_audit(self):
        dists = {n: v for n, (v, _) in x4.parse_requirements().items()}
        self.assertIn("clip (ultralytics/CLIP @ 7ffa84b) not installed", x4.environment_audit(dists, None))
        dists["clip"] = "1.0"
        self.assertEqual(x4.environment_audit(dists, None), [])
        self.assertTrue(x4.environment_audit({**dists, "nvidia-cudnn-cu12": "9"}, None))
        self.assertTrue(x4.environment_audit({**dists, "torch": "2.15.0"}, None))
        self.assertTrue(x4.environment_audit(dists, "12.8"))

    def test_preflight_images(self):
        dev = [i for i in range(1, 400) if d.split_of(i) == "dev"]
        a, b = x4.preflight_images(dev), x4.preflight_images(list(reversed(dev)))
        self.assertEqual(a, b)
        self.assertEqual(len(a), 20)
        with self.assertRaises(ScoringError):
            x4.preflight_images([i for i in range(1, 50) if d.split_of(i) == "holdout"])

    def test_schema(self):
        ok = np.array([[1, 1, 10, 10, 0.5, 3]], float)
        self.assertEqual(x4.schema_problems(ok, 100, 100), [])
        self.assertTrue(x4.schema_problems(np.array([[1, 1, 10, 10, 0.5, 96]], float), 100, 100))
        self.assertTrue(x4.schema_problems(np.array([[1, 1, 10, 10, 1.5, 3]], float), 100, 100))
        self.assertTrue(x4.schema_problems(np.array([[1, 1, 500, 10, 0.5, 3]], float), 100, 100))
        bad = np.array([[5, 5, 1, 1, 0.5, 3], [1, 1, 10, 10, 0.5, 3], [np.nan, 1, 2, 3, 0.1, 0]], float)
        kept, n = x4.drop_invalid(bad)
        self.assertEqual((len(kept), n), (1, 2))

    def test_stages_refuse_without_approval(self):
        with mock.patch.object(x4, "PREFLIGHT_APPROVED", False), mock.patch.object(x4, "FULL_RUN_APPROVED", False), \
                mock.patch.dict(x4.os.environ, {}, clear=False):
            x4.os.environ.pop(x4.SUPERVISOR_ENV, None)
            with self.assertRaises(ScoringError):
                x4.require_approval("preflight")
            with self.assertRaises(ScoringError):
                x4.require_approval("full")
            with self.assertRaises(ScoringError):
                x4.require_supervised()

    def test_supervisor_time_limit(self):
        sample = {"platform": "linux", "swap_used_mb": 0.0, "free_percent": 60, "ollama_rss_mb": 0.0,
                  "lab_peak_rss_mb": 0.0, "time": 0.0, "cgroup": {"version": 1, "events": {"oom_kill": 0, "max": 0}},
                  "psi": {"full": {"avg10": 0.0}}}
        with tempfile.TemporaryDirectory() as tmp:
            _, s = x4.supervise([sys.executable, "-c", "import time; time.sleep(30)"], label="t", kind="preflight",
                                results_dir=Path(tmp), interval=0.05, sample=lambda pid: sample, ready=READY,
                                time_limit_s=0.3)
        self.assertTrue(s["aborted"])
        self.assertIn("time limit", s["abort_reason"])


if __name__ == "__main__":
    unittest.main()


class SetupTests(unittest.TestCase):
    def test_download_budget_and_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "src.bin"; src.write_bytes(b"x" * 3000)
            import hashlib
            spec = {"name": "w.bin", "bytes": 3000, "sha256": hashlib.sha256(b"x" * 3000).hexdigest()}
            dest = Path(tmp) / "out" / "w.bin"
            b = x4.DownloadBudget(10_000)
            self.assertEqual(x4.download(src.as_uri(), dest, spec, b, chunk=1000), spec["sha256"])
            self.assertEqual(b.used, 3000)
            self.assertEqual(x4.download(src.as_uri(), dest, spec, b), spec["sha256"])   # already verified: no re-fetch
            self.assertEqual(b.used, 3000)
            with self.assertRaises(ScoringError):
                x4.download(src.as_uri(), Path(tmp) / "a.bin", spec, x4.DownloadBudget(2500), chunk=1000)
            with self.assertRaises(ScoringError):
                x4.download(src.as_uri(), Path(tmp) / "b.bin", {**spec, "sha256": "0" * 64}, x4.DownloadBudget(10_000))
            with self.assertRaises(ScoringError):
                x4.download(src.as_uri(), Path(tmp) / "c.bin", {**spec, "bytes": 2000}, x4.DownloadBudget(10_000))
            with self.assertRaises(ScoringError):
                x4.download(src.as_uri(), Path(tmp) / "d.bin", {**spec, "sha256": None}, x4.DownloadBudget(10_000))

    def test_setup_refuses_without_approval(self):
        # The flags are forced off: this test must never reach a real install or download (A3 incident).
        with mock.patch.object(x4, "PREFLIGHT_APPROVED", False), mock.patch.object(x4, "FULL_RUN_APPROVED", False), \
                mock.patch.object(x4, "download", side_effect=AssertionError("real download reached")), \
                mock.patch.object(x4.subprocess, "run", side_effect=AssertionError("real subprocess reached")):
            with self.assertRaises(ScoringError):
                x4.stage_setup("preflight")
            with self.assertRaises(ScoringError):
                x4.stage_setup("full")

    def test_archived_image_hashes(self):
        h = x4.archived_image_hashes()
        self.assertEqual(len(h), 5000)
        self.assertEqual(h["000000000139.jpg"], "ffe0f0cec3b2e27aab1967229cdf0a0d7751dcdd5800322f0b8ac0dffb3b8a8d")


class DirectWheelTests(unittest.TestCase):
    def test_direct_wheels_match_the_pins_and_host(self):
        pins = x4.parse_requirements()
        for key, spec in x4.DIRECT_WHEELS.items():
            self.assertEqual(pins[key], (spec["name"].split("-")[1], spec["sha256"]))
            self.assertTrue(spec["url"].startswith("https://download.pytorch.org/"))
            self.assertNotIn("download-r2", spec["url"])

    def test_pypi_only_requirements_keep_every_pin(self):
        text = x4.REQUIREMENTS.read_text()
        derived = x4.pypi_only_requirements(text)
        self.assertNotIn("--index-url", derived)
        self.assertNotIn("--extra-index-url", derived)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "r.txt"
            p.write_text(derived)
            self.assertEqual(x4.parse_requirements(p), x4.parse_requirements())
            self.assertEqual(len(x4.parse_requirements(p)), 39)

    def test_preflight_budget_fits(self):
        wheels = sum(int(x) for x in re.findall(r"# (\d+) B, uploaded", x4.REQUIREMENTS.read_text()))
        total = wheels + x4.FILES["clip_source"]["bytes"] + x4.FILES["weights"]["bytes"] + x4.FILES["encoder"]["bytes"] \
            + 20 * 400_000      # 20 COCO images, generous upper bound per image
        self.assertLess(total, x4.LIMITS["preflight"]["download_bytes"])

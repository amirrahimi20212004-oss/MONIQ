"""SS-PERCEPTION-001 X4 full-evaluation stages: synthetic, isolated, mocked.

No test here may download anything, load a model or run inference: every
network, subprocess, model and inference entry point is replaced by a mock that
fails the test if reached, and all files live in temporary directories.
"""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from second_sight_lab import x4
from second_sight_lab import x4_design as d
from second_sight_lab import x4_stages as xs
from second_sight_lab.errors import ScoringError
from second_sight_lab.manifest import RunDirectory, build_manifest, sha256_file
from second_sight_lab.splits import AccessLog, SplitViolation
from tests.test_lab_x4 import CATS, CID, V, ann

FORBIDDEN = AssertionError("a test reached real network, subprocess, model or inference code")


_REAL_RUN = __import__("subprocess").run


def _git_only(cmd, *a, **k):
    """Read-only git (manifests, the calibration-commit check) is allowed; any other subprocess fails."""
    if isinstance(cmd, (list, tuple)) and cmd and cmd[0] == "git" and cmd[1] in ("rev-parse", "status", "ls-files", "log"):
        return _REAL_RUN(cmd, *a, **k)
    raise FORBIDDEN


def forbid_real_io():
    """Patches that make every real I/O entry point fail loudly."""
    return [mock.patch.object(x4, "download", side_effect=FORBIDDEN),
            mock.patch("subprocess.run", side_effect=_git_only),
            mock.patch("urllib.request.urlopen", side_effect=FORBIDDEN),
            mock.patch.object(x4, "load_model", side_effect=FORBIDDEN),
            mock.patch.object(x4, "embed", side_effect=FORBIDDEN),
            mock.patch.object(x4, "infer", side_effect=FORBIDDEN)]


class Forbidden:
    def __enter__(self):
        self.ps = forbid_real_io()
        for p in self.ps:
            p.start()
        return self

    def __exit__(self, *a):
        for p in self.ps:
            p.stop()


def random_image(rng, image_id):
    anns, aid = [], image_id * 1000
    names = ["cup", "mug", "chair", "toilet_tissue", "shoe", "plate", "lamp", "table", "person", "coat"]
    for _ in range(rng.integers(0, 6)):
        x, y = rng.uniform(0, 300, 2)
        w, h = rng.uniform(20, 120, 2)
        aid += 1
        anns.append(ann(aid, str(rng.choice(names)), (x, y, x + w, y + h), image_id))
    rows = []
    for _ in range(rng.integers(0, 15)):
        if anns and rng.random() < 0.6:
            a = anns[rng.integers(len(anns))]["xyxy"]
            j = rng.uniform(-8, 8, 4)
            box = (a[0] + j[0], a[1] + j[1], a[2] + j[2], a[3] + j[3])
        else:
            x, y = rng.uniform(0, 300, 2)
            box = (x, y, x + 50, y + 50)
        rows.append([*box, round(float(rng.uniform(0.2, 1.0)), 3), int(rng.integers(0, len(d.PROMPTS)))])
    neg = [CID[n] for n in ("cup", "chair", "shoe") if rng.random() < 0.4]
    im = {"id": image_id, "neg_category_ids": neg,
          "not_exhaustive_category_ids": [CID["plate"]] if rng.random() < 0.2 else []}
    return anns, im, np.array(rows, dtype=float).reshape(-1, 6)


class ThresholdVectorTests(unittest.TestCase):
    def test_fast_path_equals_frozen_image_counts_at_every_threshold(self):
        rng = np.random.default_rng(3)
        anns_by, images, rows = {}, {}, {}
        for i in range(1, 61):
            anns_by[i], images[i], rows[i] = random_image(rng, i)
        tops = {i: x4.live_emulate(rows[i], 2.0, 2.0, V) for i in images}
        fast = xs.threshold_vectors(tops, anns_by, images, V)
        for t in d.THRESHOLD_GRID[::7] + (0.25, 0.26, 0.55, 0.95):
            slow = sum(x4.image_counts(x4.live_emulate(rows[i], t, t, V), anns_by[i], images[i], V)[0] for i in images)
            np.testing.assert_array_equal(fast[round(t, 2)] if round(t, 2) in fast else
                                          xs.threshold_vectors(tops, anns_by, images, V, grid=(t,))[t], slow)

    def test_arm_counts_and_summary(self):
        rng = np.random.default_rng(5)
        anns_by, images, rows = {}, {}, {}
        for i in range(1, 11):
            anns_by[i], images[i], rows[i] = random_image(rng, i)
        out = {i: x4.live_emulate(rows[i], 0.5, 0.6, V) for i in images}
        m = xs.arm_counts(out, list(images), anns_by, images, V)
        self.assertEqual(m.shape, (10, len(x4.COLS)))
        s = xs.summary(m)
        self.assertEqual(s["named"], sum(1 for o in out.values() for x in o if x["named"]))
        self.assertLessEqual(s["confirmed_wrong"], s["possible_wrong"])


def fake_run(results, experiment, config, files):
    run = RunDirectory(experiment, config, results)
    for name, value in files.items():
        run.write_json(name, value)
    with mock.patch("second_sight_lab.manifest.git_state", return_value={"commit": "x", "dirty": False, "dirty_paths": []}):
        run.finalise(build_manifest(experiment=experiment, config=config, datasets=[], seeds=[], started="s", finished="f"))
    return run.path


class LedgerTests(unittest.TestCase):
    def test_time_and_download_ledgers(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = Path(tmp)
            fake_run(r, "x4-supervisor", {"kind": "full"}, {"supervisor.json": {"duration_s": 100.0}})
            fake_run(r, "x4-supervisor", {"kind": "preflight"}, {"supervisor.json": {"duration_s": 999.0}})
            fake_run(r, "x4-fetch", {"split": "dev"}, {"fetch.json": {"bytes_downloaded": 1234}})
            self.assertEqual(xs.time_used_s(r), 100.0)
            self.assertEqual(xs.remaining_time_s(r), xs.TIME_CAP_S - 100.0)
            self.assertEqual(xs.downloads_used(r), xs.PRIOR_DOWNLOAD_BYTES + 1234)
            fake_run(r, "x4-supervisor", {"kind": "full"}, {"supervisor.json": {"duration_s": 7200.0}})
            with self.assertRaises(ScoringError):
                xs.remaining_time_s(r)

    def test_prior_downloads_include_preflight_and_incident(self):
        self.assertEqual(xs.PRIOR_DOWNLOAD_BYTES, 690_357_330)
        self.assertLess(xs.PRIOR_DOWNLOAD_BYTES + 4789 * xs.IMAGE_BYTES_ESTIMATE, xs.DOWNLOAD_CAP)


class SealTests(unittest.TestCase):
    def test_holdout_refused_without_committed_qualifying_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            rec = Path(tmp) / "calibration-v1.json"
            with mock.patch.object(xs, "CALIBRATION_RECORD", rec), Forbidden():
                with self.assertRaises(ScoringError):
                    xs.calibration_record()
                rec.write_text(json.dumps({"qualifies": False, "futility": "NOT PROMISING: x"}))
                with self.assertRaises(ScoringError):
                    xs.calibration_record()

    def test_final_holdout_scoring_is_once_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            xs.holdout_access("score", "run1", Path(tmp), final=True)
            with self.assertRaises(SplitViolation):
                xs.holdout_access("score", "run2", Path(tmp), final=True)
            xs.holdout_access("infer", "run3", Path(tmp))
            xs.holdout_access("infer", "run4", Path(tmp))   # resumable non-final stages log each attempt
            self.assertEqual(len(AccessLog(Path(tmp) / "access_log.jsonl").entries()), 3)

    def test_holdout_stages_check_the_seal_before_any_io(self):
        env = {x4.SUPERVISOR_ENV: "sup"}
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, env), \
                mock.patch.object(xs, "CALIBRATION_RECORD", Path(tmp) / "none.json"), Forbidden(), \
                mock.patch.object(xs, "split_ids", return_value=[1]), \
                mock.patch.object(xs.json, "loads", return_value={"images": []}), \
                mock.patch.object(Path, "read_text", return_value="{}"), \
                mock.patch.object(xs, "frozen_npz", return_value=Path("x")), \
                mock.patch.object(x4, "verify_file", return_value="ok"), \
                mock.patch.object(x4, "archived_image_hashes", return_value={"000000000001.jpg": "h"}), \
                mock.patch.object(xs, "sha256_file", return_value="h"):
            with self.assertRaises(ScoringError):
                xs.stage_fetch("holdout", results_dir=Path(tmp))
            with self.assertRaises(ScoringError):
                xs.stage_infer("holdout", results_dir=Path(tmp))


class CacheTests(unittest.TestCase):
    def test_load_cache_checks_hash_and_split(self):
        dev_id = next(i for i in range(1, 100) if d.split_of(i) == "dev")
        with tempfile.TemporaryDirectory() as tmp:
            cdir = Path(tmp) / "c"; cdir.mkdir()
            np.savez_compressed(cdir / "chunk000.npz", **{str(dev_id): np.zeros((0, 6))})
            run = fake_run(Path(tmp), "x4-infer", {}, {"infer.json": {
                "split": "holdout", "cache_dir": str(cdir), "chunks": {"0": sha256_file(cdir / "chunk000.npz")}}})
            with self.assertRaises(ScoringError):
                xs.load_cache(run, "dev")              # wrong split label
            with self.assertRaises(ScoringError):
                xs.load_cache(run, "holdout")          # a DEV image inside a holdout cache
            run2 = fake_run(Path(tmp), "x4-infer", {"n": 2}, {"infer.json": {
                "split": "dev", "cache_dir": str(cdir), "chunks": {"0": "0" * 64}}})
            with self.assertRaises(ScoringError):
                xs.load_cache(run2, "dev")             # changed chunk

    def test_resumable_inference_reuses_verified_chunks(self):
        ids = sorted(i for i in range(1, 2000) if d.split_of(i) == "dev")[:250]
        calls = []

        def fake_infer(part, npz, path):
            calls.append(list(part))
            np.savez_compressed(path, **{str(i): np.array([[1, 1, 5, 5, 0.9, 0]], float) for i in part})
            return {"head": "YOLOESegment26", "inverted_or_nonfinite_dropped": 0, "schema_problems": [],
                    "latency_s": {"median": 0.1}}

        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {x4.SUPERVISOR_ENV: "sup"}), Forbidden(), \
                mock.patch.object(x4, "CACHE_DIR", Path(tmp) / "cache"), \
                mock.patch.object(xs, "split_ids", return_value=ids), \
                mock.patch.object(xs, "frozen_npz", return_value=Path("npz")), \
                mock.patch.object(x4, "verify_file", return_value="ok"), \
                mock.patch.object(x4, "archived_image_hashes", return_value={f"{i:012d}.jpg": "h" for i in ids}), \
                mock.patch.object(xs.json, "loads", wraps=json.loads), \
                mock.patch.object(Path, "read_text", wraps=Path.read_text, autospec=True) as rt:
            rt.side_effect = lambda self: "{}" if self.name == "lvis_v1_val.json" else Path.read_bytes(self).decode()
            with mock.patch.object(xs, "sha256_file", side_effect=lambda p: "h" if str(p).endswith(".jpg")
                                   else sha256_file(p)), \
                    mock.patch("second_sight_lab.manifest.git_state",
                               return_value={"commit": "x", "dirty": False, "dirty_paths": []}):
                r1 = xs.stage_infer("dev", results_dir=Path(tmp), infer_fn=fake_infer)
                self.assertEqual(len(calls), 3)
                (Path(tmp) / "cache" / "infer-dev" / "chunk001.npz").write_bytes(b"corrupt")
                r2 = xs.stage_infer("dev", results_dir=Path(tmp), infer_fn=fake_infer)
                self.assertEqual(len(calls), 4)            # only the corrupted chunk is redone
                self.assertEqual(json.loads((r2 / "infer.json").read_text())["chunks_reused"], 2)
                self.assertEqual(sorted(xs.load_cache(r2, "dev")), ids)


class A3RegressionTests(unittest.TestCase):
    """The A3 incident: a refusal test reached the real setup once an approval flag was set."""

    def test_approved_flags_still_cannot_reach_real_io_from_tests(self):
        with mock.patch.object(x4, "PREFLIGHT_APPROVED", True), mock.patch.object(x4, "FULL_RUN_APPROVED", True), \
                mock.patch.dict(os.environ, {}, clear=False), Forbidden():
            os.environ.pop(x4.SETUP_CONFIRM_ENV, None)
            os.environ.pop(x4.SUPERVISOR_ENV, None)
            for kind in ("preflight", "full"):
                with self.assertRaises(ScoringError):
                    x4.stage_setup(kind)                       # needs the x4-setup command's confirmation
            for call in (lambda: x4.stage_preflight(), lambda: xs.stage_fetch("dev"), lambda: xs.stage_embed(),
                         lambda: xs.stage_infer("dev"), lambda: xs.stage_calibrate(Path("x")),
                         lambda: xs.stage_score(Path("x"))):
                with self.assertRaises(ScoringError):
                    call()                                     # unsupervised: refused before any I/O

    def test_setup_confirmation_is_set_only_by_the_cli(self):
        src = (Path(x4.__file__).parent / "__main__.py").read_text()
        self.assertEqual(src.count("os.environ[x4.SETUP_CONFIRM_ENV]"), 1)
        for t in Path(__file__).parent.glob("test_*.py"):
            text = t.read_text()
            literal = '"' + "SS_X4_" + 'SETUP_CONFIRM"'      # built at runtime so this file does not match itself
            self.assertNotIn(literal, text, t.name)        # no test may set the CLI-only confirmation


class NoModelImportTests(unittest.TestCase):
    def test_supervisor_with_injected_sampling_imports_no_model_code(self):
        import subprocess as sp
        import sys
        # manifest.environment() imports torch/cv2/ultralytics only to record versions in run manifests; it is
        # stubbed here so the test isolates the supervisor's own imports.
        code = ("import sys, tempfile; from pathlib import Path; from second_sight_lab import manifest, x4\n"
                "manifest.environment = lambda: {}\n"
                "s = {'platform': 'linux', 'swap_used_mb': 0.0, 'free_percent': 60, 'ollama_rss_mb': 0.0,"
                " 'lab_peak_rss_mb': 0.0, 'time': 0.0, 'cgroup': {'version': 1, 'events': {'oom_kill': 0, 'max': 0}},"
                " 'psi': {'full': {'avg10': 0.0}}}\n"
                "with tempfile.TemporaryDirectory() as t:\n"
                "    x4.supervise([sys.executable, '-c', 'pass'], label='t', kind='preflight', results_dir=Path(t),"
                " interval=0.05, sample=lambda pid: s, ready=lambda: {'ready': True, 'problems': []})\n"
                "bad = [m for m in ('torch', 'ultralytics', 'cv2') if m in sys.modules]\n"
                "print('HEAVY' if bad else 'CLEAN', bad)\n")
        out = _REAL_RUN([sys.executable, "-c", code], capture_output=True, text=True, timeout=120,
                        cwd=Path(x4.__file__).parent.parent).stdout
        self.assertIn("CLEAN", out, out)


class MiscTests(unittest.TestCase):
    def test_top10_u_images_and_npz_compare(self):
        anns_by = {i: [ann(i * 10 + k, "shoe", (0, 0, 10, 10), i) for k in range(i % 7)] for i in range(1, 30)}
        top = xs.top10_u_images(list(range(1, 30)), anns_by, V)
        self.assertEqual(len(top), 10)
        self.assertEqual(sorted(xs.top10_u_images(list(range(1, 30)), anns_by, V)), sorted(top))
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "a.npz", Path(tmp) / "b.npz"
            np.savez(a, x=np.ones(3)); np.savez(b, x=np.ones(3))
            self.assertTrue(xs.compare_npz(a, b))
            np.savez(b, x=np.zeros(3))
            self.assertFalse(xs.compare_npz(a, b))

    def test_frozen_constants(self):
        self.assertEqual(xs.SPLIT_SIZES, {"dev": 1245, "holdout": 3564})
        self.assertEqual(xs.EMBED_SHA256, "86b9364b716d77a6b0cf63fd0cc61d7828f5749a07185b2a160e9001ac4f415f")
        self.assertEqual(xs.TIME_CAP_S, 7200)
        self.assertEqual(xs.DOWNLOAD_CAP, 2_000_000_000)


if __name__ == "__main__":
    unittest.main()


class DispatchTests(unittest.TestCase):
    """A4 deviation: a lost `elif` made every X4 stage fall through into E3's stage (E3's gate refused)."""

    def test_each_x4_command_calls_exactly_one_stage_and_never_e3(self):
        from second_sight_lab import __main__ as cli, ss005_e3
        stages = {"x4-fetch": "stage_fetch", "x4-embed": "stage_embed", "x4-infer": "stage_infer",
                  "x4-calibrate": "stage_calibrate", "x4-score": "stage_score"}
        with tempfile.TemporaryDirectory() as tmp, Forbidden(), \
                mock.patch.object(ss005_e3, "stage_e3", side_effect=AssertionError("E3 reached")) as e3, \
                mock.patch.object(cli, "verify_run", return_value={}):
            for cmd, fn in stages.items():
                mocks = {name: mock.MagicMock(return_value=Path(tmp)) for name in stages.values()}
                with mock.patch.multiple(xs, **mocks):
                    args = [cmd] + (["dev"] if cmd in ("x4-fetch", "x4-infer") else [] if cmd == "x4-embed" else ["r"])
                    self.assertEqual(cli.main(args + ["--results-dir", tmp]), 0, cmd)
                    for name, m in mocks.items():
                        self.assertEqual(m.call_count, 1 if name == fn else 0, f"{cmd} -> {name}")
            e3.assert_not_called()

    def test_e3_command_still_reaches_only_its_own_gate(self):
        from second_sight_lab import __main__ as cli, ss005_e3
        with mock.patch.object(ss005_e3, "stage_e3", side_effect=ScoringError("gate")) as e3:
            self.assertEqual(cli.main(["ss005-e3"]), 1)
            e3.assert_called_once()
        self.assertFalse(ss005_e3.LINUX_AMENDMENT_APPROVED)      # E3's gate is untouched


def _npz(path, emb=None, names=None, model="yoloe-26s"):
    emb = np.linspace(-1, 1, 96 * 512, dtype=np.float32).reshape(1, 96, 512) if emb is None else emb
    names = list(d.PROMPTS) if names is None else names
    np.savez_compressed(path, embeddings=emb, names=np.asarray(names, dtype=np.str_), model=np.asarray(model, dtype=np.str_))
    return emb


class EmbeddingGateA5Tests(unittest.TestCase):
    """Amendment A5: the embedding integrity gate, every pass and fail branch, synthetic only."""

    def check(self, fresh_kwargs, assets_ok=True, tamper_frozen=False):
        with tempfile.TemporaryDirectory() as tmp:
            frozen, fresh = Path(tmp) / "frozen.npz", Path(tmp) / "fresh.npz"
            base = _npz(frozen)
            kw = dict(fresh_kwargs)
            if "delta" in kw:
                kw["emb"] = (base.astype(np.float64) + kw.pop("delta")).astype(np.float32)
            _npz(fresh, **kw)
            if tamper_frozen:
                frozen.write_bytes(frozen.read_bytes() + b"x")
            assets = (lambda: None) if assets_ok else mock.Mock(side_effect=ScoringError("weights: SHA-256 mismatch"))
            with mock.patch.object(xs, "EMBED_SHA256", sha256_file(frozen) if not tamper_frozen else "0" * 64), Forbidden():
                return xs.embedding_check(fresh, frozen, verify_assets=assets)

    def test_identical_passes_and_records_diagnostics(self):
        r = self.check({})
        self.assertTrue(r["pass"], r)
        self.assertEqual((r["max_abs_diff"], r["bitwise_identical"], r["rtol"]), (0.0, True, 0.0))
        self.assertAlmostEqual(r["min_cosine"], 1.0, places=6)

    def test_rounding_differences_within_tolerance_pass(self):
        r = self.check({"delta": 9e-8})          # the observed magnitude
        self.assertTrue(r["pass"], r)
        self.assertFalse(r["bitwise_identical"])
        self.assertGreater(r["max_abs_diff"], 0.0)
        self.assertLessEqual(r["max_abs_diff"], 1e-6)

    def test_difference_above_tolerance_fails(self):
        r = self.check({"delta": 5e-6})
        self.assertFalse(r["pass"])
        self.assertTrue(any("exceeds" in p for p in r["problems"]))

    def test_tolerance_is_absolute_not_relative(self):
        with tempfile.TemporaryDirectory() as tmp:
            frozen, fresh = Path(tmp) / "a.npz", Path(tmp) / "b.npz"
            big = np.full((1, 96, 512), 1000.0, np.float32)
            _npz(frozen, emb=big); _npz(fresh, emb=(big + np.float32(0.0625)))   # rel 6e-5, abs 0.0625
            with mock.patch.object(xs, "EMBED_SHA256", sha256_file(frozen)):
                self.assertFalse(xs.embedding_check(fresh, frozen, verify_assets=lambda: None)["pass"])

    def test_altered_prompt_order_fails(self):
        names = list(d.PROMPTS); names[0], names[1] = names[1], names[0]
        self.assertFalse(self.check({"names": names})["pass"])

    def test_altered_prompt_text_or_model_tag_fails(self):
        names = list(d.PROMPTS); names[-1] = "salad plates"
        self.assertFalse(self.check({"names": names})["pass"])
        self.assertFalse(self.check({"model": "yoloe-11s"})["pass"])

    def test_altered_asset_hash_fails(self):
        r = self.check({}, assets_ok=False)
        self.assertFalse(r["pass"])
        self.assertTrue(any("asset hash" in p for p in r["problems"]))

    def test_tampered_frozen_npz_fails(self):
        self.assertFalse(self.check({}, tamper_frozen=True)["pass"])

    def test_nonfinite_values_fail(self):
        emb = np.zeros((1, 96, 512), np.float32); emb[0, 3, 7] = np.nan
        self.assertFalse(self.check({"emb": emb})["pass"])
        emb[0, 3, 7] = np.inf
        self.assertFalse(self.check({"emb": emb})["pass"])

    def test_shape_and_dtype_mismatch_fail(self):
        self.assertFalse(self.check({"emb": np.zeros((1, 95, 512), np.float32), "names": list(d.PROMPTS)[:95]})["pass"])
        self.assertFalse(self.check({"emb": np.zeros((1, 96, 256), np.float32)})["pass"])
        self.assertFalse(self.check({"emb": np.zeros((1, 96, 512), np.float64)})["pass"])

    def test_stage_installs_the_original_frozen_npz_not_the_recomputed_one(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {x4.SUPERVISOR_ENV: "sup"}):
            cache = Path(tmp) / "cache"; cache.mkdir()
            frozen = cache / "preflight-prompts.npz"
            base = _npz(frozen)

            def fake_embed(out):
                _npz(out, emb=(base.astype(np.float64) + 8.9e-8).astype(np.float32))
                return {"npz": str(out), "sha256": sha256_file(out), "prompts": 96}

            with Forbidden(), mock.patch.object(x4, "embed", side_effect=fake_embed), \
                    mock.patch.object(x4, "CACHE_DIR", cache), mock.patch.object(xs, "PREFLIGHT_NPZ", frozen), \
                    mock.patch.object(xs, "FROZEN_NPZ", cache / "prompts-frozen.npz"), \
                    mock.patch.object(xs, "EMBED_SHA256", sha256_file(frozen)), \
                    mock.patch.object(x4, "verify_file", return_value="ok"), \
                    mock.patch("second_sight_lab.manifest.git_state",
                               return_value={"commit": "x", "dirty": False, "dirty_paths": []}):
                run = xs.stage_embed(results_dir=Path(tmp))
                rec = json.loads((run / "embed.json").read_text())
                self.assertTrue(rec["check"]["pass"])
                self.assertFalse(rec["byte_identical_file"])
                self.assertFalse(rec["check"]["bitwise_identical"])          # never reported as bitwise reproducible
                self.assertEqual(sha256_file(cache / "prompts-frozen.npz"), sha256_file(frozen))


class RoutingEndToEndTests(unittest.TestCase):
    """x4-run must build a child command for the named X4 stage only, and that command routes to that stage only."""

    def test_x4_run_child_command_routes_to_exactly_that_stage(self):
        from second_sight_lab import __main__ as cli, ss005_e3, x2a
        stages = {"x4-fetch": ("stage_fetch", ["dev"]), "x4-embed": ("stage_embed", []),
                  "x4-infer": ("stage_infer", ["dev"]), "x4-calibrate": ("stage_calibrate", ["r"]),
                  "x4-score": ("stage_score", ["r"])}
        with tempfile.TemporaryDirectory() as tmp, Forbidden(), \
                mock.patch.object(ss005_e3, "stage_e3", side_effect=AssertionError("E3 reached")), \
                mock.patch.object(x2a, "stage_score", side_effect=AssertionError("X2a reached")), \
                mock.patch.object(cli, "verify_run", return_value={}), \
                mock.patch.object(xs, "remaining_time_s", return_value=7000.0):
            for stage, (fn, extra) in stages.items():
                captured = {}

                def fake_supervise(command, **kw):
                    captured["command"], captured["kw"] = command, kw
                    return Path(tmp), {"exit_code": 0, "aborted": False, "abort_reason": None, "child_run": None,
                                       "duration_s": 0.0, "min_free_percent": 90, "max_child_peak_rss_mb": 1.0}

                with mock.patch.object(x4, "supervise", side_effect=fake_supervise):
                    self.assertEqual(cli.main(["x4-run", "full", stage, *extra, "--results-dir", tmp]), 0)
                cmd = captured["command"]
                self.assertTrue(cmd[0].endswith(".venv-x4/bin/python"), cmd)
                self.assertEqual(cmd[1:], ["-m", "second_sight_lab", stage, *extra])
                self.assertEqual(captured["kw"]["kind"], "full")
                self.assertEqual(captured["kw"]["time_limit_s"], 7000.0)
                mocks = {name: mock.MagicMock(return_value=Path(tmp)) for name, _ in stages.values()}
                with mock.patch.multiple(xs, **mocks):
                    self.assertEqual(cli.main(cmd[3:] + ["--results-dir", tmp]), 0)   # what the child would run
                for name, m in mocks.items():
                    self.assertEqual(m.call_count, 1 if name == fn else 0, f"{stage} -> {name}")

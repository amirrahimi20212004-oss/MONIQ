"""SS-PERCEPTION-001 X4 full evaluation: stage wrappers around the frozen, tested rules in x4.py.

Pre-registration: docs/SS-PERCEPTION-001-X4.md (sections 1-11, amendments A1-A4).
This module adds no scoring rule. Every status, operating point, calibration
rule, bootstrap statistic and gate comes from second_sight_lab.x4 unchanged.

Stages, each run once under the X4 supervisor (`x4-run full <stage> [split]`):
  x4-fetch dev        the DEV images only, verified against the archived Phase 1 hashes
  x4-embed            recompute the 96 prompt embeddings; must equal the frozen preflight NPZ
  x4-infer dev        resumable, chunked cache inference on DEV
  x4-calibrate        DEV-only thresholds, DEV results and the DEV futility rules
  (commit the calibration record: research_evidence/ss-perception-001-x4/calibration-v1.json)
  x4-fetch holdout    refused unless the calibration record is committed and DEV qualified
  x4-infer holdout    same refusal; one logged holdout access
  x4-score            one logged holdout scoring access; gates H0-H5 (amendment A1)

Ledgers: the cumulative wall time of all full-kind supervised stages is capped
at 120 min, and cumulative X4 network downloads at 2.0 GB, including what the
preflight and the A3 incident already fetched.
"""

from __future__ import annotations

import concurrent.futures
import hashlib
import json
import os
import shutil
import subprocess
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import numpy as np

from . import x4
from . import x4_design as d
from .errors import ScoringError
from .manifest import PROJECT_DIR, RESULTS_DIR, RunDirectory, build_manifest, sha256_file, verify_run
from .splits import AccessLog

# ------------------------------------------------------------------ frozen values
SPLIT_DIGESTS = {"dev": "e104ad644ae478f2a65f26d762d264668f5f22f87208896d4c877450ab96a5d3",
                 "holdout": "8847130fcb7cc86bc2001d5713d2d0197a2581e4193356eb4f95b6142ce09624"}
SPLIT_SIZES = {"dev": 1245, "holdout": 3564}
EMBED_SHA256 = "86b9364b716d77a6b0cf63fd0cc61d7828f5749a07185b2a160e9001ac4f415f"   # A3 preflight NPZ
PREFLIGHT_NPZ = x4.CACHE_DIR / "20261112T045853690733Z-x4-preflight-d4ec4d6f-prompts.npz"
FROZEN_NPZ = x4.CACHE_DIR / "prompts-frozen.npz"
# Upper bound of everything X4 fetched before the full run: wheels, weights, encoder, 20 images, CLIP git.
PRIOR_DOWNLOAD_BYTES = 396_776_982 + 31_072_171 + 253_794_476 + 3_225_061 + 5_488_640
DOWNLOAD_CAP = 2_000_000_000
TIME_CAP_S = 7200
DISK_MARGIN = 500_000_000
IMAGE_BYTES_ESTIMATE = 170_000           # mean val2017 JPEG size, generous
CHUNK = 100
FETCH_WORKERS = 8
DECISION_ID = "SS-PERCEPTION-001-X4-holdout-v1"
CALIBRATION_RECORD = PROJECT_DIR / "research_evidence" / "ss-perception-001-x4" / "calibration-v1.json"
ACCESS_LOG = RESULTS_DIR / "access_log.jsonl"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


# ================================================================== split and ledgers
def split_ids(lvis: dict, split: str) -> list[int]:
    covered = [im["id"] for im in lvis["images"] if "/val2017/" in im["coco_url"]]
    ids = d.split(covered)[split]
    if len(ids) != SPLIT_SIZES[split] or d.split_digest(ids) != SPLIT_DIGESTS[split]:
        raise ScoringError(f"{split}: image list differs from the frozen split")
    return ids


def _full_runs(results_dir: Path, experiment: str) -> list[Path]:
    out = []
    for p in sorted(Path(results_dir).glob(f"*-{experiment}-*")):
        m = p / "manifest.json"
        if m.is_file():
            out.append(p)
    return out


def time_used_s(results_dir: Path = RESULTS_DIR) -> float:
    """Cumulative wall time of every full-kind X4 supervised stage so far."""
    total = 0.0
    for p in _full_runs(results_dir, "x4-supervisor"):
        cfg = json.loads((p / "manifest.json").read_text())["config"]
        if cfg.get("kind") == "full" and (p / "supervisor.json").is_file():
            total += float(json.loads((p / "supervisor.json").read_text())["duration_s"])
    return total


def downloads_used(results_dir: Path = RESULTS_DIR) -> int:
    used = PRIOR_DOWNLOAD_BYTES
    for p in _full_runs(results_dir, "x4-fetch"):
        f = p / "fetch.json"
        if f.is_file():
            used += int(json.loads(f.read_text())["bytes_downloaded"])
    return used


def remaining_time_s(results_dir: Path = RESULTS_DIR) -> float:
    left = TIME_CAP_S - time_used_s(results_dir)
    if left <= 0:
        raise ScoringError(f"the 120 min X4 execution cap is spent ({time_used_s(results_dir):.0f} s used)")
    return left


# ================================================================== holdout seal
def calibration_record(check_git: bool = True) -> dict:
    """The committed DEV calibration record. Holdout stages refuse without it, or if DEV did not qualify."""
    if not CALIBRATION_RECORD.is_file():
        raise ScoringError("no committed DEV calibration record; the holdout stays sealed")
    rec = json.loads(CALIBRATION_RECORD.read_text())
    if rec.get("futility") is not None or not rec.get("qualifies"):
        raise ScoringError(f"DEV did not qualify ({rec.get('futility')}); the holdout stays sealed")
    if check_git:
        rel = str(CALIBRATION_RECORD.relative_to(PROJECT_DIR))
        tracked = subprocess.run(["git", "ls-files", "--error-unmatch", rel], cwd=PROJECT_DIR, capture_output=True)
        dirty = subprocess.run(["git", "status", "--porcelain", "--", rel], cwd=PROJECT_DIR,
                               capture_output=True, text=True).stdout.strip()
        if tracked.returncode != 0 or dirty:
            raise ScoringError("the DEV calibration record is not committed unchanged; the holdout stays sealed")
        when = subprocess.run(["git", "log", "-1", "--format=%cI", "--", rel], cwd=PROJECT_DIR,
                              capture_output=True, text=True).stdout.strip()
        rec["_committed_utc"] = when
    run = PROJECT_DIR / "lab_results" / rec["calibration_run"]
    verify_run(run)
    if sha256_file(run / "calibration.json") != rec["calibration_sha256"]:
        raise ScoringError("calibration record does not match its calibration run")
    return rec


def holdout_access(stage: str, run_id: str, results_dir: Path = RESULTS_DIR, final: bool = False) -> dict:
    decision = DECISION_ID if final else f"{DECISION_ID}:{stage}:{run_id}"
    return AccessLog(Path(results_dir) / "access_log.jsonl").request(
        dataset=f"x4-{stage}", split="holdout", purpose="holdout_final", run_id=run_id, decision_id=decision,
        reason=f"X4 {stage} after the committed DEV calibration record")


# ================================================================== fetch
def _fetch_one(name: str, digest: str, dest_dir: Path) -> int:
    p = dest_dir / name
    if p.is_file() and sha256_file(p) == digest:
        return 0
    with urllib.request.urlopen(x4.COCO_IMAGE_URL.format(name=name), timeout=60) as r:
        data = r.read()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ScoringError(f"{name}: SHA-256 differs from the archived Phase 1 value")
    tmp = p.with_suffix(".part")
    tmp.write_bytes(data)
    tmp.rename(p)
    return len(data)


def stage_fetch(split: str, results_dir: Path = RESULTS_DIR) -> Path:
    x4.require_approval("full")
    supervisor = x4.require_supervised()
    lvis = json.loads((x4.DATA_DIR / "lvis" / "lvis_v1_val.json").read_text())
    ids = split_ids(lvis, split)
    config = {"stage": "x4-fetch", "split": split, "supervisor_run": supervisor, "images": len(ids)}
    started = _now()
    run = RunDirectory("x4-fetch", config, results_dir)
    access = None
    if split == "holdout":
        calibration_record()
        access = holdout_access("fetch", run.run_id, results_dir)
    hashes = x4.archived_image_hashes()
    x4.IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    names = [f"{i:012d}.jpg" for i in ids]
    todo = [n for n in names if not ((x4.IMAGE_DIR / n).is_file() and sha256_file(x4.IMAGE_DIR / n) == hashes[n])]
    left = DOWNLOAD_CAP - downloads_used(results_dir)
    need = len(todo) * IMAGE_BYTES_ESTIMATE
    if need > left:
        raise ScoringError(f"projected download {need} B exceeds the remaining X4 cap {left} B")
    free = shutil.disk_usage(x4.IMAGE_DIR).free
    if free < need + DISK_MARGIN:
        raise ScoringError(f"free disk {free} B is below the planned {need} B plus margin")
    got = 0
    with concurrent.futures.ThreadPoolExecutor(FETCH_WORKERS) as pool:
        for b in pool.map(lambda n: _fetch_one(n, hashes[n], x4.IMAGE_DIR), todo):
            got += b
            if got > left:
                raise ScoringError("X4 download cap reached during the fetch")
    bad = [n for n in names if sha256_file(x4.IMAGE_DIR / n) != hashes[n]]
    if bad:
        raise ScoringError(f"{len(bad)} images fail the archived hash")
    out = {"split": split, "images": len(ids), "fetched": len(todo), "bytes_downloaded": got,
           "downloads_used_total": downloads_used(results_dir) + got, "access": access}
    run.write_json("fetch.json", out)
    run.finalise(build_manifest(experiment="x4-fetch", config=config, datasets=[], seeds=[],
                                started=started, finished=_now()))
    return run.path


# ================================================================== embed
EMBED_SHAPE = (1, len(d.PROMPTS), 512)
EMBED_DTYPE = "float32"
EMBED_ATOL = 1e-6        # amendment A5: absolute tolerance only (rtol = 0)
EMBED_MODEL_TAG = "yoloe-26s"


def embedding_check(fresh: Path, frozen: Path, verify_assets=None) -> dict:
    """Amendment A5 integrity gate for recomputed prompt embeddings (technical gate only).

    Passes only if: the frozen NPZ keeps its pinned SHA-256; the model and text-encoder files match their
    pinned SHA-256; both files hold exactly the 96 frozen prompt names in order and the same model tag;
    both embedding arrays have the expected shape and dtype and are finite; and every element differs by
    at most EMBED_ATOL (rtol 0). The maximum difference and minimum cosine are always recorded.
    """
    problems = []
    if sha256_file(frozen) != EMBED_SHA256:
        problems.append("frozen NPZ SHA-256 differs from the pinned preflight value")
    try:
        (verify_assets or (lambda: [x4.verify_file(x4.MODEL_DIR / x4.FILES[k]["name"], x4.FILES[k])
                                    for k in ("weights", "encoder")]))()
    except ScoringError as e:
        problems.append(f"asset hash: {e}")
    out = {"atol": EMBED_ATOL, "rtol": 0.0, "max_abs_diff": None, "min_cosine": None}
    with np.load(fresh, allow_pickle=False) as a, np.load(frozen, allow_pickle=False) as b:
        for tag, z in (("recomputed", a), ("frozen", b)):
            if set(z.files) != {"embeddings", "names", "model"}:
                problems.append(f"{tag}: unexpected fields {sorted(z.files)}")
                continue
            if [str(n) for n in z["names"].tolist()] != list(d.PROMPTS):
                problems.append(f"{tag}: prompt names or order differ from the frozen 96")
            if str(z["model"]) != EMBED_MODEL_TAG:
                problems.append(f"{tag}: model tag {str(z['model'])!r}")
            e = z["embeddings"]
            if tuple(e.shape) != EMBED_SHAPE or str(e.dtype) != EMBED_DTYPE:
                problems.append(f"{tag}: embeddings {tuple(e.shape)} {e.dtype}, expected {EMBED_SHAPE} {EMBED_DTYPE}")
            elif not np.all(np.isfinite(e)):
                problems.append(f"{tag}: non-finite embedding values")
        if not problems:
            x, y = a["embeddings"].astype(np.float64), b["embeddings"].astype(np.float64)
            diff = float(np.max(np.abs(x - y)))
            cos = float(np.min((x * y).sum(-1) / (np.linalg.norm(x, axis=-1) * np.linalg.norm(y, axis=-1))))
            out.update(max_abs_diff=diff, min_cosine=cos, bitwise_identical=bool(np.array_equal(a["embeddings"], b["embeddings"])))
            if not diff <= EMBED_ATOL:
                problems.append(f"max |diff| {diff:.3e} exceeds {EMBED_ATOL:.0e}")
    out["problems"] = problems
    out["pass"] = not problems
    return out


def compare_npz(a: Path, b: Path) -> bool:
    with np.load(a, allow_pickle=False) as x, np.load(b, allow_pickle=False) as y:
        return set(x.files) == set(y.files) and all(np.array_equal(x[k], y[k]) for k in x.files)


def stage_embed(results_dir: Path = RESULTS_DIR) -> Path:
    x4.require_approval("full")
    supervisor = x4.require_supervised()
    if sha256_file(PREFLIGHT_NPZ) != EMBED_SHA256:
        raise ScoringError("the frozen preflight prompt NPZ changed")
    config = {"stage": "x4-embed", "supervisor_run": supervisor, "frozen_sha256": EMBED_SHA256}
    started = _now()
    run = RunDirectory("x4-embed", config, results_dir)
    fresh = x4.CACHE_DIR / f"{run.run_id}-prompts.npz"
    emb = x4.embed(fresh)
    check = embedding_check(fresh, PREFLIGHT_NPZ)               # amendment A5
    run.write_json("embed.json", {"recomputed": emb, "frozen_sha256": EMBED_SHA256, "check": check,
                                  "byte_identical_file": emb["sha256"] == EMBED_SHA256,
                                  "inference_uses": "the original frozen preflight NPZ (not the recomputed one)",
                                  "frozen_npz": str(FROZEN_NPZ)})
    if not check["pass"]:
        raise ScoringError("prompt-embedding integrity gate (A5) failed: " + "; ".join(check["problems"]))
    shutil.copyfile(PREFLIGHT_NPZ, FROZEN_NPZ)
    if sha256_file(FROZEN_NPZ) != EMBED_SHA256:
        raise ScoringError("installed frozen NPZ differs from the preflight NPZ")
    run.finalise(build_manifest(experiment="x4-embed", config=config, datasets=[], seeds=[],
                                started=started, finished=_now()))
    return run.path


def frozen_npz() -> Path:
    if not FROZEN_NPZ.is_file() or sha256_file(FROZEN_NPZ) != EMBED_SHA256:
        raise ScoringError("frozen prompt NPZ missing or changed; run x4-embed")
    return FROZEN_NPZ


# ================================================================== infer (resumable, chunked)
def chunks(ids: list[int], size: int = CHUNK) -> list[list[int]]:
    return [ids[k:k + size] for k in range(0, len(ids), size)]


def load_progress(path: Path) -> dict:
    return json.loads(path.read_text()) if path.is_file() else {}


def verified_chunk(progress: dict, k: int, ids: list[int], path: Path) -> bool:
    e = progress.get(str(k))
    return bool(e and e["ids"] == ids and path.is_file() and sha256_file(path) == e["sha256"])


def stage_infer(split: str, results_dir: Path = RESULTS_DIR, infer_fn=None) -> Path:
    x4.require_approval("full")
    supervisor = x4.require_supervised()
    infer_fn = infer_fn or x4.infer
    lvis = json.loads((x4.DATA_DIR / "lvis" / "lvis_v1_val.json").read_text())
    ids = split_ids(lvis, split)
    npz = frozen_npz()
    for key in ("weights", "encoder"):
        x4.verify_file(x4.MODEL_DIR / x4.FILES[key]["name"], x4.FILES[key])
    hashes = x4.archived_image_hashes()
    bad = [i for i in ids if sha256_file(x4.IMAGE_DIR / f"{i:012d}.jpg") != hashes[f"{i:012d}.jpg"]]
    if bad:
        raise ScoringError(f"{len(bad)} {split} images missing or changed")
    config = {"stage": "x4-infer", "split": split, "supervisor_run": supervisor, "chunk": CHUNK,
              "prompt_npz_sha256": EMBED_SHA256, "split_digest": SPLIT_DIGESTS[split]}
    started = _now()
    run = RunDirectory("x4-infer", config, results_dir)
    access = None
    if split == "holdout":
        calibration_record()
        access = holdout_access("infer", run.run_id, results_dir)
    out_dir = x4.CACHE_DIR / f"infer-{split}"
    out_dir.mkdir(parents=True, exist_ok=True)
    prog_path = out_dir / "progress.json"
    progress = load_progress(prog_path)
    lat, heads, dropped, problems, reused = [], set(), 0, [], 0
    for k, part in enumerate(chunks(ids)):
        path = out_dir / f"chunk{k:03d}.npz"
        if verified_chunk(progress, k, part, path):
            reused += 1
            e = progress[str(k)]
        else:
            r = infer_fn(part, npz, path)
            e = {"ids": part, "sha256": sha256_file(path), "head": r["head"],
                 "dropped": r["inverted_or_nonfinite_dropped"], "problems": r["schema_problems"],
                 "latency_s": r["latency_s"]}
            progress[str(k)] = e
            tmp = prog_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(progress, indent=1))
            tmp.replace(prog_path)
        heads.add(e["head"]); dropped += e["dropped"]; problems += e["problems"]; lat.append(e["latency_s"]["median"])
    if problems:
        raise ScoringError(f"schema problems: {problems[:5]}")
    manifest = {"split": split, "images": len(ids), "chunks": {k: v["sha256"] for k, v in progress.items()},
                "chunks_reused": reused, "head": sorted(heads), "inverted_or_nonfinite_dropped": dropped,
                "median_of_chunk_median_latency_s": float(np.median(lat)), "access": access,
                "cache_dir": str(out_dir)}
    run.write_json("infer.json", manifest)
    run.finalise(build_manifest(experiment="x4-infer", config=config, datasets=[], seeds=[],
                                started=started, finished=_now()))
    return run.path


def load_cache(infer_run: Path, split: str) -> dict:
    """Per-image E1 rows from a verified infer run; every chunk re-hashed; split checked."""
    verify_run(infer_run)
    m = json.loads((Path(infer_run) / "infer.json").read_text())
    if m["split"] != split:
        raise ScoringError(f"{infer_run.name} is a {m['split']} run, not {split}")
    rows = {}
    out_dir = Path(m["cache_dir"])
    for k, digest in sorted(m["chunks"].items(), key=lambda x: int(x[0])):
        path = out_dir / f"chunk{int(k):03d}.npz"
        if sha256_file(path) != digest:
            raise ScoringError(f"{path.name}: cache changed since inference")
        with np.load(path, allow_pickle=False) as z:
            for key in z.files:
                if d.split_of(int(key)) != split:
                    raise ScoringError(f"image {key} in the {split} cache belongs to another split")
                rows[int(key)] = z[key]
    return rows


# ================================================================== scoring inputs
def lvis_index(lvis: dict) -> tuple[dict, dict]:
    images = {im["id"]: im for im in lvis["images"]}
    anns = {}
    for a in lvis["annotations"]:
        anns.setdefault(a["image_id"], []).append({**a, "xyxy": x4.xywh_to_xyxy(a["bbox"])})
    return images, anns


def b0_by_image(claims: list[dict]) -> dict:
    out = {}
    for c in claims:
        out.setdefault(c["image_id"], []).append(c)
    return out


# ================================================================== calibration (DEV only)
def threshold_vectors(outputs_by_image: dict, anns_by: dict, images: dict, vocab: x4.Vocab, grid=d.THRESHOLD_GRID) -> dict:
    """Fast, exact equivalent of summing x4.image_counts(live_emulate(rows, t, t)) over images for every t.

    The status of an output does not depend on t; only whether it is named (score >= t) does. An
    object is recalled at t iff some same-kind, same-group output matching it has score >= t.
    """
    scores, cols, obj_best, obj_cols = [], [], [], []
    for i, outs in outputs_by_image.items():
        anns, im = anns_by.get(i, []), images[i]
        for o in outs:
            s = x4.classify_detection(o["box"], o["prompt"], anns, im, vocab)["status"]
            scores.append(o["score"]); cols.append(x4.COL[f"{vocab.entries[o['prompt']]['kind']}:{s}"])
        for a in anns:
            c = a["category_id"]
            if c in vocab.f_owner:
                kind, k = "F", vocab.f_owner[c]
            elif c in vocab.u_owner:
                kind, k = "U", vocab.u_owner[c]
            else:
                continue
            best = max((o["score"] for o in outs if vocab.entries[o["prompt"]]["kind"] == kind
                        and vocab.entries[o["prompt"]]["group"] == k and x4.iou(o["box"], a["xyxy"]) >= d.MATCH_IOU),
                       default=-1.0)
            obj_best.append(best); obj_cols.append(kind)
    scores, cols = np.array(scores), np.array(cols, dtype=int)
    obj_best, obj_cols = np.array(obj_best), np.array(obj_cols)
    out = {}
    for t in grid:
        v = np.zeros(len(x4.COLS))
        np.add.at(v, cols[scores >= t], 1)
        for kind in x4.KINDS:
            sel = obj_cols == kind
            v[x4.COL[f"{kind}:objects"]] = sel.sum()
            v[x4.COL[f"{kind}:recalled"]] = (obj_best[sel] >= t).sum()
        out[t] = v
    return out


def arm_counts(outputs_by_image: dict, ids: list[int], anns_by: dict, images: dict, vocab: x4.Vocab) -> np.ndarray:
    return np.stack([x4.image_counts(outputs_by_image.get(i, []), anns_by.get(i, []), images[i], vocab)[0]
                     for i in ids]) if ids else np.zeros((0, len(x4.COLS)))


def summary(m: np.ndarray) -> dict:
    tot = m.sum(0)
    vn, vd = x4.verified_share(tot)
    rn, rd = x4.resolved_precision(tot)
    named = sum(tot[x4.COL[f"{k}:{s}"]] for k in x4.KINDS for s in x4.STATUSES)
    out = {"images": int(m.shape[0]), "named": int(named),
           "recall_F": float(tot[x4.COL["F:recalled"]] / max(tot[x4.COL["F:objects"]], 1)),
           "recall_U": float(tot[x4.COL["U:recalled"]] / max(tot[x4.COL["U:objects"]], 1)),
           "objects_F": int(tot[x4.COL["F:objects"]]), "objects_U": int(tot[x4.COL["U:objects"]]),
           "verified_share": float(vn / vd) if vd else None, "resolved_precision": float(rn / rd) if rd else None,
           "confirmed_wrong": int(x4.wrong_counts(tot)), "possible_wrong": int(x4.wrong_counts(tot, include_unresolved=True)),
           "status_counts": {c: int(tot[x4.COL[c]]) for c in x4.COLS if not c.endswith(("objects", "recalled"))}}
    out["resolved_share"] = float(rd / named) if named else None
    return out


def stage_calibrate(infer_run: Path, results_dir: Path = RESULTS_DIR) -> Path:
    from . import x2a
    x4.require_approval("full")
    supervisor = x4.require_supervised()
    lvis = x2a.load_lvis()
    ids = split_ids(lvis, "dev")
    rows = load_cache(Path(infer_run), "dev")
    if sorted(rows) != ids:
        raise ScoringError("DEV cache does not hold exactly the DEV images")
    claims, _, _ = x2a.load_archive_inputs()
    vocab = x4.Vocab(lvis["categories"])
    images, anns_by = lvis_index(lvis)
    config = {"stage": "x4-calibrate", "supervisor_run": supervisor, "infer_run": Path(infer_run).name,
              "split_digest": SPLIT_DIGESTS["dev"], "grid": [d.THRESHOLD_GRID[0], d.THRESHOLD_GRID[-1], 0.01]}
    started = _now()
    run = RunDirectory("x4-calibrate", config, results_dir)
    access = AccessLog(Path(results_dir) / "access_log.jsonl").request(
        dataset="x4-dev", split="development", purpose="tuning", run_id=run.run_id, reason="X4 DEV calibration")
    b0 = {i: x4.b0_outputs(c, vocab) for i, c in b0_by_image(claims).items() if i in set(ids)}
    b0_dev = arm_counts(b0, ids, anns_by, images, vocab)
    target_num, target_den = x4.verified_share(b0_dev.sum(0))
    target = float(target_num / target_den)
    tops = {i: x4.live_emulate(rows[i], 2.0, 2.0, vocab) for i in ids}          # top 10 >= 0.25, none named
    per_t = threshold_vectors(tops, anns_by, images, vocab)
    cal = x4.calibrate(per_t, target)
    e1_at = None
    if cal["t_F"] is not None:
        tu = cal["t_U"] if cal["t_U"] is not None else 2.0
        e1_out = {i: x4.live_emulate(rows[i], cal["t_F"], tu, vocab) for i in ids}
        e1_at = arm_counts(e1_out, ids, anns_by, images, vocab)
    rec_u = summary(e1_at)["recall_U"] if e1_at is not None and cal["t_U"] is not None else None
    futility = x4.dev_futility(cal, rec_u)
    result = {"target_B0_dev_verified_share": target, "calibration": cal, "futility": futility,
              "qualifies": futility is None, "dev_B0": summary(b0_dev),
              "dev_E1_at_thresholds": summary(e1_at) if e1_at is not None else None,
              "per_threshold": {f"{t:.2f}": {"F_verified": [float(x) for x in x4.verified_share(v, ("F",))],
                                             "U_verified": [float(x) for x in x4.verified_share(v, ("U",))],
                                             "U_resolved": float(sum(v[x4.COL[f"U:{s}"]] for s in x4.RESOLVED)),
                                             "recall_U": float(v[x4.COL["U:recalled"]] / max(v[x4.COL["U:objects"]], 1)),
                                             "recall_F": float(v[x4.COL["F:recalled"]] / max(v[x4.COL["F:objects"]], 1))}
                                for t, v in per_t.items()},
              "access": access}
    run.write_json("calibration.json", result)
    run.finalise(build_manifest(experiment="x4-calibrate", config=config, datasets=[], seeds=[],
                                started=started, finished=_now()))
    return run.path


def write_calibration_record(cal_run: Path) -> dict:
    """The file to commit before any holdout stage (done by hand, then committed)."""
    verify_run(cal_run)
    c = json.loads((Path(cal_run) / "calibration.json").read_text())
    rec = {"calibration_run": Path(cal_run).name, "calibration_sha256": sha256_file(Path(cal_run) / "calibration.json"),
           "t_F": c["calibration"]["t_F"], "t_U": c["calibration"]["t_U"], "target": c["target_B0_dev_verified_share"],
           "futility": c["futility"], "qualifies": c["qualifies"], "prompt_npz_sha256": EMBED_SHA256,
           "split_digests": SPLIT_DIGESTS}
    CALIBRATION_RECORD.parent.mkdir(parents=True, exist_ok=True)
    CALIBRATION_RECORD.write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n")
    return rec


# ================================================================== holdout scoring (once)
def top10_u_images(ids: list[int], anns_by: dict, vocab: x4.Vocab) -> np.ndarray:
    counts = np.array([sum(1 for a in anns_by.get(i, []) if a["category_id"] in vocab.u_owner) for i in ids])
    order = sorted(range(len(ids)), key=lambda k: (-counts[k], ids[k]))
    return np.array(order[:10], dtype=int)


def h0_problems(rec: dict, infer_run: Path, results_dir: Path) -> list[str]:
    p = []
    for key in ("weights", "encoder"):
        try:
            x4.verify_file(x4.MODEL_DIR / x4.FILES[key]["name"], x4.FILES[key])
        except ScoringError as e:
            p.append(str(e))
    if rec.get("prompt_npz_sha256") != EMBED_SHA256 or sha256_file(FROZEN_NPZ) != EMBED_SHA256:
        p.append("prompt NPZ hash")
    if rec.get("split_digests") != SPLIT_DIGESTS:
        p.append("split digests")
    started = json.loads((Path(infer_run) / "manifest.json").read_text())["started_utc"]
    committed = rec.get("_committed_utc")
    if not committed or datetime.fromisoformat(committed) >= datetime.fromisoformat(started):
        p.append("holdout inference did not start after the calibration commit")
    for e in AccessLog(Path(results_dir) / "access_log.jsonl").entries():
        if e["split"] == "holdout" and committed and datetime.fromisoformat(e["utc"]) < datetime.fromisoformat(committed):
            p.append(f"holdout access before the calibration commit: {e['dataset']}")
    return p


def stage_score(infer_run: Path, results_dir: Path = RESULTS_DIR) -> Path:
    from . import x2a
    x4.require_approval("full")
    supervisor = x4.require_supervised()
    rec = calibration_record()
    lvis = x2a.load_lvis()
    ids = split_ids(lvis, "holdout")
    config = {"stage": "x4-score", "supervisor_run": supervisor, "infer_run": Path(infer_run).name,
              "calibration_run": rec["calibration_run"], "t_F": rec["t_F"], "t_U": rec["t_U"]}
    started = _now()
    run = RunDirectory("x4-score", config, results_dir)
    access = holdout_access("score", run.run_id, results_dir, final=True)
    rows = load_cache(Path(infer_run), "holdout")
    if sorted(rows) != ids:
        raise ScoringError("HOLDOUT cache does not hold exactly the HOLDOUT images")
    claims, _, _ = x2a.load_archive_inputs()
    vocab = x4.Vocab(lvis["categories"])
    images, anns_by = lvis_index(lvis)
    b0 = {i: x4.b0_outputs(c, vocab) for i, c in b0_by_image(claims).items() if i in set(ids)}
    tu = rec["t_U"] if rec["t_U"] is not None else 2.0
    e1 = {i: x4.live_emulate(rows[i], rec["t_F"], tu, vocab) for i in ids}
    E, B = arm_counts(e1, ids, anns_by, images, vocab), arm_counts(b0, ids, anns_by, images, vocab)
    stats = x4.paired_stats(E, B, top10_u_images(ids, anns_by, vocab))
    problems = h0_problems(rec, Path(infer_run), results_dir)
    decision = x4.gates(stats, problems)
    abst = sum(1 for outs in e1.values() for o in outs if not o["named"])
    result = {"thresholds": {"t_F": rec["t_F"], "t_U": rec["t_U"]}, "stats": stats, **decision,
              "E1": summary(E), "B0": summary(B), "E1_abstentions": abst, "access": access}
    run.write_json("metrics.json", result)
    np.savez_compressed(run.path / "per_image_counts.npz", E=E, B=B, ids=np.array(ids))
    run.outputs["per_image_counts.npz"] = sha256_file(run.path / "per_image_counts.npz")
    run.finalise(build_manifest(experiment="x4-score", config=config, datasets=[], seeds=[2000],
                                started=started, finished=_now()))
    return run.path

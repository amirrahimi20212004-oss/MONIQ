"""SS-PERCEPTION-002 P2-A: discovery headroom on LVIS-annotated objects (P2-DEV only).

Pre-registration: docs/SS-PERCEPTION-002.md section 5, plus amendment P2-A.1
(docs/SS-PERCEPTION-002-P2A.md), frozen before any inference.

Measures recall of *annotated* objects only. It cannot measure proposal
precision, false object claims or exhaustive real-world recall, because LVIS
annotations are not exhaustive (X2a, X4).

Stages (each supervised under the X4 memory rule with the P2-A time ledger):
  p2a-setup         verified model downloads (<= 150 MB), P2-DEV image hashes, P2-DEV ground truth file
  p2a-infer <arm>   B1, C1, C2, C3: chunked, resumable, hash-ledgered inference on P2-DEV only
  p2a-score         recall, union arms, paired bootstrap, Holm, gates A1-A4
P2-TEST (631 images) is never listed, read, inferred or scored by any stage.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import numpy as np

from . import x4
from . import x4_design as d
from .errors import ScoringError
from .manifest import PROJECT_DIR, RESULTS_DIR, RunDirectory, build_manifest, sha256_file, verify_run
from .splits import AccessLog

# ------------------------------------------------------------------ approval and limits
P2A_APPROVED = True   # 2026-11-15 P2-A conditional execution approval (P2-DEV only)
RESULTS = RESULTS_DIR / "p2a"
CACHE = PROJECT_DIR / "lab_cache" / "p2a"
MODEL_DIR = x4.DATA_DIR / "models" / "p2a"
TIME_CAP_S = 3600
DOWNLOAD_CAP = 150_000_000
RSS_CAP_MB = 3000
LATENCY_CAP_S = 0.50

# ------------------------------------------------------------------ split (frozen in the plan)
SALT = "ss-perception-002-split-v1"
DIGESTS = {"p2dev": "ea0c91a572d40655d6c037066d506c54aab82eff924cf4ff22f4bef65a80ffec",
           "p2test": "7791344fa9079d6d44bfe7b82a51fda4b78a2aed855c21fe733d896c075700c0"}
SIZES = {"p2dev": 614, "p2test": 631}


def p2_part(image_id: int) -> str:
    h = int(hashlib.sha256(f"{SALT}:{int(image_id)}".encode()).hexdigest()[:16], 16)
    return "p2dev" if h % 2 == 0 else "p2test"


def p2dev_ids(lvis_images) -> list[int]:
    """The 614 P2-DEV ids. P2-TEST ids are computed only to check the frozen digest, never returned."""
    covered = [im["id"] for im in lvis_images if "/val2017/" in im["coco_url"]]
    dev = d.split(covered)["dev"]                         # X4 DEV only; the X4 holdout is never involved
    parts = {"p2dev": [], "p2test": []}
    for i in dev:
        parts[p2_part(i)].append(i)
    for k in parts:
        if len(parts[k]) != SIZES[k] or d.split_digest(parts[k]) != DIGESTS[k]:
            raise ScoringError(f"{k}: differs from the frozen P2 split")
    return sorted(parts["p2dev"])


def require_p2dev(ids) -> None:
    bad = [i for i in ids if p2_part(i) != "p2dev" or d.split_of(i) != "dev"]
    if bad:
        raise ScoringError(f"{len(bad)} image ids are not P2-DEV; P2-TEST and the X4 holdout stay sealed")


# ------------------------------------------------------------------ models (owner-verified official digests)
MODELS = {
    "B1": {"name": "yolo11n.pt", "bytes": 5613764,
           "sha256": "0ebbc80d4a7680d14987a577cd21342b65ecfd94632bd9a8da63ae6417644ee1",
           "loader": "YOLO", "task": "detect", "nc": 80, "kind": "80-class COCO detector, labels ignored"},
    "C1": {"name": "FastSAM-s.pt", "bytes": 23851578,
           "sha256": "c9f78716a81c7aff0d608ccc73e1b82ab3aaad86005049f6a92106a0be6d0844",
           "loader": "FastSAM", "task": "segment", "nc": 1, "kind": "class-agnostic segmentation / proposal method"},
    "C2": {"name": "yoloe-26s-seg-pf.pt", "bytes": 40003064,
           "sha256": "01605da3f2e0e5325df45d5f5eef8e40b5b5c7d085399be3c33ac638258b150a",
           "loader": "YOLOE", "task": "segment", "nc": None,
           "kind": "prompt-free open-vocabulary segmenter with a built-in vocabulary, labels ignored"},
    "C3": {"name": "yolo26s-objv1-seg.pt", "bytes": 24002461,
           "sha256": "de0f73b0338e9cffbf7e4a505a0d715230192b7229db7a67e520564e92e041ef",
           "loader": "YOLO", "task": "segment", "nc": 365, "kind": "365-category Objects365 segmenter, labels ignored"},
}
for _a, _m in MODELS.items():
    _m["url"] = f"https://github.com/ultralytics/assets/releases/download/v8.4.0/{_m['name']}"
DIGEST_SOURCE = ("official ultralytics/assets v8.4.0 release metadata "
                 "(api.github.com/repos/ultralytics/assets/releases/tags/v8.4.0), supplied by the owner 2026-11-15; "
                 "the endpoint is refused to this session (HTTP 403), so every file is re-hashed before use")
INFERRED = ("B1", "C1", "C2", "C3")
CANDIDATES = ("C1", "C2", "C3")

# ------------------------------------------------------------------ frozen rules
PREDICT = {"imgsz": 640, "conf": 0.001, "iou": 0.7, "max_det": 300, "agnostic_nms": True, "retina_masks": False}
STORE_TOP = 50
KS = (10, 20, 50)
PRIMARY_K = 10
MATCH_IOU = 0.5
CHUNK = 100
BOOT = {"resamples": 2000, "seed": 0}
ALPHA = 0.025                      # one-sided; equals the lower end of a two-sided 95% interval
A1_MARGIN, A2_MARGIN = 0.10, 0.0
GROUPS = ("all", "F", "OOV", "OOV_strict", "OOV_coco_ambiguous", "OOV_o365", "OOV_not_o365", "H",
          "small", "medium", "large")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


# ================================================================== geometry and matching
def box_iou_matrix(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """(n, 4) x (m, 4) xyxy -> (n, m) IoU."""
    if len(a) == 0 or len(b) == 0:
        return np.zeros((len(a), len(b)))
    ix = np.clip(np.minimum(a[:, None, 2], b[None, :, 2]) - np.maximum(a[:, None, 0], b[None, :, 0]), 0, None)
    iy = np.clip(np.minimum(a[:, None, 3], b[None, :, 3]) - np.maximum(a[:, None, 1], b[None, :, 1]), 0, None)
    inter = ix * iy
    area = lambda x: (x[:, 2] - x[:, 0]) * (x[:, 3] - x[:, 1])
    union = area(a)[:, None] + area(b)[None, :] - inter
    return np.where(union > 0, inter / np.maximum(union, 1e-12), 0.0)


def agnostic_nms(rows: np.ndarray, iou: float = PREDICT["iou"]) -> np.ndarray:
    """rows (n, >=5) xyxy + score: greedy class-agnostic NMS, highest score first (stable)."""
    if len(rows) == 0:
        return rows[:0]
    order = np.argsort(-rows[:, 4], kind="stable")
    rows = rows[order]
    keep, M = [], box_iou_matrix(rows[:, :4], rows[:, :4])
    alive = np.ones(len(rows), bool)
    for k in range(len(rows)):
        if alive[k]:
            keep.append(k)
            alive &= ~(M[k] > iou)
            alive[k] = False
    return rows[keep]


def valid(rows: np.ndarray) -> np.ndarray:
    if len(rows) == 0:
        return rows.reshape(0, rows.shape[1] if rows.ndim == 2 else 5)
    ok = np.all(np.isfinite(rows[:, :5]), axis=1) & (rows[:, 2] > rows[:, 0]) & (rows[:, 3] > rows[:, 1])
    return rows[ok]


def match_one_to_one(iou: np.ndarray, thr: float = MATCH_IOU) -> np.ndarray:
    """iou (proposals in rank order, objects). Greedy in proposal rank order: each proposal takes the
    unmatched object with the highest IoU >= thr. Returns a boolean vector over objects (recalled once)."""
    found = np.zeros(iou.shape[1], bool)
    for p in range(iou.shape[0]):
        cand = np.where(~found & (iou[p] >= thr))[0]
        if len(cand):
            found[cand[np.argmax(iou[p, cand])]] = True
    return found


def match_any(iou: np.ndarray, thr: float = MATCH_IOU) -> np.ndarray:
    return (iou >= thr).any(axis=0) if iou.size else np.zeros(iou.shape[1], bool)


def union_rows(b0: np.ndarray, cand: np.ndarray, k_add: int = PRIMARY_K, thr: float = MATCH_IOU) -> tuple[np.ndarray, int]:
    """B0 claims first (score order), then candidate regions in score order whose IoU with every B0 claim
    is < thr, up to k_add. Returns (rows in rank order, number added)."""
    b0 = b0[np.argsort(-b0[:, 4], kind="stable")] if len(b0) else b0.reshape(0, 5)
    if len(cand) and len(b0):
        ok = box_iou_matrix(cand[:, :4], b0[:, :4]).max(axis=1) < thr
        cand = cand[ok]
    add = cand[:k_add]
    return (np.concatenate([b0[:, :5], add[:, :5]]) if len(add) else b0[:, :5]), int(len(add))


# ================================================================== ground-truth groups (metadata only)
def normalise(name: str) -> str:
    name = re.sub(r"\(.*?\)", "", name.lower()).replace("_", " ").replace("-", " ")
    return re.sub(r"\s+", " ", name).strip()


def o365_names(path: Optional[Path] = None) -> set:
    import yaml
    path = path or (PROJECT_DIR / ".venv-x4" / "lib" / "python3.13" / "site-packages" / "ultralytics" / "cfg" /
                    "datasets" / "Objects365.yaml")
    names = yaml.safe_load(Path(path).read_text())["names"]
    out = set()
    for n in (names.values() if isinstance(names, dict) else names):
        for part in str(n).split("/"):
            out.add(normalise(part))
    return out


def object_groups(categories: list[dict], o365: set) -> dict:
    """LVIS category id -> frozen group flags. F = ACCEPTed by a COCO class (X2a taxonomy); OOV = all others."""
    from .x2a_taxonomy import EXACT_SYNSET, Taxonomy
    tax = Taxonomy(categories, list(EXACT_SYNSET))
    amb = set().union(*tax.ambiguous.values())
    house = set().union(*tax.household.values())
    out = {}
    for c in categories:
        cid = c["id"]
        f = cid in tax.accept_owner
        names = {normalise(c["name"])} | {normalise(s) for s in c.get("synonyms", [])}
        rep = bool(names & o365)
        out[cid] = {"F": f, "OOV": not f, "OOV_coco_ambiguous": (not f) and cid in amb,
                    "OOV_strict": (not f) and cid not in amb, "OOV_o365": (not f) and rep,
                    "OOV_not_o365": (not f) and not rep, "H": cid in house}
    return out


def size_group(area: float) -> str:
    return "small" if area < 32 ** 2 else "medium" if area < 96 ** 2 else "large"


# ================================================================== per-image scoring
def image_recall(rows: np.ndarray, gt: list[dict], k: int, one_to_one: bool = True) -> dict:
    """rows in rank order (score-sorted by the caller); gt objects with 'xyxy' and 'groups'."""
    top = rows[:k]
    boxes = np.array([g["xyxy"] for g in gt], float).reshape(-1, 4)
    iou = box_iou_matrix(top[:, :4], boxes) if len(top) else np.zeros((0, len(gt)))
    found = match_one_to_one(iou) if one_to_one else match_any(iou)
    out = {}
    for grp in GROUPS:
        sel = [j for j, g in enumerate(gt) if grp == "all" or g["groups"].get(grp) or g.get("size") == grp]
        out[grp] = (int(found[sel].sum()), len(sel))
    return out


def ranked(rows) -> np.ndarray:
    """Valid rows (xyxy, score) in descending score order (stable)."""
    rows = np.asarray(rows, float)
    if rows.size == 0:
        return np.zeros((0, 5))
    rows = valid(rows.reshape(-1, rows.shape[-1])[:, :5])
    return rows[np.argsort(-rows[:, 4], kind="stable")]


# ================================================================== statistics and gates
def boot_weights(n: int) -> np.ndarray:
    rng = np.random.default_rng(BOOT["seed"])
    idx = rng.integers(0, n, size=(BOOT["resamples"], n))
    return np.stack([np.bincount(r, minlength=n) for r in idx]).astype(float)


def recall_diff(W: np.ndarray, fa: np.ndarray, fb: np.ndarray, tot: np.ndarray) -> tuple[float, np.ndarray]:
    point = (fa.sum() - fb.sum()) / max(tot.sum(), 1)
    den = np.maximum(W @ tot, 1e-12)
    return float(point), (W @ fa - W @ fb) / den


def holm(dists: dict, margin: float, strict: bool, alpha: float = ALPHA) -> dict:
    """Holm step-down on bootstrap distributions. A candidate passes when its Holm-adjusted one-sided
    lower bound exceeds the margin (>= for A1, > for A2)."""
    m = len(dists)
    p = {c: (1 + int(np.sum(v <= margin))) / (len(v) + 1) for c, v in dists.items()}
    out, still = {}, True
    for i, c in enumerate(sorted(dists, key=lambda c: (p[c], c))):
        level = alpha / (m - i)
        lb = float(np.percentile(dists[c], 100 * level))
        ok = still and (lb > margin if strict else lb >= margin)
        out[c] = {"p_one_sided": p[c], "holm_level": level, "holm_lower": lb, "pass": bool(ok),
                  "unadjusted_95": [float(np.percentile(dists[c], 2.5)), float(np.percentile(dists[c], 97.5))]}
        still = still and ok
    return out


def gate_decision(a1: dict, a2: dict, a3: dict, a4: dict) -> dict:
    per = {}
    for c in CANDIDATES:
        g = {"A1": "PASS" if a1[c]["pass"] else "FAIL", "A2": "PASS" if a2[c]["pass"] else "FAIL",
             "A3": "PASS" if a3[c]["pass"] else "FAIL", "A4": a4[c]["level"]}
        g["all"] = all(v == "PASS" for v in g.values())
        per[c] = g
    passing = [c for c in CANDIDATES if per[c]["all"]]
    best = max(passing, key=lambda c: (a1[c]["point"], c)) if passing else None    # frozen tie rule
    return {"per_candidate": per, "passing": passing, "best": best,
            "decision": "PROCEED to P2-B (separate approval)" if passing else "STOP the discovery-first route at P2-A"}


# ================================================================== guards and helpers
def require() -> str:
    if not P2A_APPROVED:
        raise ScoringError("P2-A is not approved")
    return x4.require_supervised()


def access(stage: str, run_id: str) -> dict:
    return AccessLog(RESULTS / "access_log.jsonl").request(
        dataset="p2a-p2dev", split="development", purpose="development_report", run_id=run_id,
        reason=f"P2-A {stage} on P2-DEV only")


def run_dirs(experiment: str) -> list[Path]:
    return sorted(p for p in RESULTS.glob(f"*-{experiment}-*") if (p / "manifest.json").is_file())


SUPERVISOR_EXPERIMENT = "x4-supervisor"   # x4.supervise names its run directories this way; RESULTS holds only P2-A runs


def time_used_s() -> float:
    t = 0.0
    for p in run_dirs(SUPERVISOR_EXPERIMENT):
        if (p / "supervisor.json").is_file():
            t += float(json.loads((p / "supervisor.json").read_text())["duration_s"])
    return t


def remaining_time_s() -> float:
    left = TIME_CAP_S - time_used_s()
    if left <= 0:
        raise ScoringError(f"the 60 min P2-A cap is spent ({time_used_s():.0f} s)")
    return left


def gt_file() -> Path:
    return CACHE / "p2dev_gt.json"


def load_gt() -> tuple[dict, dict]:
    setup = run_dirs("p2a-setup")
    if not setup:
        raise ScoringError("run p2a-setup first")
    verify_run(setup[-1])
    rec = json.loads((setup[-1] / "setup.json").read_text())
    if sha256_file(gt_file()) != rec["gt_sha256"]:
        raise ScoringError("P2-DEV ground-truth file changed since setup")
    gt = json.loads(gt_file().read_text())
    images = {int(k): v for k, v in gt["images"].items()}
    require_p2dev(images)
    return images, rec


# ================================================================== stages
def stage_setup() -> Path:
    supervisor = require()
    from . import x2a
    lvis = x2a.load_lvis()
    ids = p2dev_ids(lvis["images"])
    config = {"stage": "p2a-setup", "supervisor_run": supervisor, "models": {a: m["sha256"] for a, m in MODELS.items()},
              "digest_source": DIGEST_SOURCE, "split_digest": DIGESTS["p2dev"]}
    started = _now()
    RESULTS.mkdir(parents=True, exist_ok=True)
    run = RunDirectory("p2a-setup", config, RESULTS)
    acc = access("setup", run.run_id)
    budget = x4.DownloadBudget(DOWNLOAD_CAP)
    got = {}
    for a, m in MODELS.items():
        dest = MODEL_DIR / m["name"]
        before = dest.is_file()
        got[a] = x4.download(m["url"], dest, m, budget)
        got[a + "_already_present"] = before
    hashes = x4.archived_image_hashes()
    bad = [i for i in ids if sha256_file(x4.IMAGE_DIR / f"{i:012d}.jpg") != hashes[f"{i:012d}.jpg"]]
    if bad:
        raise ScoringError(f"{len(bad)} P2-DEV images missing or not matching the archived hash")
    groups = object_groups(lvis["categories"], o365_names())
    keep = set(ids)
    images = {i: {"objects": []} for i in ids}
    meta = {im["id"]: im for im in lvis["images"] if im["id"] in keep}
    for i in ids:
        images[i].update({"width": meta[i]["width"], "height": meta[i]["height"]})
    for a in lvis["annotations"]:
        if a["image_id"] in keep:
            x, y, w, h = a["bbox"]
            images[a["image_id"]]["objects"].append(
                {"id": a["id"], "category_id": a["category_id"], "xyxy": [x, y, x + w, y + h], "area": a["area"],
                 "size": size_group(a["area"]), "groups": groups[a["category_id"]], "segmentation": a["segmentation"]})
    del lvis
    CACHE.mkdir(parents=True, exist_ok=True)
    gt_file().write_text(json.dumps({"split": "p2dev", "images": {str(k): v for k, v in images.items()}}))
    counts = {g: sum(1 for im in images.values() for o in im["objects"]
                     if g == "all" or o["groups"].get(g) or o["size"] == g) for g in GROUPS}
    rec = {"images": len(ids), "objects_by_group": counts, "downloads": got, "download_bytes": budget.used,
           "gt_sha256": sha256_file(gt_file()), "access": acc, "digest_source": DIGEST_SOURCE}
    if counts["OOV"] != 3334 or counts["all"] != 5635 or counts["F"] != 2301:
        raise ScoringError(f"P2-DEV object counts differ from the frozen plan: {counts}")
    run.write_json("setup.json", rec)
    run.finalise(build_manifest(experiment="p2a-setup", config=config, datasets=[], seeds=[], started=started,
                                finished=_now()))
    return run.path


def load_arm_model(arm: str):
    """Load one verified local model inside the X4 guards (no install, no download, no network)."""
    m = MODELS[arm]
    for k, v in x4.GUARD_ENV.items():
        os.environ[k] = v
    import ultralytics
    path = MODEL_DIR / m["name"]
    x4.patch_ultralytics({m["name"]: path})
    x4.verify_file(path, m)
    model = getattr(ultralytics, m["loader"])(str(path))
    names = model.names
    nc = len(names)
    head = type(model.model.model[-1]).__name__
    info = {"arm": arm, "file": m["name"], "sha256": m["sha256"], "task": model.task, "nc": nc, "head": head,
            "end2end": bool(getattr(model.model.model[-1], "end2end", False)), "kind": m["kind"]}
    if model.task != m["task"] or (m["nc"] is not None and nc != m["nc"]):
        raise ScoringError(f"{arm}: architecture differs from the approved model: {info}")
    return model, info


def rasterise(polys, h: int, w: int) -> np.ndarray:
    import cv2
    mask = np.zeros((h, w), np.uint8)
    pts = [np.asarray(p, float).reshape(-1, 2).round().astype(np.int32) for p in polys if len(p) >= 6 or np.size(p) >= 6]
    if pts:
        cv2.fillPoly(mask, pts, 1)
    return mask.astype(bool)


def mask_iou_matrix(pred_polys: list, gt_objs: list, h: int, w: int) -> np.ndarray:
    gts = [rasterise(o["segmentation"], h, w) for o in gt_objs]
    out = np.zeros((len(pred_polys), len(gts)))
    for i, p in enumerate(pred_polys):
        pm = rasterise([p], h, w) if p is not None and len(p) else np.zeros((h, w), bool)
        for j, g in enumerate(gts):
            inter = np.logical_and(pm, g).sum()
            uni = np.logical_or(pm, g).sum()
            out[i, j] = inter / uni if uni else 0.0
    return out


def infer_chunk(model, ids: list[int], images: dict, arm: str, path: Path) -> dict:
    import cv2
    rows, masks, lat, n_raw = {}, {}, [], {}
    with x4.no_network():
        for i in ids:
            img = cv2.imread(str(x4.IMAGE_DIR / f"{i:012d}.jpg"))
            t0 = time.perf_counter()
            r = model.predict(img, device="cpu", verbose=False, **PREDICT)[0]
            lat.append(time.perf_counter() - t0)
            b = r.boxes
            a = np.concatenate([b.xyxy.numpy(), b.conf.numpy()[:, None]], 1).astype(np.float64) if len(b) else np.zeros((0, 5))
            order = np.argsort(-a[:, 4], kind="stable")
            a = a[order]
            ok = np.all(np.isfinite(a), axis=1) & (a[:, 2] > a[:, 0]) & (a[:, 3] > a[:, 1]) if len(a) else np.zeros(0, bool)
            n_raw[str(i)] = [int(len(a)), int((~ok).sum())]
            keep = np.where(ok)[0][:STORE_TOP]
            rows[str(i)] = a[keep]
            if r.masks is not None:
                polys = [r.masks.xy[int(order[k])] for k in keep]
                im = images[i]
                masks[str(i)] = mask_iou_matrix(polys, im["objects"], im["height"], im["width"])
    np.savez_compressed(path, **{f"rows_{k}": v for k, v in rows.items()}, **{f"miou_{k}": v for k, v in masks.items()})
    return {"latency_s": lat, "raw_counts": n_raw, "sha256": sha256_file(path), "ids": ids}


def stage_infer(arm: str) -> Path:
    supervisor = require()
    if arm not in INFERRED:
        raise ScoringError(f"unknown inferred arm {arm}")
    images, setup = load_gt()
    ids = sorted(images)
    hashes = x4.archived_image_hashes()
    if any(sha256_file(x4.IMAGE_DIR / f"{i:012d}.jpg") != hashes[f"{i:012d}.jpg"] for i in ids):
        raise ScoringError("a P2-DEV image changed since setup")
    config = {"stage": "p2a-infer", "arm": arm, "supervisor_run": supervisor, "predict": PREDICT,
              "store_top": STORE_TOP, "chunk": CHUNK, "model_sha256": MODELS[arm]["sha256"]}
    started = _now()
    run = RunDirectory("p2a-infer", config, RESULTS)
    acc = access(f"infer-{arm}", run.run_id)
    model, info = load_arm_model(arm)
    out_dir = CACHE / f"infer-{arm}"
    out_dir.mkdir(parents=True, exist_ok=True)
    prog_path = out_dir / "progress.json"
    progress = json.loads(prog_path.read_text()) if prog_path.is_file() else {}
    reused = 0
    for k in range(0, len(ids), CHUNK):
        part, path = ids[k:k + CHUNK], out_dir / f"chunk{k // CHUNK:03d}.npz"
        e = progress.get(str(k // CHUNK))
        if e and e["ids"] == part and e.get("config") == config_key(arm) and path.is_file() and sha256_file(path) == e["sha256"]:
            reused += 1
            continue
        res = infer_chunk(model, part, images, arm, path)
        progress[str(k // CHUNK)] = {**res, "config": config_key(arm)}
        tmp = prog_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(progress))
        tmp.replace(prog_path)
    lat = np.array([v for e in progress.values() for v in e["latency_s"]])
    warm = lat[1:] if len(lat) > 1 else lat
    out = {"arm": arm, "model": info, "images": len(ids), "chunks": {k: v["sha256"] for k, v in progress.items()},
           "chunks_reused": reused, "latency_s": {"first": float(lat[0]), "median": float(np.median(warm)),
                                                  "p95": float(np.percentile(warm, 95)), "max": float(warm.max())},
           "raw_counts": {i: c for e in progress.values() for i, c in e["raw_counts"].items()},
           "cache_dir": str(out_dir), "access": acc}
    run.write_json("infer.json", out)
    run.finalise(build_manifest(experiment="p2a-infer", config=config, datasets=[], seeds=[], started=started,
                                finished=_now()))
    return run.path


def config_key(arm: str) -> str:
    return hashlib.sha256(json.dumps({"predict": PREDICT, "store_top": STORE_TOP, "model": MODELS[arm]["sha256"]},
                                     sort_keys=True).encode()).hexdigest()


def load_arm_cache(infer_run: Path, arm: str, ids: list[int]) -> tuple[dict, dict]:
    verify_run(infer_run)
    m = json.loads((Path(infer_run) / "infer.json").read_text())
    if m["arm"] != arm:
        raise ScoringError(f"{infer_run.name} is arm {m['arm']}, not {arm}")
    rows, miou = {}, {}
    out_dir = Path(m["cache_dir"])
    for k, digest in m["chunks"].items():
        path = out_dir / f"chunk{int(k):03d}.npz"
        if sha256_file(path) != digest:
            raise ScoringError(f"{arm} {path.name}: cache changed since inference")
        with np.load(path, allow_pickle=False) as z:
            for key in z.files:
                kind, i = key.split("_", 1)
                (rows if kind == "rows" else miou)[int(i)] = z[key]
    require_p2dev(rows)
    if sorted(rows) != sorted(ids):
        raise ScoringError(f"{arm}: cache images differ from P2-DEV")
    return rows, miou


def load_b2(ids: list[int]) -> dict:
    """Archived X4 DEV YOLOE-26S (96 prompts) rows for P2-DEV keys only; labels dropped; class-agnostic NMS."""
    from . import x4_stages as xs
    run = sorted((x4.PROJECT_DIR / "lab_results").glob("*-x4-infer-*"))
    run = [p for p in run if json.loads((p / "infer.json").read_text()).get("split") == "dev"][-1]
    verify_run(run)
    m = json.loads((run / "infer.json").read_text())
    want, out = {str(i) for i in ids}, {}
    for k, digest in m["chunks"].items():
        path = Path(m["cache_dir"]) / f"chunk{int(k):03d}.npz"
        if sha256_file(path) != digest:
            raise ScoringError(f"B2 {path.name}: X4 DEV cache changed")
        with np.load(path, allow_pickle=False) as z:
            for key in set(z.files) & want:               # P2-TEST keys are never read
                rows = valid(np.asarray(z[key], float)[:, :5])
                out[int(key)] = agnostic_nms(rows)[:STORE_TOP]
    require_p2dev(out)
    if sorted(out) != sorted(ids):
        raise ScoringError("B2: X4 DEV cache does not cover P2-DEV")
    return out


def stage_score() -> Path:
    supervisor = require()
    from . import x2a
    images, setup = load_gt()
    ids = sorted(images)
    config = {"stage": "p2a-score", "supervisor_run": supervisor, "ks": KS, "match_iou": MATCH_IOU,
              "primary_k": PRIMARY_K, "boot": BOOT, "alpha": ALPHA, "a1_margin": A1_MARGIN, "a2_margin": A2_MARGIN}
    started = _now()
    run = RunDirectory("p2a-score", config, RESULTS)
    acc = access("score", run.run_id)
    claims, _, _ = x2a.load_archive_inputs()
    keep = set(ids)
    b0 = {i: [] for i in ids}
    for c in claims:
        if c["image_id"] in keep:
            b0[c["image_id"]].append(list(c["box"]) + [float(c["score"])])
    arms = {"B0": {i: ranked(np.array(v, float).reshape(-1, 5)) for i, v in b0.items()}, "B2": load_b2(ids)}
    infers, mious = {}, {}
    for a in INFERRED:
        runs = [p for p in run_dirs("p2a-infer") if json.loads((p / "infer.json").read_text())["arm"] == a]
        if not runs:
            raise ScoringError(f"no completed p2a-infer run for {a}")
        rows, miou = load_arm_cache(runs[-1], a, ids)
        arms[a] = {i: ranked(rows[i]) for i in ids}
        mious[a] = miou
        infers[a] = json.loads((runs[-1] / "infer.json").read_text())
    gt = {i: images[i]["objects"] for i in ids}
    n = len(ids)

    def vecs(rows_by_img: dict, k: int, one_to_one=True):
        f = {g: np.zeros(n) for g in GROUPS}
        t = {g: np.zeros(n) for g in GROUPS}
        for j, i in enumerate(ids):
            r = image_recall(rows_by_img[i], gt[i], k, one_to_one)
            for g in GROUPS:
                f[g][j], t[g][j] = r[g]
        return f, t

    results, tot = {}, None
    for a in arms:
        for k in KS:
            f, t = vecs(arms[a], k)
            tot = t
            results[f"{a}@{k}"] = f
    for a in ("B1",) + CANDIDATES:
        for k in (10, 20):
            un = {i: union_rows(arms["B0"][i], arms[a][i], k)[0] for i in ids}
            f, _ = vecs(un, 10 + k)
            results[f"U({a})+{k}"] = f
    W = boot_weights(n)
    recall = {key: {g: float(v[g].sum() / max(tot[g].sum(), 1)) for g in GROUPS} for key, v in results.items()}
    a1d, a2d, a1, a2, a3, a4 = {}, {}, {}, {}, {}, {}
    for c in CANDIDATES:
        p1, d1 = recall_diff(W, results[f"U({c})+10"]["OOV"], results["B0@10"]["OOV"], tot["OOV"])
        p2, d2 = recall_diff(W, results[f"{c}@10"]["OOV"], results["B1@10"]["OOV"], tot["OOV"])
        a1d[c], a2d[c] = d1, d2
        a1[c], a2[c] = {"point": p1}, {"point": p2}
        fu, fb = results[f"U({c})+10"]["F"], results["B0@10"]["F"]
        a3[c] = {"pass": bool(np.all(fu >= fb)), "union_F": recall[f"U({c})+10"]["F"], "B0_F": recall["B0@10"]["F"]}
        lat, rss = infers[c]["latency_s"]["median"], infers[c].get("peak_rss_mb")
        a4[c] = {"median_latency_s": lat, "p95_latency_s": infers[c]["latency_s"]["p95"], "peak_rss_mb": rss}
    for c, h in holm(a1d, A1_MARGIN, strict=False).items():
        a1[c].update(h)
    for c, h in holm(a2d, A2_MARGIN, strict=True).items():
        a2[c].update(h)
    sup_rss = supervisor_rss()
    for c in CANDIDATES:
        rss = sup_rss.get(f"p2a-infer {c}")
        a4[c]["peak_rss_mb"] = rss
        ok = a4[c]["median_latency_s"] <= LATENCY_CAP_S and rss is not None and rss <= RSS_CAP_MB
        a4[c]["level"] = "PASS" if ok else "FAIL"
    decision = gate_decision(a1, a2, a3, a4)
    any_match = {f"{a}@10": {g: float(vecs(arms[a], 10, False)[0][g].sum() / max(tot[g].sum(), 1)) for g in ("all", "F", "OOV")}
                 for a in arms}
    extra = descriptive(arms, gt, ids, mious, {i: (images[i]["width"], images[i]["height"]) for i in ids})
    result = {"objects": {g: int(tot[g].sum()) for g in GROUPS}, "recall": recall, "A1": a1, "A2": a2, "A3": a3,
              "A4": a4, **decision, "sensitivity_any_match": any_match, "descriptive": extra,
              "models": {a: infers[a]["model"] for a in INFERRED},
              "latency": {a: infers[a]["latency_s"] for a in INFERRED}, "access": acc}
    run.write_json("metrics.json", result)
    run.finalise(build_manifest(experiment="p2a-score", config=config, datasets=[], seeds=[BOOT["seed"]],
                                started=started, finished=_now()))
    return run.path


def supervisor_rss() -> dict:
    out = {}
    for p in run_dirs(SUPERVISOR_EXPERIMENT):
        s = json.loads((p / "supervisor.json").read_text())
        if s.get("exit_code") == 0:
            out[s["label"]] = s.get("max_child_peak_rss_mb")
    return out


def descriptive(arms: dict, gt: dict, ids: list[int], mious: dict, dims: dict) -> dict:
    """Reported, never gated: region counts, duplicates, large regions, overlap with annotations, mask recall."""
    out = {}
    for a, rows in arms.items():
        counts = np.array([len(rows[i]) for i in ids])
        pair_dup = supported = n10 = big = multi = 0
        for i in ids:
            r = rows[i][:10]
            n10 += len(r)
            if len(r) > 1:
                pair_dup += int(np.triu(box_iou_matrix(r[:, :4], r[:, :4]) > 0.5, 1).sum())
            w, h = dims[i]
            big += int((((r[:, 2] - r[:, 0]) * (r[:, 3] - r[:, 1])) > 0.5 * w * h).sum()) if len(r) else 0
            boxes = np.array([g["xyxy"] for g in gt[i]], float).reshape(-1, 4)
            iou = box_iou_matrix(r[:, :4], boxes) if len(r) else np.zeros((0, len(boxes)))
            if iou.size:
                supported += int((iou >= MATCH_IOU).any(axis=1).sum())
                multi += int(((iou >= MATCH_IOU).sum(axis=0) >= 2).sum())
        out[a] = {"regions_per_image_available": {"mean": float(counts.mean()), "median": float(np.median(counts)),
                                                  "min": int(counts.min()), "max": int(counts.max())},
                  "top10_regions_total": int(n10), "top10_region_pairs_iou_gt_0.5": pair_dup,
                  "top10_regions_over_half_the_image": big,
                  "top10_regions_overlapping_an_annotated_object_lower_bound_only": supported,
                  "objects_matched_by_2plus_top10_regions": multi}
    for a, miou in mious.items():
        if miou:
            f = t = 0
            for i in ids:
                m = miou.get(i)
                t += len(gt[i])
                if m is not None and m.size:
                    f += int(match_one_to_one(m[:10]).sum())
            out[a]["mask_recall@10_one_to_one"] = f / max(t, 1)
    return out

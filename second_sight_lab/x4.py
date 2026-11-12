"""SS-PERCEPTION-001 X4: YOLOE-26S open-vocabulary pilot against archived YOLO11n claims.

Protocol: docs/SS-PERCEPTION-001-X4.md, including amendment A1 (2026-11-12),
which supersedes the original H3-H5 and the interval method where they differ.

Three layers:
  1. pure functions (vocabulary, detection statuses, live emulation, calibration,
     per-image counts, paired bootstrap, gates, decision): unit-tested synthetically;
  2. guards: pinned-file checks, a socket-level network block and patched
     ultralytics install / download hooks, an environment audit (no CUDA);
  3. stages (preflight, embed, infer, calibrate, score), each refusing to start
     until its approval flag is set in a separate commit. ultralytics and torch are
     imported only inside stages, in .venv-x4.
"""

from __future__ import annotations

import collections
import contextlib
import hashlib
import importlib.metadata as md
import json
import os
import re
import signal
import socket
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional

import numpy as np

from . import coco, resources_linux
from . import x4_design as d
from .errors import ScoringError
from .manifest import PROJECT_DIR, RESULTS_DIR, RunDirectory, build_manifest, sha256_file
from .x2a import iou, percentile_ci, rate, resample_weights, xywh_to_xyxy
from .x2a_taxonomy import EXACT_SYNSET, UNMAPPED, Taxonomy

# ------------------------------------------------------------------ approvals (separate commits)
PREFLIGHT_APPROVED = True   # 2026-11-12 limited preflight approval (A2/A3): 20 DEV images, 30 min, 0.75 GB, CPU
FULL_RUN_APPROVED = True   # 2026-11-12 full-evaluation conditional approval (A4): one DEV-then-HOLDOUT run
SETUP_CONFIRM_ENV = "SS_X4_SETUP_CONFIRM"   # set only by the x4-setup CLI command (A3 regression guard)
X4_RULE = {**resources_linux.LINUX_RULE, "min_free_percent": 20}
LIMITS = {
    "preflight": {"time_s": 1800, "download_bytes": 750_000_000, "disk_bytes": 2_500_000_000},
    "full": {"time_s": 7200, "download_bytes": 2_000_000_000, "disk_bytes": 5_000_000_000},
}
SUPERVISOR_ENV = "SS_X4_SUPERVISOR_RUN"
SAMPLE_INTERVAL_S = 1.0

# ------------------------------------------------------------------ pinned files
DATA_DIR = Path.home() / "Second-Sight-data"
MODEL_DIR = DATA_DIR / "models" / "x4"
IMAGE_DIR = DATA_DIR / "coco" / "val2017"
CACHE_DIR = PROJECT_DIR / "lab_cache" / "x4"
REQUIREMENTS = PROJECT_DIR / "requirements-x4.txt"
FILES = {
    "weights": {"name": d.CANDIDATE["weights"], "url": d.CANDIDATE["url"], "bytes": d.CANDIDATE["bytes"],
                "sha256": d.CANDIDATE["sha256"]},
    "encoder": {"name": d.TEXT_ENCODER["file"], "url": d.TEXT_ENCODER["url"], "bytes": d.TEXT_ENCODER["bytes"],
                "sha256": d.TEXT_ENCODER["sha256"]},
    "clip_source": {"name": "clip-7ffa84b.tar", "bytes": 5488640,
                    "sha256": "1cde5412833e72227f3d6cc672e1b10388feba206b32050c2990dd2739818ba2",
                    "make": "git archive --format=tar --prefix=clip-7ffa84b/ 7ffa84b3bfa40c42ecc1c77147a855e69cb2dd40"},
    "coco_val2017_zip": {"name": "val2017.zip", "url": coco.ARCHIVES["val2017.zip"]["fetched_from"],
                         "bytes": 815585330,
                         "sha256": "4f7e2ccb2866ec5041993c9cf2a952bbed69647b115d0f74da7ce8f4bef82f05"},
}
COCO_IMAGE_URL = "https://s3.amazonaws.com/images.cocodataset.org/val2017/{name}"
# The CPU index links its wheels on download-r2.pytorch.org, a host not approved for X4. The two pinned
# +cpu wheels are fetched directly from download.pytorch.org (same bytes, same pinned SHA-256) and installed
# from a local wheelhouse; pip's only index is then PyPI.
DIRECT_WHEELS = {
    "torch": {"name": "torch-2.15.0+cpu-cp313-cp313-manylinux_2_28_x86_64.whl",
              "url": "https://download.pytorch.org/whl/cpu/torch-2.15.0%2Bcpu-cp313-cp313-manylinux_2_28_x86_64.whl",
              "bytes": 209528982, "sha256": "0f6f69701b2d38ddc412364dfb92e2e13e74960d33fa3573b4930ced626e81c7"},
    "torchvision": {"name": "torchvision-0.29.2+cpu-py3-none-manylinux_2_28_x86_64.whl",
                    "url": "https://download.pytorch.org/whl/cpu/torchvision-0.29.2%2Bcpu-py3-none-manylinux_2_28_x86_64.whl",
                    "bytes": 1715515, "sha256": "87631236a47be98ab21301e8cb4fc1cbb9325fe0aa7a022e18d2f894087b68c3"},
}
PYPI_INDEX = "https://pypi.org/simple"


def pypi_only_requirements(text: str) -> str:
    """The pinned requirements with every index option removed (the index is given on the command line)."""
    return "\n".join(l for l in text.splitlines() if not l.strip().startswith(("--index-url", "--extra-index-url"))) + "\n"
BANNED_DISTRIBUTIONS = re.compile(r"nvidia|cuda|cudnn|nccl|triton|cupy", re.I)
PREFLIGHT_IMAGES = 20
PREFLIGHT_SALT = "ss-perception-001-x4-preflight-v1"

# ------------------------------------------------------------------ statuses
CORRECT, AMBIGUOUS, WRONG_NAME, LOCALISATION, FALSE_PRESENCE, UNRESOLVED = (
    "correct", "ambiguous", "wrong_name_confirmed", "localisation", "false_presence_confirmed", "unresolved")
STATUSES = (CORRECT, AMBIGUOUS, WRONG_NAME, LOCALISATION, FALSE_PRESENCE, UNRESOLVED)
RESOLVED = (CORRECT, WRONG_NAME, LOCALISATION, FALSE_PRESENCE)
CONFIRMED_WRONG = (WRONG_NAME, FALSE_PRESENCE)
KINDS = ("F", "U")
# per-image count columns
COLS = tuple(f"{k}:{s}" for k in KINDS for s in STATUSES) + ("F:objects", "F:recalled", "U:objects", "U:recalled")
COL = {c: i for i, c in enumerate(COLS)}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


# ================================================================== vocabulary
class Vocab:
    """The 96 frozen prompts with, for each, its kind, scoring sets and exact LVIS category."""

    def __init__(self, categories: list[dict]) -> None:
        self.tax = Taxonomy(categories, list(EXACT_SYNSET))
        by_name = {c["name"]: c["id"] for c in categories}
        self.prompts = list(d.PROMPTS)
        self.entries = []
        for p in d.COCO_PROMPTS:
            if p in UNMAPPED:
                self.entries.append({"prompt": p, "kind": "F", "group": p, "accept": frozenset(),
                                     "ambiguous": self.tax.ambiguous[p], "exact": None})
            else:
                self.entries.append({"prompt": p, "kind": "F", "group": p, "accept": self.tax.accept[p],
                                     "ambiguous": self.tax.ambiguous[p], "exact": self.tax.exact[p]})
        for p, (item, cat) in d.UNFAMILIAR_PROMPTS.items():
            self.entries.append({"prompt": p, "kind": "U", "group": item, "accept": self.tax.household[item],
                                 "ambiguous": frozenset(by_name[n] for n in d.UNFAMILIAR_AMBIGUOUS[item]),
                                 "exact": by_name[cat]})
        self.index = {e["prompt"]: i for i, e in enumerate(self.entries)}
        self.f_owner = dict(self.tax.accept_owner)                       # LVIS id -> COCO class
        self.u_owner = {c: item for item, cs in self.tax.household.items() for c in cs}

    def audit_rows(self) -> list[dict]:
        name = self.tax.name_of
        return [{"index": i, "prompt": e["prompt"], "kind": e["kind"], "group": e["group"],
                 "exact": name.get(e["exact"]) if e["exact"] else None,
                 "accept": sorted(name[c] for c in e["accept"]), "ambiguous": sorted(name[c] for c in e["ambiguous"])}
                for i, e in enumerate(self.entries)]


# ================================================================== detection status (frozen, both arms)
def confirmed_absent(exact: Optional[int], accept: frozenset, box, anns: list[dict], image: dict) -> bool:
    if exact is None:
        return False
    if any(a["category_id"] in accept and iou(box, a["xyxy"]) >= d.NEAR_IOU for a in anns):
        return False
    positive = {a["category_id"] for a in anns}
    return exact in set(image["neg_category_ids"]) or (
        exact in positive and exact not in set(image["not_exhaustive_category_ids"]))


def classify_detection(box, prompt: int, anns: list[dict], image: dict, vocab: Vocab) -> dict:
    """First rule that applies (protocol section 6): correct, ambiguous, wrong name, localisation,
    false presence, unresolved. Unresolved detections are never counted as correct or wrong."""
    e = vocab.entries[prompt]
    box = tuple(float(v) for v in box)
    scored = [(iou(box, a["xyxy"]), a) for a in anns]
    acc = [(v, a) for v, a in scored if a["category_id"] in e["accept"]]
    hit = [x for x in acc if x[0] >= d.MATCH_IOU]
    if hit:
        return {"status": CORRECT, "match": max(hit, key=lambda x: (x[0], -x[1]["id"]))[1]["id"]}
    matched = [(v, a) for v, a in scored if v >= d.MATCH_IOU]
    if any(a["category_id"] in e["ambiguous"] for _, a in matched):
        return {"status": AMBIGUOUS, "match": None}
    absent = confirmed_absent(e["exact"], e["accept"], box, anns, image)
    if matched:
        best = max(matched, key=lambda x: (x[0], -x[1]["id"]))[1]
        return {"status": WRONG_NAME if absent else UNRESOLVED, "match": best["id"]}
    if any(v >= d.NEAR_IOU for v, _ in acc):
        return {"status": LOCALISATION, "match": None}
    return {"status": FALSE_PRESENCE if absent else UNRESOLVED, "match": None}


# ================================================================== operating points
def live_emulate(rows: np.ndarray, t_f: float, t_u: float, vocab: Vocab) -> list[dict]:
    """E1 cache rows (x1, y1, x2, y2, score, prompt) -> at most 10 outputs with score >= 0.25,
    highest first; named when score >= the threshold of the prompt's kind, else abstention."""
    keep = [r for r in rows if r[4] >= d.ABSTAIN_MIN_SCORE]
    keep.sort(key=lambda r: -float(r[4]))
    out = []
    for r in keep[: d.LIVE_MAX_DET]:
        p = int(r[5])
        t = t_f if vocab.entries[p]["kind"] == "F" else t_u
        out.append({"box": tuple(map(float, r[:4])), "score": float(r[4]), "prompt": p,
                    "named": t is not None and float(r[4]) >= t})
    return out


def b0_outputs(claims: list[dict], vocab: Vocab) -> list[dict]:
    return [{"box": tuple(c["box"]), "score": float(c["score"]), "prompt": vocab.index[c["label"]], "named": True}
            for c in claims]


def image_counts(outputs: list[dict], anns: list[dict], image: dict, vocab: Vocab) -> tuple[np.ndarray, list]:
    """One image: COLS counts over named outputs and annotated F / U objects."""
    v = np.zeros(len(COLS))
    named = [o for o in outputs if o["named"]]
    res = [classify_detection(o["box"], o["prompt"], anns, image, vocab) for o in named]
    for o, r in zip(named, res):
        v[COL[f"{vocab.entries[o['prompt']]['kind']}:{r['status']}"]] += 1
    for a in anns:
        c = a["category_id"]
        if c in vocab.f_owner:
            k, kind = vocab.f_owner[c], "F"
            ok = any(vocab.entries[o["prompt"]]["kind"] == "F" and vocab.entries[o["prompt"]]["group"] == k
                     and iou(o["box"], a["xyxy"]) >= d.MATCH_IOU for o in named)
        elif c in vocab.u_owner:
            k, kind = vocab.u_owner[c], "U"
            ok = any(vocab.entries[o["prompt"]]["kind"] == "U" and vocab.entries[o["prompt"]]["group"] == k
                     and iou(o["box"], a["xyxy"]) >= d.MATCH_IOU for o in named)
        else:
            continue
        v[COL[f"{kind}:objects"]] += 1
        v[COL[f"{kind}:recalled"]] += ok
    return v, res


def verified_share(m: np.ndarray, kinds=KINDS) -> tuple[float, float]:
    """(numerator, denominator) of the verified-correct share: correct / (named - ambiguous)."""
    num = sum(m[..., COL[f"{k}:{CORRECT}"]] for k in kinds)
    den = sum(m[..., COL[f"{k}:{s}"]] for k in kinds for s in STATUSES if s != AMBIGUOUS)
    return num, den


def resolved_precision(m: np.ndarray, kinds=KINDS):
    num = sum(m[..., COL[f"{k}:{CORRECT}"]] for k in kinds)
    den = sum(m[..., COL[f"{k}:{s}"]] for k in kinds for s in RESOLVED)
    return num, den


def wrong_counts(m: np.ndarray, kinds=KINDS, include_unresolved=False):
    ss = CONFIRMED_WRONG + ((UNRESOLVED,) if include_unresolved else ())
    return sum(m[..., COL[f"{k}:{s}"]] for k in kinds for s in ss)


# ================================================================== calibration (DEV only)
def calibrate(per_threshold: dict, target: float) -> dict:
    """per_threshold: t -> summed COLS vector on DEV for E1 named at t (both kinds at t).

    t_F: lowest grid t whose F verified-correct share >= target.
    t_U: lowest grid t with >= 30 resolved U detections whose U verified-correct share >= target.
    """
    out = {"target": target, "t_F": None, "t_U": None, "u_calibratable": False}
    for t in d.THRESHOLD_GRID:
        m = per_threshold[t]
        num, den = verified_share(m, ("F",))
        if out["t_F"] is None and den > 0 and num / den >= target:
            out["t_F"] = t
        un, ud = verified_share(m, ("U",))
        resolved_u = sum(m[COL[f"U:{s}"]] for s in RESOLVED)
        if resolved_u >= 30:
            out["u_calibratable"] = True
            if out["t_U"] is None and ud > 0 and un / ud >= target:
                out["t_U"] = t
    return out


def dev_futility(cal: dict, dev_recall_u_at_tu: Optional[float]) -> Optional[str]:
    if cal["t_F"] is None:
        return "NOT PROMISING: no t_F reaches B0's DEV verified-correct share"
    if not cal["u_calibratable"]:
        return "INCONCLUSIVE: DEV never has >= 30 resolved unfamiliar detections"
    if cal["t_U"] is None or dev_recall_u_at_tu is None or dev_recall_u_at_tu < 0.05:
        return "NOT PROMISING: DEV unfamiliar recall at t_U < 5% (or no t_U)"
    return None


# ================================================================== holdout statistics and gates (A1)
def paired_stats(e1: np.ndarray, b0: np.ndarray, top10_u: np.ndarray, resamples: int = 2000) -> dict:
    """e1, b0: (images, COLS) per-image counts on the HOLDOUT, rows aligned. top10_u: indices of the
    10 images with the most unfamiliar objects (H1 robustness)."""
    n = e1.shape[0]
    W = resample_weights(n, resamples)
    tot_e, tot_b = e1.sum(0), b0.sum(0)
    E, B = W @ e1, W @ b0

    def ratio(num, den):
        return num / np.maximum(den, 1e-12)

    out = {}
    ru = ratio(E[:, COL["U:recalled"]], E[:, COL["U:objects"]])
    keep = np.setdiff1d(np.arange(n), top10_u)
    out["H1"] = {"recall_u": float(tot_e[COL["U:recalled"]] / max(tot_e[COL["U:objects"]], 1)),
                 "lower": percentile_ci(ru)[0], "objects": int(tot_e[COL["U:objects"]]),
                 "recall_u_without_top10": float(e1[keep, COL["U:recalled"]].sum() / max(e1[keep, COL["U:objects"]].sum(), 1))}
    rf_e, rf_b = ratio(E[:, COL["F:recalled"]], E[:, COL["F:objects"]]), ratio(B[:, COL["F:recalled"]], B[:, COL["F:objects"]])
    out["H2"] = {"diff": float(tot_e[COL["F:recalled"]] / tot_e[COL["F:objects"]] - tot_b[COL["F:recalled"]] / tot_b[COL["F:objects"]]),
                 "ci": percentile_ci(rf_e - rf_b)}
    for name, fn in (("verified", verified_share), ("resolved", resolved_precision)):
        ne, de = fn(E); nb, db = fn(B)
        pe, pb = fn(tot_e), fn(tot_b)
        out[f"H3_{name}"] = {"e1": float(pe[0] / max(pe[1], 1)), "b0": float(pb[0] / max(pb[1], 1)),
                             "ci": percentile_ci(ratio(ne, de) - ratio(nb, db))}
    un, ud = verified_share(tot_e, ("U",))
    out["H3u"] = {"e1_u_verified": float(un / ud) if ud else None}
    for name, inc in (("confirmed", False), ("possible", True)):
        we, wb = wrong_counts(E, include_unresolved=inc), wrong_counts(B, include_unresolved=inc)
        te, tb = wrong_counts(tot_e, include_unresolved=inc), wrong_counts(tot_b, include_unresolved=inc)
        out[f"H4_{name}"] = {"e1_per_1000": float(1000 * te / n), "b0_per_1000": float(1000 * tb / n),
                             "ratio": float(te / tb) if tb else None, "ci": percentile_ci(ratio(we, wb)),
                             "b0_events": int(tb)}
    for arm, tot in (("e1", tot_e), ("b0", tot_b)):
        named = sum(tot[COL[f"{k}:{s}"]] for k in KINDS for s in STATUSES)
        res = sum(tot[COL[f"{k}:{s}"]] for k in KINDS for s in RESOLVED)
        out[f"resolved_share_{arm}"] = float(res / named) if named else 0.0
    out["resolved_u_e1"] = int(sum(tot_e[COL[f"U:{s}"]] for s in RESOLVED))
    return out


def gates(s: dict, h0_problems: list[str]) -> dict:
    """Amendment A1 decision table."""
    g = {"H0": {"pass": not h0_problems, "problems": h0_problems}}
    h1 = s["H1"]["lower"] is not None and s["H1"]["lower"] >= 0.10 and s["H1"]["recall_u_without_top10"] >= 0.10
    g["H1"] = {"pass": bool(h1)}
    g["H2"] = {"pass": s["H2"]["ci"] is not None and s["H2"]["ci"][0] >= -0.02}
    v_ok = s["H3_verified"]["ci"] is not None and s["H3_verified"]["ci"][0] >= -0.02
    r_ok = s["H3_resolved"]["ci"] is not None and s["H3_resolved"]["ci"][0] >= -0.02
    u_ok = s["H3u"]["e1_u_verified"] is not None and s["H3u"]["e1_u_verified"] >= s["H3_verified"]["b0"] - 0.05
    g["H3"] = {"level": "PASS" if v_ok and r_ok and u_ok else "FAIL" if not v_ok and not r_ok else "INCONCLUSIVE"}
    c_ok = s["H4_confirmed"]["ci"] is not None and s["H4_confirmed"]["ci"][1] <= 1.10
    p_ok = s["H4_possible"]["ci"] is not None and s["H4_possible"]["ci"][1] <= 1.10
    g["H4"] = {"level": "PASS" if c_ok and p_ok else "FAIL" if not c_ok else "INCONCLUSIVE"}
    h5 = (s["resolved_share_e1"] >= 0.5 and s["resolved_share_b0"] >= 0.5
          and abs(s["resolved_share_e1"] - s["resolved_share_b0"]) <= 0.10
          and s["resolved_u_e1"] >= 100 and s["H4_confirmed"]["b0_events"] >= 50)
    g["H5"] = {"pass": bool(h5)}
    if not g["H0"]["pass"]:
        decision = "INVALID"
    elif not g["H1"]["pass"] or not g["H2"]["pass"]:
        decision = "NOT PROMISING"
    elif not g["H5"]["pass"] or "INCONCLUSIVE" in (g["H3"]["level"], g["H4"]["level"]):
        decision = "INCONCLUSIVE"
    elif "FAIL" in (g["H3"]["level"], g["H4"]["level"]):
        decision = "NOT PROMISING"
    else:
        decision = "PROMISING"
    return {"gates": g, "decision": decision}


# ================================================================== guards
def verify_file(path: Path, spec: dict) -> str:
    if spec.get("sha256") is None:
        raise ScoringError(f"{spec['name']}: no pinned SHA-256; it must be pinned from official release information first")
    path = Path(path)
    if not path.is_file() or path.stat().st_size != spec["bytes"]:
        raise ScoringError(f"{spec['name']}: missing or wrong size")
    digest = sha256_file(path)
    if digest != spec["sha256"]:
        raise ScoringError(f"{spec['name']}: SHA-256 {digest} != pinned {spec['sha256']}")
    return digest


class NetworkBlocked(RuntimeError):
    pass


@contextlib.contextmanager
def no_network():
    """Refuse every IP connection and DNS lookup in this process (Unix sockets stay allowed)."""
    saved = (socket.socket.connect, socket.socket.connect_ex, socket.create_connection, socket.getaddrinfo)

    def refuse_connect(self, address, *a, **k):
        if self.family in (socket.AF_INET, socket.AF_INET6):
            raise NetworkBlocked(f"network access attempted: {address!r}")
        return saved[0](self, address, *a, **k)

    def refuse_connect_ex(self, address, *a, **k):
        if self.family in (socket.AF_INET, socket.AF_INET6):
            raise NetworkBlocked(f"network access attempted: {address!r}")
        return saved[1](self, address, *a, **k)

    def refuse(*a, **k):
        raise NetworkBlocked(f"network access attempted: {a[:2]!r}")

    socket.socket.connect, socket.socket.connect_ex = refuse_connect, refuse_connect_ex
    socket.create_connection, socket.getaddrinfo = refuse, refuse
    try:
        yield
    finally:
        socket.socket.connect, socket.socket.connect_ex, socket.create_connection, socket.getaddrinfo = saved


GUARD_ENV = {"YOLO_OFFLINE": "1", "YOLO_AUTOINSTALL": "False", "HF_HUB_OFFLINE": "1", "PYTHONUNBUFFERED": "1",
             "YOLO_VERBOSE": "False"}


def patch_ultralytics(local_files: dict) -> None:
    """After importing ultralytics: no auto-install, and downloads resolve only to verified local files."""
    from ultralytics.utils import checks, downloads

    def no_install(*a, **k):
        raise ScoringError(f"ultralytics attempted a dependency install: {a[:1]!r}")

    def local_only(file, *a, **k):
        name = Path(str(file)).name
        if name in local_files:
            return str(local_files[name])
        raise ScoringError(f"ultralytics attempted to download {file!r}")

    checks.check_requirements = no_install
    downloads.attempt_download_asset = local_only
    downloads.safe_download = no_install   # text_model imports attempt_download_asset from downloads at call time


def parse_requirements(path: Path = REQUIREMENTS) -> dict:
    out = {}
    for m in re.finditer(r"^([A-Za-z0-9_.\-]+)==([^\s\\]+)\s*\\\s*\n\s*--hash=sha256:([0-9a-f]{64})", Path(path).read_text(), re.M):
        out[re.sub(r"[-_.]+", "-", m.group(1)).lower()] = (m.group(2), m.group(3))
    return out


def environment_audit(distributions: Optional[dict] = None, cuda: Optional[str] = "unknown") -> list[str]:
    """Problems with the active environment: anything banned, missing or at the wrong version."""
    if distributions is None:
        distributions = {re.sub(r"[-_.]+", "-", x.metadata["Name"]).lower(): x.version for x in md.distributions()}
    problems = [f"banned distribution {n}" for n in distributions if BANNED_DISTRIBUTIONS.search(n)]
    for name, (version, _) in parse_requirements().items():
        if distributions.get(name) != version:
            problems.append(f"{name}: installed {distributions.get(name)} != pinned {version}")
    if distributions.get("clip") is None:
        problems.append("clip (ultralytics/CLIP @ 7ffa84b) not installed")
    if cuda not in (None, "unknown"):
        problems.append(f"torch built with CUDA {cuda}")
    return problems


def preflight_images(dev_ids: list[int], n: int = PREFLIGHT_IMAGES) -> list[int]:
    """A fixed, outcome-independent DEV subset."""
    key = lambda i: hashlib.sha256(f"{PREFLIGHT_SALT}:{int(i)}".encode()).hexdigest()
    ids = [i for i in dev_ids if d.split_of(i) == "dev"]
    if len(ids) != len(dev_ids):
        raise ScoringError("preflight images must all be DEV images")
    return sorted(sorted(ids, key=key)[:n])


def schema_problems(rows: np.ndarray, width: int, height: int, n_prompts: int = len(d.PROMPTS)) -> list[str]:
    """Output-schema check for one image's cache rows (x1, y1, x2, y2, score, prompt)."""
    p = []
    if rows.ndim != 2 or rows.shape[1] != 6:
        return [f"shape {rows.shape}"]
    if len(rows) > d.CACHE["max_det"]:
        p.append(f"{len(rows)} rows > max_det")
    if not np.all(np.isfinite(rows)):
        p.append("non-finite values")
    if len(rows):
        if np.any((rows[:, 4] < 0) | (rows[:, 4] > 1)):
            p.append("score outside [0, 1]")
        if np.any(rows[:, 5] != np.round(rows[:, 5])) or rows[:, 5].min() < 0 or rows[:, 5].max() >= n_prompts:
            p.append("class index outside the prompt list")
        if np.any(rows[:, 0] < -1) or np.any(rows[:, 1] < -1) or np.any(rows[:, 2] > width + 1) or np.any(rows[:, 3] > height + 1):
            p.append("box outside the image")
        if np.any(rows[:, 2] <= rows[:, 0]) or np.any(rows[:, 3] <= rows[:, 1]):
            p.append("inverted or empty box (must be dropped and counted)")
    return p


def drop_invalid(rows: np.ndarray) -> tuple[np.ndarray, int]:
    ok = np.all(np.isfinite(rows), axis=1) & (rows[:, 2] > rows[:, 0]) & (rows[:, 3] > rows[:, 1])
    return rows[ok], int((~ok).sum())


# ================================================================== stages (model code: .venv-x4 only)
def require_approval(kind: str) -> None:
    if kind == "preflight" and not PREFLIGHT_APPROVED:
        raise ScoringError("the X4 preflight is not approved (x4.PREFLIGHT_APPROVED = False)")
    if kind == "full" and not FULL_RUN_APPROVED:
        raise ScoringError("the X4 full run is not approved (x4.FULL_RUN_APPROVED = False)")
    for key in ("weights", "encoder"):
        if FILES[key]["sha256"] is None:
            raise ScoringError(f"{FILES[key]['name']}: SHA-256 not pinned from official release information")


def require_supervised() -> str:
    run_id = os.environ.get(SUPERVISOR_ENV)
    if not run_id:
        raise ScoringError("X4 stages run only under the X4 supervisor (python -m second_sight_lab x4-run ...)")
    return run_id


def load_model(npz: Optional[Path] = None):
    """YOLOE-26S from the verified local file, inside the guards. With `npz`, the frozen prompt embeddings."""
    for k, v in GUARD_ENV.items():
        os.environ[k] = v
    from ultralytics import YOLOE  # noqa: imported only here
    patch_ultralytics({FILES["weights"]["name"]: MODEL_DIR / FILES["weights"]["name"],
                       FILES["encoder"]["name"]: MODEL_DIR / FILES["encoder"]["name"]})
    verify_file(MODEL_DIR / FILES["weights"]["name"], FILES["weights"])
    model = YOLOE(str(MODEL_DIR / FILES["weights"]["name"]))
    if npz is not None:
        model.load_prompt_embeddings(str(npz))
        names = list(model.names.values()) if isinstance(model.names, dict) else list(model.names)
        if names != list(d.PROMPTS):
            raise ScoringError("loaded prompt names differ from the frozen 96")
    return model


def embed(out: Path) -> dict:
    """Compute and save the 96 frozen prompt embeddings (the only use of the text encoder)."""
    verify_file(MODEL_DIR / FILES["encoder"]["name"], FILES["encoder"])
    cwd = os.getcwd()
    os.chdir(MODEL_DIR)          # ultralytics resolves the encoder relative to the working directory
    try:
        with no_network():
            model = load_model()
            model.set_classes(list(d.PROMPTS))
            model.save_prompt_embeddings(str(out))
    finally:
        os.chdir(cwd)
    return {"npz": str(out), "sha256": sha256_file(out), "prompts": len(d.PROMPTS)}


def infer(image_ids: list[int], npz: Path, cache: Path) -> dict:
    """Cache inference: conf 0.001, max_det 300, iou 0.7, imgsz 640, CPU, default head; network blocked."""
    import cv2  # noqa
    with no_network():
        model = load_model(npz)
        head = type(model.model.model[-1]).__name__
        rows, lat, dropped, problems = {}, [], 0, []
        for k, i in enumerate(image_ids):
            path = IMAGE_DIR / f"{i:012d}.jpg"
            img = cv2.imread(str(path))
            t0 = time.perf_counter()
            r = model.predict(img, conf=d.CACHE["conf"], iou=d.CACHE["iou"], max_det=d.CACHE["max_det"],
                              imgsz=d.CANDIDATE["imgsz"], device="cpu", verbose=False)[0]
            lat.append(time.perf_counter() - t0)
            b = r.boxes
            a = np.concatenate([b.xyxy.numpy(), b.conf.numpy()[:, None], b.cls.numpy()[:, None]], 1).astype(np.float64) \
                if len(b) else np.zeros((0, 6))
            for p in schema_problems(a, img.shape[1], img.shape[0]):
                if not p.startswith("inverted"):
                    problems.append(f"{i}: {p}")
            a, n_bad = drop_invalid(a)
            dropped += n_bad
            rows[str(i)] = a
    np.savez_compressed(cache, **rows)
    lat = np.array(lat)
    warm = lat[1:] if len(lat) > 1 else lat
    return {"images": len(image_ids), "head": head, "inverted_or_nonfinite_dropped": dropped,
            "schema_problems": problems, "cache": str(cache), "cache_sha256": sha256_file(cache),
            "latency_s": {"first": float(lat[0]) if len(lat) else None, "median": float(np.median(warm)),
                          "p95": float(np.percentile(warm, 95)), "max": float(warm.max())}}


def disk_usage(paths) -> int:
    total = 0
    for p in paths:
        p = Path(p)
        if p.is_file():
            total += p.stat().st_size
        elif p.is_dir():
            total += sum(f.stat().st_size for f in p.rglob("*") if f.is_file())
    return total


def stage_preflight(results_dir: Path = RESULTS_DIR) -> Path:
    """Technical preflight on 20 fixed DEV images: environment, pins, embed, load, infer, schema, cost.
    It never matches outputs against annotations, and never reports label or score summaries."""
    require_approval("preflight")
    supervisor = require_supervised()
    cuda = None
    import torch  # noqa
    cuda = torch.version.cuda
    problems = environment_audit(cuda=cuda)
    if problems:
        raise ScoringError("environment audit failed: " + "; ".join(problems))
    lvis = json.loads((DATA_DIR / "lvis" / "lvis_v1_val.json").read_text())
    dev = d.split(im["id"] for im in lvis["images"] if "/val2017/" in im["coco_url"])["dev"]
    ids = preflight_images(dev)
    config = {"stage": "x4-preflight", "supervisor_run": supervisor, "images": ids,
              "pre_registration": "docs/SS-PERCEPTION-001-X4.md (amendment A1)"}
    started = _now()
    run = RunDirectory("x4-preflight", config, results_dir)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    npz = CACHE_DIR / f"{run.run_id}-prompts.npz"
    emb = embed(npz)
    inf = infer(ids, npz, CACHE_DIR / f"{run.run_id}-preflight-cache.npz")
    report = {"torch": torch.__version__, "torch_cuda": cuda, "threads": torch.get_num_threads(), "embed": emb,
              "infer": inf, "projection_s_all_4809": float(inf["latency_s"]["median"] * 4809),
              "disk_bytes": {"venv_x4": disk_usage([PROJECT_DIR / ".venv-x4"]), "models": disk_usage([MODEL_DIR]),
                             "cache": disk_usage([CACHE_DIR])}}
    run.write_json("preflight.json", report)
    run.finalise(build_manifest(experiment="x4-preflight", config=config, datasets=[], seeds=[],
                                started=started, finished=_now()))
    return run.path


def supervise(command: list[str], *, label: str, kind: str, results_dir: Path = RESULTS_DIR,
              interval: float = SAMPLE_INTERVAL_S, sample: Optional[Callable] = None,
              ready: Optional[Callable] = None, time_limit_s: Optional[float] = None) -> tuple[Path, dict]:
    """Run a stage as a child under X4_RULE with a hard wall-time limit (the X2a supervisor pattern)."""
    if sample is None or ready is None:
        from .x1 import memory_sample      # x1 pulls in the tracker stack (ultralytics, torch): real runs only
        sample = sample or memory_sample
        ready = ready or (lambda: resources_linux.readiness(lambda: memory_sample(None)))
    state = ready()
    if not state["ready"]:
        raise ScoringError("cannot establish X4 resource monitoring: " + "; ".join(state["problems"]))
    limit = time_limit_s if time_limit_s is not None else LIMITS[kind]["time_s"]
    baseline = sample(None)
    monitor = resources_linux.LinuxResourceMonitor(baseline, X4_RULE)
    config = {"stage": "x4-supervisor", "label": label, "kind": kind, "command": command, "rule": X4_RULE,
              "time_limit_s": limit}
    started = _now()
    run = RunDirectory("x4-supervisor", config, results_dir)
    env = dict(os.environ, **GUARD_ENV, **{SUPERVISOR_ENV: run.run_id})
    log = run.path / "child_output.txt"
    with open(log, "w") as fh:
        proc = subprocess.Popen(command, cwd=PROJECT_DIR, env=env, stdout=fh, stderr=subprocess.STDOUT)
        abort, t0 = None, time.monotonic()
        while proc.poll() is None:
            time.sleep(interval)
            if proc.poll() is not None:
                break
            if time.monotonic() - t0 > limit:
                abort = f"time limit {limit} s exceeded"
            else:
                try:
                    s = sample(proc.pid)
                except resources_linux.MonitoringUnavailable as error:
                    s = {"error": str(error)}
                abort = monitor.check(s)
            if abort:
                proc.send_signal(signal.SIGTERM)
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
                break
    text = log.read_text()
    log.unlink()
    samples = monitor.samples
    valid = [s for s in samples if "free_percent" in s]
    summary = {"label": label, "exit_code": proc.returncode, "aborted": abort is not None, "abort_reason": abort,
               "duration_s": round(time.monotonic() - t0, 1),
               "min_free_percent": min(s["free_percent"] for s in valid) if valid else None,
               "max_child_peak_rss_mb": max(s.get("lab_peak_rss_mb", 0.0) for s in valid) if valid else None,
               "child_run": next((l[14:].strip() for l in reversed(text.splitlines()) if l.startswith("Run complete: ")), None),
               "output_tail": text.splitlines()[-40:], "rule": X4_RULE}
    run.write_json("supervisor.json", summary)
    run.write_json("samples.json", samples)
    run.finalise(build_manifest(experiment="x4-supervisor", config=config, datasets=[], seeds=[],
                                started=started, finished=_now()))
    return run.path, summary


def taxonomy_audit_markdown(categories: list[dict]) -> str:
    v = Vocab(categories)
    lines = ["| # | Prompt | Kind | Scored as | Exact LVIS category (confirmation) | ACCEPT (correct) | AMBIGUOUS (excluded) |",
             "|---|---|---|---|---|---|---|"]
    for r in v.audit_rows():
        lines.append(f"| {r['index']} | {r['prompt']} | {r['kind']} | {r['group']} | {r['exact'] or '— (unmapped)'} | "
                     f"{', '.join(r['accept']) or '—'} | {', '.join(r['ambiguous']) or '—'} |")
    return "\n".join(lines) + "\n"


# ================================================================== setup (system Python, stdlib only)
class DownloadBudget:
    def __init__(self, limit: int) -> None:
        self.limit, self.used = int(limit), 0

    def take(self, n: int) -> None:
        self.used += int(n)
        if self.used > self.limit:
            raise ScoringError(f"download budget exceeded: {self.used} > {self.limit} B")


def download(url: str, dest: Path, spec: dict, budget: DownloadBudget, chunk: int = 1 << 20) -> str:
    """Fetch `url` to `dest` (counting every byte against the budget), then verify size and SHA-256."""
    import urllib.request
    dest = Path(dest)
    if dest.is_file():
        try:
            return verify_file(dest, spec)
        except ScoringError:
            dest.unlink()
    if spec.get("sha256") is None:
        raise ScoringError(f"{spec['name']}: refusing to download a file with no pinned SHA-256")
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    h = hashlib.sha256()
    with urllib.request.urlopen(url, timeout=120) as r, open(tmp, "wb") as out:
        while True:
            b = r.read(chunk)
            if not b:
                break
            budget.take(len(b))
            if out.tell() + len(b) > spec["bytes"]:
                raise ScoringError(f"{spec['name']}: larger than the pinned {spec['bytes']} B")
            h.update(b)
            out.write(b)
    if h.hexdigest() != spec["sha256"]:
        tmp.unlink()
        raise ScoringError(f"{spec['name']}: SHA-256 mismatch")
    tmp.rename(dest)
    return verify_file(dest, spec)


def archived_image_hashes() -> dict:
    """Per-image SHA-256 of COCO val2017 from the committed X1 evidence archive (coco-prepare)."""
    import tarfile
    from . import x2a
    x2a.load_archive_inputs()                       # verifies the archive and member hashes
    with tarfile.open(x2a.ARCHIVE, "r:xz") as tar:
        return json.loads(tar.extractfile(x2a.IMAGES_MEMBER).read())


EXPECTED_PIP_CHECK = {"ultralytics": {"nvidia-ml-py", "ultralytics-platform"}}


def stage_setup(kind: str, budget_bytes: Optional[int] = None) -> dict:
    """Create .venv-x4 from the hash-pinned requirements, install the pinned tokenizer, fetch pinned files.

    kind="preflight": weights, encoder and the 20 preflight DEV images only.
    kind="full": also the COCO val2017 zip (Phase 1 source), extracted and per-image verified.
    """
    require_approval(kind)
    if os.environ.get(SETUP_CONFIRM_ENV) != "1":
        raise ScoringError("x4 setup runs only from the x4-setup command (A3 regression guard)")
    budget = DownloadBudget(budget_bytes or LIMITS[kind]["download_bytes"])
    venv = PROJECT_DIR / ".venv-x4"
    py = venv / "bin" / "python"
    log = {}
    if not py.exists():
        subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True)
    pip = [str(py), "-m", "pip", "install", "--no-cache-dir", "--no-input", "--disable-pip-version-check"]
    pins = parse_requirements()
    house = CACHE_DIR / "wheelhouse"
    for key, spec in DIRECT_WHEELS.items():
        if pins[key] != (spec["name"].split("-")[1], spec["sha256"]):
            raise ScoringError(f"{key}: direct wheel differs from requirements-x4.txt")
        log[f"wheel_{key}"] = download(spec["url"], house / spec["name"], spec, budget)
    reqs = CACHE_DIR / "requirements-x4-pypi-only.txt"
    reqs.write_text(pypi_only_requirements(REQUIREMENTS.read_text()))
    if parse_requirements(reqs) != pins:
        raise ScoringError("derived requirements differ from requirements-x4.txt")
    subprocess.run(pip + ["--require-hashes", "--no-deps", "--only-binary=:all:", "--index-url", PYPI_INDEX,
                          "--find-links", str(house), "-r", str(reqs)], check=True)
    direct = sum(s["bytes"] for s in DIRECT_WHEELS.values())
    budget.take(sum(int(x) for x in re.findall(r"# (\d+) B, uploaded", REQUIREMENTS.read_text())) - direct)
    src = CACHE_DIR / "clip-src"
    tar = CACHE_DIR / FILES["clip_source"]["name"]
    if not tar.is_file():
        commit = FILES["clip_source"]["make"].split()[-1]
        if not (src / ".git").exists():
            subprocess.run(["git", "clone", "-q", "--filter=blob:none", "--no-checkout",
                            "https://github.com/ultralytics/CLIP.git", str(src)], check=True)
        subprocess.run(["git", "-C", str(src), "fetch", "-q", "--depth", "1", "origin", commit], check=True)
        with open(tar, "wb") as fh:
            subprocess.run(["git", "-C", str(src), "archive", "--format=tar", "--prefix=clip-7ffa84b/", commit],
                           check=True, stdout=fh)
        budget.take(tar.stat().st_size)
    verify_file(tar, FILES["clip_source"])
    subprocess.run(pip + ["--no-deps", "--no-build-isolation", str(tar)], check=True)
    chk = subprocess.run([str(py), "-m", "pip", "check"], capture_output=True, text=True)
    missing = {}
    for line in chk.stdout.splitlines():
        m = re.match(r"(\S+) [\d.]+ requires ([A-Za-z0-9_.\-]+)", line)
        if m:
            missing.setdefault(m.group(1).lower(), set()).add(m.group(2).lower())
    if missing != EXPECTED_PIP_CHECK and chk.returncode != 0:
        raise ScoringError(f"pip check reports unexpected problems: {chk.stdout.strip()}")
    log["pip_check"] = chk.stdout.strip()
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    for key in ("weights", "encoder"):
        log[key] = download(FILES[key]["url"], MODEL_DIR / FILES[key]["name"], FILES[key], budget)
    hashes = archived_image_hashes()
    lvis = json.loads((DATA_DIR / "lvis" / "lvis_v1_val.json").read_text())
    covered = [im["id"] for im in lvis["images"] if "/val2017/" in im["coco_url"]]
    if kind == "preflight":
        ids = preflight_images(d.split(covered)["dev"])
        for i in ids:
            name = f"{i:012d}.jpg"
            p = IMAGE_DIR / name
            if not (p.is_file() and sha256_file(p) == hashes[name]):
                tmp = p.with_suffix(".part"); p.parent.mkdir(parents=True, exist_ok=True)
                import urllib.request
                with urllib.request.urlopen(COCO_IMAGE_URL.format(name=name), timeout=60) as r:
                    data = r.read()
                budget.take(len(data))
                if hashlib.sha256(data).hexdigest() != hashes[name]:
                    raise ScoringError(f"{name}: SHA-256 differs from the archived Phase 1 value")
                tmp.write_bytes(data); tmp.rename(p)
        log["images"] = len(ids)
    else:
        import zipfile
        z = DATA_DIR / "coco" / "downloads" / FILES["coco_val2017_zip"]["name"]
        download(FILES["coco_val2017_zip"]["url"], z, FILES["coco_val2017_zip"], budget)
        with zipfile.ZipFile(z) as zf:
            zf.extractall(DATA_DIR / "coco")
        bad = [n for n in (f"{i:012d}.jpg" for i in covered) if sha256_file(IMAGE_DIR / n) != hashes[n]]
        if bad:
            raise ScoringError(f"{len(bad)} extracted images differ from the archived hashes")
        z.unlink()
        log["images"] = len(covered)
    audit = subprocess.run([str(py), "-c", "import json, torch; from second_sight_lab import x4; "
                            "print(json.dumps(x4.environment_audit(cuda=torch.version.cuda)))"],
                           cwd=PROJECT_DIR, capture_output=True, text=True, check=True)
    problems = json.loads(audit.stdout.strip().splitlines()[-1])
    if problems:
        raise ScoringError("environment audit failed: " + "; ".join(problems))
    log["download_bytes"] = budget.used
    log["disk_bytes"] = disk_usage([venv, MODEL_DIR, IMAGE_DIR, CACHE_DIR])
    if log["disk_bytes"] > LIMITS[kind]["disk_bytes"]:
        raise ScoringError(f"disk use {log['disk_bytes']} B exceeds the {kind} cap")
    return log

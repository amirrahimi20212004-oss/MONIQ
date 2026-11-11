"""SS-PERCEPTION-001 X2a: unfamiliar-object mislabelling and missed objects, from archived YOLO11n claims and LVIS v1.

Pre-registration: docs/SS-PERCEPTION-001-X2a.md (frozen before any real-data scoring).

Inputs (no images, no model, no inference):
  - the 13,723 archived X1 live-setting YOLO11n claims (conf > 0.55, max_det 10,
    single-label NMS) on COCO val2017, read from the committed evidence archive
    research_evidence/ss-perception-001/v1 and verified against its hashes;
  - LVIS v1 validation annotations (CC BY 4.0), restricted to COCO val2017 images.

Every rule here is fixed by the pre-registration: the claim statuses, the object
statuses, the IoU thresholds, the confirmation rule, the metrics and the gates.
"""

from __future__ import annotations

import collections
import hashlib
import io
import json
import os
import signal
import subprocess
import sys
import tarfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional

import numpy as np

from . import coco, resources_linux
from .errors import ScoringError
from .manifest import PROJECT_DIR, RESULTS_DIR, RunDirectory, build_manifest, sha256_file, verify_run
from .x2a_taxonomy import SOURCE as TAXONOMY_SOURCE, UNMAPPED, Taxonomy

# ------------------------------------------------------------------ approvals and resources
X2A_RULE = {**resources_linux.LINUX_RULE, "min_free_percent": 20}
X2A_RULE_APPROVED = True  # 2026-11-11 decision 1: "Maintain at least 20% available memory" (X2a only)
TIME_LIMIT_S = 3600       # 2026-11-11: at most 60 minutes of execution without renewed approval
SAMPLE_INTERVAL_S = 1.0
SUPERVISOR_ENV = "SS_X2A_SUPERVISOR_RUN"
SUPERVISED_STAGES = ("x2a-score",)

# ------------------------------------------------------------------ frozen inputs
ARCHIVE = PROJECT_DIR / "research_evidence" / "ss-perception-001" / "v1" / "ss-perception-001-x1-x3-runs-v1.tar.xz"
ARCHIVE_SHA256 = "8b73e7429bd46927fdeb17192ee957b3d954d9b33da747353ff372030a42cf93"
ARCHIVE_ROOT = "ss-perception-001-x1-x3-runs-v1"
CLAIMS_MEMBER = f"{ARCHIVE_ROOT}/20261110T012733557768Z-x1-verify-2e0b25c0/claims.json"
CLAIMS_SHA256 = "d7b86391e9ca868ef17f275fdcadb6a003387b258cd11a0c74e9b2d61c5dce37"
IMAGES_MEMBER = f"{ARCHIVE_ROOT}/20261110T011247406833Z-coco-prepare-38cb5e63/image_sha256.json"
IMAGES_SHA256 = "d763ace37d2560767c3bd4217ea7cf7ea6626c693b89d766f34fb3a68f3babdf"
EXPECTED_CLAIMS = {"total": 13723,
                   "all": {"tp": 12375, "background": 453, "localisation": 415, "confusion": 292,
                           "ignored": 127, "duplicate": 61},
                   "primary": {"tp": 7472, "confusion": 115, "background": 271, "localisation": 204,
                               "duplicate": 30, "ignored": 92}}

LVIS_DIR = Path.home() / "Second-Sight-data" / "lvis"
LVIS = {
    "url": "https://dl.fbaipublicfiles.com/LVIS/lvis_v1_val.json.zip",
    "zip": "lvis_v1_val.json.zip", "zip_bytes": 64026968,
    "zip_sha256": "5cae9a3c79aadb667550c2b5dcf7f4d86e059a41ec91ef690225b667e28e9ba5",
    "json": "lvis_v1_val.json", "json_bytes": 201235232,
    "json_sha256": "2bf946b92c3037f53c172d80017f5b74ea035f00a21b20e0766b3b638b2363f9",
    "licence": "CC BY 4.0 (annotations; https://www.lvisdataset.org, fetched 2026-11-11)",
}
EXPECTED_COVERAGE = {"val2017_images": 5000, "covered_images": 4809, "claim_images": 4649,
                     "covered_claim_images": 4493}

# ------------------------------------------------------------------ frozen rules
MATCH_IOU = 0.5
NEAR_IOU = 0.1
CONFIDENT = 0.75
LIVE_MIN_SCORE = 0.55
PRIMARY_CLASSES = coco.HOUSEHOLD + coco.HOUSEHOLD_EXTRA
BOOTSTRAP = {"resamples": 2000, "seed": 0}

LVIS_CORRECT = "lvis_correct"
IN_VOCAB_CONFUSION = "in_vocab_confusion"
IN_VOCAB_RELATED = "in_vocab_related"
OOV_CONFIRMED = "oov_mislabel_confirmed"
LOCALISATION = "localisation"
CLASS_ABSENT = "class_absent_no_lvis_object"
AMBIGUOUS = "ambiguous_relation"
OOV_UNCONFIRMED = "oov_mislabel_unconfirmed"
OOV_NEAR = "oov_near_claimed_class"
NO_EVIDENCE = "no_lvis_evidence"
UNMAPPED_STATUS = "unmapped_class"
RESOLVED = (LVIS_CORRECT, IN_VOCAB_CONFUSION, IN_VOCAB_RELATED, OOV_CONFIRMED, LOCALISATION, CLASS_ABSENT)
UNRESOLVABLE = (AMBIGUOUS, OOV_UNCONFIRMED, OOV_NEAR, NO_EVIDENCE, UNMAPPED_STATUS)
CLAIM_STATUSES = RESOLVED + UNRESOLVABLE
OOV_CANDIDATES = (OOV_CONFIRMED, OOV_UNCONFIRMED, OOV_NEAR)

# object statuses
SILENT = "silent"
DETECTED = "detected"
NAMED_WRONG = "named_wrong"
NAMED_WRONG_CONFIRMED = "named_wrong_confirmed"
COVERED_BY_CORRECT = "covered_by_correct_claim"
OBJ_UNRESOLVED = "unresolved"
HOUSEHOLD_OBJ = (SILENT, NAMED_WRONG_CONFIRMED, COVERED_BY_CORRECT, OBJ_UNRESOLVED)
IN_VOCAB_OBJ = (DETECTED, NAMED_WRONG, SILENT, OBJ_UNRESOLVED)

GATES = {
    "Q0": "execution validity: every input hash, claim count, X1 category count and coverage count equals its frozen value",
    "Q1a": "mapping validity: Wilson 95% upper bound of oov_mislabel_confirmed among X1-TP claims <= 1.0%",
    "Q1b": "mapping validity: lvis_correct >= 90% of X1-TP claims whose exact LVIS category is annotated in the image",
    "Q2": "resolvability: resolved share of X1 non-TP, non-IGNORED claims (all 80 classes) >= 50% PASS; 25-50% INCONCLUSIVE; < 25% FAIL",
    "Q3": "bound width: (OOV candidates - OOV confirmed) / all covered claims <= 1.0 point PASS; else INCONCLUSIVE",
    "Q4": "sample: pooled household-OOV annotated objects >= 100 PASS; 30-99 INCONCLUSIVE; < 30 FAIL",
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ================================================================== geometry and statistics
def xywh_to_xyxy(b) -> tuple:
    return (float(b[0]), float(b[1]), float(b[0]) + float(b[2]), float(b[1]) + float(b[3]))


def iou(a, b) -> float:
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def wilson(k: int, n: int, z: float = 1.959964) -> Optional[list]:
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return [round(max(0.0, c - h), 5), round(min(1.0, c + h), 5)]


def rate(k: int, n: int) -> dict:
    return {"k": int(k), "n": int(n), "rate": round(k / n, 5) if n else None, "wilson95": wilson(int(k), int(n))}


def weighted_auroc(pos: np.ndarray, wp: np.ndarray, neg: np.ndarray, wn: np.ndarray) -> Optional[float]:
    """P(score_pos > score_neg) with ties counted half, each claim weighted (Mann-Whitney)."""
    if wp.sum() == 0 or wn.sum() == 0:
        return None
    order = np.argsort(neg, kind="mergesort")
    ns, nw = neg[order], wn[order]
    cum = np.concatenate([[0.0], np.cumsum(nw)])
    lo = np.searchsorted(ns, pos, side="left")
    hi = np.searchsorted(ns, pos, side="right")
    below = cum[lo]
    ties = cum[hi] - cum[lo]
    return float(((below + 0.5 * ties) * wp).sum() / (wp.sum() * wn.sum()))


def resample_weights(n: int, resamples: int = BOOTSTRAP["resamples"], seed: int = BOOTSTRAP["seed"]) -> np.ndarray:
    """(resamples, n) multiplicity of each image in each image-level bootstrap resample."""
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(resamples, n))
    return np.stack([np.bincount(r, minlength=n) for r in idx]).astype(np.float64)


def percentile_ci(values) -> Optional[list]:
    v = np.asarray([x for x in values if x is not None and np.isfinite(x)], dtype=float)
    if not len(v):
        return None
    return [round(float(np.percentile(v, 2.5)), 5), round(float(np.percentile(v, 97.5)), 5)]


# ================================================================== classification (frozen)
def confirmed_absent_here(k: str, tax: Taxonomy, image: dict, positive: set, strict: bool = False) -> bool:
    """LVIS establishes that no instance of k is unannotated in this image.

    Primary rule: k's EXACT category is verified negative for the image, or is
    annotated in it and not flagged not-exhaustive. Strict rule (sensitivity):
    the same for every ACCEPT(k) category.
    """
    cats = tax.accept[k] if strict else {tax.exact[k]}
    neg, not_exh = set(image["neg_category_ids"]), set(image["not_exhaustive_category_ids"])
    return all(c in neg or (c in positive and c not in not_exh) for c in cats)


def classify_claim(claim: dict, anns: list[dict], image: dict, tax: Taxonomy) -> dict:
    """One claim against the LVIS annotations of its image. Returns status and the evidence used."""
    k = claim["label"]
    if k in UNMAPPED:
        return {"status": UNMAPPED_STATUS, "match": None}
    box = tuple(claim["box"])
    positive = {a["category_id"] for a in anns}
    scored = [(iou(box, a["xyxy"]), a) for a in anns]
    accept_ious = [v for v, a in scored if a["category_id"] in tax.accept[k]]
    if any(v >= MATCH_IOU for v in accept_ious):
        return {"status": LVIS_CORRECT, "match": max((v, -a["id"], a["id"]) for v, a in scored
                                                     if a["category_id"] in tax.accept[k])[2]}
    matched = [(v, a) for v, a in scored if v >= MATCH_IOU]
    near_k = any(v >= NEAR_IOU for v in accept_ious)
    if matched:
        if any(tax.relation(k, a["category_id"]) == "ambiguous" for _, a in matched):
            return {"status": AMBIGUOUS, "match": None}
        _, _, best = max((v, -a["id"], a) for v, a in matched)
        rel = tax.relation(k, best["category_id"])
        out = {"match": best["id"], "lvis_category": tax.name_of[best["category_id"]]}
        if rel == "other_coco":
            return {**out, "status": IN_VOCAB_CONFUSION, "true_coco": tax.accept_owner[best["category_id"]]}
        if rel == "other_related":
            return {**out, "status": IN_VOCAB_RELATED}
        # rel == "oov"
        if near_k:
            return {**out, "status": OOV_NEAR}
        if confirmed_absent_here(k, tax, image, positive):
            return {**out, "status": OOV_CONFIRMED,
                    "strict_confirmed": confirmed_absent_here(k, tax, image, positive, strict=True)}
        return {**out, "status": OOV_UNCONFIRMED}
    if near_k:
        return {"status": LOCALISATION, "match": None}
    if confirmed_absent_here(k, tax, image, positive):
        return {"status": CLASS_ABSENT, "match": None}
    return {"status": NO_EVIDENCE, "match": None}


def classify_objects(anns: list[dict], claims: list[dict], results: list[dict], tax: Taxonomy) -> list[dict]:
    """Every LVIS object in one covered image that is household-OOV or ACCEPTed by a COCO class."""
    household_of = {c: item for item, cs in tax.household.items() for c in cs}
    out = []
    for a in anns:
        c = a["category_id"]
        over = [(cl, r) for cl, r in zip(claims, results) if iou(tuple(cl["box"]), a["xyxy"]) >= MATCH_IOU]
        if c in household_of:
            if not over:
                st = SILENT
            elif any(r["status"] == OOV_CONFIRMED and r["match"] == a["id"] for _, r in over):
                st = NAMED_WRONG_CONFIRMED
            elif all(r["status"] == LVIS_CORRECT for _, r in over):
                st = COVERED_BY_CORRECT
            else:
                st = OBJ_UNRESOLVED
            out.append({"kind": "household", "item": household_of[c], "lvis_category": tax.name_of[c],
                        "status": st, "area": a["area"], "image_id": a["image_id"]})
        elif c in tax.accept_owner:
            k = tax.accept_owner[c]
            if any(cl["label"] == k for cl, _ in over):
                st = DETECTED
            elif not over:
                st = SILENT
            elif any(r["status"] == IN_VOCAB_CONFUSION and r["match"] == a["id"] for _, r in over):
                st = NAMED_WRONG
            else:
                st = OBJ_UNRESOLVED
            out.append({"kind": "in_vocab", "coco_class": k, "status": st, "area": a["area"],
                        "image_id": a["image_id"]})
    return out


# ================================================================== inputs
def load_archive_inputs(archive: Path = ARCHIVE) -> tuple[list[dict], list[int], dict]:
    if sha256_file(archive) != ARCHIVE_SHA256:
        raise ScoringError("evidence archive SHA-256 differs from the frozen value")
    with tarfile.open(archive, "r:xz") as tar:
        raw_claims = tar.extractfile(CLAIMS_MEMBER).read()
        raw_images = tar.extractfile(IMAGES_MEMBER).read()
    if _sha256_bytes(raw_claims) != CLAIMS_SHA256 or _sha256_bytes(raw_images) != IMAGES_SHA256:
        raise ScoringError("archived claims.json or image_sha256.json differs from FILES.sha256")
    claims = json.loads(raw_claims)
    image_ids = sorted(int(name.split(".")[0]) for name in json.loads(raw_images))
    check = {"total": len(claims),
             "all": dict(collections.Counter(c["category"] for c in claims)),
             "primary": dict(collections.Counter(c["category"] for c in claims if c["label"] in PRIMARY_CLASSES))}
    if check != EXPECTED_CLAIMS:
        raise ScoringError(f"archived claim counts differ from X1: {check}")
    for c in claims:
        b = c["box"]
        if not (len(b) == 4 and all(np.isfinite(b)) and b[2] > b[0] and b[3] > b[1]) or c["score"] <= LIVE_MIN_SCORE:
            raise ScoringError(f"invalid archived claim {c['index']}")
    return claims, image_ids, {"archive_sha256": ARCHIVE_SHA256, "claims_sha256": CLAIMS_SHA256,
                               "images_sha256": IMAGES_SHA256, "counts": check}


def load_lvis(lvis_dir: Path = LVIS_DIR) -> dict:
    path = Path(lvis_dir) / LVIS["json"]
    if path.stat().st_size != LVIS["json_bytes"] or sha256_file(path) != LVIS["json_sha256"]:
        raise ScoringError("lvis_v1_val.json differs from the frozen size or SHA-256")
    return json.loads(path.read_text())


def coverage(image_ids: list[int], claims: list[dict], lvis: dict) -> dict:
    lv = {im["id"] for im in lvis["images"]}
    val = set(image_ids)
    claim_imgs = {c["image_id"] for c in claims}
    cov = {"val2017_images": len(val), "covered_images": len(val & lv), "claim_images": len(claim_imgs),
           "covered_claim_images": len(claim_imgs & lv)}
    return cov


# ================================================================== aggregation
def evaluate(claims: list[dict], image_ids: list[int], lvis: dict, tax: Taxonomy,
             resamples: int = BOOTSTRAP["resamples"]) -> dict:
    images = {im["id"]: im for im in lvis["images"]}
    covered = sorted(set(image_ids) & set(images))
    pos = {i: n for n, i in enumerate(covered)}
    anns_by = collections.defaultdict(list)
    for a in lvis["annotations"]:
        if a["image_id"] in pos:
            anns_by[a["image_id"]].append({**a, "xyxy": xywh_to_xyxy(a["bbox"])})
    claims_by = collections.defaultdict(list)
    for c in claims:
        claims_by[c["image_id"]].append(c)

    rows, objects = [], []
    for i in covered:
        cl = claims_by.get(i, [])
        res = [classify_claim(c, anns_by[i], images[i], tax) for c in cl]
        for c, r in zip(cl, res):
            rows.append({"index": c["index"], "image_id": i, "label": c["label"], "score": c["score"],
                         "x1_category": c["category"], "primary": c["label"] in PRIMARY_CLASSES, **r})
        objects.extend(classify_objects(anns_by[i], cl, res, tax))
    excluded = [c for c in claims if c["image_id"] not in pos]

    W = resample_weights(len(covered), resamples)

    def per_image(select) -> np.ndarray:
        v = np.zeros(len(covered))
        for r in select:
            v[pos[r["image_id"]]] += 1
        return v

    def share(num_rows, den_rows) -> dict:
        n, d = per_image(num_rows), per_image(den_rows)
        bs = (W @ n) / np.maximum(W @ d, 1e-12)
        return {**rate(int(n.sum()), int(d.sum())), "bootstrap95": percentile_ci(bs)}

    def per_1000(num_rows) -> dict:
        n = per_image(num_rows)
        bs = 1000 * (W @ n) / len(covered)
        return {"value": round(1000 * n.sum() / len(covered), 3), "bootstrap95": percentile_ci(bs)}

    def scope(sel: list[dict]) -> dict:
        counts = collections.Counter(r["status"] for r in sel)
        oov = [r for r in sel if r["status"] == OOV_CONFIRMED]
        cand = [r for r in sel if r["status"] in OOV_CANDIDATES]
        conf = [r for r in sel if r["score"] >= CONFIDENT]
        return {
            "claims": len(sel),
            "status_counts": {s: counts.get(s, 0) for s in CLAIM_STATUSES},
            "resolved": sum(counts.get(s, 0) for s in RESOLVED),
            "oov_confirmed_share": share(oov, sel),
            "oov_candidate_share_upper": share(cand, sel),
            "oov_confirmed_per_1000_images": per_1000(oov),
            "oov_confirmed_strict": sum(1 for r in oov if r.get("strict_confirmed")),
            "x1_confusion_in_covered": sum(1 for r in sel if r["x1_category"] == "confusion"),
            "confident": {
                "claims": len(conf),
                "oov_confirmed_share": share([r for r in conf if r["status"] == OOV_CONFIRMED], conf),
                "oov_candidate_share_upper": share([r for r in conf if r["status"] in OOV_CANDIDATES], conf),
                "oov_confirmed_per_1000_images": per_1000([r for r in conf if r["status"] == OOV_CONFIRMED]),
                "x1_confusion": sum(1 for r in conf if r["x1_category"] == "confusion"),
            },
            "by_x1_category": {cat: dict(collections.Counter(r["status"] for r in sel if r["x1_category"] == cat))
                               for cat in EXPECTED_CLAIMS["all"]},
        }

    prim = [r for r in rows if r["primary"]]
    result = {"coverage": {**coverage(image_ids, claims, lvis), "excluded_claims": len(excluded),
                           "covered_claims": len(rows)},
              "claims_all": scope(rows), "claims_primary": scope(prim)}

    # mapping validity (Q1)
    tp = [r for r in rows if r["x1_category"] == "tp"]
    positive_by = collections.defaultdict(set)
    for i, anns in anns_by.items():
        positive_by[i] = {a["category_id"] for a in anns}
    tp_annot = [r for r in tp if r["label"] not in UNMAPPED and tax.exact[r["label"]] in positive_by[r["image_id"]]]
    result["mapping_validity"] = {
        "tp_oov_confirmed": rate(sum(r["status"] == OOV_CONFIRMED for r in tp), len(tp)),
        "tp_lvis_correct_where_exact_annotated": rate(sum(r["status"] == LVIS_CORRECT for r in tp_annot),
                                                      len(tp_annot)),
        "tp_status_counts": dict(collections.Counter(r["status"] for r in tp)),
    }

    # resolvability among X1 non-TP, non-IGNORED claims (Q2)
    fp = [r for r in rows if r["x1_category"] not in ("tp", "ignored")]
    result["resolvability_non_tp"] = {"all": rate(sum(r["status"] in RESOLVED for r in fp), len(fp)),
                                      "primary": rate(sum(r["status"] in RESOLVED for r in fp if r["primary"]),
                                                      sum(1 for r in fp if r["primary"]))}

    # score separation, descriptive: detector score for lvis_correct vs oov_mislabel_confirmed
    def auroc_block(sel):
        p = [r for r in sel if r["status"] == LVIS_CORRECT]
        q = [r for r in sel if r["status"] == OOV_CONFIRMED]
        ps, qs = np.array([r["score"] for r in p]), np.array([r["score"] for r in q])
        pi, qi = np.array([pos[r["image_id"]] for r in p], int), np.array([pos[r["image_id"]] for r in q], int)
        point = weighted_auroc(ps, np.ones(len(ps)), qs, np.ones(len(qs)))
        bs = [weighted_auroc(ps, w[pi], qs, w[qi]) for w in W] if len(p) and len(q) else []
        return {"auroc": None if point is None else round(point, 4), "bootstrap95": percentile_ci(bs),
                "n_correct": len(p), "n_oov_confirmed": len(q)}
    result["score_separation"] = {"all": auroc_block(rows), "primary": auroc_block(prim)}

    # the confirmed OOV mislabels: what was claimed, and what LVIS says it was
    pairs = collections.Counter((r["label"], r["lvis_category"]) for r in rows if r["status"] == OOV_CONFIRMED)
    result["oov_confirmed_pairs_top"] = [{"claimed": a, "lvis": b, "n": n} for (a, b), n in pairs.most_common(40)]
    result["oov_confirmed_by_claimed_label"] = dict(collections.Counter(
        r["label"] for r in rows if r["status"] == OOV_CONFIRMED).most_common())

    # objects
    def size_bin(area):
        for name, (lo, hi) in coco.SIZE_BINS.items():
            if lo <= area < hi:
                return name
        return "large"

    def obj_block(objs, statuses):
        out = {"n": len(objs)}
        for s in statuses:
            out[s] = share([o for o in objs if o["status"] == s], objs)
        out["by_size"] = {b: {"n": sum(1 for o in objs if size_bin(o["area"]) == b),
                              **{s: sum(1 for o in objs if size_bin(o["area"]) == b and o["status"] == s)
                                 for s in statuses}} for b in coco.SIZE_BINS}
        return out

    hh = [o for o in objects if o["kind"] == "household"]
    iv = [o for o in objects if o["kind"] == "in_vocab"]
    result["household_objects"] = {"pooled": obj_block(hh, HOUSEHOLD_OBJ),
                                   "by_item": {item: {"n": sum(1 for o in hh if o["item"] == item),
                                                      **{s: sum(1 for o in hh if o["item"] == item and o["status"] == s)
                                                         for s in HOUSEHOLD_OBJ}}
                                               for item in tax.household}}
    result["in_vocab_objects"] = {
        "all": obj_block(iv, IN_VOCAB_OBJ),
        "primary": obj_block([o for o in iv if o["coco_class"] in PRIMARY_CLASSES], IN_VOCAB_OBJ),
        "by_primary_class": {k: {"n": sum(1 for o in iv if o["coco_class"] == k),
                                 **{s: sum(1 for o in iv if o["coco_class"] == k and o["status"] == s)
                                    for s in IN_VOCAB_OBJ}} for k in PRIMARY_CLASSES},
    }
    return {"result": result, "rows": rows, "objects": objects}


def gates(result: dict, q0_problems: list[str]) -> dict:
    mv = result["mapping_validity"]
    q1a_upper = (mv["tp_oov_confirmed"]["wilson95"] or [1, 1])[1]
    q1b = mv["tp_lvis_correct_where_exact_annotated"]["rate"] or 0.0
    q2 = result["resolvability_non_tp"]["all"]["rate"] or 0.0
    a = result["claims_all"]
    q3 = (a["oov_candidate_share_upper"]["rate"] or 0.0) - (a["oov_confirmed_share"]["rate"] or 0.0)
    q4 = result["household_objects"]["pooled"]["n"]
    g = {
        "Q0": {"pass": not q0_problems, "problems": q0_problems},
        "Q1a": {"pass": q1a_upper <= 0.010, "wilson_upper": q1a_upper},
        "Q1b": {"pass": q1b >= 0.90, "rate": q1b},
        "Q2": {"level": "PASS" if q2 >= 0.50 else "INCONCLUSIVE" if q2 >= 0.25 else "FAIL", "rate": q2},
        "Q3": {"level": "PASS" if q3 <= 0.010 else "INCONCLUSIVE", "width": round(q3, 5)},
        "Q4": {"level": "PASS" if q4 >= 100 else "INCONCLUSIVE" if q4 >= 30 else "FAIL", "n": q4},
    }
    if not (g["Q0"]["pass"] and g["Q1a"]["pass"] and g["Q1b"]["pass"]) or "FAIL" in (g["Q2"]["level"], g["Q4"]["level"]):
        decision = "FAIL"
    elif "INCONCLUSIVE" in (g["Q2"]["level"], g["Q3"]["level"], g["Q4"]["level"]):
        decision = "INCONCLUSIVE"
    else:
        decision = "PASS"
    return {"gates": g, "decision": decision}


# ================================================================== stage and supervisor
def require_supervised() -> str:
    run_id = os.environ.get(SUPERVISOR_ENV)
    if not run_id:
        raise ScoringError("x2a-score runs only under the X2a supervisor (python -m second_sight_lab x2a-run x2a-score)")
    return run_id


def stage_score(results_dir: Path = RESULTS_DIR, lvis_dir: Path = LVIS_DIR, archive: Path = ARCHIVE) -> Path:
    supervisor = require_supervised()
    claims, image_ids, archive_info = load_archive_inputs(archive)
    lvis = load_lvis(lvis_dir)
    from .x2a_taxonomy import EXACT_SYNSET
    tax = Taxonomy(lvis["categories"], list(EXACT_SYNSET))
    problems = []
    cov = coverage(image_ids, claims, lvis)
    if cov != EXPECTED_COVERAGE:
        problems.append(f"coverage {cov} != frozen {EXPECTED_COVERAGE}")
    config = {"stage": "x2a-score", "supervisor_run": supervisor, "match_iou": MATCH_IOU, "near_iou": NEAR_IOU,
              "confident_min_score": CONFIDENT, "bootstrap": BOOTSTRAP, "taxonomy_source": TAXONOMY_SOURCE,
              "pre_registration": "docs/SS-PERCEPTION-001-X2a.md"}
    started = _now()
    run = RunDirectory("x2a-score", config, results_dir)
    t0 = time.monotonic()
    out = evaluate(claims, image_ids, lvis, tax)
    decision = gates(out["result"], problems)
    metrics = {**out["result"], **decision, "taxonomy": tax.summary(), "inputs": archive_info,
               "scoring_seconds": round(time.monotonic() - t0, 1)}
    run.write_json("metrics.json", metrics)
    run.write_json("claims_lvis.json", out["rows"])
    run.write_json("objects_lvis.json", out["objects"])
    run.write_text("report.md", render(metrics))
    datasets = [{"name": "LVIS v1 val annotations", "sha256": LVIS["json_sha256"], "licence": LVIS["licence"]},
                {"name": "X1 archived claims (YOLO11n live setting, COCO val2017)", "sha256": CLAIMS_SHA256}]
    run.finalise(build_manifest(experiment="x2a-score", config=config, datasets=datasets,
                                seeds=[BOOTSTRAP["seed"]], thresholds={"match_iou": MATCH_IOU, "near_iou": NEAR_IOU},
                                started=started, finished=_now()))
    return run.path


def require_x2a_monitoring(check: Optional[Callable[[], dict]] = None) -> dict:
    from .x1 import memory_sample
    if not sys.platform.startswith("linux"):
        raise ScoringError(f"X2a is registered for Linux only, not {sys.platform}")
    state = (check or (lambda: resources_linux.readiness(lambda: memory_sample(None))))()
    if not state["ready"]:
        raise ScoringError("cannot establish X2a resource monitoring: " + "; ".join(state["problems"]))
    if not X2A_RULE_APPROVED:
        raise ScoringError("the X2a resource rule is not approved")
    return state


def supervise(command: list[str], *, label: str, results_dir: Path = RESULTS_DIR,
              time_limit_s: float = TIME_LIMIT_S, interval: float = SAMPLE_INTERVAL_S,
              sample: Optional[Callable[[Optional[int]], dict]] = None,
              ready: Optional[Callable[[], dict]] = None) -> tuple[Path, dict]:
    """Run `command` as a child under X2A_RULE, with a hard wall-time limit; terminate on any abort."""
    from .x1 import memory_sample
    sample = sample or memory_sample
    require_x2a_monitoring(check=ready)
    baseline = sample(None)
    monitor = resources_linux.LinuxResourceMonitor(baseline, X2A_RULE)
    config = {"stage": "x2a-supervisor", "label": label, "command": command, "rule": X2A_RULE,
              "time_limit_s": time_limit_s, "interval_s": interval}
    started = _now()
    run = RunDirectory("x2a-supervisor", config, results_dir)
    env = dict(os.environ, PYTHONUNBUFFERED="1", **{SUPERVISOR_ENV: run.run_id})
    log = run.path / "child_output.txt"
    with open(log, "w") as out_handle:
        proc = subprocess.Popen(command, cwd=PROJECT_DIR, env=env, stdout=out_handle, stderr=subprocess.STDOUT)
        abort, t0 = None, time.monotonic()
        while proc.poll() is None:
            time.sleep(interval)
            if proc.poll() is not None:
                break
            if time.monotonic() - t0 > time_limit_s:
                abort = f"time limit {time_limit_s} s exceeded"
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
    duration = time.monotonic() - t0
    text = log.read_text()
    log.unlink()
    child = [l[len("Run complete: "):].strip() for l in text.splitlines() if l.startswith("Run complete: ")]
    try:
        final = sample(None)
    except resources_linux.MonitoringUnavailable as error:
        final = {"error": str(error)}
    samples = monitor.samples + [final]
    valid = [s for s in samples if "free_percent" in s]
    summary = {
        "label": label, "command": command, "exit_code": proc.returncode, "aborted": abort is not None,
        "abort_reason": abort, "child_run": child[-1] if child else None, "duration_s": round(duration, 1),
        "samples": len(samples),
        "min_free_percent": min(s["free_percent"] for s in valid) if valid else None,
        "max_child_peak_rss_mb": max(s.get("lab_peak_rss_mb", 0.0) for s in valid) if valid else None,
        "oom_kills_since_baseline": (valid[-1]["cgroup"]["events"].get("oom_kill", 0)
                                     - baseline["cgroup"]["events"].get("oom_kill", 0)) if valid else None,
        "rule": X2A_RULE, "output_tail": text.splitlines()[-40:],
    }
    run.write_json("supervisor.json", summary)
    run.write_json("samples.json", samples)
    run.finalise(build_manifest(experiment="x2a-supervisor", config=config, datasets=[], seeds=[],
                                started=started, finished=_now()))
    return run.path, summary


# ================================================================== report
def _r(x: dict) -> str:
    if not x or x.get("rate") is None:
        return "n/a"
    s = f"{100 * x['rate']:.2f}% ({x['k']}/{x['n']}"
    if x.get("wilson95"):
        s += f"; Wilson {100 * x['wilson95'][0]:.2f}-{100 * x['wilson95'][1]:.2f}%"
    if x.get("bootstrap95"):
        s += f"; bootstrap {100 * x['bootstrap95'][0]:.2f}-{100 * x['bootstrap95'][1]:.2f}%"
    return s + ")"


def render(m: dict) -> str:
    a, p = m["claims_all"], m["claims_primary"]
    lines = [f"# SS-PERCEPTION-001 X2a: {m['decision']}", "",
             "Development evidence on public COCO val2017 images with LVIS v1 annotations. Not evidence about",
             "Second Sight's camera, homes, users or spoken safety. No runtime decision follows.", "",
             f"Coverage: {json.dumps(m['coverage'])}", "", "## Gates", ""]
    for k, v in m["gates"].items():
        lines.append(f"- {k}: {json.dumps(v)}")
    lines += ["", "## Claims (all 80 classes | 27 primary)", "",
              f"- claims: {a['claims']} | {p['claims']}",
              f"- OOV mislabel, confirmed: {_r(a['oov_confirmed_share'])} | {_r(p['oov_confirmed_share'])}",
              f"- OOV mislabel, upper bound: {_r(a['oov_candidate_share_upper'])} | {_r(p['oov_candidate_share_upper'])}",
              f"- confident (>= 0.75) confirmed: {_r(a['confident']['oov_confirmed_share'])} | "
              f"{_r(p['confident']['oov_confirmed_share'])}",
              f"- status counts (all): {json.dumps(a['status_counts'])}",
              f"- status counts (primary): {json.dumps(p['status_counts'])}",
              f"- score AUROC correct vs OOV-confirmed: {json.dumps(m['score_separation'])}", "",
              "## Household unfamiliar objects", "", json.dumps(m["household_objects"]["by_item"], indent=1), ""]
    return "\n".join(lines) + "\n"

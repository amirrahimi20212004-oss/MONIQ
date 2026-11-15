"""SS-PERCEPTION-002 P2-B: human-verified discovery precision — schemas, workflow, blinding and scorer.

Protocol: docs/SS-PERCEPTION-002-P2B.md and docs/p2b/ (with amendment P2-B.1).
Status: tool preparation only. Execution (image download, inference, annotation, scoring of real data) is
NOT approved: P2B_EXECUTION_APPROVED = False, and every real-data entry point refuses.

Matching, union construction, bootstrap weights and Holm come from second_sight_lab.p2a unchanged.
No function here downloads, loads a model, or touches P2-TEST or the X4 holdout.
"""

from __future__ import annotations

import hashlib
import json
import random
from pathlib import Path
from typing import Optional

import numpy as np

from . import p2a
from .errors import ScoringError

P2B_EXECUTION_APPROVED = False          # tool preparation only (2026-11-15)

# ------------------------------------------------------------------ frozen constants
SELECTION_SALT = "ss-perception-002-p2b-v1"
N_PILOT, N_STUDY, N_RESERVE = 5, 80, 10
MIN_BOX_PX = 8
MATCH_IOU = p2a.MATCH_IOU                # 0.5
DISPUTE_BOX_IOU = 0.7                    # matched pair below this goes to the adjudicator
REVIEW_MERGE_IOU = 0.9                   # pooled regions merged for display only
TOP_K = 10
ARMS = ("B0", "B1", "C1", "C2", "C3")
CANDIDATES = ("C1", "C2", "C3")
PHASE2_CATEGORIES = ("missed_object", "poor_fit", "part", "group", "background_stuff", "texture",
                     "reflection_shadow", "depicted", "ambiguous", "unresolvable")
REGION_STATUSES = ("genuine", "duplicate", "ambiguous_object") + PHASE2_CATEGORIES[1:]   # after adjudication
GATES = {"completion": 72, "f1": 0.75, "kappa": 0.60, "unresolvable_max": 0.15, "precision_floor": 0.40}
TYPE_KINDS = ("coco", "household", "other", "unknown")
HOUSEHOLD = ("toilet roll", "keys", "wallet", "glasses", "medicine", "shoe", "coat", "pen", "plate")
SCENES = ("indoor", "outdoor", "mixed")
SCHEMAS = {"phase1": "p2b-phase1-v1", "adj1": "p2b-adj1-v1", "gt": "p2b-gt-v1", "review": "p2b-review-v1",
           "phase2": "p2b-phase2-v1", "adj2": "p2b-adj2-v1", "key": "p2b-key-v1", "manifest": "p2b-manifest-v1"}
LOCK_ORDER = ("L0", "L-sel", "L1", "L2", "L-inf", "L3", "L4", "L5")


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


# ================================================================== selection and independence
def select_images(image_info: dict) -> dict:
    """Deterministic, outcome-blind selection from COCO test2017 image_info (ids, file names, licences)."""
    imgs = sorted(image_info["images"], key=lambda im: _sha(f"{SELECTION_SALT}:{int(im['id'])}"))
    if len(imgs) < N_PILOT + N_STUDY + N_RESERVE:
        raise ScoringError("not enough images")
    pick = lambda a, b: [{"image_id": int(im["id"]), "file_name": im["file_name"], "licence": im.get("license"),
                          "width": im.get("width"), "height": im.get("height")} for im in imgs[a:b]]
    return {"pilot": pick(0, N_PILOT), "study": pick(N_PILOT, N_PILOT + N_STUDY),
            "reserve": pick(N_PILOT + N_STUDY, N_PILOT + N_STUDY + N_RESERVE)}


def previous_image_sets() -> tuple[set, set]:
    """Ids and SHA-256 of all 5,000 COCO val2017 images, from the committed X1 evidence archive.

    Every earlier experiment's images (X1, X2a, X3, X4 DEV and HOLDOUT, P2-DEV and P2-TEST) are subsets of
    val2017 by construction, so this covers them without listing or opening any sealed split."""
    import tarfile
    from . import x2a
    x2a.load_archive_inputs()                       # verifies the archive and member hashes
    with tarfile.open(x2a.ARCHIVE, "r:xz") as tar:
        names = json.loads(tar.extractfile(x2a.IMAGES_MEMBER).read())
    return {int(n.split(".")[0]) for n in names}, set(names.values())


def independence_problems(selected: dict, used_ids: set, used_sha256: set, image_sha256: Optional[dict] = None) -> list:
    """Every selected image must be outside every previously used experimental image set.

    `used_ids` / `used_sha256` cover COCO val2017 (all 5,000, which contains every X1, X2a, X3, X4 and P2-A
    image, including P2-TEST and the X4 holdout, as id sets only — no image or annotation is read).
    """
    p = []
    for part in ("pilot", "study", "reserve"):
        for im in selected[part]:
            if im["image_id"] in used_ids:
                p.append(f"{part} image {im['image_id']}: id used in an earlier experiment")
            if not str(im["file_name"]).startswith("0") or not str(im["file_name"]).endswith(".jpg"):
                p.append(f"{part} image {im['image_id']}: unexpected file name")
            if image_sha256 and image_sha256.get(im["image_id"]) in used_sha256:
                p.append(f"{part} image {im['image_id']}: content identical to an earlier experiment's image")
    ids = [im["image_id"] for part in selected.values() for im in part]
    if len(set(ids)) != len(ids):
        p.append("duplicate ids across pilot, study and reserve")
    return p


# ================================================================== schema validation
def _box_ok(b, w=None, h=None) -> bool:
    if not (isinstance(b, list) and len(b) == 4 and all(isinstance(v, (int, float)) for v in b)):
        return False
    x1, y1, x2, y2 = b
    if not (np.isfinite(b).all() and x2 > x1 and y2 > y1):
        return False
    if (x2 - x1) < MIN_BOX_PX or (y2 - y1) < MIN_BOX_PX:
        return False
    if w is not None and h is not None and (x1 < -0.5 or y1 < -0.5 or x2 > w + 0.5 or y2 > h + 0.5):
        return False
    return True


def validate_manifest(m: dict) -> list:
    p = [] if m.get("schema") == SCHEMAS["manifest"] else ["schema"]
    for im in m.get("images", []):
        if not (isinstance(im.get("image_id"), int) and isinstance(im.get("sha256"), str) and len(im["sha256"]) == 64):
            p.append(f"manifest entry {im}")
    return p


def validate_phase1(doc: dict, manifest: dict) -> list:
    p = [] if doc.get("schema") == SCHEMAS["phase1"] else ["schema"]
    if doc.get("annotator") not in ("A", "B", "J"):
        p.append("annotator must be A or B (J only for the pilot debrief)")
    man = {im["image_id"]: im for im in manifest["images"]}
    seen = set()
    for im in doc.get("images", []):
        i = im.get("image_id")
        if i not in man:
            p.append(f"image {i} not in manifest"); continue
        if i in seen:
            p.append(f"image {i} twice")
        seen.add(i)
        if im.get("sha256") != man[i]["sha256"]:
            p.append(f"image {i}: SHA-256 differs from manifest")
        if im.get("scene") not in SCENES or not isinstance(im.get("exhaustive"), bool):
            p.append(f"image {i}: scene / exhaustive")
        oids = set()
        for o in im.get("objects", []):
            if o.get("oid") in oids:
                p.append(f"image {i}: duplicate oid {o.get('oid')}")
            oids.add(o.get("oid"))
            if not _box_ok(o.get("box"), man[i].get("width"), man[i].get("height")):
                p.append(f"image {i} object {o.get('oid')}: invalid box (>= {MIN_BOX_PX} px, inside the image)")
            t = o.get("type") or {}
            if t.get("kind") not in TYPE_KINDS or (t.get("kind") == "household" and t.get("value") not in HOUSEHOLD):
                p.append(f"image {i} object {o.get('oid')}: type")
            f = o.get("flags") or {}
            if set(f) != {"occluded", "truncated", "ambiguous", "group"} or not all(isinstance(v, bool) for v in f.values()):
                p.append(f"image {i} object {o.get('oid')}: flags")
    return p


def validate_phase2(doc: dict, review: dict) -> list:
    p = [] if doc.get("schema") == SCHEMAS["phase2"] else ["schema"]
    if doc.get("annotator") not in ("A", "B"):
        p.append("annotator")
    items = {it["review_id"]: it for it in review["items"]}
    seen = set()
    for lab in doc.get("labels", []):
        r = lab.get("review_id")
        if r not in items:
            p.append(f"unknown review id {r}"); continue
        if r in seen:
            p.append(f"review id {r} twice")
        seen.add(r)
        if lab.get("category") not in PHASE2_CATEGORIES:
            p.append(f"{r}: category")
        if lab.get("category") == "missed_object" and not _box_ok(lab.get("box")):
            p.append(f"{r}: missed_object needs a valid box")
        if any(k in lab for k in ("arm", "score", "rank")):
            p.append(f"{r}: label carries model information")
    return p


def validate_review(review: dict) -> list:
    """The blinded review list must carry no arm, score, rank or count."""
    p = [] if review.get("schema") == SCHEMAS["review"] else ["schema"]
    for it in review.get("items", []):
        if set(it) != {"review_id", "image_id", "box"}:
            p.append(f"review item {it.get('review_id')} has fields {sorted(it)}")
    return p


# ================================================================== locks
def lock_record(stage: str, files: dict) -> dict:
    """files: name -> bytes. A lock is a list of (name, sha256) committed to Git at that stage."""
    if stage not in LOCK_ORDER:
        raise ScoringError(f"unknown lock {stage}")
    return {"stage": stage, "files": {n: hashlib.sha256(b).hexdigest() for n, b in sorted(files.items())}}


def check_locks(records: list, needed: str, present: dict) -> None:
    """Refuse unless every lock up to `needed` exists in order and every locked file is unchanged."""
    stages = [r["stage"] for r in records]
    want = LOCK_ORDER[: LOCK_ORDER.index(needed) + 1]
    if stages[: len(want)] != list(want):
        raise ScoringError(f"locks {stages} do not include {list(want)} in order")
    for r in records[: len(want)]:
        for name, digest in r["files"].items():
            if name in present and hashlib.sha256(present[name]).hexdigest() != digest:
                raise ScoringError(f"{name} changed after lock {r['stage']}")


# ================================================================== Phase 1: agreement and adjudication
def _boxes(objs) -> np.ndarray:
    return np.array([o["box"] for o in objs], float).reshape(-1, 4)


def match_pairs(a: list, b: list, thr: float = MATCH_IOU) -> list:
    """One-to-one matching of two annotators' objects: greedy by descending IoU (ties: lower indices first)."""
    M = p2a.box_iou_matrix(_boxes(a), _boxes(b))
    cand = sorted(((M[i, j], i, j) for i in range(len(a)) for j in range(len(b)) if M[i, j] >= thr),
                  key=lambda x: (-x[0], x[1], x[2]))
    ua, ub, out = set(), set(), []
    for v, i, j in cand:
        if i not in ua and j not in ub:
            ua.add(i); ub.add(j); out.append((i, j, float(v)))
    return out


def type_key(t: dict) -> str:
    return f"{t['kind']}:{(t.get('value') or '').strip().lower()}" if t["kind"] in ("coco", "household") else t["kind"]


def phase1_agreement(docA: dict, docB: dict) -> dict:
    """Object F1 (presence; one-to-one, IoU >= 0.5), pooled over images both annotated: F1 = 2M / (nA + nB).
    Class agreement (reported, not gated): share of matched pairs with the same type key."""
    A = {im["image_id"]: im for im in docA["images"]}
    B = {im["image_id"]: im for im in docB["images"]}
    both = sorted(set(A) & set(B))
    M = nA = nB = same = 0
    for i in both:
        pairs = match_pairs(A[i]["objects"], B[i]["objects"])
        M += len(pairs); nA += len(A[i]["objects"]); nB += len(B[i]["objects"])
        same += sum(type_key(A[i]["objects"][x]["type"]) == type_key(B[i]["objects"][y]["type"]) for x, y, _ in pairs)
    f1 = 2 * M / (nA + nB) if (nA + nB) else None
    return {"images_both": len(both), "matched": M, "nA": nA, "nB": nB, "f1": f1,
            "class_agreement": same / M if M else None}


def phase1_disputes(docA: dict, docB: dict) -> dict:
    """Per image: consensus candidates and items needing the adjudicator (deterministic item ids)."""
    A = {im["image_id"]: im for im in docA["images"]}
    B = {im["image_id"]: im for im in docB["images"]}
    out = {}
    for i in sorted(set(A) & set(B)):
        a, b = A[i]["objects"], B[i]["objects"]
        pairs = match_pairs(a, b)
        agreed, disputes = [], []
        ma, mb = {x for x, _, _ in pairs}, {y for _, y, _ in pairs}
        for x, y, v in pairs:
            oa, ob = a[x], b[y]
            box = list(np.mean([oa["box"], ob["box"]], axis=0))
            reasons = []
            if v < DISPUTE_BOX_IOU:
                reasons.append("box_extent")
            if oa["flags"]["ambiguous"] != ob["flags"]["ambiguous"]:
                reasons.append("ambiguity")
            if type_key(oa["type"]) != type_key(ob["type"]):
                reasons.append("type")
            item = {"item_id": f"{i}:p:{oa['oid']}:{ob['oid']}", "box": box, "a": oa, "b": ob, "reasons": reasons}
            (disputes if reasons else agreed).append(item)
        for x, o in enumerate(a):
            if x not in ma:
                disputes.append({"item_id": f"{i}:a:{o['oid']}", "box": o["box"], "a": o, "b": None, "reasons": ["only_A"]})
        for y, o in enumerate(b):
            if y not in mb:
                disputes.append({"item_id": f"{i}:b:{o['oid']}", "box": o["box"], "a": None, "b": o, "reasons": ["only_B"]})
        out[i] = {"agreed": agreed, "disputes": disputes}
    return out


def build_gt_p1(disputes: dict, adj1: dict) -> dict:
    """GT-P1 from agreed items plus the adjudicator's decisions. Refuses if any dispute is undecided."""
    if adj1.get("schema") != SCHEMAS["adj1"] or adj1.get("adjudicator") != "J":
        raise ScoringError("adjudication 1 must be by the separate adjudicator J")
    dec = {d["item_id"]: d for d in adj1["decisions"]}
    images, missing = {}, []
    for i, part in disputes.items():
        objs = []
        for it in part["agreed"]:
            o = it["a"]
            objs.append({"gid": it["item_id"], "box": it["box"], "type": o["type"], "ambiguous": o["flags"]["ambiguous"],
                         "source": "agreed"})
        for it in part["disputes"]:
            d = dec.get(it["item_id"])
            if d is None:
                missing.append(it["item_id"]); continue
            if d["decision"] not in ("object", "not_object", "ambiguous"):
                raise ScoringError(f"{it['item_id']}: decision")
            if d["decision"] == "not_object":
                continue
            src = it["a"] or it["b"]
            objs.append({"gid": it["item_id"], "box": d.get("box") or it["box"], "type": d.get("type") or src["type"],
                         "ambiguous": d["decision"] == "ambiguous", "source": "adjudicated"})
        images[i] = objs
    if missing:
        raise ScoringError(f"{len(missing)} Phase-1 disputes undecided, e.g. {missing[:3]}")
    return {"schema": SCHEMAS["gt"], "set": "GT-P1", "images": {str(k): v for k, v in images.items()}}


# ================================================================== blinding: pooled review list and sealed key
def pool_regions(proposals: dict, gt: dict, k: int = TOP_K, seed: int = 0) -> tuple[dict, dict]:
    """proposals: arm -> image_id -> rows (ranked, xyxy+score). Regions of any arm's top k (B0: all) that match
    no GT-P1 object (IoU >= 0.5) are pooled per image, merged at IoU >= 0.9 for display, shuffled (seed), and
    given random review ids. Returns (review list without any model information, sealed key)."""
    rng = random.Random(seed)
    items, key = [], {}
    for i in sorted({int(x) for x in gt["images"]}):
        gboxes = _boxes(gt["images"][str(i)])
        regs = []
        b0 = p2a.ranked(proposals["B0"].get(i, np.zeros((0, 5))))
        for arm in ARMS:
            rows = p2a.ranked(proposals[arm].get(i, np.zeros((0, 5))))
            ranks = range(len(rows)) if arm == "B0" else sorted(set(range(min(k, len(rows)))) | set(union_ranks(b0, rows, k)))
            for r in ranks:
                row = rows[r]
                if len(gboxes) and p2a.box_iou_matrix(row[None, :4], gboxes).max() >= MATCH_IOU:
                    continue
                regs.append((arm, r, [float(v) for v in row[:4]]))
        groups = []
        for arm, r, box in regs:
            for g in groups:
                if p2a.box_iou_matrix(np.array([box]), np.array([g["box"]]))[0, 0] >= REVIEW_MERGE_IOU:
                    g["members"].append({"arm": arm, "rank": r}); break
            else:
                groups.append({"box": box, "members": [{"arm": arm, "rank": r}]})
        for g in groups:
            rid = f"r{rng.getrandbits(48):012x}"
            items.append({"review_id": rid, "image_id": i, "box": [round(v, 2) for v in g["box"]]})
            key[rid] = g["members"]
    rng.shuffle(items)
    return ({"schema": SCHEMAS["review"], "items": items}, {"schema": SCHEMAS["key"], "items": key})


def union_ranks(b0: np.ndarray, rows: np.ndarray, k: int = TOP_K) -> list:
    """Ranks (in `rows`) of the regions p2a.union_rows adds: IoU < 0.5 with every B0 claim, first k in score order."""
    if not len(rows):
        return []
    ok = np.ones(len(rows), bool) if not len(b0) else p2a.box_iou_matrix(rows[:, :4], b0[:, :4]).max(axis=1) < MATCH_IOU
    return [int(r) for r in np.where(ok)[0][:k]]


# ================================================================== Phase 2: agreement and adjudication
def cohen_kappa(la: list, lb: list, categories=PHASE2_CATEGORIES) -> Optional[float]:
    """Unweighted Cohen's kappa over paired labels."""
    n = len(la)
    if n == 0:
        return None
    po = sum(x == y for x, y in zip(la, lb)) / n
    pe = sum((la.count(c) / n) * (lb.count(c) / n) for c in categories)
    if pe >= 1.0:
        return 1.0 if po == 1.0 else 0.0
    return (po - pe) / (1 - pe)


def phase2_agreement(docA: dict, docB: dict) -> dict:
    """Kappa over the 10 Phase-2 categories on review items labelled by BOTH annotators (study images only)."""
    A = {l["review_id"]: l for l in docA["labels"]}
    B = {l["review_id"]: l for l in docB["labels"]}
    both = sorted(set(A) & set(B))
    la, lb = [A[r]["category"] for r in both], [B[r]["category"] for r in both]
    binary = lambda c: "object" if c in ("missed_object", "poor_fit") else "non_object"
    return {"items_both": len(both), "only_one": len(set(A) ^ set(B)), "kappa": cohen_kappa(la, lb),
            "kappa_object_vs_not": cohen_kappa([binary(c) for c in la], [binary(c) for c in lb], ("object", "non_object")),
            "raw_agreement": (sum(x == y for x, y in zip(la, lb)) / len(both)) if both else None}


def adjudicate_phase2(docA: dict, docB: dict, adj2: dict) -> dict:
    """Final category per review item: agreement stands (missed_object boxes must match at IoU >= 0.5, then
    averaged); otherwise the separate adjudicator J decides. Refuses if any item is undecided."""
    if adj2.get("schema") != SCHEMAS["adj2"] or adj2.get("adjudicator") != "J":
        raise ScoringError("adjudication 2 must be by the separate adjudicator J")
    A = {l["review_id"]: l for l in docA["labels"]}
    B = {l["review_id"]: l for l in docB["labels"]}
    dec = {d["review_id"]: d for d in adj2["decisions"]}
    final, missing = {}, []
    for r in sorted(set(A) | set(B)):
        a, b = A.get(r), B.get(r)
        agreed = a and b and a["category"] == b["category"]
        if agreed and a["category"] == "missed_object":
            agreed = p2a.box_iou_matrix(np.array([a["box"]], float), np.array([b["box"]], float))[0, 0] >= MATCH_IOU
        if agreed:
            box = list(np.mean([a["box"], b["box"]], axis=0)) if a["category"] == "missed_object" else None
            final[r] = {"category": a["category"], "box": box, "by": "agreement"}
        elif r in dec:
            d = dec[r]
            if d["category"] not in PHASE2_CATEGORIES or (d["category"] == "missed_object" and not _box_ok(d.get("box"))):
                raise ScoringError(f"{r}: adjudicated category")
            final[r] = {"category": d["category"], "box": d.get("box"), "by": "J"}
        else:
            missing.append(r)
    if missing:
        raise ScoringError(f"{len(missing)} Phase-2 items undecided, e.g. {missing[:3]}")
    return final


def build_gt_adj(gt_p1: dict, review: dict, final: dict) -> dict:
    """GT-ADJ = GT-P1 + confirmed missed objects (merged when their boxes overlap at IoU >= 0.5)."""
    img_of = {it["review_id"]: it["image_id"] for it in review["items"]}
    images = {k: [dict(o) for o in v] for k, v in gt_p1["images"].items()}
    for r in sorted(final):
        f = final[r]
        if f["category"] != "missed_object":
            continue
        objs = images.setdefault(str(img_of[r]), [])
        added = [o for o in objs if o.get("source") == "phase2"]
        if added and p2a.box_iou_matrix(np.array([f["box"]], float), _boxes(added)).max() >= MATCH_IOU:
            continue
        objs.append({"gid": f"m:{r}", "box": f["box"], "type": {"kind": "unknown", "value": ""}, "ambiguous": False,
                     "source": "phase2"})
    return {"schema": SCHEMAS["gt"], "set": "GT-ADJ", "images": images}


# ================================================================== region status and per-image counts (frozen)
def region_statuses(rows: np.ndarray, objs: list, cat_of_region) -> list:
    """Status of each region in rank order (first rule that applies):
    1 genuine — one-to-one match (IoU >= 0.5) to a non-ambiguous GT-ADJ object
    2 duplicate — IoU >= 0.5 with a non-ambiguous object already matched by a higher-ranked region
    3 ambiguous_object — IoU >= 0.5 with an ambiguous object
    4 otherwise the adjudicated Phase-2 category of the region's review item (missed_object regions are
      already genuine/duplicate via GT-ADJ; an unreviewed region is 'unresolvable')."""
    clear = [o for o in objs if not o["ambiguous"]]
    amb = [o for o in objs if o["ambiguous"]]
    Mc = p2a.box_iou_matrix(rows[:, :4], _boxes(clear)) if len(rows) else np.zeros((0, len(clear)))
    Ma = p2a.box_iou_matrix(rows[:, :4], _boxes(amb)) if len(rows) else np.zeros((0, len(amb)))
    taken, out = np.zeros(len(clear), bool), []
    for p in range(len(rows)):
        free = np.where(~taken & (Mc[p] >= MATCH_IOU))[0] if len(clear) else []
        if len(free):
            j = free[np.argmax(Mc[p, free])]
            taken[j] = True
            out.append(("genuine", j))
        elif len(clear) and (Mc[p] >= MATCH_IOU).any():
            out.append(("duplicate", None))
        elif len(amb) and (Ma[p] >= MATCH_IOU).any():
            out.append(("ambiguous_object", None))
        else:
            c = cat_of_region(p)
            out.append(("unresolvable" if c in (None, "missed_object") else c, None))
    return out


def recall_found(rows: np.ndarray, objs: list) -> np.ndarray:
    """GT-P1 recall: one-to-one over non-ambiguous objects."""
    clear = [o for o in objs if not o["ambiguous"]]
    if not len(clear) or not len(rows):
        return np.zeros(len(clear), bool)
    return p2a.match_one_to_one(p2a.box_iou_matrix(rows[:, :4], _boxes(clear)))


# ================================================================== scoring
def score(proposals: dict, gt_p1: dict, gt_adj: dict, review: dict, key: dict, final: dict,
          completed: list, agreement: dict) -> dict:
    """All endpoints, gates PB0-PB4, decision and the no-winner rule. Every top-10 region is accounted for."""
    ids = sorted(int(i) for i in completed)
    img_of = {it["review_id"]: it["image_id"] for it in review["items"]}
    region_cat = {}
    for rid, members in key["items"].items():
        for m in members:
            region_cat[(m["arm"], m["rank"], img_of[rid])] = final.get(rid, {}).get("category")
    n = len(ids)
    per = {a: {s: np.zeros(n) for s in REGION_STATUSES} for a in ARMS}
    per_added = {a: {"added": np.zeros(n), "new_genuine": np.zeros(n), "added_unresolvable": np.zeros(n)} for a in ("B1",) + CANDIDATES}
    rec = {a: np.zeros(n) for a in ("B0",) + tuple(f"U({c})" for c in ("B1",) + CANDIDATES)}
    fam = {a: np.zeros(n) for a in ("B0",) + tuple(f"U({c})" for c in CANDIDATES)}
    tot = np.zeros(n)
    fam_tot = np.zeros(n)
    for j, i in enumerate(ids):
        adj, p1 = gt_adj["images"].get(str(i), []), gt_p1["images"].get(str(i), [])
        b0 = p2a.ranked(proposals["B0"].get(i, np.zeros((0, 5))))
        for a in ARMS:
            rows = b0 if a == "B0" else p2a.ranked(proposals[a].get(i, np.zeros((0, 5))))[:TOP_K]
            for s, _ in region_statuses(rows, adj, lambda r, a=a: region_cat.get((a, r, i))):
                per[a][s][j] += 1
        clear_adj = [o for o in adj if not o["ambiguous"]]
        b0_found = p2a.match_one_to_one(p2a.box_iou_matrix(b0[:, :4], _boxes(clear_adj))) if len(b0) and clear_adj else np.zeros(len(clear_adj), bool)
        for c in ("B1",) + CANDIDATES:
            rows = p2a.ranked(proposals[c].get(i, np.zeros((0, 5))))
            u, added = p2a.union_rows(b0, rows, TOP_K)
            src = union_ranks(b0, rows, TOP_K)
            st = region_statuses(u, adj, lambda r, c=c, nb=len(b0), src=src, i=i:
                                 region_cat.get(("B0", r, i)) if r < nb else region_cat.get((c, src[r - nb], i)))
            new = sum(1 for k, (s, g) in enumerate(st) if k >= len(b0) and s == "genuine" and not b0_found[g])
            per_added[c]["added"][j] = added
            per_added[c]["new_genuine"][j] = new
            per_added[c]["added_unresolvable"][j] = sum(1 for k, (s, _) in enumerate(st) if k >= len(b0) and s == "unresolvable")
            rec[f"U({c})"][j] = recall_found(u, p1).sum()
            if c in CANDIDATES:
                fam[f"U({c})"][j] = _familiar_found(u, p1)
        rec["B0"][j] = recall_found(b0, p1).sum()
        fam["B0"][j] = _familiar_found(b0, p1)
        tot[j] = sum(1 for o in p1 if not o["ambiguous"])
        fam_tot[j] = sum(1 for o in p1 if not o["ambiguous"] and o["type"]["kind"] == "coco")
    W = p2a.boot_weights(n) if n else np.zeros((p2a.BOOT["resamples"], 0))
    ratio = lambda num, den: (W @ num) / np.maximum(W @ den, 1e-12)
    counts = {a: {s: int(v.sum()) for s, v in per[a].items()} for a in ARMS}
    regions = {a: np.sum([v for v in per[a].values()], axis=0) for a in ARMS}
    prec = {}
    for a in ARMS:
        g, allr, unr = per[a]["genuine"], regions[a], per[a]["unresolvable"]
        prec[a] = {"conservative": float(g.sum() / max(allr.sum(), 1)),
                   "excluding_unresolvable": float(g.sum() / max((allr - unr).sum(), 1)),
                   "unresolvable_as_genuine": float((g + unr).sum() / max(allr.sum(), 1)),
                   "regions": int(allr.sum())}
    Y = {c: float(per_added[c]["new_genuine"].sum() / max(per_added[c]["added"].sum(), 1)) for c in ("B1",) + CANDIDATES}
    Y_excl = {c: float(per_added[c]["new_genuine"].sum() / max((per_added[c]["added"] - per_added[c]["added_unresolvable"]).sum(), 1))
              for c in ("B1",) + CANDIDATES}
    d_pb1 = {c: ratio(per_added[c]["new_genuine"], per_added[c]["added"]) - ratio(per_added["B1"]["new_genuine"], per_added["B1"]["added"])
             for c in CANDIDATES}
    d_pb2 = {c: (W @ rec[f"U({c})"] - W @ rec["U(B1)"]) / np.maximum(W @ tot, 1e-12) for c in CANDIDATES}
    d_pb3 = {c: ratio(per[c]["genuine"], regions[c]) for c in CANDIDATES}
    pb1 = p2a.holm(d_pb1, 0.0, strict=True)
    pb2 = p2a.holm(d_pb2, 0.0, strict=True)
    pb3 = p2a.holm(d_pb3, GATES["precision_floor"], strict=False)
    pb4 = {c: bool(np.all(fam[f"U({c})"] >= fam["B0"])) for c in CANDIDATES}
    unres_share = {a: counts[a]["unresolvable"] / max(prec[a]["regions"], 1) for a in ARMS}
    pb0 = {"completion": n >= GATES["completion"], "f1": (agreement.get("f1") or 0) >= GATES["f1"],
           "kappa": (agreement.get("kappa") or 0) >= GATES["kappa"],
           "unresolvable": all(v <= GATES["unresolvable_max"] for v in unres_share.values())}
    per_c = {c: {"PB1": pb1[c]["pass"], "PB2": pb2[c]["pass"], "PB3": pb3[c]["pass"], "PB4": pb4[c]} for c in CANDIDATES}
    if not all(pb0.values()):
        decision, passing = "INCONCLUSIVE", []
    else:
        passing = [c for c in CANDIDATES if all(per_c[c].values())]
        decision = "PASS" if passing else "FAIL"
    winner = no_winner_rule(passing, per_added, rec, tot, W)
    return {"images": n, "pb0": pb0, "agreement": agreement, "unresolvable_share": unres_share,
            "region_counts": counts, "precision": prec, "Y": Y, "Y_excluding_unresolvable": Y_excl,
            "recall_gt_p1": {a: float(v.sum() / max(tot.sum(), 1)) for a, v in rec.items()},
            "familiar_recall_gt_p1": {a: float(v.sum() / max(fam_tot.sum(), 1)) for a, v in fam.items()},
            "objects_gt_p1": int(tot.sum()), "PB1": pb1, "PB2": pb2, "PB3": pb3, "PB4": pb4, "per_candidate": per_c,
            "decision": decision, "passing": passing, "preferred": winner}


def no_winner_rule(passing: list, per_added: dict, rec: dict, tot: np.ndarray, W: np.ndarray) -> dict:
    """A single preferred candidate only if it beats every other passing candidate on BOTH Y and E2 with
    Holm-adjusted (over the pairs) paired lower bounds > 0. Otherwise: tied."""
    if len(passing) <= 1:
        return {"preferred": passing[0] if passing else None, "basis": "only passing candidate" if passing else "none"}
    ratio = lambda num, den: (W @ num) / np.maximum(W @ den, 1e-12)
    for c in passing:
        others = [o for o in passing if o != c]
        dy = {o: ratio(per_added[c]["new_genuine"], per_added[c]["added"]) - ratio(per_added[o]["new_genuine"], per_added[o]["added"]) for o in others}
        de = {o: (W @ rec[f"U({c})"] - W @ rec[f"U({o})"]) / np.maximum(W @ tot, 1e-12) for o in others}
        hy, he = p2a.holm(dy, 0.0, strict=True), p2a.holm(de, 0.0, strict=True)
        if all(hy[o]["pass"] and he[o]["pass"] for o in others):
            return {"preferred": c, "basis": "beats every other passing candidate on Y and E2 (Holm)"}
    return {"preferred": None, "basis": "tied: no candidate beats all others on both Y and E2", "tied": passing}


def _familiar_found(rows: np.ndarray, objs: list) -> int:
    fam = [o for o in objs if not o["ambiguous"] and o["type"]["kind"] == "coco"]
    if not fam or not len(rows):
        return 0
    return int(p2a.match_one_to_one(p2a.box_iou_matrix(rows[:, :4], _boxes(fam))).sum())


# ================================================================== execution guard
def require_execution() -> None:
    if not P2B_EXECUTION_APPROVED:
        raise ScoringError("P2-B execution (download, inference, annotation, real scoring) is not approved")

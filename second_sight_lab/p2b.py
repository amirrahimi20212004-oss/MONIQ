"""SS-PERCEPTION-002 P2-B: human-verified discovery precision — schemas, workflow, blinding and scorer.

Protocol: docs/SS-PERCEPTION-002-P2B.md and docs/p2b/ (amendments P2-B.1 and P2-B.2).
Status: tool preparation only. Execution (image download, inference, annotation, scoring of real data) is
NOT approved: P2B_EXECUTION_APPROVED = False, and every real-data entry point refuses.

P2-B.2 (audit fixes D1-D7):
  D1  pooling and scoring take lock records plus the exact locked file bytes; every hash is verified, inputs are
      parsed from those bytes, and GT-P1 / GT-ADJ are recomputed from the locked exports and must match.
  D3  validators are type-safe and fail closed; validate_export returns structured errors.
  D4  the no-single-winner rule uses Holm over all three candidate pairs.
  D6  pseudonymous participant registry; distinct A, B and a separate J are enforced in code.
  D7  zero denominators give undefined metrics (None) and fail the affected gate; they never create a gain.

Matching, union construction, bootstrap weights and Holm come from second_sight_lab.p2a unchanged.
No function here downloads, loads a model, or touches P2-TEST or the X4 holdout.
"""

from __future__ import annotations

import hashlib
import json
import random
import re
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
DISPUTE_BOX_IOU = 0.7
REVIEW_MERGE_IOU = 0.9
TOP_K = 10
ARMS = ("B0", "B1", "C1", "C2", "C3")
CANDIDATES = ("C1", "C2", "C3")
PHASE2_CATEGORIES = ("missed_object", "poor_fit", "part", "group", "background_stuff", "texture",
                     "reflection_shadow", "depicted", "ambiguous", "unresolvable")
REGION_STATUSES = ("genuine", "duplicate", "ambiguous_object") + PHASE2_CATEGORIES[1:]
GATES = {"completion": 72, "f1": 0.75, "kappa": 0.60, "unresolvable_max": 0.15, "precision_floor": 0.40}
NO_WINNER_ALPHA = 0.05                   # two-sided (0.025 per side), Holm over the 3 fixed candidate pairs
TYPE_KINDS = ("coco", "household", "other", "unknown")
HOUSEHOLD = ("toilet roll", "keys", "wallet", "glasses", "medicine", "shoe", "coat", "pen", "plate")
SCENES = ("indoor", "outdoor", "mixed")
PARTS = ("pilot", "study", "reserve")
SCHEMAS = {"phase1": "p2b-phase1-v1", "adj1": "p2b-adj1-v1", "gt": "p2b-gt-v1", "review": "p2b-review-v1",
           "phase2": "p2b-phase2-v1", "adj2": "p2b-adj2-v1", "key": "p2b-key-v1", "manifest": "p2b-manifest-v1",
           "participants": "p2b-participants-v1", "proposals": "p2b-proposals-v1"}
LOCK_ORDER = ("L0", "L-sel", "L1", "L2", "L-inf", "L3", "L4", "L5")
LOCK_FILES = {"L0": ("protocol",), "L-sel": ("manifest.json", "participants.json"),
              "L1": ("phase1_A.json", "phase1_B.json"), "L2": ("adj1.json", "gt_p1.json"),
              "L-inf": ("review.json", "key.json", "proposals.json"), "L3": ("phase2_A.json", "phase2_B.json"),
              "L4": ("adj2.json", "gt_adj.json"), "L5": ("result.json",)}
PARTICIPANT_RE = re.compile(r"^P2B-[A-HJ-NP-Z2-9]{6}$")     # no 0/O/1/I to avoid confusable ids
PLACEHOLDERS = {"P2B-AAAAAA", "P2B-XXXXXX", "P2B-ABCDEF", "P2B-234567", "P2B-TESTAB", "P2B-SAMPLE", "P2B-DEMOAB"}


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def blob(obj) -> bytes:
    """The exact bytes a JSON artefact is locked as."""
    return canonical(obj).encode()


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
    x2a.load_archive_inputs()
    with tarfile.open(x2a.ARCHIVE, "r:xz") as tar:
        names = json.loads(tar.extractfile(x2a.IMAGES_MEMBER).read())
    return {int(n.split(".")[0]) for n in names}, set(names.values())


def independence_problems(selected: dict, used_ids: set, used_sha256: set, image_sha256: Optional[dict] = None) -> list:
    p = []
    for part in PARTS:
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


# ================================================================== D3: type-safe, fail-closed validation
def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and bool(np.isfinite(v))


def _box_shape_ok(b) -> bool:
    return isinstance(b, list) and len(b) == 4 and all(_is_num(v) for v in b) and b[2] > b[0] and b[3] > b[1]


def _box_ok(b, w=None, h=None) -> bool:
    if not _box_shape_ok(b):
        return False
    x1, y1, x2, y2 = b
    if (x2 - x1) < MIN_BOX_PX or (y2 - y1) < MIN_BOX_PX:
        return False
    if w is not None and h is not None and (x1 < -0.5 or y1 < -0.5 or x2 > w + 0.5 or y2 > h + 0.5):
        return False
    return True


def _keys(errs, path, obj, required, optional=()) -> bool:
    if not isinstance(obj, dict):
        errs.append(f"{path}: expected an object, got {type(obj).__name__}")
        return False
    missing = [k for k in required if k not in obj]
    extra = [k for k in obj if k not in required and k not in optional]
    if missing:
        errs.append(f"{path}: missing fields {missing}")
    if extra:
        errs.append(f"{path}: unexpected fields {extra}" + (" (carries model information)" if set(extra) & {"arm", "score", "rank"} else ""))
    return not missing


def _list(errs, path, v) -> bool:
    if not isinstance(v, list):
        errs.append(f"{path}: expected a list, got {type(v).__name__}")
        return False
    return True


def participant_id_ok(pid) -> bool:
    return isinstance(pid, str) and bool(PARTICIPANT_RE.match(pid)) and pid not in PLACEHOLDERS and len(set(pid[4:])) > 1


def validate_participants(doc) -> list:
    """D6: exactly one A, one B and one J, distinct well-formed pseudonymous ids, and nothing else (no names)."""
    e = []
    if not _keys(e, "$", doc, ("schema", "participants")):
        return e
    if doc["schema"] != SCHEMAS["participants"]:
        e.append("$.schema: wrong schema")
    if not _list(e, "$.participants", doc["participants"]):
        return e
    roles, ids = [], []
    for k, p in enumerate(doc["participants"]):
        path = f"$.participants[{k}]"
        if not _keys(e, path, p, ("participant_id", "role")):
            continue
        if not participant_id_ok(p["participant_id"]):
            e.append(f"{path}.participant_id: missing, malformed or placeholder (expected P2B- plus 6 of A-Z/2-9)")
        if p["role"] not in ("A", "B", "J"):
            e.append(f"{path}.role: must be A, B or J")
        roles.append(p["role"]); ids.append(p["participant_id"])
    if sorted(roles) != ["A", "B", "J"]:
        e.append(f"$.participants: roles must be exactly A, B, J (got {sorted(map(str, roles))})")
    if len(set(ids)) != len(ids):
        e.append("$.participants: participant ids must be distinct (A, B and J are three different people)")
    return e


def _role_of(participants: Optional[dict]) -> dict:
    return {p["participant_id"]: p["role"] for p in participants["participants"]} if participants else {}


def _identity(e, doc, role_field, allowed, participants):
    role, pid = doc.get(role_field), doc.get("participant_id")
    if role not in allowed:
        e.append(f"$.{role_field}: must be one of {list(allowed)}")
    if not participant_id_ok(pid):
        e.append("$.participant_id: missing, malformed or placeholder")
    elif participants is not None and _role_of(participants).get(pid) != role:
        e.append(f"$.participant_id: not registered as role {role} in participants.json")


def validate_manifest(m) -> list:
    e = []
    if not _keys(e, "$", m, ("schema", "images")):
        return e
    if m["schema"] != SCHEMAS["manifest"]:
        e.append("$.schema: wrong schema")
    if not _list(e, "$.images", m["images"]):
        return e
    seen = set()
    for k, im in enumerate(m["images"]):
        path = f"$.images[{k}]"
        if not _keys(e, path, im, ("image_id", "file_name", "sha256", "width", "height"), ("licence", "etag_md5", "part")):
            continue
        if not _is_int(im["image_id"]) or im["image_id"] in seen:
            e.append(f"{path}.image_id: must be a unique integer")
        seen.add(im["image_id"] if _is_int(im["image_id"]) else None)
        if not (isinstance(im["sha256"], str) and re.fullmatch(r"[0-9a-f]{64}", im["sha256"])):
            e.append(f"{path}.sha256: must be 64 lowercase hex characters")
        if not (_is_int(im["width"]) and _is_int(im["height"]) and im["width"] > 0 and im["height"] > 0):
            e.append(f"{path}.width/height: positive integers required")
        if not isinstance(im["file_name"], str):
            e.append(f"{path}.file_name: string required")
        if "part" in im and im["part"] not in PARTS:
            e.append(f"{path}.part: must be one of {list(PARTS)}")
    return e


def validate_phase1(doc, manifest, participants=None) -> list:
    e = []
    if not _keys(e, "$", doc, ("schema", "annotator", "participant_id", "images")):
        return e
    if doc["schema"] != SCHEMAS["phase1"]:
        e.append("$.schema: wrong schema")
    _identity(e, doc, "annotator", ("A", "B"), participants)
    if not _list(e, "$.images", doc["images"]):
        return e
    man = {im["image_id"]: im for im in manifest["images"]}
    seen = set()
    for k, im in enumerate(doc["images"]):
        path = f"$.images[{k}]"
        if not _keys(e, path, im, ("image_id", "sha256", "scene", "exhaustive", "note", "objects")):
            continue
        i = im["image_id"]
        if not _is_int(i) or i not in man:
            e.append(f"{path}.image_id: {i!r} is not in the manifest"); continue
        if man[i].get("part", "study") != "study":
            e.append(f"{path}.image_id: {i} is a {man[i].get('part')} image, not a study image")
        if i in seen:
            e.append(f"{path}.image_id: image {i} appears twice")
        seen.add(i)
        if im["sha256"] != man[i]["sha256"]:
            e.append(f"{path}.sha256: differs from the manifest (SHA-256 mismatch)")
        if im["scene"] not in SCENES:
            e.append(f"{path}.scene: must be one of {list(SCENES)}")
        if not isinstance(im["exhaustive"], bool):
            e.append(f"{path}.exhaustive: boolean required")
        if not isinstance(im["note"], str):
            e.append(f"{path}.note: string required")
        if not _list(e, f"{path}.objects", im["objects"]):
            continue
        oids = set()
        for j, o in enumerate(im["objects"]):
            op = f"{path}.objects[{j}]"
            if not _keys(e, op, o, ("oid", "box", "type", "flags")):
                continue
            if not isinstance(o["oid"], str) or o["oid"] in oids:
                e.append(f"{op}.oid: must be a unique string (duplicate oid)")
            oids.add(o["oid"] if isinstance(o["oid"], str) else None)
            if not _box_ok(o["box"], man[i].get("width"), man[i].get("height")):
                e.append(f"{op}.box: invalid box (4 finite numbers, >= {MIN_BOX_PX} px, inside the image)")
            t = o["type"]
            if not _keys(e, f"{op}.type", t, ("kind", "value")):
                pass
            elif t["kind"] not in TYPE_KINDS or not isinstance(t["value"], str) or \
                    (t["kind"] == "household" and t["value"] not in HOUSEHOLD):
                e.append(f"{op}.type: invalid kind or value")
            f = o["flags"]
            if _keys(e, f"{op}.flags", f, ("occluded", "truncated", "ambiguous", "group")) and \
                    not all(isinstance(v, bool) for v in f.values()):
                e.append(f"{op}.flags: booleans required")
    return e


def validate_review(review) -> list:
    """The blinded review list carries exactly review_id, image_id and box per item."""
    e = []
    if not _keys(e, "$", review, ("schema", "items")):
        return e
    if review["schema"] != SCHEMAS["review"]:
        e.append("$.schema: wrong schema")
    if not _list(e, "$.items", review["items"]):
        return e
    seen = set()
    for k, it in enumerate(review["items"]):
        path = f"$.items[{k}]"
        if not _keys(e, path, it, ("review_id", "image_id", "box")):
            continue
        if not isinstance(it["review_id"], str) or it["review_id"] in seen:
            e.append(f"{path}.review_id: must be a unique string")
        seen.add(it["review_id"] if isinstance(it["review_id"], str) else None)
        if not _is_int(it["image_id"]) or not _box_shape_ok(it["box"]):
            e.append(f"{path}: image_id integer and a valid box required")
    return e


def validate_phase2(doc, review, participants=None) -> list:
    e = []
    if not _keys(e, "$", doc, ("schema", "annotator", "participant_id", "labels")):
        return e
    if doc["schema"] != SCHEMAS["phase2"]:
        e.append("$.schema: wrong schema")
    _identity(e, doc, "annotator", ("A", "B"), participants)
    if not _list(e, "$.labels", doc["labels"]):
        return e
    items = {it["review_id"] for it in review["items"]}
    seen = set()
    for k, lab in enumerate(doc["labels"]):
        path = f"$.labels[{k}]"
        if not _keys(e, path, lab, ("review_id", "category"), ("box",)):
            continue
        r = lab["review_id"]
        if r not in items:
            e.append(f"{path}.review_id: unknown review id {r!r}"); continue
        if r in seen:
            e.append(f"{path}.review_id: {r} labelled twice")
        seen.add(r)
        if lab["category"] not in PHASE2_CATEGORIES:
            e.append(f"{path}.category: not one of the 10 categories")
        if lab["category"] == "missed_object" and not _box_ok(lab.get("box")):
            e.append(f"{path}.box: missed_object needs a valid box")
    return e


def validate_adjudication(doc, kind: str, participants=None) -> list:
    e = []
    if not _keys(e, "$", doc, ("schema", "adjudicator", "participant_id", "decisions")):
        return e
    if doc["schema"] != SCHEMAS[kind]:
        e.append("$.schema: wrong schema")
    _identity(e, doc, "adjudicator", ("J",), participants)
    if not _list(e, "$.decisions", doc["decisions"]):
        return e
    idf = "item_id" if kind == "adj1" else "review_id"
    seen = set()
    for k, d in enumerate(doc["decisions"]):
        path = f"$.decisions[{k}]"
        req = (idf, "decision") if kind == "adj1" else (idf, "category")
        if not _keys(e, path, d, req, ("box", "type")):
            continue
        if not isinstance(d[idf], str) or d[idf] in seen:
            e.append(f"{path}.{idf}: must be a unique string")
        seen.add(d[idf] if isinstance(d[idf], str) else None)
        if kind == "adj1" and d["decision"] not in ("object", "not_object", "ambiguous"):
            e.append(f"{path}.decision: invalid")
        if kind == "adj2" and d["category"] not in PHASE2_CATEGORIES:
            e.append(f"{path}.category: invalid")
        if "box" in d and d["box"] is not None and not _box_ok(d["box"]):
            e.append(f"{path}.box: invalid")
    return e


def validate_proposals(doc) -> list:
    e = []
    if not _keys(e, "$", doc, ("schema", "arms")):
        return e
    if doc["schema"] != SCHEMAS["proposals"] or not isinstance(doc["arms"], dict) or set(doc["arms"]) != set(ARMS):
        e.append("$: wrong schema or arms")
        return e
    for a, imgs in doc["arms"].items():
        if not isinstance(imgs, dict):
            e.append(f"$.arms.{a}: expected an object"); continue
        for i, rows in imgs.items():
            if not (isinstance(rows, list) and all(isinstance(r, list) and len(r) == 5 and all(_is_num(v) for v in r) for r in rows)):
                e.append(f"$.arms.{a}.{i}: rows must be [x1, y1, x2, y2, score] numbers")
    return e


VALIDATORS = {"manifest": lambda d, c: validate_manifest(d), "participants": lambda d, c: validate_participants(d),
              "phase1": lambda d, c: validate_phase1(d, c["manifest"], c.get("participants")),
              "review": lambda d, c: validate_review(d),
              "phase2": lambda d, c: validate_phase2(d, c["review"], c.get("participants")),
              "adj1": lambda d, c: validate_adjudication(d, "adj1", c.get("participants")),
              "adj2": lambda d, c: validate_adjudication(d, "adj2", c.get("participants")),
              "proposals": lambda d, c: validate_proposals(d)}


def validate_export(raw, kind: str, **context) -> dict:
    """Fail-closed structured validation: {'ok': bool, 'errors': [{'path', 'error'}], 'doc': parsed or None}."""
    try:
        doc = json.loads(raw) if isinstance(raw, (bytes, str)) else raw
    except (ValueError, UnicodeDecodeError) as err:
        return {"ok": False, "errors": [{"path": "$", "error": f"not valid JSON: {err}"}], "doc": None}
    try:
        problems = VALIDATORS[kind](doc, context)
    except Exception as err:                                   # anything unexpected fails closed
        problems = [f"$: unexpected structure ({type(err).__name__}: {err})"]
    errs = [{"path": p.split(": ", 1)[0] if ": " in p else "$", "error": p.split(": ", 1)[1] if ": " in p else p}
            for p in problems]
    return {"ok": not errs, "errors": errs, "doc": doc if not errs else None}


def _require_valid(raw, kind, name, **ctx):
    r = validate_export(raw, kind, **ctx)
    if not r["ok"]:
        raise ScoringError(f"{name} fails validation: {r['errors'][:3]}")
    return r["doc"]


# ================================================================== D1: locks
def lock_record(stage: str, files: dict) -> dict:
    """files: name -> bytes. A lock is the list of (name, SHA-256) committed to Git at that stage."""
    if stage not in LOCK_ORDER:
        raise ScoringError(f"unknown lock {stage}")
    missing = [n for n in LOCK_FILES[stage] if n not in files]
    if missing:
        raise ScoringError(f"lock {stage} must include {missing}")
    return {"stage": stage, "files": {n: hashlib.sha256(b).hexdigest() for n, b in sorted(files.items())}}


def check_locks(records: list, needed: str, present: dict) -> None:
    """Refuse unless the locks L0..needed exist exactly once each, in order, each with its required files, no file
    is locked twice, and every locked file is supplied with bytes whose SHA-256 equals the lock. Fails closed."""
    if not isinstance(records, list) or not all(isinstance(r, dict) and "stage" in r and "files" in r for r in records):
        raise ScoringError("malformed lock records")
    stages = [r["stage"] for r in records]
    want = list(LOCK_ORDER[: LOCK_ORDER.index(needed) + 1])
    if stages[: len(want)] != want or len(set(stages)) != len(stages):
        raise ScoringError(f"locks {stages} do not contain {want} exactly once each, in order")
    seen = {}
    for r in records[: len(want)]:
        missing = [n for n in LOCK_FILES[r["stage"]] if n not in r["files"]]
        if missing:
            raise ScoringError(f"lock {r['stage']} lacks required files {missing}")
        for name, digest in r["files"].items():
            if name in seen:
                raise ScoringError(f"{name} is locked twice ({seen[name]} and {r['stage']}): re-locking is not allowed")
            seen[name] = r["stage"]
            if name not in present:
                raise ScoringError(f"{name} (locked at {r['stage']}) was not supplied")
            if not isinstance(present[name], (bytes, bytearray)) or hashlib.sha256(present[name]).hexdigest() != digest:
                raise ScoringError(f"{name} changed after lock {r['stage']}: stage invalidated")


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



def _verified_phase1(locks: list, files: dict) -> dict:
    """Shared D1/D6 chain up to L2: verified locks, valid participants and exports, distinct identities, and GT-P1
    exactly recomputable from the locked Phase-1 exports and adjudication."""
    check_locks(locks, "L2", files)
    manifest = _require_valid(files["manifest.json"], "manifest", "manifest.json")
    participants = _require_valid(files["participants.json"], "participants", "participants.json")
    docA = _require_valid(files["phase1_A.json"], "phase1", "phase1_A.json", manifest=manifest, participants=participants)
    docB = _require_valid(files["phase1_B.json"], "phase1", "phase1_B.json", manifest=manifest, participants=participants)
    if (docA["annotator"], docB["annotator"]) != ("A", "B") or docA["participant_id"] == docB["participant_id"]:
        raise ScoringError("phase1_A.json and phase1_B.json must come from the distinct annotators A and B")
    adj1 = _require_valid(files["adj1.json"], "adj1", "adj1.json", participants=participants)
    if adj1["participant_id"] in (docA["participant_id"], docB["participant_id"]):
        raise ScoringError("the adjudicator must not be one of the annotators")
    gt_p1 = json.loads(files["gt_p1.json"])
    if canonical(build_gt_p1(phase1_disputes(docA, docB), adj1)) != canonical(gt_p1):
        raise ScoringError("gt_p1.json does not equal GT-P1 recomputed from the locked exports and adjudication")
    return {"manifest": manifest, "participants": participants, "A": docA, "B": docB, "adj1": adj1, "gt_p1": gt_p1}


# ================================================================== blinding: pooled review list and sealed key
def _pool(proposals: dict, gt: dict, k: int = TOP_K, seed: int = 0) -> tuple[dict, dict]:
    """Pooling core (no lock check; use pool_regions). See pool_regions."""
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


def pool_regions(locks: list, files: dict, proposals: dict, k: int = TOP_K, seed: int = 0) -> tuple[dict, dict]:
    """D1: requires the verified Phase-1 consensus lock (L2). Every top-k region of B1 and C1-C3, every union-added
    region (which may lie below the top k) and every B0 claim that matches no GT-P1 object (IoU >= 0.5) is pooled,
    merged at IoU >= 0.9 for display, shuffled and given a random review id. Returns (blinded review list, sealed key)."""
    ver = _verified_phase1(locks, files)
    return _pool(proposals, ver["gt_p1"], k, seed)


def proposals_doc(proposals: dict) -> dict:
    return {"schema": SCHEMAS["proposals"],
            "arms": {a: {str(i): [[float(v) for v in r] for r in np.asarray(rows, float).reshape(-1, 5)]
                         for i, rows in sorted(proposals[a].items())} for a in ARMS}}


def proposals_from_doc(doc: dict) -> dict:
    return {a: {int(i): np.array(rows, float).reshape(-1, 5) for i, rows in imgs.items()} for a, imgs in doc["arms"].items()}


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



# ================================================================== D7: zero-safe statistics
def _point(num, den) -> Optional[float]:
    num, den = float(np.sum(num)), float(np.sum(den))
    return num / den if den > 0 else None


def _ratio_dist(W: np.ndarray, num: np.ndarray, den: np.ndarray) -> np.ndarray:
    """Bootstrap ratios; a resample with a zero denominator is undefined (nan)."""
    n, d = W @ num, W @ den
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(d > 0, n / np.where(d > 0, d, 1.0), np.nan)


def _fail_closed(dist: np.ndarray) -> np.ndarray:
    """Undefined resamples count against the candidate in a lower-bound test (they can never help it pass)."""
    return np.where(np.isfinite(dist), dist, -np.inf)


def _holm(dists: dict, margin: float, strict: bool) -> dict:
    return p2a.holm({c: _fail_closed(v) for c, v in dists.items()}, margin, strict=strict)


# ================================================================== scoring
def score(locks: list, files: dict) -> dict:
    """D1: requires every lock through the final adjudication (L4) with exact file bytes. Inputs are parsed from the
    locked bytes; GT-P1 and GT-ADJ are recomputed from the locked exports and decisions and must equal the locked
    copies; identities are checked (D6). Then all endpoints, gates PB0-PB4, decision and the no-winner rule."""
    check_locks(locks, "L4", files)
    ver = _verified_phase1(locks, files)
    participants, gt_p1 = ver["participants"], ver["gt_p1"]
    review = _require_valid(files["review.json"], "review", "review.json")
    key = json.loads(files["key.json"])
    if key.get("schema") != SCHEMAS["key"] or set(key.get("items", {})) != {it["review_id"] for it in review["items"]}:
        raise ScoringError("key.json does not match the review list")
    proposals = proposals_from_doc(_require_valid(files["proposals.json"], "proposals", "proposals.json"))
    re_review, re_key = _pool(proposals, gt_p1)
    if canonical(re_review) != canonical(review) or canonical(re_key) != canonical(key):
        raise ScoringError("review.json/key.json do not equal the pool recomputed from the locked proposals and GT-P1 "
                           "(a region is omitted, duplicated or carries the wrong source rank)")
    pa = _require_valid(files["phase2_A.json"], "phase2", "phase2_A.json", review=review, participants=participants)
    pb = _require_valid(files["phase2_B.json"], "phase2", "phase2_B.json", review=review, participants=participants)
    if (pa["annotator"], pb["annotator"]) != ("A", "B") or pa["participant_id"] != ver["A"]["participant_id"] \
            or pb["participant_id"] != ver["B"]["participant_id"]:
        raise ScoringError("Phase-2 exports must come from the same distinct annotators A and B as Phase 1")
    adj2 = _require_valid(files["adj2.json"], "adj2", "adj2.json", participants=participants)
    if adj2["participant_id"] != ver["adj1"]["participant_id"]:
        raise ScoringError("adjudication 2 must be by the registered adjudicator J")
    final = adjudicate_phase2(pa, pb, adj2)
    gt_adj = json.loads(files["gt_adj.json"])
    if canonical(build_gt_adj(gt_p1, review, final)) != canonical(gt_adj):
        raise ScoringError("gt_adj.json does not equal GT-ADJ recomputed from the locked Phase-2 exports and adjudication")
    study = {im["image_id"] for im in ver["manifest"]["images"] if im.get("part", "study") == "study"}
    done = {im["image_id"] for im in ver["A"]["images"]} & {im["image_id"] for im in ver["B"]["images"]}
    completed = sorted(study & done & {int(k) for k in gt_p1["images"]})
    a1, a2 = phase1_agreement(ver["A"], ver["B"]), phase2_agreement(pa, pb)
    return _score_core(proposals, gt_p1, gt_adj, review, key, final, completed, {"f1": a1["f1"], "kappa": a2["kappa"]},
                       n_study=len(study))


def _score_core(proposals, gt_p1, gt_adj, review, key, final, completed, agreement, n_study=None) -> dict:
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
    tot, fam_tot = np.zeros(n), np.zeros(n)
    trace = {c: 0 for c in ("B1",) + CANDIDATES}
    for j, i in enumerate(ids):
        adj, p1 = gt_adj["images"].get(str(i), []), gt_p1["images"].get(str(i), [])
        b0 = p2a.ranked(proposals["B0"].get(i, np.zeros((0, 5))))
        for a in ARMS:
            rows = b0 if a == "B0" else p2a.ranked(proposals[a].get(i, np.zeros((0, 5))))[:TOP_K]
            for s, _ in region_statuses(rows, adj, lambda r, a=a, i=i: region_cat.get((a, r, i))):
                per[a][s][j] += 1
        clear_adj = [o for o in adj if not o["ambiguous"]]
        b0_found = p2a.match_one_to_one(p2a.box_iou_matrix(b0[:, :4], _boxes(clear_adj))) if len(b0) and clear_adj else np.zeros(len(clear_adj), bool)
        for c in ("B1",) + CANDIDATES:
            rows = p2a.ranked(proposals[c].get(i, np.zeros((0, 5))))
            u, added = p2a.union_rows(b0, rows, TOP_K)
            src = union_ranks(b0, rows, TOP_K)
            if len(src) != added or (added and not np.allclose(u[len(b0):], rows[src, :5])):
                raise ScoringError(f"union source ranks are not traceable for {c} image {i}")
            trace[c] += added
            st = region_statuses(u, adj, lambda r, c=c, nb=len(b0), src=src, i=i:
                                 region_cat.get(("B0", r, i)) if r < nb else region_cat.get((c, src[r - nb], i)))
            per_added[c]["added"][j] = added
            per_added[c]["new_genuine"][j] = sum(1 for k, (s, g) in enumerate(st) if k >= len(b0) and s == "genuine" and not b0_found[g])
            per_added[c]["added_unresolvable"][j] = sum(1 for k, (s, _) in enumerate(st) if k >= len(b0) and s == "unresolvable")
            rec[f"U({c})"][j] = recall_found(u, p1).sum()
            if c in CANDIDATES:
                fam[f"U({c})"][j] = _familiar_found(u, p1)
        rec["B0"][j] = recall_found(b0, p1).sum()
        fam["B0"][j] = _familiar_found(b0, p1)
        tot[j] = sum(1 for o in p1 if not o["ambiguous"])
        fam_tot[j] = sum(1 for o in p1 if not o["ambiguous"] and o["type"]["kind"] == "coco")
    W = p2a.boot_weights(n) if n else np.zeros((p2a.BOOT["resamples"], 0))
    counts = {a: {s: int(v.sum()) for s, v in per[a].items()} for a in ARMS}
    regions = {a: np.sum([v for v in per[a].values()], axis=0) for a in ARMS}
    prec = {}
    for a in ARMS:
        g, allr, unr = per[a]["genuine"], regions[a], per[a]["unresolvable"]
        prec[a] = {"conservative": _point(g, allr), "excluding_unresolvable": _point(g, allr - unr),
                   "unresolvable_as_genuine": _point(g + unr, allr), "regions": int(allr.sum())}
    Y = {c: _point(per_added[c]["new_genuine"], per_added[c]["added"]) for c in ("B1",) + CANDIDATES}
    Y_excl = {c: _point(per_added[c]["new_genuine"], per_added[c]["added"] - per_added[c]["added_unresolvable"]) for c in ("B1",) + CANDIDATES}
    yb1 = _ratio_dist(W, per_added["B1"]["new_genuine"], per_added["B1"]["added"])
    d_pb1 = {c: _ratio_dist(W, per_added[c]["new_genuine"], per_added[c]["added"]) - yb1 for c in CANDIDATES}
    d_pb2 = {c: _ratio_dist(W, rec[f"U({c})"] - rec["U(B1)"], tot) for c in CANDIDATES}
    d_pb3 = {c: _ratio_dist(W, per[c]["genuine"], regions[c]) for c in CANDIDATES}
    pb1, pb2, pb3 = _holm(d_pb1, 0.0, True), _holm(d_pb2, 0.0, True), _holm(d_pb3, GATES["precision_floor"], False)
    pb4 = {c: bool(np.all(fam[f"U({c})"] >= fam["B0"])) for c in CANDIDATES}
    unres_share = {a: (counts[a]["unresolvable"] / prec[a]["regions"]) if prec[a]["regions"] else 0.0 for a in ARMS}
    f1, kappa = agreement.get("f1"), agreement.get("kappa")
    pb0 = {"completion": n >= GATES["completion"], "f1": f1 is not None and f1 >= GATES["f1"],
           "kappa": kappa is not None and kappa >= GATES["kappa"],
           "unresolvable": all(v <= GATES["unresolvable_max"] for v in unres_share.values())}
    per_c = {c: {"PB1": pb1[c]["pass"] and Y[c] is not None and Y["B1"] is not None,
                 "PB2": pb2[c]["pass"] and tot.sum() > 0,
                 "PB3": pb3[c]["pass"] and prec[c]["conservative"] is not None, "PB4": pb4[c]} for c in CANDIDATES}
    if not all(pb0.values()):
        decision, passing = "INCONCLUSIVE", []
    else:
        passing = [c for c in CANDIDATES if all(per_c[c].values())]
        decision = "PASS" if passing else "FAIL"
    winner = no_winner_rule(passing, per_added, rec, tot, W)
    return {"images": n, "study_images": n_study, "pb0": pb0, "agreement": agreement, "unresolvable_share": unres_share,
            "region_counts": counts, "precision": prec, "Y": Y, "Y_excluding_unresolvable": Y_excl,
            "recall_gt_p1": {a: _point(v, tot) for a, v in rec.items()},
            "familiar_recall_gt_p1": {a: _point(v, fam_tot) for a, v in fam.items()},
            "objects_gt_p1": int(tot.sum()), "union_added_traced": trace, "PB1": pb1, "PB2": pb2, "PB3": pb3,
            "PB4": pb4, "per_candidate": per_c, "decision": decision, "passing": passing, "preferred": winner}


def holm_pairs(dists: dict, alpha: float = NO_WINNER_ALPHA) -> dict:
    """D4: two-sided Holm over a FIXED family of pairwise differences (all three candidate pairs).
    dists: (c, o) -> bootstrap distribution of metric(c) - metric(o). Undefined resamples count as no difference."""
    m = len(dists)
    p = {}
    for pair, v in dists.items():
        v = np.where(np.isfinite(v), v, 0.0)
        lo, hi = (1 + int(np.sum(v <= 0))) / (len(v) + 1), (1 + int(np.sum(v >= 0))) / (len(v) + 1)
        p[pair] = min(1.0, 2 * min(lo, hi))
    out, still = {}, True
    for i, pair in enumerate(sorted(dists, key=lambda q: (p[q], q))):
        level = alpha / (m - i)
        v = np.where(np.isfinite(dists[pair]), dists[pair], 0.0)
        ok = still and p[pair] <= level
        out[pair] = {"p_two_sided": p[pair], "holm_level": level, "significant": bool(ok),
                     "direction": int(np.sign(np.median(v))) if ok else 0,
                     "adjusted_interval": [float(np.percentile(v, 100 * level / 2)), float(np.percentile(v, 100 - 100 * level / 2))]}
        still = still and ok
    return out


def no_winner_rule(passing: list, per_added: dict, rec: dict, tot: np.ndarray, W: np.ndarray) -> dict:
    """D4: a single preferred candidate only if it beats EVERY other passing candidate on BOTH Y and E2, judged with
    two-sided Holm over all three candidate pairs for each metric. Otherwise: tied."""
    if len(passing) <= 1:
        return {"preferred": passing[0] if passing else None, "basis": "only passing candidate" if passing else "none"}
    pairs = [("C1", "C2"), ("C1", "C3"), ("C2", "C3")]
    y = {c: _ratio_dist(W, per_added[c]["new_genuine"], per_added[c]["added"]) for c in CANDIDATES}
    e2 = {c: _ratio_dist(W, rec[f"U({c})"], tot) for c in CANDIDATES}
    hy = holm_pairs({(a, b): y[a] - y[b] for a, b in pairs})
    he = holm_pairs({(a, b): e2[a] - e2[b] for a, b in pairs})

    def beats(c, o, h):
        q = (c, o) if (c, o) in h else (o, c)
        sign = 1 if q == (c, o) else -1
        return h[q]["significant"] and h[q]["direction"] * sign > 0

    for c in passing:
        if all(beats(c, o, hy) and beats(c, o, he) for o in passing if o != c):
            return {"preferred": c, "basis": "beats every other passing candidate on Y and E2 (Holm over 3 pairs)",
                    "pairs_Y": {f"{a}-{b}": v for (a, b), v in hy.items()}, "pairs_E2": {f"{a}-{b}": v for (a, b), v in he.items()}}
    return {"preferred": None, "basis": "tied: no candidate beats all others on both Y and E2 (Holm over 3 pairs)",
            "tied": passing, "pairs_Y": {f"{a}-{b}": v for (a, b), v in hy.items()}, "pairs_E2": {f"{a}-{b}": v for (a, b), v in he.items()}}


def _familiar_found(rows: np.ndarray, objs: list) -> int:
    fam = [o for o in objs if not o["ambiguous"] and o["type"]["kind"] == "coco"]
    if not fam or not len(rows):
        return 0
    return int(p2a.match_one_to_one(p2a.box_iou_matrix(rows[:, :4], _boxes(fam))).sum())


# ================================================================== execution guard
def require_execution() -> None:
    if not P2B_EXECUTION_APPROVED:
        raise ScoringError("P2-B execution (download, inference, annotation, real scoring) is not approved")

"""SS-PERCEPTION-002 P2-B single-observer EXPLORATORY PILOT: schemas, locks, blinding and a descriptive scorer.

Protocol: docs/SS-PERCEPTION-002-P2B-PILOT.md (amendment P2-B.3, a separate document; the formal P2-B protocol,
scorer and tool are unchanged). Status: preparation only. Real-data execution is NOT approved:
PILOT_EXECUTION_APPROVED = False and require_execution() refuses.

What this pilot can and cannot say
  * One observer (role "O"): there is no inter-annotator agreement, no adjudication and no independent ground truth.
  * Output is descriptive: counts, proportions and 95% image-level bootstrap intervals that EXCLUDE observer error.
  * No pass/fail gate, Holm test, decision or winner exists here; the formal P2-B gates are never evaluated.
  * Self-consistency (hidden repeats of 8 Phase-1 images and 5% of Phase-2 judgements) is reported separately and is
    never inter-annotator agreement.
  * Objects the observer marked in Phase 1 (GT-O1, primary) are kept apart from proposals the observer later judged
    genuine (GT-O2 additions); Phase 2 can never alter GT-O1.

Safeguards kept from the formal P2-B (reused read-only from second_sight_lab.p2b and p2a):
  locks with exact SHA-256 bytes and recomputation, blinded pooling with no model identity or score, below-top-10
  union tracing, the complete precision denominator, pseudonymous ids, fail-closed structured validation.
Additional: lock timestamps and a 48-hour minimum gap between the Phase-1 lock and the start of Phase 2.
No function here downloads, loads a model, runs inference or touches P2-TEST or the X4 holdout.
"""

from __future__ import annotations

import hashlib
import json
import random
from datetime import datetime, timedelta, timezone
from typing import Optional

import numpy as np

from . import p2a, p2b
from .errors import ScoringError
from .p2b import _box_ok, _box_shape_ok, _is_int, _keys, _list, _point, _ratio_dist, blob, canonical  # noqa: F401

PILOT_EXECUTION_APPROVED = False         # synthetic preparation only (2026-11-15)

# ------------------------------------------------------------------ frozen pilot constants (fixed before any data)
SELECTION_SALT = "ss-perception-002-p2b-pilot-v1"
N_PRACTICE, N_STUDY, N_RESERVE = 5, 80, 10
N_REPEAT_P1 = 8                          # hidden repeat images in Phase 1
REPEAT_P1_FROM_FIRST = 60                # repeats are drawn from the first 60 study slots ...
REPEAT_P1_MIN_GAP = 20                   # ... and shown at least 20 slots after the first viewing
P2_REPEAT_FRACTION = 0.05                # hidden repeat judgements in Phase 2
P2_REPEAT_MIN_GAP = 50
MIN_GAP_HOURS = 48                       # Phase-1 lock -> earliest start of Phase 2
CI_LEVEL = 0.95
ROLE = "O"
LABEL = ("EXPLORATORY SINGLE-OBSERVER PILOT - NOT THE P2-B STUDY. Formal P2-B gates were not evaluated. "
         "One observer: no inter-annotator agreement and no independent ground truth.")
NOT_CLAIMED = ("inter-annotator agreement", "independent human-confirmed precision", "statistical superiority of any model",
               "real-world safety", "performance on Second Sight's own camera", "satisfaction of the P2-B acceptance gates")
# Pre-registered descriptive warning signs (NOT gates; nothing passes or fails on them).
WARNING_SIGNS = {
    "W1_low_precision_everywhere": "every candidate's conservative precision (point) is below 0.25",
    "W2_no_recall_beyond_low_threshold": "no candidate union finds more Phase-1-marked objects than U(B1) (point)",
    "W3_no_yield_beyond_low_threshold": "no candidate's added-region yield exceeds B1's (point)",
    "W4_many_unclear_regions": "more than 25% of reviewed regions were judged ambiguous, unresolvable or left unlabelled",
    "W5_unstable_observer": "Phase-1 repeat F1 below 0.75 or Phase-2 repeat agreement below 70%",
    "W6_incomplete": "fewer than 72 of the 80 study images were confirmed complete in Phase 1",
}
SCHEMAS = {k: f"p2b-pilot-{k}-v1" for k in ("manifest", "observer", "phase1", "gt", "review", "key", "proposals",
                                              "phase2", "result")}
LOCK_ORDER = ("P0", "P-sel", "P1", "P-inf", "P2", "P3")
LOCK_FILES = {"P0": ("protocol",), "P-sel": ("manifest.json", "observer.json"),
              "P1": ("phase1.json", "gt_o1.json"), "P-inf": ("review.json", "key.json", "proposals.json"),
              "P2": ("phase2.json", "gt_o2.json"), "P3": ("result.json",)}
CATEGORIES = p2b.PHASE2_CATEGORIES       # frozen 10 categories; plain-language labels live in the tool
ARMS, CANDIDATES, TOP_K = p2b.ARMS, p2b.CANDIDATES, p2b.TOP_K


def _h(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _iso(v) -> Optional[datetime]:
    if not isinstance(v, str) or not v.endswith("Z"):
        return None
    try:
        return datetime.strptime(v, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ================================================================== selection (outcome-blind, disjoint from P2-B)
def select_images(image_info: dict) -> dict:
    """Practice / study / reserve images by the pilot salt, EXCLUDING all 95 images of the formal P2-B selection, so
    the formal study's images stay unseen. The formal selection rule itself is not changed."""
    formal = {im["image_id"] for part in p2b.select_images(image_info).values() for im in part}
    imgs = [im for im in sorted(image_info["images"], key=lambda im: _h(f"{SELECTION_SALT}:{int(im['id'])}"))
            if int(im["id"]) not in formal]
    if len(imgs) < N_PRACTICE + N_STUDY + N_RESERVE:
        raise ScoringError("not enough images outside the formal P2-B selection")
    pick = lambda a, b: [{"image_id": int(im["id"]), "file_name": im["file_name"], "licence": im.get("license"),
                          "width": im.get("width"), "height": im.get("height")} for im in imgs[a:b]]
    n1, n2 = N_PRACTICE, N_PRACTICE + N_STUDY
    return {"practice": pick(0, n1), "study": pick(n1, n2), "reserve": pick(n2, n2 + N_RESERVE)}


def independence_problems(selected: dict, used_ids: set, used_sha256: set, image_sha256: Optional[dict] = None,
                          formal_ids: Optional[set] = None) -> list:
    p = p2b.independence_problems({"pilot": selected["practice"], "study": selected["study"], "reserve": selected["reserve"]},
                                  used_ids, used_sha256, image_sha256)
    for part in ("practice", "study", "reserve"):
        for im in selected[part]:
            if formal_ids and im["image_id"] in formal_ids:
                p.append(f"{part} image {im['image_id']}: belongs to the formal P2-B selection")
    return p


def phase1_slots(study_ids: list) -> list:
    """Presentation order: the study images in selection order, plus N_REPEAT_P1 hidden repeats. Repeats are chosen by
    hash among the first REPEAT_P1_FROM_FIRST slots and inserted at least REPEAT_P1_MIN_GAP slots after the original."""
    order = list(study_ids)
    eligible = order[:min(REPEAT_P1_FROM_FIRST, max(0, len(order) - REPEAT_P1_MIN_GAP))]   # 80 images: the first 60
    rep = sorted(eligible, key=lambda i: _h(f"{SELECTION_SALT}:repeat:{i}"))[:N_REPEAT_P1]
    slots = list(order)
    for i in sorted(rep, key=lambda i: order.index(i)):
        lo = slots.index(i) + REPEAT_P1_MIN_GAP + 1
        span = len(slots) - lo + 1
        pos = lo + int(_h(f"{SELECTION_SALT}:pos:{i}"), 16) % span
        slots.insert(pos, i)
    return [{"slot": k + 1, "image_id": i} for k, i in enumerate(slots)]


def primary_slots(manifest: dict) -> dict:
    """image_id -> the slot of its FIRST presentation (the pre-registered primary annotation)."""
    out = {}
    for s in manifest["slots"]:
        out.setdefault(s["image_id"], s["slot"])
    return out


# ================================================================== fail-closed validation (pilot schemas only)
def validate_observer(doc) -> list:
    e = []
    if not _keys(e, "$", doc, ("schema", "observer")):
        return e
    if doc["schema"] != SCHEMAS["observer"]:
        e.append("$.schema: wrong schema (pilot observer registry required)")
    o = doc["observer"]
    if _keys(e, "$.observer", o, ("participant_id", "role")):
        if not p2b.participant_id_ok(o["participant_id"]):
            e.append("$.observer.participant_id: missing, malformed or placeholder (expected P2B- plus 6 of A-Z/2-9)")
        if o["role"] != ROLE:
            e.append(f"$.observer.role: must be {ROLE!r} (the single observer)")
    return e


def _observer_id(e, doc, observer):
    if doc.get("role") != ROLE:
        e.append(f"$.role: must be {ROLE!r}")
    pid = doc.get("participant_id")
    if not p2b.participant_id_ok(pid):
        e.append("$.participant_id: missing, malformed or placeholder")
    elif observer is not None and pid != observer["observer"]["participant_id"]:
        e.append("$.participant_id: not the registered observer")


def validate_manifest(m) -> list:
    e = []
    if not _keys(e, "$", m, ("schema", "images", "slots")):
        return e
    if m["schema"] != SCHEMAS["manifest"]:
        e.append("$.schema: wrong schema (pilot manifest required)")
    inner = p2b.validate_manifest({"schema": p2b.SCHEMAS["manifest"],
                                   "images": [{k: v for k, v in im.items() if k != "part"} if isinstance(im, dict) else im
                                              for im in m["images"]] if isinstance(m["images"], list) else m["images"]})
    e += inner
    if e:
        return e
    for k, im in enumerate(m["images"]):
        if im.get("part", "study") not in ("practice", "study", "reserve"):
            e.append(f"$.images[{k}].part: must be practice, study or reserve")
    if not _list(e, "$.slots", m["slots"]):
        return e
    ids = {im["image_id"] for im in m["images"]}
    for k, s in enumerate(m["slots"]):
        if not _keys(e, f"$.slots[{k}]", s, ("slot", "image_id")):
            continue
        if s["slot"] != k + 1 or not _is_int(s["slot"]):
            e.append(f"$.slots[{k}].slot: slots must be numbered 1, 2, 3, ...")
        if s["image_id"] not in ids:
            e.append(f"$.slots[{k}].image_id: not in the manifest")
    return e


def validate_phase1(doc, manifest, observer=None) -> list:
    e = []
    if not _keys(e, "$", doc, ("schema", "role", "participant_id", "slots")):
        return e
    if doc["schema"] != SCHEMAS["phase1"]:
        e.append("$.schema: wrong schema (pilot Phase-1 export required)")
    _observer_id(e, doc, observer)
    if not _list(e, "$.slots", doc["slots"]):
        return e
    man = {im["image_id"]: im for im in manifest["images"]}
    slot_img = {s["slot"]: s["image_id"] for s in manifest["slots"]}
    seen = set()
    for k, s in enumerate(doc["slots"]):
        path = f"$.slots[{k}]"
        if not _keys(e, path, s, ("slot", "image_id", "sha256", "scene", "complete", "note", "objects")):
            continue
        if not _is_int(s["slot"]) or s["slot"] not in slot_img:
            e.append(f"{path}.slot: {s['slot']!r} is not a manifest slot"); continue
        if s["slot"] in seen:
            e.append(f"{path}.slot: slot {s['slot']} appears twice")
        seen.add(s["slot"])
        i = s["image_id"]
        if i != slot_img[s["slot"]]:
            e.append(f"{path}.image_id: does not match slot {s['slot']} of the manifest"); continue
        if man[i].get("part", "study") != "study":
            e.append(f"{path}.image_id: {i} is a {man[i].get('part')} image, not a study image")
        if s["sha256"] != man[i]["sha256"]:
            e.append(f"{path}.sha256: differs from the manifest (SHA-256 mismatch)")
        if s["scene"] not in p2b.SCENES:
            e.append(f"{path}.scene: must be one of {list(p2b.SCENES)}")
        if not isinstance(s["complete"], bool):
            e.append(f"{path}.complete: boolean required")
        if not isinstance(s["note"], str):
            e.append(f"{path}.note: string required")
        # the object rules are the formal Phase-1 rules, checked through the formal validator
        if not _list(e, f"{path}.objects", s["objects"]):
            continue
        inner = p2b.validate_phase1({"schema": p2b.SCHEMAS["phase1"], "annotator": "A", "participant_id": "P2B-K7M4QR",
                                     "images": [{"image_id": i, "sha256": man[i]["sha256"], "scene": "indoor",
                                                 "exhaustive": True, "note": "", "objects": s["objects"]}]},
                                    {"schema": p2b.SCHEMAS["manifest"], "images": [{**{k2: v for k2, v in man[i].items() if k2 != "part"}}]})
        e += [x.replace("$.images[0]", path) for x in inner]
    return e


def validate_review(review) -> list:
    """Blinded review list: per item exactly review_id, image_id, box; plus the not-before time of Phase 2."""
    e = []
    if not _keys(e, "$", review, ("schema", "not_before", "items")):
        return e
    if review["schema"] != SCHEMAS["review"]:
        e.append("$.schema: wrong schema (pilot review list required)")
    if _iso(review["not_before"]) is None:
        e.append("$.not_before: UTC time YYYY-MM-DDTHH:MM:SSZ required")
    e += [x for x in p2b.validate_review({"schema": p2b.SCHEMAS["review"], "items": review["items"]}) if not x.startswith("$.schema")]
    return e


def validate_phase2(doc, review, observer=None) -> list:
    e = []
    if not _keys(e, "$", doc, ("schema", "role", "participant_id", "started_at", "labels")):
        return e
    if doc["schema"] != SCHEMAS["phase2"]:
        e.append("$.schema: wrong schema (pilot Phase-2 export required)")
    _observer_id(e, doc, observer)
    if _iso(doc["started_at"]) is None:
        e.append("$.started_at: UTC time YYYY-MM-DDTHH:MM:SSZ required")
    inner = p2b.validate_phase2({"schema": p2b.SCHEMAS["phase2"], "annotator": "A", "participant_id": "P2B-K7M4QR",
                                 "labels": doc["labels"]}, {"items": review["items"]})
    e += inner
    return e


def validate_proposals(doc) -> list:
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMAS["proposals"]:
        return ["$.schema: wrong schema (pilot proposals required)"]
    return p2b.validate_proposals({**doc, "schema": p2b.SCHEMAS["proposals"]})


VALIDATORS = {"manifest": lambda d, c: validate_manifest(d), "observer": lambda d, c: validate_observer(d),
              "phase1": lambda d, c: validate_phase1(d, c["manifest"], c.get("observer")),
              "review": lambda d, c: validate_review(d),
              "phase2": lambda d, c: validate_phase2(d, c["review"], c.get("observer")),
              "proposals": lambda d, c: validate_proposals(d)}


def validate_export(raw, kind: str, **context) -> dict:
    """Fail-closed structured validation: {'ok', 'errors': [{'path', 'error'}], 'doc'} (same contract as P2-B)."""
    try:
        doc = json.loads(raw) if isinstance(raw, (bytes, str)) else raw
    except (ValueError, UnicodeDecodeError) as err:
        return {"ok": False, "errors": [{"path": "$", "error": f"not valid JSON: {err}"}], "doc": None}
    try:
        problems = VALIDATORS[kind](doc, context)
    except Exception as err:                                    # anything unexpected fails closed
        problems = [f"$: unexpected structure ({type(err).__name__}: {err})"]
    errs = [{"path": p.split(": ", 1)[0] if ": " in p else "$", "error": p.split(": ", 1)[1] if ": " in p else p}
            for p in problems]
    return {"ok": not errs, "errors": errs, "doc": doc if not errs else None}


def _require_valid(raw, kind, name, **ctx):
    r = validate_export(raw, kind, **ctx)
    if not r["ok"]:
        raise ScoringError(f"{name} fails validation: {r['errors'][:3]}")
    return r["doc"]


# ================================================================== locks (exact bytes, order, timestamps)
def lock_record(stage: str, files: dict, at: str) -> dict:
    """files: name -> bytes; at: the UTC time the lock is committed (YYYY-MM-DDTHH:MM:SSZ)."""
    if stage not in LOCK_ORDER:
        raise ScoringError(f"unknown pilot lock {stage}")
    missing = [n for n in LOCK_FILES[stage] if n not in files]
    if missing:
        raise ScoringError(f"pilot lock {stage} must include {missing}")
    if _iso(at) is None:
        raise ScoringError("lock time must be UTC YYYY-MM-DDTHH:MM:SSZ")
    return {"stage": stage, "at": at, "files": {n: hashlib.sha256(b).hexdigest() for n, b in sorted(files.items())}}


def check_locks(records: list, needed: str, present: dict) -> dict:
    """Refuse unless P0..needed exist exactly once each, in order, in non-decreasing time, each with its required
    files, no file locked twice, and every locked file is supplied with bytes matching its SHA-256. Returns stage times."""
    if not isinstance(records, list) or not all(isinstance(r, dict) and {"stage", "files", "at"} <= set(r) for r in records):
        raise ScoringError("malformed pilot lock records")
    stages = [r["stage"] for r in records]
    want = list(LOCK_ORDER[: LOCK_ORDER.index(needed) + 1])
    if stages[: len(want)] != want or len(set(stages)) != len(stages):
        raise ScoringError(f"pilot locks {stages} do not contain {want} exactly once each, in order")
    seen, times, prev = {}, {}, None
    for r in records[: len(want)]:
        t = _iso(r["at"])
        if t is None or (prev is not None and t < prev):
            raise ScoringError(f"pilot lock {r['stage']}: time missing or earlier than the previous lock")
        prev = times[r["stage"]] = t
        missing = [n for n in LOCK_FILES[r["stage"]] if n not in r["files"]]
        if missing:
            raise ScoringError(f"pilot lock {r['stage']} lacks required files {missing}")
        for name, digest in r["files"].items():
            if name in seen:
                raise ScoringError(f"{name} is locked twice ({seen[name]} and {r['stage']}): re-locking is not allowed")
            seen[name] = r["stage"]
            if name not in present:
                raise ScoringError(f"{name} (locked at {r['stage']}) was not supplied")
            if not isinstance(present[name], (bytes, bytearray)) or hashlib.sha256(present[name]).hexdigest() != digest:
                raise ScoringError(f"{name} changed after pilot lock {r['stage']}: stage invalidated")
    return times


# ================================================================== Phase 1 -> GT-O1 (observer's own marks, frozen)
def build_gt_o1(doc: dict, manifest: dict) -> dict:
    """GT-O1: the observer's PRIMARY (first-presentation) annotation of every study image confirmed complete.
    Repeat slots never enter GT-O1. Incomplete images are listed and excluded from scoring."""
    prim = primary_slots(manifest)
    by_slot = {s["slot"]: s for s in doc["slots"]}
    images, incomplete = {}, []
    for i, slot in sorted(prim.items()):
        s = by_slot.get(slot)
        if s is None or not s["complete"]:
            incomplete.append(i); continue
        images[str(i)] = [{"gid": f"{i}:{o['oid']}", "box": [float(v) for v in o["box"]], "type": o["type"],
                           "ambiguous": bool(o["flags"]["ambiguous"]), "source": "observer_phase1"} for o in s["objects"]]
    return {"schema": SCHEMAS["gt"], "set": "GT-O1", "images": images, "incomplete": incomplete}


def phase1_self_consistency(doc: dict, manifest: dict) -> dict:
    """Same observer, same image, two viewings: object F1 (one-to-one, IoU >= 0.5) pooled over the repeat pairs.
    SELF-CONSISTENCY ONLY - never inter-annotator agreement."""
    prim = primary_slots(manifest)
    by_slot = {s["slot"]: s for s in doc["slots"]}
    M = n1 = n2 = same = pairs = 0
    for s in manifest["slots"]:
        if s["slot"] == prim[s["image_id"]]:
            continue
        a, b = by_slot.get(prim[s["image_id"]]), by_slot.get(s["slot"])
        if not a or not b or not a["complete"] or not b["complete"]:
            continue
        pairs += 1
        mp = p2b.match_pairs(a["objects"], b["objects"])
        M += len(mp); n1 += len(a["objects"]); n2 += len(b["objects"])
        same += sum(p2b.type_key(a["objects"][x]["type"]) == p2b.type_key(b["objects"][y]["type"]) for x, y, _ in mp)
    return {"what": "self-consistency of ONE observer on hidden repeat images (not inter-annotator agreement)",
            "repeat_pairs": pairs, "matched": M, "objects_first": n1, "objects_repeat": n2,
            "object_f1": (2 * M / (n1 + n2)) if (n1 + n2) else None, "same_type_share": (same / M) if M else None}


# ================================================================== blinding: pooled list with hidden repeats
def _pool(proposals: dict, gt_o1: dict, not_before: str, seed: int = 0) -> tuple[dict, dict]:
    """Formal P2-B pooling (every top-10 region of B1, C1-C3, every union-added region including below-top-10 ones
    and every B0 claim not matching a Phase-1 object at IoU >= 0.5; merged at IoU >= 0.9; random ids; shuffled),
    then P2_REPEAT_FRACTION hidden repeats with fresh ids, at least P2_REPEAT_MIN_GAP positions from the original
    where possible. Items carry only review_id, image_id and box."""
    rev, key = p2b._pool(proposals, {"images": gt_o1["images"]}, TOP_K, seed)
    items = rev["items"]
    rng = random.Random(f"{SELECTION_SALT}:p2repeat:{seed}")
    n_rep = int(np.ceil(P2_REPEAT_FRACTION * len(items))) if items else 0
    originals = rng.sample(range(len(items)), n_rep) if n_rep else []
    repeats, out = {}, list(items)
    for idx in sorted(originals):
        it = items[idx]
        rid = f"r{rng.getrandbits(48):012x}"
        while rid in key["items"] or rid in repeats:
            rid = f"r{rng.getrandbits(48):012x}"
        repeats[rid] = it["review_id"]
        pos0 = out.index(it)
        far = [p for p in range(len(out) + 1) if abs(p - pos0) >= P2_REPEAT_MIN_GAP]
        out.insert(rng.choice(far) if far else len(out), {"review_id": rid, "image_id": it["image_id"], "box": list(it["box"])})
    return ({"schema": SCHEMAS["review"], "not_before": not_before, "items": out},
            {"schema": SCHEMAS["key"], "items": key["items"], "repeats": repeats})


def _verified_phase1(locks: list, files: dict) -> dict:
    times = check_locks(locks, "P1", files)
    manifest = _require_valid(files["manifest.json"], "manifest", "manifest.json")
    observer = _require_valid(files["observer.json"], "observer", "observer.json")
    doc = _require_valid(files["phase1.json"], "phase1", "phase1.json", manifest=manifest, observer=observer)
    gt_o1 = json.loads(files["gt_o1.json"])
    if canonical(build_gt_o1(doc, manifest)) != canonical(gt_o1):
        raise ScoringError("gt_o1.json does not equal GT-O1 recomputed from the locked Phase-1 export")
    return {"times": times, "manifest": manifest, "observer": observer, "phase1": doc, "gt_o1": gt_o1}


def pool_regions(locks: list, files: dict, proposals: dict, seed: int = 0) -> tuple[dict, dict]:
    """Requires the verified Phase-1 lock (P1): no proposal may be pooled (or produced) before the observer's own
    Phase-1 annotations are locked. The review list may not be opened before P1 + 48 hours."""
    ver = _verified_phase1(locks, files)
    return _pool(proposals, ver["gt_o1"], iso(ver["times"]["P1"] + timedelta(hours=MIN_GAP_HOURS)), seed)


def proposals_doc(proposals: dict) -> dict:
    return {**p2b.proposals_doc(proposals), "schema": SCHEMAS["proposals"]}


# ================================================================== Phase 2 -> GT-O2 (additions only)
def phase2_final(doc: dict, review: dict, key: dict) -> dict:
    """Judgement per ORIGINAL review item. Repeat items are used only for self-consistency. An unlabelled item stays
    in the denominator as 'unresolvable' (every proposal is accounted for)."""
    lab = {l["review_id"]: l for l in doc["labels"]}
    out = {}
    for rid in key["items"]:
        l = lab.get(rid)
        out[rid] = ({"category": l["category"], "box": l.get("box"), "by": "observer"} if l
                    else {"category": "unresolvable", "box": None, "by": "unlabelled"})
    return out


def build_gt_o2(gt_o1: dict, review: dict, final: dict) -> dict:
    """GT-O2 = GT-O1, unchanged, plus objects the observer judged genuine in Phase 2 (merged at IoU >= 0.5)."""
    g = p2b.build_gt_adj({"images": gt_o1["images"]}, review, final)
    return {"schema": SCHEMAS["gt"], "set": "GT-O2", "images": g["images"]}


def phase2_self_consistency(doc: dict, key: dict) -> dict:
    """Same observer judging the same region twice (hidden repeat): raw agreement over the 10 categories and
    on 'object vs not object'. SELF-CONSISTENCY ONLY - never inter-annotator agreement."""
    lab = {l["review_id"]: l["category"] for l in doc["labels"]}
    pairs = [(lab[o], lab[r]) for r, o in sorted(key["repeats"].items()) if o in lab and r in lab]
    obj = lambda c: c in ("missed_object", "poor_fit")
    return {"what": "self-consistency of ONE observer on hidden repeat judgements (not inter-annotator agreement)",
            "repeat_pairs": len(pairs), "repeats_planned": len(key["repeats"]),
            "same_category_share": (sum(a == b for a, b in pairs) / len(pairs)) if pairs else None,
            "same_object_vs_not_share": (sum(obj(a) == obj(b) for a, b in pairs) / len(pairs)) if pairs else None}


# ================================================================== descriptive scoring
def _ci(W: np.ndarray, num: np.ndarray, den: np.ndarray) -> Optional[list]:
    if not len(num):
        return None
    d = _ratio_dist(W, num, den)
    d = d[np.isfinite(d)]
    if len(d) < 0.5 * len(W):                                    # mostly undefined: no honest interval
        return None
    a = (1 - CI_LEVEL) / 2 * 100
    return [float(np.percentile(d, a)), float(np.percentile(d, 100 - a))]


def score(locks: list, files: dict) -> dict:
    """Requires every pilot lock through P2 with exact bytes. GT-O1, the pool (with repeats) and GT-O2 are recomputed
    from the locked files and must equal the locked copies; GT-O2 must contain GT-O1 unchanged; Phase 2 must have
    started at least 48 hours after the Phase-1 lock. Returns DESCRIPTIVE results only (no gate, no decision)."""
    times = check_locks(locks, "P2", files)
    ver = _verified_phase1(locks, files)
    gt_o1, observer = ver["gt_o1"], ver["observer"]
    review = _require_valid(files["review.json"], "review", "review.json")
    key = json.loads(files["key.json"])
    proposals = p2b.proposals_from_doc(_require_valid(files["proposals.json"], "proposals", "proposals.json"))
    not_before = iso(times["P1"] + timedelta(hours=MIN_GAP_HOURS))
    re_rev, re_key = _pool(proposals, gt_o1, not_before)
    if canonical(re_rev) != canonical(review) or canonical(re_key) != canonical(key):
        raise ScoringError("review.json/key.json do not equal the pool recomputed from the locked proposals and GT-O1 "
                           "(a region is omitted, duplicated, mis-ranked, or the not-before time is wrong)")
    p2 = _require_valid(files["phase2.json"], "phase2", "phase2.json", review=review, observer=observer)
    if p2["participant_id"] != ver["phase1"]["participant_id"]:
        raise ScoringError("Phase 2 must be by the same registered observer as Phase 1")
    started = _iso(p2["started_at"])
    if started < times["P1"] + timedelta(hours=MIN_GAP_HOURS):
        raise ScoringError(f"Phase 2 started {p2['started_at']}, less than {MIN_GAP_HOURS} h after the Phase-1 lock")
    if started < times["P-inf"]:
        raise ScoringError("Phase 2 start time is before the review list was released (P-inf)")
    if started > times["P2"]:
        raise ScoringError("Phase 2 start time is after its own lock")
    final = phase2_final(p2, review, key)
    gt_o2 = json.loads(files["gt_o2.json"])
    if canonical(build_gt_o2(gt_o1, review, final)) != canonical(gt_o2):
        raise ScoringError("gt_o2.json does not equal GT-O2 recomputed from the locked Phase-2 export")
    for i, objs in gt_o1["images"].items():                       # Phase 2 can only ADD; GT-O1 is untouchable
        if canonical(gt_o2["images"].get(i, [])[: len(objs)]) != canonical(objs):
            raise ScoringError(f"GT-O2 alters the locked Phase-1 objects of image {i}")
    res = describe(proposals, gt_o1, gt_o2, review, key, final)
    res["self_consistency"] = {"phase1": phase1_self_consistency(ver["phase1"], ver["manifest"]),
                               "phase2": phase2_self_consistency(p2, key)}
    res["images"]["study"] = sum(1 for im in ver["manifest"]["images"] if im.get("part", "study") == "study")
    res["warning_signs"] = warning_signs(res)
    return res


def describe(proposals, gt_o1, gt_o2, review, key, final) -> dict:
    """Descriptive endpoints on completed images. Regions are classified with the frozen formal P2-B rules
    (p2b.region_statuses) against GT-O2; recall is on GT-O1 (objects the observer marked before seeing proposals)."""
    ids = sorted(int(i) for i in gt_o1["images"])
    img_of = {it["review_id"]: it["image_id"] for it in review["items"]}
    region_cat = {}
    for rid, members in key["items"].items():
        for m in members:
            region_cat[(m["arm"], m["rank"], img_of[rid])] = final.get(rid, {}).get("category")
    n = len(ids)
    statuses = p2b.REGION_STATUSES
    per = {a: {s: np.zeros(n) for s in statuses} for a in ARMS}
    per_added = {a: {"added": np.zeros(n), "new_genuine": np.zeros(n)} for a in ("B1",) + CANDIDATES}
    rec = {a: np.zeros(n) for a in ("B0",) + tuple(f"U({c})" for c in ("B1",) + CANDIDATES)}
    p2_found = {a: 0 for a in ARMS}
    via = {a: {"observer_phase1": 0, "phase2": 0} for a in ARMS}
    tot = np.zeros(n)
    trace = {c: 0 for c in ("B1",) + CANDIDATES}
    for j, i in enumerate(ids):
        o2, o1 = gt_o2["images"].get(str(i), []), gt_o1["images"].get(str(i), [])
        new_objs = [o for o in o2 if o.get("source") == "phase2"]
        b0 = p2a.ranked(proposals["B0"].get(i, np.zeros((0, 5))))
        for a in ARMS:
            rows = b0 if a == "B0" else p2a.ranked(proposals[a].get(i, np.zeros((0, 5))))[:TOP_K]
            clear_o2 = [o for o in o2 if not o["ambiguous"]]
            for s, g in p2b.region_statuses(rows, o2, lambda r, a=a, i=i: region_cat.get((a, r, i))):
                per[a][s][j] += 1
                if s == "genuine":
                    via[a][clear_o2[g].get("source", "observer_phase1")] += 1
            p2_found[a] += int(p2b.recall_found(rows, new_objs).sum())
        clear = [o for o in o2 if not o["ambiguous"]]
        b0_found = p2a.match_one_to_one(p2a.box_iou_matrix(b0[:, :4], p2b._boxes(clear))) if len(b0) and clear else np.zeros(len(clear), bool)
        for c in ("B1",) + CANDIDATES:
            rows = p2a.ranked(proposals[c].get(i, np.zeros((0, 5))))
            u, added = p2a.union_rows(b0, rows, TOP_K)
            src = p2b.union_ranks(b0, rows, TOP_K)
            if len(src) != added or (added and not np.allclose(u[len(b0):], rows[src, :5])):
                raise ScoringError(f"union source ranks are not traceable for {c} image {i}")
            trace[c] += added
            st = p2b.region_statuses(u, o2, lambda r, c=c, nb=len(b0), src=src, i=i:
                                     region_cat.get(("B0", r, i)) if r < nb else region_cat.get((c, src[r - nb], i)))
            per_added[c]["added"][j] = added
            per_added[c]["new_genuine"][j] = sum(1 for k, (s, g) in enumerate(st) if k >= len(b0) and s == "genuine" and not b0_found[g])
            rec[f"U({c})"][j] = p2b.recall_found(u, o1).sum()
        rec["B0"][j] = p2b.recall_found(b0, o1).sum()
        tot[j] = sum(1 for o in o1 if not o["ambiguous"])
    W = p2a.boot_weights(n) if n else np.zeros((p2a.BOOT["resamples"], 0))
    counts = {a: {s: int(v.sum()) for s, v in per[a].items()} for a in ARMS}
    regions = {a: np.sum([v for v in per[a].values()], axis=0) if n else np.zeros(0) for a in ARMS}
    prec = {}
    for a in ARMS:
        g, allr, unr = per[a]["genuine"], regions[a], per[a]["unresolvable"]
        prec[a] = {"conservative": _point(g, allr), "ci95": _ci(W, g, allr),
                   "sensitivity_excluding_unresolvable": _point(g, allr - unr),
                   "sensitivity_unresolvable_as_genuine": _point(g + unr, allr), "regions": int(allr.sum()),
                   "genuine_matching_phase1_marked_objects": via[a]["observer_phase1"],
                   "genuine_only_by_phase2_judgement": via[a]["phase2"]}
    yld = {c: {"point": _point(per_added[c]["new_genuine"], per_added[c]["added"]),
               "ci95": _ci(W, per_added[c]["new_genuine"], per_added[c]["added"]),
               "added_regions": int(per_added[c]["added"].sum())} for c in ("B1",) + CANDIDATES}
    recall = {a: {"point": _point(v, tot), "ci95": _ci(W, v, tot)} for a, v in rec.items()}
    reviewed = [final[r]["category"] for r in key["items"]]
    unclear = sum(c in ("ambiguous", "unresolvable") for c in reviewed)
    return {
        "schema": SCHEMAS["result"], "label": LABEL, "not_claimed": list(NOT_CLAIMED),
        "uncertainty_note": ("95% intervals are image-level percentile bootstrap intervals (2,000 resamples, seed 0) "
                             "over these images given ONE observer's judgements. They exclude observer error, which a "
                             "single observer cannot estimate. Differences between models are described, not tested."),
        "images": {"completed": n, "incomplete": list(gt_o1.get("incomplete", []))},
        "observer_marked_objects_phase1": {"objects": int(sum(len(v) for v in gt_o1["images"].values())),
                                           "non_ambiguous": int(tot.sum())},
        "proposals_judged_genuine_phase2": {"new_objects": int(sum(sum(o.get("source") == "phase2" for o in v)
                                                                   for v in gt_o2["images"].values())),
                                            "found_by_arm_top10": p2_found},
        "region_counts": counts, "precision": prec, "added_region_yield": yld,
        "recall_on_observer_phase1_objects": recall,
        "reviewed_regions": {"original_items": len(key["items"]), "hidden_repeats": len(key["repeats"]),
                             "unlabelled": sum(1 for r in key["items"] if final[r]["by"] == "unlabelled"),
                             "ambiguous_or_unresolvable_share": (unclear / len(reviewed)) if reviewed else None},
        "union_added_traced": trace,
    }


def warning_signs(res: dict) -> dict:
    """Pre-registered DESCRIPTIVE warning signs. They are not gates: nothing passes or fails, and no decision follows."""
    pc = {c: res["precision"][c]["conservative"] for c in CANDIDATES}
    rc = {c: res["recall_on_observer_phase1_objects"][f"U({c})"]["point"] for c in CANDIDATES}
    rb1 = res["recall_on_observer_phase1_objects"]["U(B1)"]["point"]
    yc = {c: res["added_region_yield"][c]["point"] for c in CANDIDATES}
    yb1 = res["added_region_yield"]["B1"]["point"]
    s1, s2 = res["self_consistency"]["phase1"], res["self_consistency"]["phase2"]
    unclear = res["reviewed_regions"]["ambiguous_or_unresolvable_share"]
    raised = {
        "W1_low_precision_everywhere": all(v is None or v < 0.25 for v in pc.values()),
        "W2_no_recall_beyond_low_threshold": rb1 is None or all(v is None or v <= rb1 for v in rc.values()),
        "W3_no_yield_beyond_low_threshold": yb1 is None or all(v is None or v <= yb1 for v in yc.values()),
        "W4_many_unclear_regions": unclear is not None and unclear > 0.25,
        "W5_unstable_observer": (s1["object_f1"] is not None and s1["object_f1"] < 0.75) or
                                (s2["same_category_share"] is not None and s2["same_category_share"] < 0.70),
        "W6_incomplete": res["images"]["completed"] < 72,
    }
    return {"what": "pre-registered descriptive warning signs; NOT pass/fail gates; no decision follows from them",
            "signs": {k: {"raised": bool(v), "meaning": WARNING_SIGNS[k]} for k, v in raised.items()}}


# ================================================================== execution guard
def require_execution() -> None:
    if not PILOT_EXECUTION_APPROVED:
        raise ScoringError("P2-B pilot execution (download, inference, annotation, real scoring) is not approved")

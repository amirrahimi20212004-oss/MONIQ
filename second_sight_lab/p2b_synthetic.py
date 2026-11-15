"""Synthetic P2-B world for tests and the demonstration. No real image, model or annotation is involved.

Each synthetic image has true objects. Two simulated annotators miss, jitter and occasionally mis-type them;
a simulated adjudicator decides disputes from the truth. Each arm's regions have a hidden true category
(genuine, duplicate, part, background, reflection, depicted), so the scorer can be checked against known values.
"""

from __future__ import annotations

import numpy as np

from . import p2b

COCO_TYPES = ("cup", "chair", "bottle", "cell phone", "book", "person")
PARTICIPANTS = {"schema": p2b.SCHEMAS["participants"], "participants": [
    {"participant_id": "P2B-K7M4QR", "role": "A"}, {"participant_id": "P2B-W9T3HC", "role": "B"},
    {"participant_id": "P2B-N5FD8V", "role": "J"}]}
PID = {p["role"]: p["participant_id"] for p in PARTICIPANTS["participants"]}


def _box(rng, w, h, size):
    x, y = rng.uniform(0, w - size), rng.uniform(0, h - size)
    s2 = size * rng.uniform(0.6, 1.4)
    return [float(x), float(y), float(min(x + size, w)), float(min(y + s2, h))]


def world(n_images=80, seed=0, objects_per_image=(6, 14), miss=(0.08, 0.10), both_miss=0.04, jitter=2.0,
          type_error=0.05, false_add=0.03, phase2_error=0.08, arm_mix=None):
    rng = np.random.default_rng(seed)
    W, H = 640, 480
    arm_mix = arm_mix or {
        "B0": {"genuine": 0.95, "duplicate": 0.0, "part": 0.02, "background": 0.03, "n": (1, 5)},
        "B1": {"genuine": 0.45, "duplicate": 0.30, "part": 0.10, "background": 0.15, "n": (10, 10)},
        "C1": {"genuine": 0.40, "duplicate": 0.05, "part": 0.30, "background": 0.25, "n": (10, 10)},
        "C2": {"genuine": 0.55, "duplicate": 0.10, "part": 0.15, "background": 0.20, "n": (10, 10)},
        "C3": {"genuine": 0.58, "duplicate": 0.12, "part": 0.15, "background": 0.15, "n": (10, 10)},
    }
    manifest = {"schema": p2b.SCHEMAS["manifest"], "images": []}
    truth = {}
    A = {"schema": p2b.SCHEMAS["phase1"], "annotator": "A", "participant_id": PID["A"], "images": []}
    B = {"schema": p2b.SCHEMAS["phase1"], "annotator": "B", "participant_id": PID["B"], "images": []}
    proposals = {a: {} for a in p2b.ARMS}
    hidden = {}
    for i in range(1, n_images + 1):
        manifest["images"].append({"image_id": i, "file_name": f"{i:012d}.jpg", "sha256": f"{i:064x}", "width": W, "height": H,
                                  "part": "study"})
        objs = [{"box": _box(rng, W, H, rng.uniform(20, 160)), "type": {"kind": "coco", "value": str(rng.choice(COCO_TYPES))},
                 "ambiguous": bool(rng.random() < 0.04)} for _ in range(rng.integers(*objects_per_image))]
        truth[i] = objs
        unseen = {k for k in range(len(objs)) if rng.random() < both_miss}
        for doc, m, tag in ((A, miss[0], "a"), (B, miss[1], "b")):
            out = []
            for k, o in enumerate(objs):
                if k in unseen or rng.random() < m:
                    continue
                bx = [float(np.clip(v + rng.normal(0, jitter), 0, W if q % 2 == 0 else H)) for q, v in enumerate(o["box"])]
                t = o["type"] if rng.random() > type_error else {"kind": "other", "value": "thing"}
                out.append({"oid": f"{tag}{k}", "box": bx, "type": t,
                            "flags": {"occluded": False, "truncated": False, "ambiguous": o["ambiguous"], "group": False}})
            if rng.random() < false_add:
                out.append({"oid": f"{tag}x", "box": _box(rng, W, H, 30), "type": {"kind": "unknown", "value": ""},
                            "flags": {"occluded": False, "truncated": False, "ambiguous": False, "group": False}})
            doc["images"].append({"image_id": i, "sha256": f"{i:064x}", "scene": "indoor", "exhaustive": True, "note": "",
                                  "objects": out})
        for arm, mix in arm_mix.items():
            n = int(rng.integers(mix["n"][0], mix["n"][1] + 1))
            rows, cats = [], []
            used = []
            for r in range(n):
                c = rng.choice(["genuine", "duplicate", "part", "background"],
                               p=[mix["genuine"], mix["duplicate"], mix["part"], mix["background"]])
                clear = [k for k, o in enumerate(objs) if not o["ambiguous"]]
                if c == "genuine" and clear:
                    free = [k for k in clear if k not in used] or clear
                    k = int(rng.choice(free)); used.append(k)
                    b = [v + rng.normal(0, 1.5) for v in objs[k]["box"]]
                elif c == "duplicate" and used:
                    k = int(rng.choice(used)); b = [v + rng.normal(0, 3) for v in objs[k]["box"]]
                elif c == "part" and objs:
                    o = objs[int(rng.integers(len(objs)))]["box"]
                    cx, cy = (o[0] + o[2]) / 2, (o[1] + o[3]) / 2
                    s = max(8.5, 0.3 * min(o[2] - o[0], o[3] - o[1]))
                    b = [cx - s, cy - s, cx + s, cy + s]
                else:
                    c = rng.choice(["background_stuff", "reflection_shadow", "depicted", "texture"], p=[0.7, 0.1, 0.1, 0.1])
                    b = _box(rng, W, H, rng.uniform(40, 300))
                rows.append(b + [float(1.0 - 0.05 * r + rng.uniform(0, 0.01))])
                cats.append(str(c))
            proposals[arm][i] = np.array(rows, float).reshape(-1, 5)
            hidden[(arm, i)] = cats
    return {"manifest": manifest, "truth": truth, "A": A, "B": B, "proposals": proposals, "hidden": hidden,
            "phase2_error": phase2_error, "seed": seed}


def adjudicate1(w, disputes):
    """Simulated J: decides each dispute by the truth (best-overlapping true object)."""
    decs = []
    for i, part in disputes.items():
        objs = w["truth"][i]
        for it in part["disputes"]:
            tb = np.array([o["box"] for o in objs], float).reshape(-1, 4)
            iou = p2b.p2a.box_iou_matrix(np.array([it["box"]], float), tb)[0] if len(tb) else np.zeros(0)
            if len(iou) and iou.max() >= 0.5:
                o = objs[int(iou.argmax())]
                decs.append({"item_id": it["item_id"], "decision": "ambiguous" if o["ambiguous"] else "object",
                             "box": o["box"], "type": o["type"]})
            else:
                decs.append({"item_id": it["item_id"], "decision": "not_object"})
    return {"schema": p2b.SCHEMAS["adj1"], "adjudicator": "J", "participant_id": PID["J"], "decisions": decs}


def true_category(w, image_id, box):
    """Truth for a pooled region: missed_object if it covers a true object that GT-P1 lacks, else its planted
    category, found by nearest planted region."""
    for o in w["truth"][image_id]:
        if p2b.p2a.box_iou_matrix(np.array([box]), np.array([o["box"]]))[0, 0] >= 0.5:
            return ("missed_object", o["box"]) if not o["ambiguous"] else ("ambiguous", None)
    best, cat = 1e9, "background_stuff"
    for arm in p2b.ARMS:
        rows = w["proposals"][arm].get(image_id, np.zeros((0, 5)))
        for r, row in enumerate(rows):
            d = float(np.abs(row[:4] - np.array(box)).sum())
            if d < best:
                best, cat = d, w["hidden"][(arm, image_id)][r]
    if cat in ("genuine", "duplicate"):
        cat = "poor_fit"
    return cat, None


def phase2_labels(w, review, who, rng_seed):
    rng = np.random.default_rng(rng_seed)
    labels = []
    for it in review["items"]:
        c, box = true_category(w, it["image_id"], it["box"])
        if rng.random() < w["phase2_error"]:
            c = str(rng.choice([x for x in p2b.PHASE2_CATEGORIES if x not in ("missed_object", c)])); box = None
        lab = {"review_id": it["review_id"], "category": c}
        if c == "missed_object":
            lab["box"] = [float(v + rng.normal(0, 1.0)) for v in box]
        labels.append(lab)
    return {"schema": p2b.SCHEMAS["phase2"], "annotator": who, "participant_id": PID[who], "labels": labels}


def adjudicate2(w, review, docA, docB):
    A = {l["review_id"]: l for l in docA["labels"]}
    B = {l["review_id"]: l for l in docB["labels"]}
    by_id = {it["review_id"]: it for it in review["items"]}
    decs = []
    for r in sorted(set(A) | set(B)):
        a, b = A.get(r), B.get(r)
        if a and b and a["category"] == b["category"] and a["category"] != "missed_object":
            continue
        c, box = true_category(w, by_id[r]["image_id"], by_id[r]["box"])
        d = {"review_id": r, "category": c}
        if box is not None:
            d["box"] = box
        decs.append(d)
    return {"schema": p2b.SCHEMAS["adj2"], "adjudicator": "J", "participant_id": PID["J"], "decisions": decs}


def run_pipeline(w):
    """The full P2-B workflow on synthetic data, in protocol order, through the locked entry points (D1)."""
    blob = p2b.blob
    files = {"protocol": b"synthetic P2-B protocol", "manifest.json": blob(w["manifest"]),
             "participants.json": blob(w.get("participants", PARTICIPANTS))}
    locks = [p2b.lock_record("L0", {"protocol": files["protocol"]}),
             p2b.lock_record("L-sel", {k: files[k] for k in ("manifest.json", "participants.json")})]
    files.update({"phase1_A.json": blob(w["A"]), "phase1_B.json": blob(w["B"])})
    locks.append(p2b.lock_record("L1", {k: files[k] for k in ("phase1_A.json", "phase1_B.json")}))
    disputes = p2b.phase1_disputes(w["A"], w["B"])
    agree1 = p2b.phase1_agreement(w["A"], w["B"])
    adj1 = adjudicate1(w, disputes)
    gt_p1 = p2b.build_gt_p1(disputes, adj1)
    files.update({"adj1.json": blob(adj1), "gt_p1.json": blob(gt_p1)})
    locks.append(p2b.lock_record("L2", {k: files[k] for k in ("adj1.json", "gt_p1.json")}))
    review, key = p2b.pool_regions(locks, files, w["proposals"])
    files.update({"review.json": blob(review), "key.json": blob(key), "proposals.json": blob(p2b.proposals_doc(w["proposals"]))})
    locks.append(p2b.lock_record("L-inf", {k: files[k] for k in ("review.json", "key.json", "proposals.json")}))
    pa, pb = phase2_labels(w, review, "A", 11), phase2_labels(w, review, "B", 12)
    files.update({"phase2_A.json": blob(pa), "phase2_B.json": blob(pb)})
    locks.append(p2b.lock_record("L3", {k: files[k] for k in ("phase2_A.json", "phase2_B.json")}))
    agree2 = p2b.phase2_agreement(pa, pb)
    adj2 = adjudicate2(w, review, pa, pb)
    final = p2b.adjudicate_phase2(pa, pb, adj2)
    gt_adj = p2b.build_gt_adj(gt_p1, review, final)
    files.update({"adj2.json": blob(adj2), "gt_adj.json": blob(gt_adj)})
    locks.append(p2b.lock_record("L4", {k: files[k] for k in ("adj2.json", "gt_adj.json")}))
    result = p2b.score(locks, files)
    return {"disputes": disputes, "agree1": agree1, "gt_p1": gt_p1, "review": review, "key": key,
            "phase2": (pa, pb), "agree2": agree2, "final": final, "gt_adj": gt_adj, "result": result,
            "locks": locks, "files": files}

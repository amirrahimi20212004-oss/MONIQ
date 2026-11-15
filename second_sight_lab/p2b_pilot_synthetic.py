"""Synthetic world for the P2-B single-observer pilot (tests and demonstration only; no real image, model or person).

Built on the formal P2-B synthetic world (p2b_synthetic.world): planted true objects and planted region categories
per arm. One simulated observer annotates every slot (including the 8 hidden repeats, re-annotated with fresh noise)
and judges every pooled region (including the 5% hidden repeats, re-judged with fresh noise).
"""

from __future__ import annotations

import numpy as np

from . import p2b_pilot as pl
from . import p2b_synthetic as syn

PID = "P2B-H4RT7Q"
OBSERVER = {"schema": pl.SCHEMAS["observer"], "observer": {"participant_id": PID, "role": "O"}}
TIMES = {"P0": "2026-12-01T09:00:00Z", "P-sel": "2026-12-01T10:00:00Z", "P1": "2026-12-10T18:00:00Z",
         "P-inf": "2026-12-11T12:00:00Z", "started_at": "2026-12-13T09:00:00Z", "P2": "2026-12-14T17:00:00Z"}


def world(n_images=80, seed=0, repeat_noise=0.06, **kw):
    w = syn.world(n_images, seed=seed, **kw)
    ids = [im["image_id"] for im in w["manifest"]["images"]]
    w["pilot_manifest"] = {"schema": pl.SCHEMAS["manifest"], "images": w["manifest"]["images"], "slots": pl.phase1_slots(ids)}
    rng = np.random.default_rng(seed + 500)
    primary = {im["image_id"]: im for im in w["A"]["images"]}
    prim_slot = pl.primary_slots(w["pilot_manifest"])
    slots = []
    for s in w["pilot_manifest"]["slots"]:
        im = primary[s["image_id"]]
        objs = [dict(o, box=list(o["box"])) for o in im["objects"]]
        if s["slot"] != prim_slot[s["image_id"]]:                        # hidden repeat: a fresh, noisy re-annotation
            objs = [dict(o, box=[float(np.clip(v + rng.normal(0, 2.0), 0, 640 if q % 2 == 0 else 480)) for q, v in enumerate(o["box"])])
                    for o in objs if rng.random() > repeat_noise]
            objs = [o for o in objs if o["box"][2] - o["box"][0] >= 8 and o["box"][3] - o["box"][1] >= 8]
        slots.append({"slot": s["slot"], "image_id": s["image_id"], "sha256": im["sha256"], "scene": im["scene"],
                      "complete": True, "note": "", "objects": objs})
    w["phase1"] = {"schema": pl.SCHEMAS["phase1"], "role": "O", "participant_id": PID, "slots": slots}
    return w


def phase2_labels(w, review, seed=21, started_at=None):
    rng = np.random.default_rng(seed)
    labels = []
    for it in review["items"]:
        c, box = syn.true_category(w, it["image_id"], it["box"])
        if rng.random() < w["phase2_error"]:
            c = str(rng.choice([x for x in pl.CATEGORIES if x not in ("missed_object", c)])); box = None
        lab = {"review_id": it["review_id"], "category": c}
        if c == "missed_object":
            lab["box"] = [float(v + rng.normal(0, 1.0)) for v in box]
        labels.append(lab)
    return {"schema": pl.SCHEMAS["phase2"], "role": "O", "participant_id": PID,
            "started_at": started_at or TIMES["started_at"], "labels": labels}


def run_pipeline(w, times=None, phase2=None):
    """The whole pilot in protocol order through the locked entry points."""
    t = {**TIMES, **(times or {})}
    blob = pl.blob
    files = {"protocol": b"synthetic P2-B pilot protocol", "manifest.json": blob(w["pilot_manifest"]),
             "observer.json": blob(w.get("observer", OBSERVER))}
    locks = [pl.lock_record("P0", {"protocol": files["protocol"]}, t["P0"]),
             pl.lock_record("P-sel", {k: files[k] for k in ("manifest.json", "observer.json")}, t["P-sel"])]
    gt_o1 = pl.build_gt_o1(w["phase1"], w["pilot_manifest"])
    files.update({"phase1.json": blob(w["phase1"]), "gt_o1.json": blob(gt_o1)})
    locks.append(pl.lock_record("P1", {k: files[k] for k in ("phase1.json", "gt_o1.json")}, t["P1"]))
    review, key = pl.pool_regions(locks, files, w["proposals"])
    files.update({"review.json": blob(review), "key.json": blob(key), "proposals.json": blob(pl.proposals_doc(w["proposals"]))})
    locks.append(pl.lock_record("P-inf", {k: files[k] for k in ("review.json", "key.json", "proposals.json")}, t["P-inf"]))
    p2 = phase2 or phase2_labels(w, review, started_at=t["started_at"])
    final = pl.phase2_final(p2, review, key)
    gt_o2 = pl.build_gt_o2(gt_o1, review, final)
    files.update({"phase2.json": blob(p2), "gt_o2.json": blob(gt_o2)})
    locks.append(pl.lock_record("P2", {k: files[k] for k in ("phase2.json", "gt_o2.json")}, t["P2"]))
    result = pl.score(locks, files)
    return {"gt_o1": gt_o1, "review": review, "key": key, "phase2": p2, "final": final, "gt_o2": gt_o2,
            "result": result, "locks": locks, "files": files}

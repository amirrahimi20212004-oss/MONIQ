"""Tracking scoring over whole sequences: CLEAR-MOT and identity (IDF1).

The CLEAR and identity fields reproduce TrackEval (Luiten & Hoffhues, 2020;
MOTChallenge 2D box pipeline). SS-003A cross-checked them against trackeval
1.3.0 on hand-built and randomised sequences; see docs/SS-003A-validation.md.

CLEAR (per frame, IoU similarity)
  score = 1000 * [tracker id == id matched to this GT in the previous frame]
          + IoU, zeroed where IoU < threshold - eps; assignment by
  scipy.optimize.linear_sum_assignment on -score (TrackEval's solver, so
  equally optimal ties resolve identically); zero-score pairs are unmatched.
  A frame with no ground truth or no tracker boxes only adds FP or FN and
  does NOT reset continuity (TrackEval behaviour, discrepancy D3), so such a
  frame neither breaks a fragment nor removes the continuity bonus.
  IDSW: a GT matched to a tracker id different from the last id it was ever
        matched to.
  Frag: per GT, (number of tracked segments - 1), TrackEval definition.
  MT / PT / ML: tracked ratio > 0.8 / >= 0.2 / otherwise.
  MOTA = (TP - FP - IDSW) / max(1, TP + FN).

Frag_strict (lab-defined, NOT reference-validated): segments break at every
annotated frame where the GT is unmatched, including frames where the
tracker output nothing. Reported because "no tracker output" is Second
Sight's dominant failure mode and TrackEval's Frag does not count it.

Identity (Ristani et al., 2016; TrackEval Identity)
  IDTP is the maximum, over one-to-one maps between GT ids and tracker ids,
  of the number of frames where the mapped pair overlaps with IoU >= 0.5
  (exact comparison, no epsilon, as in TrackEval).
  IDF1 = IDTP / (IDTP + 0.5 IDFP + 0.5 IDFN).

Ignore regions follow TrackEval's MOT distractor preprocessing: per frame, a
one-to-one assignment over all ground truth (objects and ignore regions) at
IoU >= 0.5 - eps; tracker boxes assigned to an ignore region are removed.
"""

from __future__ import annotations

from typing import Iterable, Optional

import numpy as np
from scipy.optimize import linear_sum_assignment

from .assignment import maximise
from .errors import ScoringError
from .schema import Frame, iou

VALIDATION_LEVEL = "CLEAR and identity cross-checked against TrackEval 1.3.0 (SS-003A); Frag_strict lab-defined"
_EPS = np.finfo(float).eps


def _frame_tables(frame: Frame, label: Optional[str]):
    """Ground truth ids/boxes and tracker ids/boxes for one frame, ignore-filtered."""
    gts = [g for g in frame.ground_truth if not g.ignore and (label is None or g.label == label)]
    regions = [g for g in frame.ground_truth if g.ignore]
    preds = [p for p in frame.predictions if label is None or p.label == label]
    for g in gts:
        if g.track_id is None:
            raise ScoringError(f"frame {frame.frame_id}: ground truth without track id")
    for p in preds:
        if p.track_id is None:
            raise ScoringError(f"frame {frame.frame_id}: prediction without track id")
    if len({g.track_id for g in gts}) != len(gts):
        raise ScoringError(f"frame {frame.frame_id}: duplicate ground-truth track id")
    if len({p.track_id for p in preds}) != len(preds):
        raise ScoringError(f"frame {frame.frame_id}: duplicate tracker id")
    # TrackEval MOT preprocessing: one-to-one match over all ground truth in
    # frame order (objects and ignore regions); drop tracker boxes matched
    # to an ignore region.
    if regions and preds:
        everything = [g for g in frame.ground_truth
                      if g.ignore or label is None or g.label == label]
        sim = np.array([[iou(g.box, p.box) for p in preds] for g in everything])
        sim[sim < 0.5 - _EPS] = 0
        rows, cols = linear_sum_assignment(-sim)
        drop = {int(c) for r, c in zip(rows, cols) if sim[r, c] > _EPS and everything[r].ignore}
        preds = [p for k, p in enumerate(preds) if k not in drop]
    return gts, preds


def evaluate_tracking(
    frames: Iterable[Frame], *, label: Optional[str] = None, threshold: float = 0.5
) -> dict:
    frames = [f for f in frames if f.annotated]
    if not frames:
        raise ScoringError("no annotated frames in sequence")
    tables = [_frame_tables(f, label) for f in frames]
    gt_ids = sorted({g.track_id for gts, _ in tables for g in gts})
    trk_ids = sorted({p.track_id for _, ps in tables for p in ps})
    gi = {g: k for k, g in enumerate(gt_ids)}
    ti = {t: k for k, t in enumerate(trk_ids)}

    tp = fn = fp = idsw = 0
    motp_sum = 0.0
    prev_timestep = np.full(len(gt_ids), -1)
    prev_ever = np.full(len(gt_ids), -1)
    gt_count = np.zeros(len(gt_ids), dtype=int)
    gt_matched = np.zeros(len(gt_ids), dtype=int)
    gt_segments = np.zeros(len(gt_ids), dtype=int)
    strict_prev = np.zeros(len(gt_ids), dtype=bool)
    strict_segments = np.zeros(len(gt_ids), dtype=int)
    matches = np.zeros((len(gt_ids), len(trk_ids)), dtype=int)
    trk_count = np.zeros(len(trk_ids), dtype=int)

    for gts, preds in tables:
        g_idx = [gi[g.track_id] for g in gts]
        t_idx = [ti[p.track_id] for p in preds]
        sim = np.array([[iou(g.box, p.box) for p in preds] for g in gts]).reshape(len(gts), len(preds))
        # identity bookkeeping: exact '>=' as in TrackEval Identity
        for a, g in enumerate(g_idx):
            for b, t in enumerate(t_idx):
                if sim[a, b] >= threshold:
                    matches[g, t] += 1
        trk_count[t_idx] += 1
        gt_count[g_idx] += 1
        matched_now = np.zeros(len(gt_ids), dtype=bool)
        if not gts or not preds:
            # TrackEval: count FN/FP and skip, keeping continuity (D3)
            fn += len(gts)
            fp += len(preds)
        else:
            continuity = np.array([[prev_timestep[g] == t for t in t_idx] for g in g_idx]).reshape(sim.shape)
            score = 1000.0 * continuity + sim
            score[sim < threshold - _EPS] = 0
            rows, cols = linear_sum_assignment(-score)
            keep = score[rows, cols] > _EPS
            pairs = list(zip(rows[keep].tolist(), cols[keep].tolist()))
            matched_g = np.array([g_idx[a] for a, _ in pairs], dtype=int)
            matched_t = np.array([t_idx[b] for _, b in pairs], dtype=int)
            for (a, b), g, t in zip(pairs, matched_g, matched_t):
                if prev_ever[g] != -1 and prev_ever[g] != t:
                    idsw += 1
                prev_ever[g] = t
                motp_sum += sim[a, b]
            tp += len(pairs)
            fn += len(gts) - len(pairs)
            fp += len(preds) - len(pairs)
            gt_matched[matched_g] += 1
            matched_now[matched_g] = True
            not_prev = prev_timestep == -1
            prev_timestep[:] = -1
            prev_timestep[matched_g] = matched_t
            gt_segments += np.logical_and(not_prev, prev_timestep != -1)
        strict_segments += np.logical_and(matched_now, ~strict_prev)
        strict_prev = matched_now

    present = gt_count > 0
    ratio = gt_matched[present] / gt_count[present]
    mt = int(np.sum(ratio > 0.8))
    pt = int(np.sum(ratio >= 0.2)) - mt
    ml = int(present.sum()) - mt - pt
    frag = int(np.sum(gt_segments[gt_segments > 0] - 1))
    frag_strict = int(np.sum(strict_segments[strict_segments > 0] - 1))

    idtp = 0
    if gt_ids and trk_ids:
        _, idtp_f = maximise(matches.astype(float))
        idtp = int(round(idtp_f))
    total_gt = int(gt_count.sum())
    total_trk = int(trk_count.sum())
    idfn, idfp = total_gt - idtp, total_trk - idtp
    if idfn < 0 or idfp < 0:
        raise ScoringError("identity counts inconsistent")

    return {
        "label": label,
        "frames": len(frames),
        "gt_tracks": len(gt_ids),
        "tracker_tracks": len(trk_ids),
        "gt_detections": total_gt,
        "tracker_detections": total_trk,
        "clear": {
            "TP": tp, "FN": fn, "FP": fp, "IDSW": idsw, "Frag": frag, "Frag_strict": frag_strict,
            "MT": mt, "PT": pt, "ML": ml,
            "MOTA": (tp - fp - idsw) / max(1, tp + fn),
            "MOTP": motp_sum / tp if tp else None,
        },
        "identity": {
            "IDTP": idtp, "IDFN": idfn, "IDFP": idfp,
            "IDF1": idtp / (idtp + 0.5 * idfp + 0.5 * idfn) if (idtp + idfp + idfn) else None,
            "IDP": idtp / total_trk if total_trk else None,
            "IDR": idtp / total_gt if total_gt else None,
        },
        "validation_level": VALIDATION_LEVEL,
        "no_ground_truth": total_gt == 0,
    }

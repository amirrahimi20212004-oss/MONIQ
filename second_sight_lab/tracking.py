"""Tracking scoring over whole sequences: CLEAR-MOT and identity (IDF1).

Conventions mirror TrackEval (Luiten & Hoffhues, 2020) as documented:

CLEAR (per frame, IoU similarity, threshold 0.5 inclusive)
  score = 1000 * [tracker id == id matched to this GT in the previous frame]
          + IoU,  zeroed where IoU < threshold;
  optimal assignment maximises the total; zero-score pairs are unmatched.
  IDSW: a GT matched to a tracker id different from the last id it was ever
        matched to.
  Frag: per GT, (number of tracked segments - 1); a frame where the GT is
        absent breaks a segment, as in TrackEval.
  MT / PT / ML: tracked ratio > 0.8 / >= 0.2 / otherwise.
  MOTA = (TP - FP - IDSW) / max(1, TP + FN).

Identity (Ristani et al., 2016)
  IDTP is the maximum, over one-to-one maps between GT ids and tracker ids,
  of the number of frames where the mapped pair overlaps with IoU >= 0.5.
  IDF1 = IDTP / (IDTP + 0.5 IDFP + 0.5 IDFN).

Validation status (Phase 0): verified against hand-computed sequences and an
exhaustive brute-force oracle for every assignment. NOT yet cross-checked
against TrackEval or py-motmetrics output (neither is installed); results
carry `validation_level` so they are not cited as reference-equivalent.
Known divergence: under exact score ties, a different but equally optimal
assignment may be chosen than TrackEval's SciPy solver.
"""

from __future__ import annotations

from typing import Iterable, Optional

import numpy as np

from .assignment import maximise
from .errors import ScoringError
from .schema import Frame, iou

VALIDATION_LEVEL = "hand-computed + brute-force oracle; reference cross-check pending"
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
    # Like TrackEval's distractor handling: tracker boxes that match an ignore
    # region (and no real object) are removed before scoring.
    if regions and preds:
        keep = []
        for p in preds:
            best_real = max((iou(p.box, g.box) for g in gts), default=0.0)
            best_ignore = max((iou(p.box, r.box) for r in regions), default=0.0)
            if best_ignore >= 0.5 - _EPS and best_ignore > best_real:
                continue
            keep.append(p)
        preds = keep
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
    matches = np.zeros((len(gt_ids), len(trk_ids)), dtype=int)
    trk_count = np.zeros(len(trk_ids), dtype=int)

    for gts, preds in tables:
        g_idx = [gi[g.track_id] for g in gts]
        t_idx = [ti[p.track_id] for p in preds]
        sim = np.array([[iou(g.box, p.box) for p in preds] for g in gts]).reshape(len(gts), len(preds))
        valid = sim >= threshold - _EPS
        # identity bookkeeping uses every valid overlap
        for a, g in enumerate(g_idx):
            for b, t in enumerate(t_idx):
                if valid[a, b]:
                    matches[g, t] += 1
        trk_count[t_idx] += 1
        # CLEAR assignment
        continuity = np.array([[prev_timestep[g] == t for t in t_idx] for g in g_idx]).reshape(sim.shape)
        score = np.where(valid, 1000.0 * continuity + sim, 0.0)
        pairs, _ = maximise(score)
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
        gt_count[g_idx] += 1
        gt_matched[matched_g] += 1
        not_prev = prev_timestep == -1
        prev_timestep[:] = -1
        prev_timestep[matched_g] = matched_t
        gt_segments += np.logical_and(not_prev, prev_timestep != -1)

    present = gt_count > 0
    ratio = gt_matched[present] / gt_count[present]
    mt = int(np.sum(ratio > 0.8))
    pt = int(np.sum(ratio >= 0.2)) - mt
    ml = int(present.sum()) - mt - pt
    frag = int(np.sum(gt_segments[gt_segments > 0] - 1))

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
            "TP": tp, "FN": fn, "FP": fp, "IDSW": idsw, "Frag": frag,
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

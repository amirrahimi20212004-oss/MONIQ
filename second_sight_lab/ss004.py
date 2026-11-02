"""SS-004 E1: low-confidence tracker input (C1) on the S1 development recordings.

Three layers are kept separate on purpose:

1. Detection evidence: what the detector passes to ByteTrack (post-hoc
   filtered from a verified cache at the configuration's tracker-input
   confidence, max_det 10).
2. Track existence: ByteTrack identities (`ByteTrackReplay`) and, for tracks
   admitted by the policy, V0.3 `TrackMemory` lifecycle and confirmation.
3. Announcement permission: an explicit `AdmissionGate` decides which tracker
   outputs may enter V0.3 memory, and so may ever be announced. V0.3 memory,
   events and speech policy run unchanged on what the gate admits.

Configurations (pre-registered in docs/SS-004-E1.md before any E1 output was
seen; never tuned on these recordings):

A  baseline: tracker input conf > 0.55; every output admitted (all > 0.55).
B  C1 as originally defined: tracker input conf > 0.10. A ByteTrack ID is
   admitted from its first output scoring > 0.55, permanently; weaker outputs
   of an admitted ID then continue it. ID-less outputs need > 0.55.
C  B, plus a temporal-evidence path: an unadmitted ID is admitted when, over
   its last 10 processed frames, it was output in >= 8, >= 80% of those
   outputs agree on one class and their median score is >= 0.35. A
   temporally admitted ID that V0.3 marks LOST (or drops) loses admission
   and must meet the rule again. Strong (> 0.55) admission behaves as in B.

C is a hypothesis. Repeated weak outputs can be one correlated error, so a
stable wrong label is scored as a failure, never as a recovery.

Nothing here touches the live application.
"""

from __future__ import annotations

import json
import os
import resource
import statistics
import sys
import time
from collections import Counter, deque
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from multiprocessing import get_context
from pathlib import Path
from typing import Optional

import numpy as np

from .detcache import ByteTrackReplay, CacheSpec, load_cache, posthoc_filter, save_cache
from .errors import ScoringError
from .manifest import (PROJECT_DIR, RESULTS_DIR, RunDirectory, build_manifest, sha256_file, sha256_json,
                       verify_run)
from .registry import require_registered
from .splits import DEVELOPMENT, AccessLog

STRONG = 0.55
MAX_DET = 10
IMGSZ = 640
MATCH_IOU = 0.3  # the S1 annotations are coarse (+/-3% of frame): IoU >= 0.3 only
DRIFT_IOU = 0.1
KEYFRAME_TOLERANCE = 15  # frames: announcement verified against a keyframe this close
OBJECT_LABEL = "cell phone"
TEMPORAL_RULE = {"window": 10, "min_matched": 8, "min_class_agreement": 0.8, "min_median_score": 0.35}

CONFIGS = {
    "A": {"tracker_input_conf": 0.55, "admission": "baseline"},
    "B": {"tracker_input_conf": 0.10, "admission": "strong"},
    "C": {"tracker_input_conf": 0.10, "admission": "strong_or_temporal"},
}
TRACKER_CONFS = (0.55, 0.10)

# SS-004 E2 (pre-registered in docs/SS-004-E2.md before this code existed).
MIN_STRONG = 3
EVIDENCE_WINDOW_S = 1.0
JUMP_IOU = 0.1  # V0.3 TemporalConfig.identity_jump_iou
EPOCH_STRIDE = 1_000_000
E2_CONFIGS = {
    "Bp": {"tracker_input_conf": 0.10, "admission": "strong_evidence", "min_strong": MIN_STRONG,
           "evidence_window_s": EVIDENCE_WINDOW_S, "jump_iou": JUMP_IOU, "weak_outputs": "carry established class"},
}
ALL_CONFIGS = {**CONFIGS, **E2_CONFIGS}

REC_DIR = PROJECT_DIR / "recordings" / "S1"
SS002 = PROJECT_DIR / "logs" / "ss002"
RECORDINGS = {
    "S1-rep1-20261101-210124": {
        "ground_truth": SS002 / "S1-modified-rep1" / "ground_truth_keyframes.json", "kind": "keyframes",
        "basis": "approximate annotation: assistant by eye on 640x360 thumbnails, +/-3% of frame, "
                 "29 keyframes 60 frames apart; not independent",
        "protocol": "modified S1: camera not fixed, arm in view 30-52 s, toilet roll moved early"},
    "S1-rep2-20261101-214439": {
        "ground_truth": SS002 / "S1-rep2-20261101-214439" / "ground_truth_keyframes.json", "kind": "keyframes",
        "basis": "approximate annotation: assistant by eye on 640x360 thumbnails before viewing detections, "
                 "+/-3% of frame, 29 keyframes; not independent",
        "protocol": "camera moved in 41% of frames; patterned bedding; phone screen lit at times"},
    "S1-rep3-20261101-224953": {
        "ground_truth": SS002 / "S1-rep3-20261101-224953" / "phone_boxes_auto.json", "kind": "per_frame",
        "basis": "automatic segmentation of the phone in every frame, checked visually on montages; "
                 "not independent of the analyst",
        "protocol": "near-baseline: phone screen off, camera drifting slowly; NEGATIVE CONTROL "
                    "(phone's best cell-phone score 0.08 < 0.10)"},
}


# ------------------------------------------------------------------ geometry
def iou(a, b) -> float:
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


# ---------------------------------------------------------- admission policy
@dataclass
class TrackEvidence:
    track_id: int
    first_frame: int
    window: deque
    observations: list = field(default_factory=list)  # (frame, cls, score)
    max_by_class: dict = field(default_factory=dict)
    status: Optional[str] = None  # baseline | strong | temporal
    first_admitted_frame: Optional[int] = None
    admissions: list = field(default_factory=list)  # (frame, path, evidence)
    revocations: list = field(default_factory=list)  # frames


def temporal_rule(window) -> tuple[bool, dict]:
    matched = [o for o in window if o is not None]
    stats = {"matched": len(matched), "window": len(window)}
    if len(matched) < TEMPORAL_RULE["min_matched"]:
        return False, stats
    cls, count = Counter(c for c, _ in matched).most_common(1)[0]
    share = count / len(matched)
    median = float(statistics.median(s for _, s in matched))
    stats.update(modal_class=int(cls), class_agreement=round(share, 4), median_score=round(median, 4))
    ok = share >= TEMPORAL_RULE["min_class_agreement"] and median >= TEMPORAL_RULE["min_median_score"]
    return ok, stats


class AdmissionGate:
    """Decides which tracker outputs may enter V0.3 memory (and so be announced)."""

    def __init__(self, policy: str) -> None:
        if policy not in ("baseline", "strong", "strong_or_temporal"):
            raise ScoringError(f"unknown admission policy {policy!r}")
        self.policy = policy
        self.tracks: dict[int, TrackEvidence] = {}

    def filter(self, frame: int, outputs: list[tuple]) -> tuple[list[tuple], list[bool]]:
        """outputs: (cls, score, box, tracker_id or None) -> (admitted outputs, admitted flags)."""
        present = {o[3]: o for o in outputs if o[3] is not None}
        for tid, evidence in self.tracks.items():
            if tid not in present:
                evidence.window.append(None)
        flags = []
        for cls, score, _box, tid in outputs:
            if self.policy == "baseline" and not score > STRONG:
                raise ScoringError(f"baseline received a tracker output at {score} <= {STRONG}")
            if tid is None:
                flags.append(self.policy == "baseline" or score > STRONG)
                continue
            ev = self.tracks.get(tid)
            if ev is None:
                ev = self.tracks[tid] = TrackEvidence(tid, frame, deque(maxlen=TEMPORAL_RULE["window"]))
            ev.window.append((cls, score))
            ev.observations.append((frame, cls, score))
            ev.max_by_class[cls] = max(score, ev.max_by_class.get(cls, 0.0))
            if self.policy == "baseline":
                self._admit(ev, frame, "baseline", {"score": score})
            elif score > STRONG and ev.status != "strong":
                self._admit(ev, frame, "strong", {"score": round(score, 4), "cls": cls})
            elif self.policy == "strong_or_temporal" and ev.status is None:
                ok, stats = temporal_rule(ev.window)
                if ok:
                    self._admit(ev, frame, "temporal", stats)
            flags.append(ev.status is not None)
        return [o for o, f in zip(outputs, flags) if f], flags

    def _admit(self, ev: TrackEvidence, frame: int, path: str, evidence: dict) -> None:
        if ev.status == path:
            return
        ev.status = path
        if ev.first_admitted_frame is None:
            ev.first_admitted_frame = frame
        ev.admissions.append((frame, path, evidence))

    def permit(self, event, memory, frame: int, now: float) -> bool:
        """E1 policies have no speech-permission layer."""
        return True

    def after_update(self, frame: int, memory) -> None:
        """Temporal admission does not survive V0.3 LOST (pre-registered rule)."""
        if self.policy != "strong_or_temporal":
            return
        from second_sight_core import TrackState

        for tid, ev in self.tracks.items():
            if ev.status != "temporal":
                continue
            record = memory.records.get(f"bt:{tid}")
            if record is None or record.state in (TrackState.LOST, TrackState.EXPIRED):
                ev.status = None
                ev.revocations.append(frame)


@dataclass
class EpochEvidence(TrackEvidence):
    """One unbroken stretch of a ByteTrack ID (B′). `track_id` is the memory tracker ID."""
    bytetrack_id: int = 0
    epoch: int = 0
    established: Optional[int] = None
    class_changes: list = field(default_factory=list)  # (frame, old, new)
    ended: Optional[int] = None  # frame of the jump that closed this epoch


class StrongEvidenceGate:
    """B′ (pre-registered in docs/SS-004-E2.md, section 3).

    Track existence: an epoch of a ByteTrack ID enters V0.3 memory once one
    class has MIN_STRONG outputs > STRONG within EVIDENCE_WINDOW_S; afterwards
    weak outputs carry location only (they enter memory under the established
    class). A box jump (IoU < JUMP_IOU with the ID's previous output) starts a
    new epoch under a fresh memory ID, with no evidence.

    Speech permission: APPEARED / STARTED_MOVING for label L reaches the speech
    policy only with MIN_STRONG observations of L > STRONG on that record
    within the window. Withheld events are logged, never retried.
    """

    policy = "strong_evidence"

    def __init__(self, names: dict) -> None:
        self.names = names
        self.tracks: dict[int, EpochEvidence] = {}  # memory tracker ID -> epoch
        self.current: dict[int, EpochEvidence] = {}  # ByteTrack ID -> open epoch
        self.last_box: dict[int, tuple] = {}
        self.epochs: Counter = Counter()
        self.times: dict[int, float] = {}
        self.routing: list = []  # per output of the last frame: (memory ID, memory class) or None
        self.breaks: list = []  # (frame, bytetrack ID, closed memory ID, IoU)
        self.decisions: list = []  # speech-permission decisions

    def _strong(self, ev: EpochEvidence, cls: int, now: float) -> list:
        return [(f, s) for f, c, s in ev.observations
                if c == cls and s > STRONG and self.times[f] >= now - EVIDENCE_WINDOW_S]

    def filter(self, frame: int, outputs: list[tuple], now: float) -> tuple[list[tuple], list[bool]]:
        self.times[frame] = now
        admitted, flags, self.routing = [], [], []
        for cls, score, box, tid in outputs:
            if tid is None:
                ok = score > STRONG
                flags.append(ok)
                self.routing.append((None, cls) if ok else None)
                if ok:
                    admitted.append((cls, score, box, None))
                continue
            ev = self.current.get(tid)
            if ev is not None:
                overlap = iou(box, self.last_box[tid])
                if overlap < JUMP_IOU:
                    ev.ended = frame
                    self.breaks.append((frame, tid, ev.track_id, round(overlap, 4)))
                    ev = None
            if ev is None:
                k = self.epochs[tid]
                self.epochs[tid] += 1
                memory_id = tid + EPOCH_STRIDE * k
                ev = self.current[tid] = self.tracks[memory_id] = EpochEvidence(
                    memory_id, frame, deque(), bytetrack_id=tid, epoch=k)
            self.last_box[tid] = box
            ev.observations.append((frame, cls, score))
            ev.max_by_class[cls] = max(score, ev.max_by_class.get(cls, 0.0))
            if score > STRONG:
                support = self._strong(ev, cls, now)
                if len(support) >= MIN_STRONG:
                    if ev.status is None:
                        ev.status = "strong3"
                        ev.first_admitted_frame = frame
                        ev.admissions.append((frame, "strong3", {"cls": cls, "support": support}))
                        ev.established = cls
                    elif ev.established != cls:
                        ev.class_changes.append((frame, ev.established, cls))
                        ev.established = cls
            if ev.status is None:
                flags.append(False)
                self.routing.append(None)
                continue
            memory_cls = cls if score > STRONG else ev.established
            flags.append(True)
            self.routing.append((ev.track_id, memory_cls))
            admitted.append((memory_cls, score, box, ev.track_id))
        return admitted, flags

    def permit(self, event, memory, frame: int, now: float) -> bool:
        from second_sight_core import EventType

        if event.type not in (EventType.APPEARED, EventType.STARTED_MOVING):
            return True
        support = self.support(event.track_id, event.label, memory, now)
        ok = len(support) >= MIN_STRONG
        self.decisions.append({"frame": frame, "t": round(now, 4), "event": event.type.value,
                               "track_id": event.track_id, "label": event.label, "permitted": ok,
                               "support": [[f, round(s, 4)] for f, s in sorted(support.items())]})
        return ok

    def support(self, track_id: str, label: str, memory, now: float) -> dict:
        """Distinct frames with an observation of `label` > STRONG on this record in the window."""
        out = {}
        if track_id.startswith("bt:"):
            ev = self.tracks.get(int(track_id[3:]))
            if ev is not None:
                for f, c, s in ev.observations:
                    if str(self.names[c]) == label and s > STRONG and self.times[f] >= now - EVIDENCE_WINDOW_S:
                        out[f] = s
        record = memory.records.get(track_id)
        if record is not None:  # ID-less or adopted observations (all > STRONG on entry)
            for o in record.history:
                if o.label == label and o.confidence > STRONG and o.timestamp >= now - EVIDENCE_WINDOW_S:
                    out.setdefault(o.frame_index, o.confidence)
        return out

    def after_update(self, frame: int, memory) -> None:
        return None


# --------------------------------------------------------------- ground truth
def load_ground_truth(name: str, width: int, height: int) -> dict:
    spec = RECORDINGS[name]
    data = json.loads(Path(spec["ground_truth"]).read_text())
    frames: dict[int, Optional[tuple]] = {}
    if spec["kind"] == "keyframes":
        for frame, _code, box in data["keyframes"]:
            frames[int(frame)] = None if box is None else (
                box[0] * width / 100, box[1] * height / 100, box[2] * width / 100, box[3] * height / 100)
    else:
        frames = {i: (None if b is None else tuple(float(v) for v in b)) for i, b in enumerate(data)}
    return {"kind": spec["kind"], "basis": spec["basis"], "object": OBJECT_LABEL, "frames": frames,
            "sha256": sha256_file(Path(spec["ground_truth"]))}


# ----------------------------------------------------------------- one config
def run_config(config_name: str, cached_frames: list[np.ndarray], timestamps: list[float],
               shape: tuple[int, int], names: dict, gt: Optional[dict], permission=None) -> dict:
    """Fresh tracker, gate, memory, events and speech policy; identical inputs.

    `permission` (SS-005 E3) replaces only the speech-permission step; detection,
    tracking, memory and events are untouched. None keeps the configuration's own gate.
    """
    permit = permission.permit if permission is not None else None
    from second_sight_core import EventDetector, RawDetection, SpeechPolicy, TemporalConfig, TrackMemory, TrackState

    spec = ALL_CONFIGS[config_name]
    conf = spec["tracker_input_conf"]
    height, width = shape
    replay = ByteTrackReplay()
    gate = (StrongEvidenceGate(names) if spec["admission"] == "strong_evidence"
            else AdmissionGate(spec["admission"]))
    routed = isinstance(gate, StrongEvidenceGate)
    temporal = TemporalConfig()
    memory, detector, speech = TrackMemory(temporal), EventDetector(temporal), SpeechPolicy()
    gt_frames = (gt or {}).get("frames", {})
    frames, announcements, timing = [], [], {"tracker_ms": [], "gate_ms": [], "core_ms": []}
    inputs = {"total": 0, "gt_0.55": 0, "0.25-0.55": 0, "0.10-0.25": 0, "frames_at_cap": 0, "inexact": 0}
    first_output: dict[int, int] = {}
    for index, cached in enumerate(cached_frames):
        now = timestamps[index]
        rows, exact, _reasons = posthoc_filter(cached, CacheSpec(), live_conf=conf, live_max_det=MAX_DET)
        inputs["inexact"] += not exact
        scores = rows[:, 4]
        inputs["total"] += len(rows)
        inputs["gt_0.55"] += int((scores > 0.55).sum())
        inputs["0.25-0.55"] += int(((scores > 0.25) & (scores <= 0.55)).sum())
        inputs["0.10-0.25"] += int((scores <= 0.25).sum())
        inputs["frames_at_cap"] += len(rows) == MAX_DET
        t0 = time.perf_counter()
        outputs = replay.step(rows, shape)
        t1 = time.perf_counter()
        admitted, flags = gate.filter(index, outputs, now) if routed else gate.filter(index, outputs)
        t2 = time.perf_counter()
        detections = [RawDetection(str(names[c]), s, box, tid) for c, s, box, tid in admitted]
        result = memory.update(detections, now, index, width, height)
        events = detector.process(memory, result)
        requests = [speech.consider(e) if (permit or gate.permit)(e, memory, index, now) else None for e in events]
        t3 = time.perf_counter()
        gate.after_update(index, memory)
        timing["tracker_ms"].append((t1 - t0) * 1000)
        timing["gate_ms"].append((t2 - t1) * 1000)
        timing["core_ms"].append((t3 - t2) * 1000)
        for k, (_c, _s, _b, tid) in enumerate(outputs):
            if routed:
                tid = None if gate.routing[k] is None else gate.routing[k][0]
                tid = tid if tid is not None else _raw_memory_id(gate, outputs[k][3])
            if tid is not None:
                first_output.setdefault(tid, index)

        observed = [{"id": r.track_id, "state": r.state.value, "label": r.label,
                     "bbox": [round(v, 1) for v in r.last_observation.bbox],
                     "conf": round(r.last_observation.confidence, 4)}
                    for r in memory.records.values() if r.observed_in_frame(index)]
        logged = [[tid, str(names[c]), round(s, 4), [round(v, 1) for v in box], bool(f)]
                  for (c, s, box, tid), f in zip(outputs, flags)]
        if routed:  # memory ID first (so traces match records), then ByteTrack ID and memory label
            for k, entry in enumerate(logged):
                raw = entry[0]
                entry[0] = gate.routing[k][0] if gate.routing[k] else _raw_memory_id(gate, raw)
                entry += [raw, str(names[gate.routing[k][1]]) if gate.routing[k] else None]
        log = {"frame": index, "t": round(now, 4), "inputs": len(rows),
               "outputs": logged,
               "records": observed,
               "events": [[e.type.value, e.track_id, e.label] for e in events]}
        if index in gt_frames and gt_frames[index] is not None:
            g = gt_frames[index]
            log["gt_input_hit"] = bool(any(iou(tuple(map(float, r[:4])), g) >= MATCH_IOU for r in rows))
        frames.append(log)
        for event, request in zip(events, requests):
            if request is None:
                continue
            announcements.append(_trace_announcement(config_name, index, now, event, request, memory, gate,
                                                     first_output, timestamps, names))
    tracks = {str(t): {"first_frame": e.first_frame, "outputs": len(e.observations),
                       "max_by_class": {str(names[c]): round(s, 4) for c, s in e.max_by_class.items()},
                       "admissions": [[f, p, ev] for f, p, ev in e.admissions],
                       "revocations": e.revocations}
              for t, e in gate.tracks.items()}
    result = {"config": config_name, "spec": spec, "frames": frames, "announcements": announcements,
              "inputs": inputs, "timing": timing, "tracks": tracks}
    if routed:
        for t, e in gate.tracks.items():
            tracks[str(t)].update(bytetrack_id=e.bytetrack_id, epoch=e.epoch, ended=e.ended,
                                  established=None if e.established is None else str(names[e.established]),
                                  class_changes=[[f, str(names[a]), str(names[b])] for f, a, b in e.class_changes])
        result["epoch_breaks"] = gate.breaks
        result["speech_decisions"] = gate.decisions
    return result


def _raw_memory_id(gate, tid):
    """Memory ID of an unadmitted output: its ByteTrack ID's open epoch (for logs only)."""
    if tid is None:
        return None
    ev = gate.current.get(tid)
    return ev.track_id if ev is not None else tid


def _trace_announcement(config_name, index, now, event, request, memory, gate, first_output, timestamps, names):
    record = memory.records.get(request.track_id)
    trace = {"config": config_name, "frame": index, "t": round(now, 4), "track_id": request.track_id,
             "message": request.message, "kind": request.kind, "label": event.label, "region": request.region,
             "bbox": [round(v, 1) for v in record.last_observation.bbox] if record else None,
             "memory_history": [[o.frame_index, o.label, round(o.confidence, 4)] for o in record.history][-12:]
             if record else []}
    tid = int(request.track_id[3:]) if request.track_id.startswith("bt:") else None
    ev = gate.tracks.get(tid) if tid is not None else None
    if ev is not None:
        label_scores = [s for _f, c, s in ev.observations if str(names[c]) == event.label]
        trace.update(
            tracker_id=tid, first_tracker_output_frame=first_output.get(tid),
            delay_from_first_output_s=round(now - timestamps[first_output[tid]], 4),
            admissions=[[f, p, e] for f, p, e in ev.admissions], revocations=list(ev.revocations),
            tracker_observations=[[f, str(names[c]), round(s, 4)] for f, c, s in ev.observations][-12:],
            label_max_score=round(max(label_scores), 4) if label_scores else None,
            label_strong_support=bool(label_scores and max(label_scores) > STRONG))
    else:  # an untracked (fallback) record: every admitted observation was > 0.55
        label_scores = [o.confidence for o in record.history if o.label == event.label] if record else []
        trace.update(tracker_id=None, admissions=[], label_max_score=max(label_scores) if label_scores else None,
                     label_strong_support=bool(label_scores and max(label_scores) > STRONG))
    if isinstance(gate, StrongEvidenceGate):
        decision = next(d for d in reversed(gate.decisions)
                        if d["frame"] == index and d["track_id"] == request.track_id and d["label"] == event.label)
        trace.update(speech_permission=decision,
                     bytetrack_id=ev.bytetrack_id if ev is not None else None,
                     epoch=ev.epoch if ev is not None else None)
    return trace


# --------------------------------------------------------------------- scoring
def score_object(run: dict, gt: dict) -> dict:
    """Annotated-object metrics for one config on one recording."""
    frames = run["frames"]
    gtf = gt["frames"]
    annotated = sorted(f for f in gtf if f < len(frames))
    visible = [f for f in annotated if gtf[f] is not None]
    attribution = Counter()
    covered, covered_label, duplicates = 0, 0, 0
    sequence, object_records = [], set()
    for f in visible:
        g = gtf[f]
        log = frames[f]
        hits = [(iou(r["bbox"], g), r) for r in log["records"]]
        hits = [h for h in hits if h[0] >= MATCH_IOU]
        for _, r in hits:
            object_records.add(r["id"])
        active = sorted([h for h in hits if h[1]["state"] == "active"], key=lambda h: -h[0])
        if active:
            covered += 1
            covered_label += active[0][1]["label"] == gt["object"]
            duplicates += len(active) > 1
            sequence.append(active[0][1]["id"])
            attribution["covered"] += 1
            continue
        outputs = [o for o in log["outputs"] if iou(o[3], g) >= MATCH_IOU]
        if not log.get("gt_input_hit"):
            attribution["detection: no tracker-input box on object"] += 1
        elif not outputs:
            attribution["tracker: input box but no tracker output"] += 1
        elif not any(o[4] for o in outputs):
            attribution["admission policy: output not admitted"] += 1
        else:
            attribution["memory: admitted but not confirmed (tentative)"] += 1
    switches = sum(1 for a, b in zip(sequence, sequence[1:]) if a != b)
    # A record that covered the object and later, at an annotated visible frame, sits elsewhere.
    drift = Counter()
    seen_on_object = set()
    for f in visible:
        g = gtf[f]
        for r in frames[f]["records"]:
            overlap = iou(r["bbox"], g)
            if overlap >= MATCH_IOU:
                seen_on_object.add(r["id"])
            elif overlap < DRIFT_IOU and r["id"] in seen_on_object:
                drift[r["id"]] += 1
    lost_on_object = reappeared_on_object = false_lost = 0
    for log in frames:
        for kind, track_id, _label in log["events"]:
            if track_id not in object_records:
                continue
            if kind == "lost":
                lost_on_object += 1
                g = gtf.get(log["frame"])
                if gt["kind"] == "per_frame" and g is not None:
                    false_lost += 1
            elif kind == "reappeared":
                reappeared_on_object += 1
    labels = Counter()
    for f in visible:
        for r in frames[f]["records"]:
            if iou(r["bbox"], gtf[f]) >= MATCH_IOU and r["state"] == "active":
                labels[r["label"]] += 1
    n = len(visible)
    return {
        "annotated_frames": len(annotated), "visible_frames": n, "ground_truth_basis": gt["basis"],
        "confirmed_coverage": round(covered / n, 4) if n else None,
        "correct_label_coverage": round(covered_label / n, 4) if n else None,
        "labels_on_object_frames": dict(labels.most_common()),
        "miss_attribution": dict(attribution),
        "distinct_records_on_object": len(object_records),
        "identity_switches": switches,
        "identity_switch_basis": "consecutive covered annotated frames" + (
            " (keyframes 60 frames apart: coarse)" if gt["kind"] == "keyframes" else ""),
        "duplicate_frames": duplicates,
        "records_drifting_off_object": len(drift), "drift_frames": sum(drift.values()),
        "lost_events_on_object_records": lost_on_object,
        "reappeared_events_on_object_records": reappeared_on_object,
        "false_lost_while_annotated_visible": false_lost if gt["kind"] == "per_frame" else None,
    }


def verify_announcements(run: dict, gt: Optional[dict]) -> list[dict]:
    out = []
    for a in run["announcements"]:
        a = dict(a)
        a["on_annotated_object"], a["verification_basis"] = None, "no annotation near this frame"
        if gt is not None and a["bbox"] is not None:
            frames = gt["frames"]
            if gt["kind"] == "per_frame":
                near = a["frame"] if a["frame"] in frames else None
            else:
                near = min(frames, key=lambda f: abs(f - a["frame"]))
                near = near if abs(near - a["frame"]) <= KEYFRAME_TOLERANCE else None
            if near is not None:
                box = frames[near]
                overlap = iou(a["bbox"], box) if box is not None else 0.0
                a["on_annotated_object"] = overlap >= MATCH_IOU
                a["object_iou"] = round(overlap, 3)
                a["verification_basis"] = f"annotation at frame {near} ({gt['kind']})"
        if a["on_annotated_object"]:
            a["verdict"] = "correct label" if a["label"] == gt["object"] else "WRONG LABEL on annotated object"
        elif a["on_annotated_object"] is False:
            a["verdict"] = "not on the annotated object: unverifiable (no annotation for other objects)"
        else:
            a["verdict"] = "unverifiable"
        out.append(a)
    return out


def class_flips(run: dict) -> int:
    last, flips = {}, 0
    for log in run["frames"]:
        for r in log["records"]:
            if r["state"] != "active":
                continue
            if r["id"] in last and last[r["id"]] != r["label"]:
                flips += 1
            last[r["id"]] = r["label"]
    return flips


def summarise_run(run: dict, gt: Optional[dict], duration_s: float) -> dict:
    events = Counter(e[0] for log in run["frames"] for e in log["events"])
    records = {}
    for log in run["frames"]:
        for r in log["records"]:
            records.setdefault(r["id"], set()).add(r["state"])
    confirmed = [rid for rid, states in records.items() if "active" in states]
    tracker_ids = {o[0] for log in run["frames"] for o in log["outputs"] if o[0] is not None}
    admitted_ids = {int(t) for t, e in run["tracks"].items() if e["admissions"]}
    announcements = verify_announcements(run, gt)
    timing = run["timing"]

    def ms(values):
        return {"median": round(statistics.median(values), 3),
                "p95": round(float(np.percentile(values, 95)), 3)} if values else None

    summary = {
        "detections_entering_tracker": run["inputs"],
        "tracker_ids": len(tracker_ids), "tracker_ids_admitted": len(admitted_ids & tracker_ids),
        "admission_paths": dict(Counter(a[1] for e in run["tracks"].values() for a in e["admissions"])),
        "temporal_revocations": sum(len(e["revocations"]) for e in run["tracks"].values()),
        "memory_records": len(records), "confirmed_records": len(confirmed),
        "events": dict(sorted(events.items())),
        "class_flips_on_confirmed_records": class_flips(run),
        "announcements": len(announcements),
        "announcement_labels": dict(Counter(a["label"] for a in announcements)),
        "announcements_without_strong_label_support": sum(not a.get("label_strong_support") for a in announcements),
        "announcements_per_minute": round(len(announcements) / (duration_s / 60), 3) if duration_s else None,
        "timing_ms": {k: ms(v) for k, v in timing.items()},
    }
    if gt is not None:
        obj = score_object(run, gt)
        verdicts = Counter(a["verdict"] for a in announcements)
        correct = [a for a in announcements if a["verdict"] == "correct label"]
        obj["announcement_verdicts"] = dict(verdicts)
        obj["first_correct_announcement_s"] = correct[0]["t"] if correct else None
        obj["wrong_label_announcements_on_object"] = verdicts.get("WRONG LABEL on annotated object", 0)
        summary["object"] = obj
        unverified = [rid for rid in confirmed if rid not in _object_ids(run, gt)]
        summary["confirmed_records_not_on_annotated_object"] = len(unverified)
    return summary, announcements


def _object_ids(run, gt):
    ids = set()
    for f, g in gt["frames"].items():
        if g is None or f >= len(run["frames"]):
            continue
        for r in run["frames"][f]["records"]:
            if iou(r["bbox"], g) >= MATCH_IOU:
                ids.add(r["id"])
    return ids


GUARDS = (
    ("G1", "wrong-label announcements on the annotated object", lambda s: s.get("object", {}).get(
        "wrong_label_announcements_on_object"), "any increase over A"),
    ("G1b", "announcements whose label never scored > 0.55 on that track", lambda s: s[
        "announcements_without_strong_label_support"], "any increase over A"),
    ("G2", "identity switches on the annotated object", lambda s: s.get("object", {}).get("identity_switches"),
     "any increase over A"),
    ("G3", "LOST events on records covering the annotated object", lambda s: s.get("object", {}).get(
        "lost_events_on_object_records"), "any increase over A"),
    ("G4", "confirmed records not on the annotated object (unverified extra tracks)", lambda s: s.get(
        "confirmed_records_not_on_annotated_object"), "> 25% increase over A: needs visual check"),
    ("G5", "class flips on confirmed records", lambda s: s["class_flips_on_confirmed_records"],
     "any increase over A"),
    ("G-dup", "frames with two confirmed records on the annotated object", lambda s: s.get("object", {}).get(
        "duplicate_frames"), "any increase over A"),
    ("G-drift", "records that drifted off the annotated object", lambda s: s.get("object", {}).get(
        "records_drifting_off_object"), "any increase over A"),
)


def evaluate_guards(summaries: dict, configs: tuple = ("B", "C")) -> list[dict]:
    out = []
    base = summaries["A"]
    for config in configs:
        s = summaries[config]
        for gid, name, get, rule in GUARDS:
            a, x = get(base), get(s)
            if a is None or x is None:
                continue
            if gid == "G4":
                failed = x > a * 1.25 if a else x > 0
            else:
                failed = x > a
            out.append({"guard": gid, "config": config, "metric": name, "A": a, config: x, "rule": rule,
                        "failed": bool(failed)})
    return out


# ---------------------------------------------------------------- cache stage
def _track_rows(result) -> list[tuple]:
    rows = []
    for box in result.boxes:
        tid = int(box.id[0]) if box.id is not None else None
        rows.append((int(box.cls[0]), float(box.conf[0]), tuple(float(v) for v in box.xyxy[0]), tid))
    return rows


def stage_cache(results_dir: Path = RESULTS_DIR, limit: Optional[int] = None) -> Path:
    """Cache detections once per recording and check them against direct inference at
    both tracker-input confidences (model.track exactly as V0.3 calls it)."""
    from second_sight_v03 import VideoSource
    from ultralytics import YOLO

    require_registered("second_sight_recordings")
    model_path = PROJECT_DIR / "yolo11n.pt"
    spec = CacheSpec()
    config = {"stage": "ss004-cache", "recordings": list(RECORDINGS), "cache": asdict(spec),
              "tracker_input_confs": list(TRACKER_CONFS), "max_det": MAX_DET, "imgsz": IMGSZ, "limit": limit,
              "decode": "second_sight_v03.VideoSource (cv2.VideoCapture, sidecar timestamps)"}
    started = datetime.now(timezone.utc).isoformat()
    run = RunDirectory("ss004-cache", config, results_dir)
    access = [AccessLog(Path(results_dir) / "access_log.jsonl").request(
        dataset="second_sight_recordings", split=DEVELOPMENT, purpose="development_report", run_id=run.run_id,
        reason="SS-004 E1: detection cache and direct-inference equivalence on S1 rep1-rep3")]
    cache_dir = PROJECT_DIR / "lab_cache" / "ss004" / run.run_id
    summary, datasets = {}, []
    for name in RECORDINGS:
        video = REC_DIR / f"{name}.mp4"
        source = VideoSource(video)
        cache_model = YOLO(str(model_path))
        live = {c: YOLO(str(model_path)) for c in TRACKER_CONFS}
        replay = {c: ByteTrackReplay() for c in TRACKER_CONFS}
        cached_frames, timestamps = [], []
        stats = {c: {"frames": 0, "detector_exact": 0, "pipeline_exact": 0, "posthoc_provably_exact": 0,
                     "track_call_ms": [], "first_mismatches": []} for c in TRACKER_CONFS}
        shape = None
        try:
            while limit is None or len(cached_frames) < limit:
                ok, frame, now = source.read()
                if not ok or frame is None:
                    break
                shape = frame.shape[:2]
                cached = cache_model.predict(frame, verbose=False, conf=spec.conf_floor, imgsz=IMGSZ,
                                             max_det=spec.max_det)[0].boxes.data.cpu().numpy()
                cached_frames.append(cached)
                timestamps.append(now)
                for c in TRACKER_CONFS:
                    t0 = time.perf_counter()
                    result = live[c].track(frame, persist=True, verbose=False, conf=c, tracker="bytetrack.yaml",
                                           imgsz=IMGSZ, max_det=MAX_DET)[0]
                    stats[c]["track_call_ms"].append((time.perf_counter() - t0) * 1000)
                    live_rows = _track_rows(result)
                    rows, exact, reasons = posthoc_filter(cached, spec, live_conf=c, live_max_det=MAX_DET)
                    direct = cache_model.predict(frame, verbose=False, conf=c, imgsz=IMGSZ,
                                                 max_det=MAX_DET)[0].boxes.data.cpu().numpy()
                    replayed = replay[c].step(rows, shape)
                    det_same = direct.shape == rows.shape and np.array_equal(direct, rows)
                    pipe_same = live_rows == replayed
                    s = stats[c]
                    s["frames"] += 1
                    s["detector_exact"] += det_same
                    s["pipeline_exact"] += pipe_same
                    s["posthoc_provably_exact"] += exact
                    if (not det_same or not pipe_same) and len(s["first_mismatches"]) < 5:
                        s["first_mismatches"].append({"frame": len(cached_frames) - 1, "detector_same": det_same,
                                                      "pipeline_same": pipe_same, "reasons": reasons})
        finally:
            source.release()
        path = cache_dir / f"{name}.npz"
        save_cache(path, cached_frames, {"recording": name, "spec": asdict(spec)})
        for c in TRACKER_CONFS:
            s = stats[c]
            calls = s.pop("track_call_ms")
            s["track_call_ms"] = {"median": round(statistics.median(calls), 3),
                                  "p95": round(float(np.percentile(calls, 95)), 3), "n": len(calls)}
            s["equivalent"] = s["frames"] > 0 and s["detector_exact"] == s["frames"] == s["pipeline_exact"]
        summary[name] = {"frames": len(cached_frames), "shape": list(shape), "timestamps": timestamps,
                         "timestamp_source": source.timestamp_source,
                         "names": {int(k): v for k, v in cache_model.names.items()},
                         "cache": {"path": str(path), "sha256": sha256_file(path)},
                         "tracker_config": replay[TRACKER_CONFS[0]].config,
                         "equivalence": {str(c): stats[c] for c in TRACKER_CONFS}}
        datasets.append({"name": "second_sight_recordings", "file": video.name, "file_sha256": sha256_file(video),
                         "timestamps_sha256": sha256_file(video.with_name(f"{name}.timestamps.csv"))})
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1 if sys.platform == "darwin" else 1024) / 2**20
    run.write_json("cache.json", {"recordings": summary, "process_peak_rss_mb": round(peak, 1),
                                  "note": "peak RSS covers four model instances in one process"})
    lines = ["# SS-004 E1 detection cache and direct-inference equivalence", ""]
    for name, rec in summary.items():
        for c, s in rec["equivalence"].items():
            lines.append(f"- {name} @ conf {c}: frames {s['frames']}, detector exact {s['detector_exact']}, "
                         f"tracker pipeline exact {s['pipeline_exact']} -> "
                         f"**{'EXACT' if s['equivalent'] else 'NOT EQUIVALENT (invalid)'}**; "
                         f"model.track median {s['track_call_ms']['median']} ms")
    run.write_text("report.md", "\n".join(lines) + "\n")
    manifest = build_manifest(
        experiment="ss004-cache", config=config, datasets=datasets, seeds=[],
        model={"path": model_path.name, "sha256": sha256_file(model_path)},
        tracker={"yaml": "bytetrack.yaml", "config": summary[next(iter(summary))]["tracker_config"]},
        thresholds={"tracker_input_confs": list(TRACKER_CONFS), "max_det": MAX_DET,
                    "cache_conf_floor": spec.conf_floor, "cache_max_det": spec.max_det},
        preprocessing={"imgsz": IMGSZ, "decode": config["decode"], "device": "cpu (default)"},
        split_access=access, started=started, finished=datetime.now(timezone.utc).isoformat())
    run.finalise(manifest)
    return run.path


# ------------------------------------------------------------------- E1 stage
def run_config_job(job: dict) -> dict:
    """Runs in a fresh spawned process: no state shared between configurations."""
    frames = load_cache(Path(job["cache_path"]))
    names = {int(k): v for k, v in job["names"].items()}
    gt = None
    if job["gt"] is not None:
        gt = dict(job["gt"])
        gt["frames"] = {int(k): (tuple(v) if v is not None else None) for k, v in gt["frames"].items()}
    started = time.perf_counter()
    result = run_config(job["config"], frames, job["timestamps"], tuple(job["shape"]), names, gt)
    result["wall_s"] = round(time.perf_counter() - started, 3)
    result["process_peak_rss_mb"] = round(
        resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1 if sys.platform == "darwin" else 1024) / 2**20, 1)
    result["pid"] = os.getpid()
    return result


def canonical(result: dict) -> str:
    """Hash of everything except timing, memory and process identity."""
    keep = {k: v for k, v in result.items() if k not in ("timing", "wall_s", "process_peak_rss_mb", "pid")}
    return sha256_json(keep)


def stage_e1(cache_run: Path, results_dir: Path = RESULTS_DIR, repeats: int = 2) -> Path:
    cache_run = Path(cache_run)
    verified = verify_run(cache_run)
    cache_manifest = json.loads((cache_run / "manifest.json").read_text())
    cache = json.loads((cache_run / "cache.json").read_text())
    config = {"stage": "ss004-e1", "cache_run": cache_manifest["run_id"], "configs": CONFIGS,
              "temporal_rule": TEMPORAL_RULE, "strong": STRONG, "match_iou": MATCH_IOU, "repeats": repeats,
              "keyframe_tolerance_frames": KEYFRAME_TOLERANCE}
    started = datetime.now(timezone.utc).isoformat()
    run = RunDirectory("ss004-e1", config, results_dir)
    access = [AccessLog(Path(results_dir) / "access_log.jsonl").request(
        dataset="second_sight_recordings", split=DEVELOPMENT, purpose="development_report", run_id=run.run_id,
        reason="SS-004 E1 A/B/C replay on S1 rep1-rep3 (development only; no parameter selected)")]
    validity = {"cache_run_authoritative": verified["authoritative"], "cache_limit": cache_manifest["config"]["limit"]}
    results, summaries, guards, all_announcements, repro = {}, {}, {}, {}, {}
    ctx = get_context("spawn")
    for name, rec in cache["recordings"].items():
        if sha256_file(Path(rec["cache"]["path"])) != rec["cache"]["sha256"]:
            raise ScoringError(f"{name}: cache file changed since the cache run")
        equivalent = {c: s["equivalent"] for c, s in rec["equivalence"].items()}
        gt = load_ground_truth(name, rec["shape"][1], rec["shape"][0])
        job_gt = {**gt, "frames": {str(k): (list(v) if v is not None else None) for k, v in gt["frames"].items()}}
        per = {}
        for cfg in CONFIGS:
            hashes = []
            for _ in range(repeats):
                job = {"config": cfg, "cache_path": rec["cache"]["path"], "timestamps": rec["timestamps"],
                       "shape": rec["shape"], "names": rec["names"], "gt": job_gt}
                with ProcessPoolExecutor(max_workers=1, mp_context=ctx) as pool:
                    result = pool.submit(run_config_job, job).result()
                hashes.append(canonical(result))
                per.setdefault(cfg, result)
            repro[f"{name}/{cfg}"] = {"identical": len(set(hashes)) == 1, "sha256": hashes}
        tracker_bc = [[o[:4] for o in log["outputs"]] for log in per["B"]["frames"]]
        tracker_bc_same = tracker_bc == [[o[:4] for o in log["outputs"]] for log in per["C"]["frames"]]
        duration = rec["timestamps"][-1] - rec["timestamps"][0]
        rec_summ, rec_ann = {}, {}
        for cfg, result in per.items():
            conf = str(CONFIGS[cfg]["tracker_input_conf"])
            summary, announcements = summarise_run(result, gt, duration)
            summary["valid"] = bool(equivalent.get(conf)) and verified["authoritative"] and validity["cache_limit"] is None
            summary["cache_equivalent_at_tracker_conf"] = equivalent.get(conf)
            summary["direct_model_track_ms"] = rec["equivalence"][conf]["track_call_ms"]
            summary["replay_process_peak_rss_mb"] = result["process_peak_rss_mb"]
            rec_summ[cfg], rec_ann[cfg] = summary, announcements
        summaries[name] = {"protocol": RECORDINGS[name]["protocol"], "ground_truth_basis": gt["basis"],
                           "ground_truth_sha256": gt["sha256"], "duration_s": round(duration, 3),
                           "frames": rec["frames"], "tracker_outputs_identical_B_C": tracker_bc_same,
                           "configs": rec_summ}
        guards[name] = evaluate_guards(rec_summ)
        all_announcements[name] = rec_ann
        results[name] = per
        for cfg, result in per.items():
            run.write_json(f"frames_{name}_{cfg}.json", {"frames": result["frames"], "tracks": result["tracks"]})
    negative = {}
    rep3 = "S1-rep3-20261101-224953"
    if rep3 in summaries:
        for cfg in ("B", "C"):
            wrong = [a for a in all_announcements[rep3][cfg] if a["verdict"] == "WRONG LABEL on annotated object"]
            negative[cfg] = {"passed": not wrong, "wrong_label_announcements_on_phone": wrong}
    metrics = {"validity": validity, "reproducibility": repro, "recordings": summaries, "guards": guards,
               "negative_control_rep3": negative,
               "evidence_types": {"measured": "pipeline outputs, events, announcements, timings",
                                  "approximate_annotation": "phone boxes (see ground_truth_basis per recording)",
                                  "synthetic_expected": "unit tests only (tests/test_lab_ss004.py)"}}
    run.write_json("metrics.json", metrics)
    run.write_json("announcements.json", all_announcements)
    run.write_text("report.md", render_e1(metrics, all_announcements, results))
    datasets = [{"name": "second_sight_recordings", "file": f"{n}.mp4", "ground_truth_sha256": s["ground_truth_sha256"]}
                for n, s in summaries.items()]
    manifest = build_manifest(
        experiment="ss004-e1", config=config, datasets=datasets, seeds=[], model=cache_manifest["model"],
        tracker=cache_manifest["tracker"], thresholds={"strong": STRONG, "temporal_rule": TEMPORAL_RULE},
        preprocessing=cache_manifest["preprocessing"], split_access=access, started=started,
        finished=datetime.now(timezone.utc).isoformat())
    run.finalise(manifest)
    return run.path


# ------------------------------------------------------------------- report
def _timeline(result: dict, track_id: str, frame: int, before: int = 12) -> list[str]:
    tid = int(track_id[3:]) if track_id.startswith("bt:") else None
    lines = []
    for log in result["frames"][max(0, frame - before): frame + 1]:
        outs = [o for o in log["outputs"] if o[0] == tid] if tid is not None else []
        rec = next((r for r in log["records"] if r["id"] == track_id), None)
        evs = [e[0] for e in log["events"] if e[1] == track_id]
        out = f"{outs[0][1]} {outs[0][2]:.2f} {'admitted' if outs[0][4] else 'NOT admitted'}" if outs else "-"
        state = f"{rec['state']} as {rec['label']}" if rec else "-"
        lines.append(f"| {log['frame']} | {log['t']:.2f} | {out} | {state} | {', '.join(evs) or ''} |")
    return lines


def render_e1(metrics: dict, announcements: dict, results: dict) -> str:
    L = ["# SS-004 E1: C1 low-confidence tracker input on S1 (development only)", "",
         "> Three development recordings of one desk. Coarse, non-independent phone annotations. "
         "**No generalisation, recognition-improvement, deployment or safety claim follows from this.**", ""]
    for name, rec in metrics["recordings"].items():
        L += [f"## {name}", "", f"Protocol: {rec['protocol']}  ", f"Annotation: {rec['ground_truth_basis']}  ",
              f"Duration {rec['duration_s']} s, {rec['frames']} frames. Tracker outputs identical in B and C: "
              f"{rec['tracker_outputs_identical_B_C']}", "",
              "| Metric | A | B | C |", "|---|---|---|---|"]
        c = rec["configs"]

        def row(label, get):
            L.append(f"| {label} | " + " | ".join(str(get(c[k])) for k in ("A", "B", "C")) + " |")

        row("valid (cache exact, authoritative)", lambda s: s["valid"])
        row("detections entering tracker", lambda s: s["detections_entering_tracker"]["total"])
        row("  of which > 0.55 / 0.25-0.55 / 0.10-0.25", lambda s: "{} / {} / {}".format(
            s["detections_entering_tracker"]["gt_0.55"], s["detections_entering_tracker"]["0.25-0.55"],
            s["detections_entering_tracker"]["0.10-0.25"]))
        row("frames at the 10-box cap", lambda s: s["detections_entering_tracker"]["frames_at_cap"])
        row("ByteTrack IDs (admitted)", lambda s: f"{s['tracker_ids']} ({s['tracker_ids_admitted']})")
        row("admission paths", lambda s: s["admission_paths"])
        row("confirmed records", lambda s: s["confirmed_records"])
        row("LOST / REAPPEARED / EXPIRED", lambda s: "{} / {} / {}".format(
            s["events"].get("lost", 0), s["events"].get("reappeared", 0), s["events"].get("expired", 0)))
        row("class flips on confirmed records", lambda s: s["class_flips_on_confirmed_records"])
        row("announcements", lambda s: f"{s['announcements']} {s['announcement_labels']}")
        row("announcements without > 0.55 support for their label", lambda s: s[
            "announcements_without_strong_label_support"])
        row("phone: confirmed coverage (any label)", lambda s: s["object"]["confirmed_coverage"])
        row("phone: correct-label coverage", lambda s: s["object"]["correct_label_coverage"])
        row("phone: labels while covered (frames)", lambda s: s["object"]["labels_on_object_frames"])
        row("phone: records / identity switches", lambda s: "{} / {}".format(
            s["object"]["distinct_records_on_object"], s["object"]["identity_switches"]))
        row("phone: LOST / REAPPEARED on its records", lambda s: "{} / {}".format(
            s["object"]["lost_events_on_object_records"], s["object"]["reappeared_events_on_object_records"]))
        row("phone: false LOST (annotated visible)", lambda s: s["object"]["false_lost_while_annotated_visible"])
        row("phone: duplicate frames / drifting records", lambda s: "{} / {}".format(
            s["object"]["duplicate_frames"], s["object"]["records_drifting_off_object"]))
        row("phone: miss attribution", lambda s: s["object"]["miss_attribution"])
        row("phone: announcement verdicts", lambda s: s["object"]["announcement_verdicts"])
        row("first correct phone announcement (s)", lambda s: s["object"]["first_correct_announcement_s"])
        row("confirmed records not on the phone (unverified)", lambda s: s[
            "confirmed_records_not_on_annotated_object"])
        row("direct model.track median / p95 ms", lambda s: "{} / {}".format(
            s["direct_model_track_ms"]["median"], s["direct_model_track_ms"]["p95"]))
        row("replay tracker / gate / V0.3 core median ms", lambda s: "{} / {} / {}".format(
            *(s["timing_ms"][k]["median"] for k in ("tracker_ms", "gate_ms", "core_ms"))))
        row("replay process peak RSS MB", lambda s: s["replay_process_peak_rss_mb"])
        failed = [g for g in metrics["guards"][name] if g["failed"]]
        L += ["", "Guard failures: " + ("none" if not failed else ""), ""]
        for g in failed:
            L.append(f"- **{g['guard']} {g['config']}**: {g['metric']}: A {g['A']} -> {g['config']} {g[g['config']]} "
                     f"({g['rule']})")
        L += ["", "Announcements:", "", "| Config | Frame | t (s) | Message | Track | Path | Label max score | Verdict |",
              "|---|---|---|---|---|---|---|---|"]
        for cfg in ("A", "B", "C"):
            for a in announcements[name][cfg]:
                path = a["admissions"][0][1] if a.get("admissions") else "untracked"
                L.append(f"| {cfg} | {a['frame']} | {a['t']} | {a['message']} | {a['track_id']} | {path} | "
                         f"{a['label_max_score']} | {a['verdict']} |")
        L.append("")
    neg = metrics.get("negative_control_rep3", {})
    L += ["## rep3 negative control", ""]
    for cfg, r in neg.items():
        L.append(f"- {cfg}: **{'PASSED' if r['passed'] else 'FAILED'}** "
                 f"({len(r['wrong_label_announcements_on_phone'])} wrong-label announcements on the phone)")
    L += ["", "## Reproducibility", ""]
    same = all(v["identical"] for v in metrics["reproducibility"].values())
    L.append(f"Each configuration ran twice in fresh processes: outputs identical in "
             f"{sum(v['identical'] for v in metrics['reproducibility'].values())}/{len(metrics['reproducibility'])}"
             f" ({'all' if same else 'NOT all'}).")
    L += ["", "## Example timelines (12 frames before each announcement in B and C that A did not make)", ""]
    shown = 0
    for name in announcements:
        a_keys = {(a["label"], a["track_id"]) for a in announcements[name]["A"]}
        for cfg in ("B", "C"):
            for a in announcements[name][cfg]:
                if (a["label"], a["track_id"]) in a_keys or shown >= 8:
                    continue
                shown += 1
                L += [f"### {name} {cfg}: \"{a['message']}\" at frame {a['frame']} ({a['verdict']})", "",
                      f"Admissions {a.get('admissions')}; label max score {a['label_max_score']}", "",
                      "| Frame | t | Tracker output for this ID | V0.3 record | Events |", "|---|---|---|---|---|",
                      *_timeline(results[name][cfg], a["track_id"], a["frame"]), ""]
    return "\n".join(L) + "\n"

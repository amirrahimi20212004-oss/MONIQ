"""SYN-MEM-v1: synthetic engineering tests of V0.3 temporal memory.

Each scenario generates per-frame detections (as the tracker would hand them
to V0.3) from a ground-truth timeline of object visibility, then runs the
unchanged V0.3 TrackMemory, EventDetector and SpeechPolicy. Scores compare
V0.3 lifecycle events with ground truth.

THESE ARE ENGINEERING TESTS. They check that V0.3 behaves as designed for
known inputs. They are not evidence of real-world accuracy: the detection
streams are generated, not observed.
"""

from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass, field
from typing import Optional

from second_sight_core import (
    EventDetector,
    EventType,
    RawDetection,
    SpeechPolicy,
    TemporalConfig,
    TrackMemory,
)

from .errors import ScoringError

BENCHMARK = "SYN-MEM-v1"
GENERATOR_VERSION = 1
WIDTH, HEIGHT = 640, 480
# Ground-truth rule, fixed by the benchmark and independent of the system
# under test: a disappearance at least this long should produce LOST.
MIN_REPORTABLE_DISAPPEARANCE_S = 0.5


@dataclass(frozen=True)
class ObjectSpec:
    gt_id: str
    label: str
    centre: tuple[float, float]
    size: tuple[float, float] = (60.0, 90.0)
    # Visibility as [start_s, end_s) intervals in ground truth.
    visible: tuple[tuple[float, float], ...] = ((0.0, 1e9),)
    # (from_s, tracker_id) changes; the tracker id in use from that time on.
    tracker_ids: tuple[tuple[float, int], ...] = ((0.0, 1),)
    confidence: float = 0.8
    # Probability that a visible object is missing from the tracker output
    # in a frame (e.g. its confidence dipped under the cutoff).
    dropout: float = 0.0
    # Optional label sequence cycled per frame (class flicker).
    label_cycle: tuple[str, ...] = ()


@dataclass(frozen=True)
class Scenario:
    name: str
    description: str
    duration_s: float
    objects: tuple[ObjectSpec, ...]
    fps: float = 15.0
    expectations: dict = field(default_factory=dict)


def _visible(spec: ObjectSpec, t: float) -> bool:
    return any(a <= t < b for a, b in spec.visible)


def _tracker_id(spec: ObjectSpec, t: float) -> int:
    current = spec.tracker_ids[0][1]
    for start, tid in spec.tracker_ids:
        if t >= start:
            current = tid
    return current


def generate(scenario: Scenario, seed: int) -> list[dict]:
    """Deterministic frames: {t, detections[(gt_id, RawDetection)], visible{gt_id: bool}}."""
    rng = random.Random(f"{BENCHMARK}:{scenario.name}:{seed}")
    frames = []
    n = int(round(scenario.duration_s * scenario.fps))
    for k in range(n):
        t = k / scenario.fps
        detections, visible = [], {}
        for spec in scenario.objects:
            vis = _visible(spec, t)
            visible[spec.gt_id] = vis
            if not vis or rng.random() < spec.dropout:
                continue
            cx, cy = spec.centre
            w, h = spec.size
            jx, jy = rng.uniform(-2, 2), rng.uniform(-2, 2)
            label = spec.label_cycle[k % len(spec.label_cycle)] if spec.label_cycle else spec.label
            detections.append((spec.gt_id, RawDetection(
                label, spec.confidence,
                (cx - w / 2 + jx, cy - h / 2 + jy, cx + w / 2 + jx, cy + h / 2 + jy),
                _tracker_id(spec, t),
            )))
        frames.append({"t": t, "detections": detections, "visible": visible})
    return frames


def dataset_hash(frames: list[dict]) -> str:
    canonical = [
        [round(f["t"], 6), sorted(f["visible"].items()),
         [[g, d.label, round(d.confidence, 6), [round(v, 6) for v in d.bbox], d.tracker_id]
          for g, d in f["detections"]]]
        for f in frames
    ]
    return hashlib.sha256(json.dumps(canonical, sort_keys=True).encode()).hexdigest()


def run_scenario(scenario: Scenario, seed: int, config: Optional[TemporalConfig] = None) -> dict:
    config = config or TemporalConfig()
    frames = generate(scenario, seed)
    memory, detector, policy = TrackMemory(config), EventDetector(config), SpeechPolicy()
    record_gt: dict[str, set] = {}  # V0.3 record id -> ground-truth object ids it covered
    events, speech, invariant_violations = [], [], []
    for index, frame in enumerate(frames):
        for gt_id, det in frame["detections"]:
            record_gt.setdefault(f"bt:{det.tracker_id}", set()).add(gt_id)
        result = memory.update([d for _, d in frame["detections"]], frame["t"], index, WIDTH, HEIGHT)
        if result.rejected:
            raise ScoringError(f"V0.3 rejected a generated frame: {result.rejection_reason}")
        for event in detector.process(memory, result):
            events.append((index, frame["t"], event))
            request = policy.consider(event)
            if request is not None:
                speech.append((index, frame["t"], request))
        for record in memory.records.values():
            view = record.describe(frame["t"], index)
            if view["current_position"] is not None and not view["observed_now"]:
                invariant_violations.append(f"frame {index}: {record.track_id} claims a current position while unobserved")
    return score_scenario(scenario, frames, events, speech, record_gt, invariant_violations, config, seed)


def score_scenario(scenario, frames, events, speech, record_gt, violations, config, seed) -> dict:
    fps = scenario.fps
    per_object = {}
    for spec in scenario.objects:
        gid = spec.gt_id
        vis = [f["visible"][gid] for f in frames]
        mine = [(i, t, e) for i, t, e in events if gid in record_gt.get(e.track_id, ())]
        lost = [(i, t) for i, t, e in mine if e.type is EventType.LOST]
        # A LOST is false when ground truth says the object was visible then.
        false_lost = [i for i, _ in lost if vis[i]]
        expired = [(i, t) for i, t, e in mine if e.type is EventType.EXPIRED]
        false_expired = [i for i, _ in expired if vis[i]]
        # Real disappearances long enough that LOST is expected (benchmark rule,
        # never derived from the configuration being evaluated).
        min_frames = math.ceil(MIN_REPORTABLE_DISAPPEARANCE_S * fps - 1e-9)
        gaps, start = [], None
        for i, v in enumerate(vis + [True]):
            if not v and start is None:
                start = i
            elif v and start is not None:
                gaps.append((start, i - 1))
                start = None
        long_gaps = [(a, b) for a, b in gaps if b - a + 1 >= min_frames and a > 0]
        missed_lost = [g for g in long_gaps if not any(g[0] <= i <= g[1] for i, _ in lost)]
        expiry_errors = []
        for a, b in long_gaps:
            if (b - a + 1) / fps > config.memory_ttl_seconds + 1 / fps:
                exp = [t for i, t in expired if a <= i <= b]
                last_seen = (a - 1) / fps
                if exp:
                    expiry_errors.append(round(exp[0] - (last_seen + config.memory_ttl_seconds), 6))
                else:
                    expiry_errors.append(None)
        announcements = [r for i, t, r in speech if gid in record_gt.get(r.track_id, ())]
        per_object[gid] = {
            "visible_frames": sum(vis),
            "records": sorted(r for r, g in record_gt.items() if gid in g),
            "appeared": sum(e.type is EventType.APPEARED for _, _, e in mine),
            "lost": len(lost), "false_lost": len(false_lost),
            "reappeared": sum(e.type is EventType.REAPPEARED for _, _, e in mine),
            "expired": len(expired), "false_expired": len(false_expired),
            "real_disappearances": len(long_gaps), "missed_lost": len(missed_lost),
            "expiry_timing_error_s": expiry_errors,
            "announcements": len(announcements),
            "duplicate_announcements": max(0, len(announcements) - 1),
            "announced_labels": [r.message for r in announcements],
            "identity_uncertain_events": sum(e.type is EventType.IDENTITY_UNCERTAIN for _, _, e in mine),
        }
    return {
        "benchmark": BENCHMARK,
        "evidence_type": "synthetic engineering test - not real-world accuracy",
        "scenario": scenario.name,
        "seed": seed,
        "frames": len(frames),
        "fps": fps,
        "dataset_sha256": dataset_hash(frames),
        "objects": per_object,
        "stale_position_violations": violations,
        "_scenario": {
            "records_spanning_multiple_objects": sorted(r for r, g in record_gt.items() if len(g) > 1),
            "identity_uncertain_total": sum(e.type is EventType.IDENTITY_UNCERTAIN for _, _, e in events),
        },
        "expectations": scenario.expectations,
    }


def check_expectations(result: dict) -> list[str]:
    """Return unmet expectations (empty list = engineering test passed)."""
    failures = []
    for path, expected in result["expectations"].items():
        gid, key = path.split(".")
        actual = result["_scenario"][key] if gid == "_scenario" else result["objects"][gid][key]
        if isinstance(expected, list) and len(expected) == 2 and isinstance(actual, (int, float)):
            ok = expected[0] <= actual <= expected[1]
        else:
            ok = actual == expected
        if not ok:
            failures.append(f"{result['scenario']} seed {result['seed']}: {path} = {actual!r}, expected {expected!r}")
    if result["stale_position_violations"]:
        failures.append(f"{result['scenario']}: stale position claims {result['stale_position_violations'][:3]}")
    return failures


SCENARIOS: tuple[Scenario, ...] = (
    Scenario("steady", "one object visible throughout", 10.0,
             (ObjectSpec("phone", "cell phone", (320, 240)),),
             expectations={"phone.appeared": 1, "phone.lost": 0, "phone.announcements": 1}),
    Scenario("occlusion_short", "hidden 0.2 s: below V0.3's LOST rule", 8.0,
             (ObjectSpec("phone", "cell phone", (320, 240), visible=((0, 3.0), (3.2, 99))),),
             expectations={"phone.lost": 0, "phone.false_lost": 0, "phone.announcements": 1}),
    Scenario("occlusion_1s", "hidden 1 s then back with the same tracker id", 8.0,
             (ObjectSpec("phone", "cell phone", (320, 240), visible=((0, 3.0), (4.0, 99))),),
             expectations={"phone.lost": 1, "phone.false_lost": 0, "phone.reappeared": 1,
                           "phone.missed_lost": 0, "phone.duplicate_announcements": 0}),
    Scenario("disappears", "leaves for good after 2 s", 10.0,
             (ObjectSpec("phone", "cell phone", (320, 240), visible=((0, 2.0),)),),
             expectations={"phone.lost": 1, "phone.expired": 1, "phone.false_expired": 0,
                           "phone.missed_lost": 0}),
    Scenario("confidence_flicker", "visible throughout; 30% of frames missing (confidence under cutoff)", 20.0,
             (ObjectSpec("phone", "cell phone", (320, 240), dropout=0.3),),
             expectations={"phone.false_expired": 0}),
    Scenario("id_change_short", "same object gets a new tracker id after a 2 s gap", 10.0,
             (ObjectSpec("phone", "cell phone", (320, 240), visible=((0, 3.0), (5.0, 99)),
                         tracker_ids=((0, 1), (5.0, 2))),),
             expectations={"phone.appeared": 2, "phone.announcements": 1}),
    Scenario("id_change_late", "new tracker id after a 12 s gap: 10 s speech suppression has lapsed", 20.0,
             (ObjectSpec("phone", "cell phone", (320, 240), visible=((0, 3.0), (15.0, 99)),
                         tracker_ids=((0, 1), (15.0, 2))),),
             expectations={"phone.appeared": 2, "phone.duplicate_announcements": 1}),
    Scenario("class_flicker", "label alternates cup/bowl on one tracker id", 6.0,
             (ObjectSpec("cup", "cup", (320, 240), label_cycle=("cup", "cup", "bowl")),),
             expectations={"cup.appeared": 1, "cup.announcements": 1}),
    Scenario("id_swap", "two objects swap tracker ids at 3 s (identity handoff)", 6.0,
             (ObjectSpec("phone", "cell phone", (150, 240), tracker_ids=((0, 1), (3.0, 2))),
              ObjectSpec("roll", "toilet", (450, 240), tracker_ids=((0, 2), (3.0, 1)))),
             expectations={"_scenario.identity_uncertain_total": [2, 99]}),
    Scenario("two_objects", "two separate objects, steady", 6.0,
             (ObjectSpec("phone", "cell phone", (150, 240)),
              ObjectSpec("roll", "toilet", (450, 240), tracker_ids=((0, 2),))),
             expectations={"phone.appeared": 1, "roll.appeared": 1,
                           "phone.false_lost": 0, "roll.false_lost": 0}),
)

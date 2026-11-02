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

from .errors import ScoringError, SplitViolation

BENCHMARK = "SYN-MEM-v1"
GENERATOR_VERSION = 1
WIDTH, HEIGHT = 640, 480
# Scorer version 2 (SS-003A): events are attributed to the ground-truth
# object that last fed the V0.3 record at the event's frame (v1 attributed a
# record's events to every object it ever covered, double-counting after an
# identity swap), repeat announcements are split by the absence rule below,
# and concurrent records per object are measured.
SCORER_VERSION = 2
# Ground-truth rules, fixed by the benchmark and independent of the system
# under test: a disappearance at least this long should produce LOST ...
MIN_REPORTABLE_DISAPPEARANCE_S = 0.5
# ... and an object continuously absent at least this long before it is seen
# again may legitimately be announced again (product rule pending owner
# approval; equal to the V0.3 design's 5 s memory, but never read from the
# configuration under test).
REANNOUNCE_AFTER_ABSENCE_S = 5.0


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


def _require_development(scenario: Scenario, seed: int, holdout_access: Optional[dict]) -> None:
    """Benchmark scenarios on holdout seeds need a logged holdout_final access."""
    if scenario not in SCENARIOS + ID_SCENARIOS:
        return  # ad-hoc test scenarios are not benchmark data
    from .splits import HOLDOUT, load_split
    if f"seed-{seed}" not in load_split("syn_mem_v1")[HOLDOUT]:
        return
    if not (holdout_access and holdout_access.get("split") == HOLDOUT
            and holdout_access.get("purpose") == "holdout_final"
            and holdout_access.get("dataset") == "syn_mem_v1"):
        raise SplitViolation(f"seed {seed} is SYN-MEM holdout; pass the AccessLog holdout_final entry")


def generate(scenario: Scenario, seed: int, holdout_access: Optional[dict] = None) -> list[dict]:
    """Deterministic frames: {t, detections[(gt_id, RawDetection)], visible{gt_id: bool}}."""
    _require_development(scenario, seed, holdout_access)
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


def run_scenario(scenario: Scenario, seed: int, config: Optional[TemporalConfig] = None,
                 holdout_access: Optional[dict] = None) -> dict:
    config = config or TemporalConfig()
    frames = generate(scenario, seed, holdout_access)
    memory, detector, policy = TrackMemory(config), EventDetector(config), SpeechPolicy()
    record_gt: dict[str, set] = {}  # V0.3 record id -> ground-truth object ids it ever covered
    feeder: dict[str, str] = {}  # V0.3 record id -> object that fed it most recently
    events, speech, invariant_violations = [], [], []
    live_records: list[dict[str, int]] = []  # per frame: object -> non-expired records it last fed
    for index, frame in enumerate(frames):
        for gt_id, det in frame["detections"]:
            record_gt.setdefault(f"bt:{det.tracker_id}", set()).add(gt_id)
            feeder[f"bt:{det.tracker_id}"] = gt_id
        result = memory.update([d for _, d in frame["detections"]], frame["t"], index, WIDTH, HEIGHT)
        if result.rejected:
            raise ScoringError(f"V0.3 rejected a generated frame: {result.rejection_reason}")
        for old_id, new_id in result.renamed.items():
            # A merged record carries the history of both ids; a merge of two
            # different objects then shows up as a record spanning both.
            record_gt.setdefault(new_id, set()).update(record_gt.get(old_id, ()))
        for event in detector.process(memory, result):
            events.append((index, frame["t"], event, feeder.get(event.track_id)))
            request = policy.consider(event)
            if request is not None:
                speech.append((index, frame["t"], request, feeder.get(request.track_id)))
        counts: dict[str, int] = {}
        for record in memory.records.values():
            view = record.describe(frame["t"], index)
            if view["current_position"] is not None and not view["observed_now"]:
                invariant_violations.append(f"frame {index}: {record.track_id} claims a current position while unobserved")
            if record.state.value != "expired" and record.track_id in feeder:
                counts[feeder[record.track_id]] = counts.get(feeder[record.track_id], 0) + 1
        live_records.append(counts)
    return score_scenario(scenario, frames, events, speech, record_gt, invariant_violations, config, seed,
                          live_records)


def _run_start(vis: list[bool], i: int) -> int:
    """First frame of the visible run containing frame i."""
    while i > 0 and vis[i - 1]:
        i -= 1
    return i


def _absent_before(vis: list[bool], start: int) -> int:
    """Frames of continuous absence just before `start`; 0 if never seen before."""
    gap = 0
    while start - 1 - gap >= 0 and not vis[start - 1 - gap]:
        gap += 1
    return gap if start - 1 - gap >= 0 else 0


def score_scenario(scenario, frames, events, speech, record_gt, violations, config, seed,
                   live_records=None) -> dict:
    fps = scenario.fps
    per_object = {}
    for spec in scenario.objects:
        gid = spec.gt_id
        vis = [f["visible"][gid] for f in frames]
        mine = [(i, t, e) for i, t, e, who in events if who == gid]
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
        spoken = [(i, r) for i, t, r, who in speech if who == gid]
        announcements = [r for _, r in spoken]
        # A repeat is a legitimate re-announcement only when it is the first in
        # a visible run that followed a long enough absence; any other repeat
        # is a duplicate.
        reannounced = 0
        for n, (i, _) in enumerate(spoken):
            run_start = _run_start(vis, i)
            long_absence = _absent_before(vis, run_start) / fps >= REANNOUNCE_AFTER_ABSENCE_S - 1e-9
            first_in_run = all(j < run_start for j, _ in spoken[:n])
            if n > 0 and long_absence and first_in_run:
                reannounced += 1
        concurrent = [c.get(gid, 0) for c in (live_records or [])]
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
            "duplicate_announcements": max(0, len(announcements) - 1 - reannounced),
            "reannouncements_after_absence": reannounced,
            "max_concurrent_records": max(concurrent, default=0),
            "duplicate_record_frames": sum(c > 1 for c in concurrent),
            "announced_labels": [r.message for r in announcements],
            "identity_uncertain_events": sum(e.type is EventType.IDENTITY_UNCERTAIN for _, _, e in mine),
        }
    return {
        "benchmark": BENCHMARK,
        "scorer_version": SCORER_VERSION,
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
            "identity_uncertain_total": sum(e.type is EventType.IDENTITY_UNCERTAIN for _, _, e, _ in events),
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
    Scenario("id_change_late", "new tracker id after a 12 s gap: memory expired, so it is announced again", 20.0,
             (ObjectSpec("phone", "cell phone", (320, 240), visible=((0, 3.0), (15.0, 99)),
                         tracker_ids=((0, 1), (15.0, 2))),),
             # Scorer v1 called the second announcement a duplicate; the same
             # happens with an unchanged tracker id, so it is a re-announcement.
             expectations={"phone.appeared": 2, "phone.duplicate_announcements": 0,
                           "phone.reannouncements_after_absence": 1}),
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


# SYN-MEM-ID-v1 (SS-003A): tracker identity changes as seen live in SS-002.
# Same generator and scorer as SYN-MEM-v1. Expectations describe CURRENT V0.3
# behaviour (characterisation); IDENTITY_TARGETS are the proposed acceptance
# criteria for a future identity fix and are not met by V0.3.
ID_BENCHMARK = "SYN-MEM-ID-v1"
ID_SCENARIOS: tuple[Scenario, ...] = (
    Scenario("id_switch_visible_early", "visible throughout; tracker id 1 -> 2 at 5 s", 20.0,
             (ObjectSpec("phone", "cell phone", (320, 240), tracker_ids=((0, 1), (5.0, 2))),),
             expectations={"phone.false_lost": 1, "phone.false_expired": 1,
                           "phone.max_concurrent_records": 2, "phone.duplicate_announcements": 0}),
    Scenario("id_switch_visible_late", "visible throughout; tracker id 1 -> 2 at 12 s", 20.0,
             (ObjectSpec("phone", "cell phone", (320, 240), tracker_ids=((0, 1), (12.0, 2))),),
             expectations={"phone.false_lost": 1, "phone.false_expired": 1,
                           "phone.max_concurrent_records": 2, "phone.duplicate_announcements": 1}),
    Scenario("id_change_after_gap", "hidden 2 s (beyond tracker buffer), back with a new id", 12.0,
             (ObjectSpec("phone", "cell phone", (320, 240), visible=((0, 3.0), (5.0, 99)),
                         tracker_ids=((0, 1), (5.0, 2))),),
             expectations={"phone.appeared": 2, "phone.reappeared": 0, "phone.false_expired": 1,
                           "phone.max_concurrent_records": 2}),
    Scenario("two_phones_one_switch", "two phones far apart; the left one changes id at 5 s", 12.0,
             (ObjectSpec("left", "cell phone", (120, 240), tracker_ids=((0, 1), (5.0, 3))),
              ObjectSpec("right", "cell phone", (520, 240), tracker_ids=((0, 2),))),
             expectations={"right.false_lost": 0, "right.max_concurrent_records": 1,
                           "_scenario.records_spanning_multiple_objects": []}),
    Scenario("replaced_same_place", "phone removed at 3 s; a different phone put in the same place at 4 s", 12.0,
             (ObjectSpec("first", "cell phone", (320, 240), visible=((0, 3.0),)),
              ObjectSpec("second", "cell phone", (320, 240), visible=((4.0, 99),), tracker_ids=((0, 2),))),
             expectations={"first.false_expired": 0, "second.announcements": 0,
                           "_scenario.records_spanning_multiple_objects": []}),
)

# Proposed acceptance criteria for an identity-handoff fix (not met by V0.3).
# replaced_same_place has no target: boxes alone cannot tell the two phones
# apart, so a fix is expected to merge them; that risk is tracked, not hidden.
IDENTITY_TARGETS: dict[str, dict] = {
    "id_switch_visible_early": {"phone.false_lost": 0, "phone.false_expired": 0,
                                "phone.max_concurrent_records": 1, "phone.duplicate_announcements": 0},
    "id_switch_visible_late": {"phone.false_lost": 0, "phone.false_expired": 0,
                               "phone.max_concurrent_records": 1, "phone.duplicate_announcements": 0},
    "id_change_after_gap": {"phone.appeared": 1, "phone.reappeared": 1, "phone.false_expired": 0,
                            "phone.max_concurrent_records": 1, "phone.duplicate_announcements": 0},
    "two_phones_one_switch": {"left.false_expired": 0, "left.max_concurrent_records": 1,
                              "right.false_lost": 0, "right.max_concurrent_records": 1,
                              "_scenario.records_spanning_multiple_objects": []},
}


def check_targets(result: dict) -> list[str]:
    """Unmet IDENTITY_TARGETS for a SYN-MEM-ID-v1 result."""
    target = IDENTITY_TARGETS.get(result["scenario"])
    if target is None:
        return []
    return check_expectations(dict(result, expectations=target, stale_position_violations=[]))

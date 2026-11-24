"""SS-SPATIAL-001 (A): schema validation of typed records and serialised snapshots (synthetic)."""

from __future__ import annotations

import copy
import json
import unittest

from second_sight_world import (Estimate, Freshness, Health, Interval, ValidationError, validate_snapshot_dict)

from tests.world_support import det, perception, run


def good_snapshot_dict() -> dict:
    sp = perception(centre_bound_px=2.0)
    snaps = run(sp, [[det(100, tid=1), det(500, tid=2, label="cup")]] * 4)
    return snaps[-1].as_dict()


class EstimateTests(unittest.TestCase):
    def test_unknown_has_no_value_and_needs_reason(self) -> None:
        e = Estimate.unknown("depth", "no depth source")
        self.assertFalse(e.known)
        self.assertIsNone(e.value)
        with self.assertRaises(ValidationError):
            Estimate("depth", "m", "unknown", value=2.0, reason="x")
        with self.assertRaises(ValidationError):
            Estimate("depth", "m", "unknown")

    def test_known_needs_interval_containing_value_and_a_method(self) -> None:
        Estimate("depth", "m", "measured", 2.0, Interval(1.9, 2.1), method="synthetic sensor")
        with self.assertRaises(ValidationError):
            Estimate("depth", "m", "measured", 2.0, None, method="m")  # bare number: fabricated precision
        with self.assertRaises(ValidationError):
            Estimate("depth", "m", "measured", 2.0, Interval(2.5, 3.0), method="m")
        with self.assertRaises(ValidationError):
            Estimate("depth", "m", "measured", 2.0, Interval(1, 3))  # no method

    def test_invalid_units_are_refused(self) -> None:
        for quantity, unit in (("depth", "ft"), ("depth", "deg"), ("width", "px"), ("yaw", "rad")):
            with self.subTest(quantity=quantity, unit=unit), self.assertRaises(ValidationError):
                Estimate(quantity, unit, "unknown", reason="x")
        with self.assertRaises(ValidationError):
            Estimate("speed", "m/s", "unknown", reason="x")


class RecordTests(unittest.TestCase):
    def test_freshness_rejects_invalid_timestamps(self) -> None:
        good = dict(observed_at=1.0, first_seen=0.5, frame_time=1.0, snapshot_time=1.0, age_at_build_s=0.0,
                    observation="observed_in_frame",
                    hits=3, tracking_confidence=1.0)
        Freshness(**good)
        for override in (dict(observed_at=float("nan")), dict(age_at_build_s=-0.1), dict(first_seen=2.0),
                         dict(observation="current"), dict(tracking_confidence=1.5), dict(snapshot_time=None)):
            with self.subTest(override=override), self.assertRaises(ValidationError):
                Freshness(**{**good, **override})

    def test_non_current_health_must_explain(self) -> None:
        with self.assertRaises(ValidationError):
            Health("stale", "ok", "valid", "accepted", ())
        with self.assertRaises(ValidationError):
            Health("fine", "ok", "valid", "accepted", ("x",))


class SnapshotDictTests(unittest.TestCase):
    def test_valid_snapshot_validates_and_survives_json(self) -> None:
        d = good_snapshot_dict()
        validate_snapshot_dict(d)
        validate_snapshot_dict(json.loads(json.dumps(d)))

    def test_corruptions_are_refused(self) -> None:
        base = good_snapshot_dict()

        def mutate(fn):
            d = copy.deepcopy(base)
            fn(d)
            return d

        cases = {
            "missing field": mutate(lambda d: d.pop("health")),
            "unexpected field": mutate(lambda d: d.update(extra=1)),
            "wrong schema": mutate(lambda d: d.update(schema="ss.world/9")),
            "missing object field": mutate(lambda d: d["records"][0].pop("freshness")),
            "confidence > 1": mutate(lambda d: d["records"][0].update(detection_confidence=1.2)),
            "confidence NaN": mutate(lambda d: d["records"][0].update(detection_confidence=float("nan"))),
            "confidence as text": mutate(lambda d: d["records"][0].update(detection_confidence="0.8")),
            "box outside frame": mutate(lambda d: d["records"][0]["box"].update(x2=900)),
            "box wrong unit": mutate(lambda d: d["records"][0]["box"].update(unit="m")),
            "angle out of range": mutate(lambda d: d["records"][0]["direction"].update(azimuth=120)),
            "angle in radians": mutate(lambda d: d["records"][0]["direction"].update(unit="rad")),
            "depth fabricated": mutate(lambda d: d["records"][0]["depth"].update(value=2.0)),
            "depth in feet": mutate(lambda d: d["records"][0]["depth"].update(unit="ft")),
            "3d without depth": mutate(lambda d: d["records"][0].update(position_3d=[0, 0, 2])),
            "negative age": mutate(lambda d: d["records"][0]["freshness"].update(age_at_build_s=-1)),
            "timestamp missing": mutate(lambda d: d["records"][0]["freshness"].update(observed_at=None)),
            "expiry before frame": mutate(lambda d: d.update(valid_until=d["frame_time"] - 1)),
            "physical relation": mutate(lambda d: d.update(relations=[
                {"kind": "in_front_of", "subject": "a", "object": "b", "third": None, "frame": "image",
                 "evidence": {}}])),
        }
        for name, d in cases.items():
            with self.subTest(case=name), self.assertRaises(ValidationError):
                validate_snapshot_dict(d)


if __name__ == "__main__":
    unittest.main()

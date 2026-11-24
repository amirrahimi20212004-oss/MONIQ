#!/usr/bin/env python3
"""SS-SPATIAL-002 benchmark: world-model cost on synthetic scenes (no camera, no YOLO).

Timing and memory are measured in SEPARATE passes: tracemalloc is never active
while anything is timed (IVP-SPATIAL-001 finding X1: tracing inflated SS-SPATIAL-001's
published latencies 4-6x).

Per object count, it reports medians over warm frames of:
  build        WorldModelBuilder.build (no relations: they are computed on demand)
  view         snapshot.view(now)
  rel_all      view.relations()                         (every pair: O(n^2) output)
  rel_of_one   view.relations_of(one object)            (O(n))
  rel_top8     view.relations(among=8 objects)           (selective)
  as_dict      snapshot.as_dict()                        (serialisation incl. digest)
and, in a separate pass, the peak Python allocation of the builds.

Numbers depend on this machine and its load. They are not end-to-end latency and
not a real-time guarantee.  Run:  python benchmarks/bench_world.py [--json]
"""

from __future__ import annotations

import argparse
import json
import platform
import statistics
import sys
import time
import tracemalloc
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from second_sight_core import RawDetection, TemporalConfig, TrackMemory  # noqa: E402

from second_sight_world import (CalibrationUncertainty, CameraCalibration, FrameSize, WorldConfig,  # noqa: E402
                                WorldModelBuilder)

W, H, FPS = 640, 480, 30.0
WARMUP = 10


def scene(frame: int, objects: int) -> list:
    """Objects on a grid (the same layout as SS-SPATIAL-001's benchmark), with slight motion."""
    t = frame / FPS
    out = []
    cols = 10 if objects > 80 else 8
    for k in range(objects):
        col, row = k % cols, k // cols
        x = 6 + col * (W - 50) / cols + 6 * ((t + k) % 2)
        y = 6 + row * min(58.0, (H - 50) / max(1, (objects + cols - 1) // cols))
        out.append(RawDetection("cup", 0.8, (x, y, x + 36, y + 36), k))
    return out


def calibration() -> CameraCalibration:
    return CameraCalibration.from_fov(calibration_id="bench", version=1, width=W, height=H, hfov_deg=60.0,
                                      source="synthetic", provenance="benchmark fixture",
                                      uncertainty=CalibrationUncertainty(5.0, 3.0, "synthetic bound"))


def _med(values: list) -> float:
    return round(statistics.median(values[WARMUP:]), 4)


def _p95(values: list) -> float:
    ordered = sorted(values[WARMUP:])
    return round(ordered[min(len(ordered) - 1, int(round(0.95 * (len(ordered) - 1))))], 4)


def time_builds(objects: int, frames: int, bound) -> dict:
    """Timed pass. Must never enable tracemalloc (checked by a regression test)."""
    memory = TrackMemory(TemporalConfig(max_tracks=max(32, objects)))
    builder = WorldModelBuilder(calibration=calibration(), config=WorldConfig(centre_bound_px=bound))
    size = FrameSize(W, H)
    t = {k: [] for k in ("build", "view", "rel_all", "rel_of_one", "rel_top8", "as_dict")}
    snap = None
    for i in range(frames):
        now = i / FPS
        result = memory.update(scene(i, objects), now, i, W, H)
        t0 = time.perf_counter()
        snap = builder.build(memory, result, now=now, frame_size=size)
        t1 = time.perf_counter()
        view = snap.view(now)
        t2 = time.perf_counter()
        relations = view.relations()
        t3 = time.perf_counter()
        if view.objects:
            view.relations_of(view.objects[0].entity_id)
        t4 = time.perf_counter()
        view.relations(among=[o.entity_id for o in view.objects[:8]])
        t5 = time.perf_counter()
        snap.as_dict()
        t6 = time.perf_counter()
        for key, a, b in (("build", t0, t1), ("view", t1, t2), ("rel_all", t2, t3), ("rel_of_one", t3, t4),
                          ("rel_top8", t4, t5), ("as_dict", t5, t6)):
            t[key].append((b - a) * 1000)
    row = {"objects": objects, "frames": frames, "centre_bound_px": bound,
           "confirmed_in_view": len(view.objects), "relations_all": len(relations)}
    for key, values in t.items():
        row[f"{key}_ms_median"] = _med(values)
    row["build_ms_p95"] = _p95(t["build"])
    return row


def memory_pass(objects: int, frames: int, bound) -> float:
    """Separate, untimed pass: peak Python allocation (KB) during builds and full relation queries."""
    memory = TrackMemory(TemporalConfig(max_tracks=max(32, objects)))
    builder = WorldModelBuilder(calibration=calibration(), config=WorldConfig(centre_bound_px=bound))
    size = FrameSize(W, H)
    tracemalloc.start()
    try:
        for i in range(frames):
            now = i / FPS
            snap = builder.build(memory, memory.update(scene(i, objects), now, i, W, H), now=now, frame_size=size)
            snap.view(now).relations()
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return round(peak / 1024, 1)


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--frames", type=int, default=200)
    p.add_argument("--objects", type=int, nargs="+", default=[1, 8, 16, 32, 64, 100])
    p.add_argument("--json", action="store_true")
    args = p.parse_args(argv)
    report = {"machine": {"python": platform.python_version(), "platform": platform.platform(),
                          "processor": platform.processor() or platform.machine()},
              "rows": []}
    for bound in (None, 2.0):
        for n in args.objects:
            row = time_builds(n, args.frames, bound)
            row["peak_alloc_kb_separate_pass"] = memory_pass(n, min(args.frames, 40), bound)
            report["rows"].append(row)
    if args.json:
        print(json.dumps(report, indent=2))
        return 0
    print(f"Python {report['machine']['python']} on {report['machine']['platform']}")
    print(f"{'bound':>5} {'n':>4} {'build':>8} {'p95':>8} {'view':>7} {'rel_all':>8} {'rels':>6} "
          f"{'rel_of1':>8} {'rel_top8':>8} {'as_dict':>8} {'peakKB':>8}")
    for r in report["rows"]:
        print(f"{str(r['centre_bound_px']):>5} {r['objects']:>4} {r['build_ms_median']:>8} {r['build_ms_p95']:>8} "
              f"{r['view_ms_median']:>7} {r['rel_all_ms_median']:>8} {r['relations_all']:>6} "
              f"{r['rel_of_one_ms_median']:>8} {r['rel_top8_ms_median']:>8} {r['as_dict_ms_median']:>8} "
              f"{r['peak_alloc_kb_separate_pass']:>8}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

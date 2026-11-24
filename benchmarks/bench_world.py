#!/usr/bin/env python3
"""SS-SPATIAL-001 benchmark: world-model cost on synthetic scenes (no camera, no YOLO).

Measures, per object count:
  - world-model build latency (WorldModelBuilder.build, given an already-updated TrackMemory)
  - relation derivation latency (derive_relations alone)
  - pixel -> angle conversion latency, with and without uncertainty bounds
  - peak Python allocation during builds (tracemalloc; excludes the interpreter baseline)

Numbers depend on this machine and its load. They are not end-to-end latency
and are not a real-time guarantee. Run:  python benchmarks/bench_world.py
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
                                WorldModelBuilder, derive_relations)

W, H, FPS = 640, 480, 30.0


def scene(frame: int, objects: int) -> list:
    t = frame / FPS
    out = []
    for k in range(objects):
        col, row = k % 8, k // 8
        x = 10 + col * 78 + 8 * ((t + k) % 2)
        y = 10 + row * 58
        out.append(RawDetection("cup", 0.8, (x, y, x + 40, y + 40), k))
    return out


def pct(values: list, q: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(round(q * (len(ordered) - 1))))]


def bench(objects: int, frames: int, cal: CameraCalibration, bound) -> dict:
    memory = TrackMemory(TemporalConfig(max_tracks=max(32, objects)))
    builder = WorldModelBuilder(calibration=cal, config=WorldConfig(centre_bound_px=bound))
    size = FrameSize(W, H)
    build_ms, rel_ms = [], []
    tracemalloc.start()
    for i in range(frames):
        now = i / FPS
        result = memory.update(scene(i, objects), now, i, W, H)
        t0 = time.perf_counter()
        snap = builder.build(memory, result, now=now, frame_size=size)
        build_ms.append((time.perf_counter() - t0) * 1000)
        t0 = time.perf_counter()
        derive_relations(snap.objects, builder.config.relations)
        rel_ms.append((time.perf_counter() - t0) * 1000)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    warm = build_ms[10:]
    return {"objects": objects, "frames": frames, "build_ms_median": round(statistics.median(warm), 4),
            "build_ms_p95": round(pct(warm, 0.95), 4), "build_ms_max": round(max(warm), 4),
            "relations_ms_median": round(statistics.median(rel_ms[10:]), 4),
            "relations_ms_p95": round(pct(rel_ms[10:], 0.95), 4),
            "objects_in_last_snapshot": len(snap.objects), "relations_in_last_snapshot": len(snap.relations),
            "peak_python_alloc_kb": round(peak / 1024, 1)}


def bench_angles(cal: CameraCalibration, n: int = 20000) -> dict:
    size = FrameSize(W, H)
    out = {}
    for name, bound in (("unbounded", None), ("bounded", 2.0)):
        t0 = time.perf_counter()
        for k in range(n):
            cal.pixel_to_angle((k * 7) % W, (k * 13) % H, size, bound)
        out[f"pixel_to_angle_{name}_us"] = round((time.perf_counter() - t0) / n * 1e6, 3)
    return out


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--frames", type=int, default=300)
    p.add_argument("--objects", type=int, nargs="+", default=[1, 8, 16, 32, 64])
    p.add_argument("--json", action="store_true")
    args = p.parse_args(argv)
    cal = CameraCalibration.from_fov(calibration_id="bench", version=1, width=W, height=H, hfov_deg=60.0,
                                     source="synthetic", provenance="benchmark fixture",
                                     uncertainty=CalibrationUncertainty(5.0, 3.0, "synthetic bound"))
    report = {"machine": {"python": platform.python_version(), "platform": platform.platform(),
                          "processor": platform.processor() or platform.machine()},
              "angles": bench_angles(cal),
              "unbounded_angles": [bench(n, args.frames, cal, None) for n in args.objects],
              "bounded_angles": [bench(n, args.frames, cal, 2.0) for n in args.objects]}
    if args.json:
        print(json.dumps(report, indent=2))
        return 0
    print(f"Python {report['machine']['python']} on {report['machine']['platform']}")
    print(f"pixel_to_angle: {report['angles']}")
    for key in ("unbounded_angles", "bounded_angles"):
        print(f"\n{key}:")
        print(f"{'objects':>7} {'build med ms':>12} {'p95':>8} {'max':>8} {'rel med ms':>10} {'rel p95':>8} "
              f"{'relations':>9} {'peak KB':>8}")
        for r in report[key]:
            print(f"{r['objects']:>7} {r['build_ms_median']:>12} {r['build_ms_p95']:>8} {r['build_ms_max']:>8} "
                  f"{r['relations_ms_median']:>10} {r['relations_ms_p95']:>8} {r['relations_in_last_snapshot']:>9} "
                  f"{r['peak_python_alloc_kb']:>8}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

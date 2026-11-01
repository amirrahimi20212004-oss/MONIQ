#!/usr/bin/env python3
"""Benchmark the pure-Python temporal core only (no camera, no YOLO).

Synthetic scene: N tracked objects, some moving, some disappearing, at a
fixed frame rate. Reports per-frame latency percentiles and the core's peak
Python allocation (tracemalloc), which excludes the interpreter baseline.

Results depend on this machine and its load; they are not YOLO numbers.
"""

from __future__ import annotations

import argparse
import platform
import statistics
import sys
import time
import tracemalloc
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from second_sight_core import (  # noqa: E402
    EventDetector,
    RawDetection,
    SpeechPolicy,
    TemporalConfig,
    TrackMemory,
)


def scene(frame: int, objects: int, fps: float) -> list[RawDetection]:
    t = frame / fps
    detections = []
    for k in range(objects):
        if k % 4 == 3 and (frame // 30) % 3 == 1:
            continue  # periodically occluded
        x = 40 + k * 55 + (k % 2) * 40 * ((t % 4) - 2)
        y = 80 + (k % 4) * 90
        detections.append(RawDetection("cup", 0.8, (x, y, x + 40, y + 40), k))
    return detections


def percentile(ordered: list[float], fraction: float) -> float:
    return ordered[min(len(ordered) - 1, round(fraction * (len(ordered) - 1)))]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames", type=int, default=3000)
    parser.add_argument("--objects", type=int, default=10)
    parser.add_argument("--fps", type=float, default=15.0)
    args = parser.parse_args()

    config = TemporalConfig()
    memory, detector, policy = TrackMemory(config), EventDetector(config), SpeechPolicy()
    frames = [scene(i, args.objects, args.fps) for i in range(args.frames)]

    tracemalloc.start()
    latencies = []
    events = 0
    for index, detections in enumerate(frames):
        started = time.perf_counter()
        result = memory.update(detections, index / args.fps, index, 640, 480)
        for event in detector.process(memory, result):
            policy.consider(event)
            events += 1
        latencies.append((time.perf_counter() - started) * 1000)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    ordered = sorted(latencies)
    print(f"machine: {platform.machine()} {platform.platform()} python {platform.python_version()}")
    print(f"scene: {args.frames} frames, {args.objects} objects, {args.fps} fps synthetic")
    print(
        f"core latency per frame: median {statistics.median(ordered):.3f} ms, "
        f"p95 {percentile(ordered, 0.95):.3f} ms, p99 {percentile(ordered, 0.99):.3f} ms, "
        f"max {ordered[-1]:.3f} ms"
    )
    print(f"core-only throughput: {1000 / statistics.fmean(ordered):.0f} frames/s")
    print(f"core peak Python allocation (tracemalloc): {peak / 1024:.0f} KiB")
    print(f"events emitted: {events}, live records at end: {len(memory.records)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

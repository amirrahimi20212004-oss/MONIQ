"""Measure generated PCM activity or score normalized MONIQ ASR results."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import resource
import struct
import sys
import time
from itertools import cycle, islice

SAMPLE_RATE = 16_000
FRAME_MS = 20
FRAME_SAMPLES = SAMPLE_RATE * FRAME_MS // 1_000
FRAMES_PER_SECOND = 1_000 // FRAME_MS
FIXTURE_VERSION = 1
PCM_FRAME = struct.Struct(f"<{FRAME_SAMPLES}h")


def fixture(scene):
    """Return one second of labelled PCM. Tones stand in for activity, not speech."""
    # A fixed PCM pattern avoids random seeds and cross-platform sin rounding.
    waveform = (0, 707, 1000, 707, 0, -707, -1000, -707) * (FRAME_SAMPLES // 8)
    if scene == "quiet":
        schedule = [(20, 4, False), (600, 24, True), (20, 10, False), (950, 12, True)]
    elif scene == "noisy":
        schedule = [(20, 4, False), (300, 8, False), (180, 8, True),
                    (1_200, 16, True), (20, 10, False), (600, 4, True)]
    else:
        raise ValueError(f"unknown scene: {scene}")
    return tuple(
        (PCM_FRAME.pack(*(x * amplitude // 1_000 for x in waveform)), active)
        for amplitude, count, active in schedule
        for _ in range(count)
    )


def rms_active(pcm, rms_threshold):
    """A stateless frame-energy baseline, without smoothing or hang-over."""
    samples = PCM_FRAME.unpack(pcm)
    mean_square = sum(sample * sample for sample in samples) / FRAME_SAMPLES
    return mean_square >= rms_threshold ** 2


def activity_metrics(tp, fp, fn, tn):
    def ratio(num, denom):
        return num / denom if denom else None

    return {
        "true_positive_frames": tp, "false_positive_frames": fp,
        "false_negative_frames": fn, "true_negative_frames": tn,
        "precision": ratio(tp, tp + fp), "recall": ratio(tp, tp + fn),
        "f1": ratio(2 * tp, 2 * tp + fp + fn),
    }


def nearest_rank(samples, fraction):
    """Return the nearest-rank percentile of a nonempty set."""
    return sorted(samples)[math.ceil(len(samples) * fraction) - 1]


def word_edits(reference, hypothesis):
    """Return (substitutions, deletions, insertions) for a minimum edit path."""
    prior = [(0, 0, j) for j in range(len(hypothesis) + 1)]
    for i, expected in enumerate(reference, start=1):
        row = [(0, i, 0)]
        for j, actual in enumerate(hypothesis, start=1):
            s, d, k = prior[j - 1]
            if expected == actual:
                row.append((s, d, k))
                continue
            ds, dd, dk = prior[j]
            ins, ind, ink = row[-1]
            # Stable ties prefer the diagonal, then deletion, then insertion.
            row.append(min((s + 1, d, k), (ds, dd + 1, dk), (ins, ind, ink + 1), key=sum))
        prior = row
    return prior[-1]


def score_asr(data):
    """Score already normalized tokens by test condition without echoing text."""
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise ValueError("ASR input must use schema_version 1")
    records = data.get("utterances")
    if not isinstance(records, list) or not records:
        raise ValueError("utterances must be a nonempty list")
    seen = set()
    conditions = {}
    for record in records:
        if not isinstance(record, dict):
            raise ValueError("each utterance must be an object")
        identifier, condition = record.get("id"), record.get("condition")
        if not isinstance(identifier, str) or not identifier or identifier in seen:
            raise ValueError("utterance IDs must be unique nonempty strings")
        if condition not in ("TC-Q", "TC-G", "TC-N", "TC-E"):
            raise ValueError("unrecognized test condition")
        reference, hypothesis = record.get("reference"), record.get("hypothesis")
        for sequence in (reference, hypothesis):
            if not isinstance(sequence, list) or any(
                not isinstance(word, str) or not word or word.split() != [word]
                for word in sequence
            ):
                raise ValueError("reference and hypothesis must be lists of normalized tokens")
        seen.add(identifier)
        s, d, i = word_edits(reference, hypothesis)
        counts = conditions.setdefault(condition, {
            "utterances": 0, "reference_words": 0,
            "substitutions": 0, "deletions": 0, "insertions": 0,
        })
        counts["utterances"] += 1
        counts["reference_words"] += len(reference)
        counts["substitutions"] += s
        counts["deletions"] += d
        counts["insertions"] += i
    for counts in conditions.values():
        denominator = counts["reference_words"]
        errors = counts["substitutions"] + counts["deletions"] + counts["insertions"]
        counts["wer"] = errors / denominator if denominator else None
    return {"schema_version": 1, "mode": "asr_score", "conditions": conditions}


def run(scene, seconds, rms_threshold, paced=False):
    if not 1 <= seconds <= 1_800:
        raise ValueError("seconds must be in [1, 1800]")
    if not 1 <= rms_threshold <= 32_767:
        raise ValueError("rms-threshold must be in [1, 32767]")
    frames = fixture(scene)
    count = seconds * FRAMES_PER_SECOND
    stream_hash = hashlib.sha256()
    processing_ns = []
    paced_lateness_ns = []
    tp = fp = fn = tn = 0
    cpu_start = time.process_time_ns()
    wall_start = time.monotonic_ns()

    for index, (pcm, expected) in enumerate(islice(cycle(frames), count), start=1):
        if paced:
            # Frames are available at their end time, without feeding future audio.
            release = wall_start + index * FRAME_MS * 1_000_000
            while (remaining := release - time.monotonic_ns()) > 0:
                time.sleep(remaining / 1e9)
            paced_lateness_ns.append(max(0, time.monotonic_ns() - release))

        begin = time.perf_counter_ns()
        observed = rms_active(pcm, rms_threshold)
        processing_ns.append(time.perf_counter_ns() - begin)

        stream_hash.update(pcm)
        stream_hash.update(bytes([expected]))
        if observed:
            tp += expected
            fp += not expected
        else:
            fn += expected
            tn += not expected

    elapsed = (time.monotonic_ns() - wall_start) / 1e9
    cpu_seconds = (time.process_time_ns() - cpu_start) / 1e9
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # macOS reports bytes and Linux reports KiB.
    rss_bytes = None
    if sys.platform == "darwin":
        rss_bytes = peak
    elif sys.platform.startswith("linux"):
        rss_bytes = peak * 1_024

    return {
        "schema_version": 1,
        "fixture": {
            "kind": "synthetic_tones", "version": FIXTURE_VERSION, "scene": scene,
            "sample_rate_hz": SAMPLE_RATE, "frame_ms": FRAME_MS,
            "input_seconds": seconds, "frame_count": count,
            "pcm_and_labels_sha256": stream_hash.hexdigest(),
        },
        "baseline": {"name": "frame_rms", "threshold_pcm_units": rms_threshold},
        "environment": {
            "system": platform.system(), "release": platform.release(),
            "machine": platform.machine(), "python": platform.python_version(),
        },
        "mode": "paced" if paced else "accelerated",
        "activity": activity_metrics(tp, fp, fn, tn),
        "measurement": {
            "wall_seconds": elapsed, "process_cpu_seconds": cpu_seconds,
            "process_peak_rss_bytes": rss_bytes,
            "wall_rtf": None if paced else elapsed / seconds,
            "frame_compute_p50_ms": nearest_rank(processing_ns, 0.50) / 1e6,
            "frame_compute_p95_ms": nearest_rank(processing_ns, 0.95) / 1e6,
            "paced_input_lateness_p95_ms": (
                nearest_rank(paced_lateness_ns, 0.95) / 1e6 if paced else None
            ),
        },
        "scope": "Synthetic frame activity and harness timing only. No end-to-end acceptance result.",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--asr-results", help="score a local JSON file of pre-normalized ASR tokens")
    parser.add_argument("--scene", choices=("quiet", "noisy"), default="quiet")
    parser.add_argument("--seconds", type=int, default=30, help="generated input duration")
    parser.add_argument("--rms-threshold", type=int, default=200)
    parser.add_argument("--paced", action="store_true", help="release PCM at audio rate")
    args = parser.parse_args(argv)
    try:
        if args.asr_results:
            with open(args.asr_results, "rb") as file:
                payload = file.read()
            report = score_asr(json.loads(payload))
            report["input_sha256"] = hashlib.sha256(payload).hexdigest()
        else:
            report = run(args.scene, args.seconds, args.rms_threshold, args.paced)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())

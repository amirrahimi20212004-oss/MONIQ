#!/usr/bin/env python3
"""Offline detector-only pass over a recording at a low confidence floor.

The live trace only sees detections above the configured threshold (0.55),
because Ultralytics filters them before ByteTrack. This tool runs YOLO
*without* a tracker on recorded footage to capture the full per-frame
confidence distribution, so claims about the threshold can be tested
instead of assumed. It never touches the live pipeline.

    YOLO_OFFLINE=1 python tools/detect_trace.py recordings/S2/S2-rep1-....mp4
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR))

import cv2  # noqa: E402

from second_sight import DEFAULT_MODEL_PATH, IMAGE_SIZE, load_model  # noqa: E402
from second_sight_diag.recorder import read_timestamps, sidecar_paths  # noqa: E402
from second_sight_diag.trace import TraceWriter, _r, bbox_list, environment_info  # noqa: E402


def detections_for(result, names) -> list[dict]:
    boxes = getattr(result, "boxes", None)
    if boxes is None:
        return []
    out = []
    for cls, conf, xyxy in zip(boxes.cls.tolist(), boxes.conf.tolist(), boxes.xyxy.tolist()):
        out.append({"cls": int(cls), "label": str(names[int(cls)]), "conf": _r(conf), "bbox": bbox_list(xyxy)})
    return out


def run(video: Path, model, writer: TraceWriter, conf: float, image_size: int, max_det: int) -> int:
    timestamps_path, _ = sidecar_paths(video)
    timestamps = read_timestamps(video) if timestamps_path.exists() else None
    capture = cv2.VideoCapture(str(video))
    if not capture.isOpened():
        raise OSError(f"cannot open {video}")
    index = 0
    try:
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            results = model.predict(frame, conf=conf, imgsz=image_size, max_det=max_det, verbose=False)
            writer.frame(
                video_frame=index,
                timestamp=None if timestamps is None or index >= len(timestamps) else timestamps[index],
                detections=detections_for(results[0], model.names),
            )
            index += 1
    finally:
        capture.release()
    return index


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("video", type=Path)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL_PATH)
    parser.add_argument("--conf", type=float, default=0.05, help="Confidence floor (default 0.05)")
    parser.add_argument("--image-size", type=int, default=IMAGE_SIZE)
    parser.add_argument("--max-det", type=int, default=50)
    args = parser.parse_args(argv)

    model = load_model(args.model)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    out = PROJECT_DIR / "logs" / "detect" / f"{args.video.stem}-conf{args.conf}-{stamp}.jsonl"
    writer = TraceWriter(out)
    try:
        writer.start(tool="detect_trace", video=str(args.video), conf_floor=args.conf,
                     image_size=args.image_size, max_det=args.max_det, tracker=None,
                     environment=environment_info())
        frames = run(args.video, model, writer, args.conf, args.image_size, args.max_det)
        writer.end(frames=frames)
    finally:
        writer.close()
    print(f"{frames} frames -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

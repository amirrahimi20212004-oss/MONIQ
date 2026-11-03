#!/usr/bin/env python3
"""Record one SS-002 scene from the camera, with per-frame timestamps.

No YOLO runs while recording, so the full camera rate is captured. Files go
to recordings/<scene>/ (Git-ignored). Nothing is uploaded anywhere.

Examples:
    python tools/record_session.py --list
    python tools/record_session.py --scene S1 --rep 1
    python tools/record_session.py --scene S5 --rep 2 --codec mjpg
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from datetime import datetime
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR))

import cv2  # noqa: E402

from second_sight import CAMERA_INDEX, open_camera  # noqa: E402
from second_sight_diag.recorder import CODEC_FALLBACKS, CODECS, record_session, sidecar_paths  # noqa: E402
from second_sight_diag.scenes import SCENES  # noqa: E402
from second_sight_diag.trace import environment_info  # noqa: E402

PREVIEW_WIDTH = 960


def make_preview(scene, window: str):
    marker_keys = {ord(k): k for k in scene.markers}

    def show(frame, elapsed: float):
        height, width = frame.shape[:2]
        scale = PREVIEW_WIDTH / width
        small = cv2.resize(frame, (PREVIEW_WIDTH, int(height * scale)))
        text = f"{scene.scene_id} {elapsed:5.1f}/{scene.seconds}s  keys: " + " ".join(
            f"{k}={v}" for k, v in scene.markers.items()
        ) + "  q=stop"
        cv2.rectangle(small, (0, 0), (PREVIEW_WIDTH, 24), (0, 0, 0), -1)
        cv2.putText(small, text, (6, 17), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
        cv2.imshow(window, small)
        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            return "q"
        return marker_keys.get(key)

    return show


def warm_up_preview(camera, preview, seconds: float, clock=time.monotonic, announce=print) -> int:
    """Show live frames for `seconds` before recording; returns frames shown.

    Without a preview this is a plain countdown. Keys pressed now are ignored.
    """
    start = clock()
    shown = 0
    last_announced = None
    while clock() - start < seconds:
        remaining = math.ceil(seconds - (clock() - start))
        if remaining != last_announced:
            announce(f"Recording starts in {remaining}...")
            last_announced = remaining
        if preview is None:
            time.sleep(0.05)
            continue
        ok, frame = camera.read()
        remaining_s = seconds - (clock() - start)
        if remaining_s <= 0:
            break
        if ok and frame is not None and getattr(frame, "size", 0):
            preview(frame, -remaining_s)
            shown += 1
    return shown


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--list", action="store_true", help="Show the scene catalogue and exit")
    parser.add_argument("--scene", choices=sorted(SCENES, key=lambda s: int(s[1:])))
    parser.add_argument("--rep", type=int, help="Repetition number (1-3)")
    parser.add_argument("--seconds", type=float, help="Override the scene duration")
    parser.add_argument("--camera-index", type=int, default=CAMERA_INDEX)
    parser.add_argument("--codec", choices=sorted(CODECS), default="avc1",
                        help="avc1 (H.264, small) or mjpg (larger, fewer compression artefacts)")
    parser.add_argument("--strict-codec", action="store_true",
                        help="Fail instead of falling back (avc1 -> mp4v) when the encoder is "
                             "unavailable on this platform")
    parser.add_argument("--countdown", type=int, default=5, help="Seconds before recording starts")
    parser.add_argument("--no-preview", action="store_true", help="No window (markers unavailable)")
    parser.add_argument("--notes", default="", help="Free-text notes saved in the metadata")
    parser.add_argument("--out-dir", type=Path, default=PROJECT_DIR / "recordings")
    args = parser.parse_args(argv)

    if args.list:
        for scene in SCENES.values():
            print(f"{scene.scene_id:4s} {scene.title} ({scene.seconds}s, camera {scene.camera})")
            for step in scene.steps:
                print(f"       - {step}")
            print(f"       markers: {scene.markers}")
        return 0
    if args.scene is None or args.rep is None:
        parser.error("--scene and --rep are required (or use --list)")
    if args.rep < 1:
        parser.error("--rep must be >= 1")

    scene = SCENES[args.scene]
    seconds = args.seconds or scene.seconds
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    video_path = args.out_dir / scene.scene_id / f"{scene.scene_id}-rep{args.rep}-{stamp}{CODECS[args.codec]}"

    print(f"Scene {scene.scene_id}: {scene.title} - {seconds:.0f} s, camera {scene.camera}")
    for step in scene.steps:
        print(f"  - {step}")
    print(f"Markers: {scene.markers}   (press in the preview window)")

    camera = open_camera(args.camera_index)
    if camera is None:
        return 3
    try:
        reported_fps = camera.get(cv2.CAP_PROP_FPS) or None
        window = f"Second Sight recorder - {scene.scene_id}"
        preview = None if args.no_preview else make_preview(scene, window)
        # Open the preview window during the countdown so creating it does not
        # delay the first recorded frame (measured: ~0.23 s on this Mac).
        warm_up_preview(camera, preview, args.countdown)
        print("Measuring the camera's frame rate (~2 s, not recorded), then RECORDING.")
        result = record_session(
            camera,
            video_path,
            duration_s=seconds,
            codec=args.codec,
            reported_fps=reported_fps,
            writer_factory=cv2.VideoWriter,
            fourcc=cv2.VideoWriter_fourcc,
            reader_factory=cv2.VideoCapture,
            codec_fallbacks=() if args.strict_codec else CODEC_FALLBACKS.get(args.codec, ()),
            preview=preview,
            metadata={
                "scene_id": scene.scene_id,
                "scene_title": scene.title,
                "scene_steps": list(scene.steps),
                "marker_meanings": scene.markers,
                "camera_setup": scene.camera,
                "repetition": args.rep,
                "camera_index": args.camera_index,
                "requested_seconds": seconds,
                "started_wall": datetime.now().isoformat(timespec="seconds"),
                "notes": args.notes,
                "environment": environment_info(),
            },
        )
    except (RuntimeError, ValueError, FileExistsError) as error:
        print(f"Recording failed: {error}")
        return 4
    finally:
        camera.release()
        if not args.no_preview:
            try:
                cv2.destroyAllWindows()
            except cv2.error:
                pass

    _, meta_path = sidecar_paths(video_path)
    meta = json.loads(meta_path.read_text())
    print(f"Camera reported {meta['camera_reported_fps']} fps; measured "
          f"{meta['calibration_measured_fps']} fps; video saved at {meta['container_fps']} fps "
          f"({meta['container_fps_source']})")
    if meta["codec_fallback_used"]:
        print(f"WARNING: {meta['codec_requested']} encoder unavailable on this platform; recorded "
              f"with {meta['codec']}. Do not pool with {meta['codec_requested']} recordings "
              "without a detection-equivalence check.")
    decode = meta["post_recording_decode"]
    if decode and not decode["matches_frames_written"]:
        print(f"WARNING: decoded {decode['frames_decoded']} frames but wrote {result.frames_written}.")
    print(f"Stopped by: {result.stopped_by}")
    print(f"Captured {result.frames_captured} frames in {result.duration_s:.1f} s; "
          f"written {result.frames_written}, recorder dropped {result.recorder_dropped}, "
          f"read failures {result.read_failures}, markers {len(result.markers)}")
    print(f"Video:      {result.video_path}")
    print(f"Timestamps: {result.timestamps_path}")
    print(f"Metadata:   {meta_path}")
    if result.recorder_dropped:
        print("WARNING: the recorder dropped frames; consider --codec avc1 or closing other apps.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

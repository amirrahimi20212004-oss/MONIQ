# SS-002 — Recording the ten controlled scenes

Everything stays on this Mac. `recordings/` and `logs/` are excluded from Git;
nothing is uploaded. Tracking behaviour is unchanged in this phase.

## Before you start

```bash
cd ~/Second-Sight
source .venv/bin/activate
export YOLO_OFFLINE=1        # stops Ultralytics' anonymous analytics
python tools/record_session.py --list
python second_sight.py --camera-smoke-test --max-frames 30
```

- Grant the terminal camera access (System Settings → Privacy & Security → Camera).
- Mount the camera on a stand for every scene except S8.
- Use the same room, lighting and camera position for all three repetitions.
- Close other heavy apps. Check the "recorder dropped" count printed at the
  end of each recording; it should be 0.

## Recording

Each command shows a live preview during a 5 s countdown (so opening the
window does not delay the first recorded frame), spends about 2 s on a frame
rate pre-roll (discarded, not recorded), then records. A preview window shows the
elapsed time. **Press the number keys in the preview window** at the moments
the scene describes (for example 1 = occlusion starts, 2 = occlusion ends);
they are saved against the exact frame. Press `q` to stop early.

```bash
for rep in 1 2 3; do
  python tools/record_session.py --scene S1  --rep $rep   # static desk, 60 s
  python tools/record_session.py --scene S2  --rep $rep   # person cut off at right edge, 60 s
  python tools/record_session.py --scene S3  --rep $rep   # person centred, 60 s
  python tools/record_session.py --scene S4  --rep $rep   # phone raised in front of body, 60 s
  python tools/record_session.py --scene S5  --rep $rep   # phone covered 1 s / 3 s / 6 s, 60 s
  python tools/record_session.py --scene S6  --rep $rep   # phone slid, cup still, 45 s
  python tools/record_session.py --scene S7  --rep $rep   # two identical cups swap, 45 s
  python tools/record_session.py --scene S8  --rep $rep   # camera pan, 45 s
  python tools/record_session.py --scene S9  --rep $rep   # phone 20 cm from lens, 45 s
  python tools/record_session.py --scene S10 --rep $rep   # empty scene, 30 s
done
```

Run them one at a time if you prefer; each prints its own instructions.
Add `--notes "..."` to record anything unusual (lighting, who was present).

Output per recording, e.g. `recordings/S5/`:

| File | Contents |
|---|---|
| `S5-rep1-<time>.mp4` | H.264 video, frames in capture order |
| `S5-rep1-<time>.timestamps.csv` | One row per captured frame: sequential capture index, video frame number (`-1` = dropped by the recorder), monotonic and wall capture time, time blocked in `camera.read()` (`read_ms`), recorder time outside it (`outside_read_ms`), gap, marker key |
| `S5-rep1-<time>.meta.json` | Scene, camera, codec, reported vs pre-roll fps, **nominal** container fps, duration, median fps, fps in each 1 s window, long gaps attributed to camera wait or recorder delay, timestamp semantics, markers |

### Timing: what to trust

- **The timestamps CSV is the only authoritative timing.** Scientific replay
  (`second_sight_v03.py --replay`, `tools/detect_trace.py`) uses it.
- Timestamps are **application read times**: taken immediately after
  `camera.read()` returns. Sensor exposure timestamps are not available
  through OpenCV's AVFoundation capture path.
- **The video file's frame rate is nominal.** The camera's rate varies during
  a recording (measured: 16–30 fps within one minute), so a player may show
  the wrong duration and per-frame times (e.g. the S1-rep2 diagnostic plays
  73.5 s for 60 s of capture). Check `container_to_capture_duration_ratio`.
  Do not read event times off a video player; use frame numbers and the CSV.
- A long gap shows when a frame arrived, not why. `attributed_to` says
  whether the recorder was waiting inside `camera.read()` or busy outside it;
  **neither proves a physical camera frame was dropped**. The per-row
  `camera_frames_skipped_est` uses the nominal period and is indicative only.
- Recordings made before these fixes keep their original files: their
  `capture_wall` was taken after the preview (up to ~0.23 s late) and they
  have no `outside_read_ms` column. Their monotonic timestamps are correct.

Disk use (measured on synthetic 1080p content): avc1 ≈ 0.3 MB/s, so all 30
recordings ≈ 0.5 GB. `--codec mjpg` is ≈ 13 MB/s (≈ 20 GB in total).

### Codec fidelity (measured, limited evidence)

Compression changes pixels, so detector confidences on recorded footage
differ slightly from live. On 30 frames of `camera1.jpg` content:

| Codec | Median person-confidence shift vs uncompressed | Largest shift |
|---|---|---|
| avc1 (default) | −0.002 | 0.071 |
| mjpg | +0.038 | 0.149 |
| mp4v | +0.059 | 0.151 |

Offline replay is therefore **close to, not identical with,** live input.
Results near a confidence threshold must be interpreted with this margin.

## Traced live run (optional, same protocol)

To record what the live system does while a scene happens:

```bash
python second_sight_v03.py --trace --log-events --no-audio
```

The trace (`logs/trace-*.jsonl`) has, per processed frame:

- **timing:** read wait, inference, extract, pipeline, overlay, display, loop;
- **frame-level gaps:** `gap_s` and `camera_frames_skipped_est`, kept separate
  from object visibility;
- **`detector`:** boxes handed to ByteTrack (class, confidence, box), i.e.
  after NMS at `--confidence`;
- **`tracker_outputs`:** ByteTrack's tracks, each with the index of the
  detection it was associated with, plus ByteTrack's confirmed, unconfirmed
  and lost counts;
- **`consumed`:** what V0.3 actually received, with
  `passthrough_without_ids`;
- record states, events and speech requests.

A detection present in `detector` but absent from `tracker_outputs` points to
association or confirmation; no detection at all points to the detector.
Neither proves anything about physical identity.

## Full confidence distributions (offline, after recording)

The live trace cannot see detections below `--confidence`. To check the
threshold hypothesis on the recorded footage:

```bash
python tools/detect_trace.py recordings/S2/S2-rep1-<time>.mp4 --conf 0.05
```

This runs YOLO without a tracker and writes every detection ≥ 0.05 to
`logs/detect/`. It does not touch the live pipeline.

## Replay

```bash
python second_sight_v03.py --replay recordings/S5/S5-rep1-<time>.mp4 \
    --no-audio --no-display --trace --log-events
```

Replay uses the real capture timestamps from the sidecar CSV. It processes
every recorded frame. The live loop processes about every second frame, so
replay is not yet a faithful model of live frame dropping. That belongs to
the experiment phase.

# Second Sight V0.3

Second Sight is a cautious object-awareness prototype for macOS. It keeps the
working configuration from V0.2:

- OpenCV AVFoundation camera index `1`
- local `yolo11n.pt` model
- Ultralytics `model.track(..., tracker="bytetrack.yaml", persist=True)`
- macOS `say` announcements

V0.3 adds bounded object histories, ByteTrack-based continuity, image-plane
left/right motion labels, expiring visual memory, and a single priority audio
worker. The worker plays a short stereo-weighted cue (via `afplay`) before its
spoken message, so cues and speech never overlap or block camera inference.

## Important limits

This is not a navigation or safety device. One camera cannot reliably determine
distance, collision risk, a safe route, or whether apparent size change means an
object is approaching. V0.3 therefore never says “move”, “stop”, “safe”, or
“collision”, and it treats expansion only as **larger in image** in the preview.
Image motion can also result from the wearer moving the camera.

Stereo cue direction requires a stereo output device; a mono speaker will not
produce a directional effect. Use `--no-cues` to keep spoken announcements only.

## Run

```bash
cd ~/Second-Sight
source .venv/bin/activate
python second_sight.py
```

Press `Q` in the video window to quit. The default camera is intentionally
index `1`; do not omit or change it unless the original hardware setup changes.

Useful variants:

```bash
# Preview with speech but no stereo cue tones
python second_sight.py --no-cues

# A finite, silent full-inference run (useful for a supervised check)
python second_sight.py --no-audio --no-display --max-frames 120
```

## Checks

Run the camera-free validation suite:

```bash
cd ~/Second-Sight
source .venv/bin/activate
python -m unittest -v test_second_sight_v03.py
python -m py_compile second_sight.py test_second_sight_v03.py
```

The tests use synthetic image frames for movement and memory, validate
priority/non-overlapping audio scheduling without playing audio, and simulate a
closed camera without accessing hardware.

## Linux and GitHub Codespaces

`.devcontainer/` builds a CPU-only, headless Linux environment that installs
the pinned dependencies (lab packages hash-verified) and runs the full test
suite. The camera, speech and audio cues are macOS-only and stay inactive on
Linux. See `docs/linux-codespaces.md` for the differences, the recorder's
codec fallback and the recommended machine size.

## Controlled real-camera check (only with permission and supervision)

First allow the terminal application (or the IDE running Python) to access the
camera in **System Settings → Privacy & Security → Camera**. With a clear indoor
scene and a second person supervising, verify that AVFoundation camera index `1`
can deliver a small bounded sample:

```bash
cd ~/Second-Sight
source .venv/bin/activate
python second_sight.py --camera-smoke-test --max-frames 30
```

Then, if that passes, run a supervised 120-frame full-inference check with no
audio and no display:

```bash
python second_sight.py --no-audio --no-display --max-frames 120
```

Do this only in a static, controlled indoor space with harmless objects. Do not
use the result while walking, crossing roads, or making mobility decisions.

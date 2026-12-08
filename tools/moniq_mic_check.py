"""MONIQ Stage 0 (task S0-06): prove the microphone path works, with numbers.

Records a short clip, reports its level, optionally plays it back. Nothing is
saved to disk unless --save is given (privacy rule SR-PRIV-02).

    python tools/moniq_mic_check.py --list          # show audio devices
    python tools/moniq_mic_check.py                  # 5 s from the default input
    python tools/moniq_mic_check.py --device 1       # a specific input

Needs `numpy` and `sounddevice` in the active virtual environment.

On macOS, an app without microphone permission receives digital silence, not
an error. The "SILENT" verdict below is how that failure shows up.
"""

from __future__ import annotations

import argparse
import math
import sys
import wave
from typing import Dict, Optional, Sequence

SILENT_RMS_DBFS = -70.0  # below this, treat the clip as no signal
QUIET_RMS_DBFS = -50.0  # below this, signal is present but very low
CLIP_LEVEL = 0.999
CLIP_FRACTION_LIMIT = 0.001


def to_dbfs(value: float) -> float:
    return 20.0 * math.log10(value) if value > 0 else float("-inf")


def analyse(samples) -> Dict[str, float]:
    """Level statistics for mono float samples in [-1, 1]."""
    import numpy as np

    x = np.asarray(samples, dtype=np.float64).reshape(-1)
    if x.size == 0:
        raise ValueError("no samples recorded")
    peak = float(np.max(np.abs(x)))
    rms = float(np.sqrt(np.mean(x * x)))
    return {
        "samples": float(x.size),
        "peak_dbfs": to_dbfs(peak),
        "rms_dbfs": to_dbfs(rms),
        "clipped_fraction": float(np.mean(np.abs(x) >= CLIP_LEVEL)),
        "dc_offset": float(np.mean(x)),
    }


def verdict(stats: Dict[str, float]) -> str:
    if stats["rms_dbfs"] < SILENT_RMS_DBFS:
        return ("SILENT: no signal. On macOS check System Settings > Privacy & "
                "Security > Microphone for your terminal or IDE, then retry.")
    if stats["clipped_fraction"] > CLIP_FRACTION_LIMIT:
        return "CLIPPING: input too loud; lower the input level or move the mic away."
    if stats["rms_dbfs"] < QUIET_RMS_DBFS:
        return "QUIET: signal present but very low; speak during the recording or raise input level."
    return "OK: signal present, not clipping."


def save_wav(path: str, samples, rate: int) -> None:
    import numpy as np

    pcm = (np.clip(np.asarray(samples).reshape(-1), -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(pcm.tobytes())


def main(argv: Optional[Sequence[str]] = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--list", action="store_true", help="list audio devices and exit")
    p.add_argument("--device", type=int, default=None, help="input device index")
    p.add_argument("--seconds", type=float, default=5.0)
    p.add_argument("--rate", type=int, default=16000, help="sample rate (Hz)")
    p.add_argument("--no-playback", action="store_true")
    p.add_argument("--save", metavar="PATH", help="write the clip as 16-bit WAV (not committed)")
    args = p.parse_args(argv)

    try:
        import sounddevice as sd
    except ImportError:
        print("sounddevice is not installed in this environment: pip install sounddevice")
        return 2

    if args.list:
        print(sd.query_devices())
        return 0

    device = args.device if args.device is not None else sd.default.device[0]
    info = sd.query_devices(device, "input")
    print("Input device %s: %s" % (device, info["name"]))
    print("Recording %.1f s at %d Hz. Speak normally now..." % (args.seconds, args.rate))
    clip = sd.rec(int(args.seconds * args.rate), samplerate=args.rate,
                  channels=1, dtype="float32", device=device)
    sd.wait()

    stats = analyse(clip)
    print("Peak: %.1f dBFS | RMS: %.1f dBFS | clipped: %.3f%% | DC offset: %.4f"
          % (stats["peak_dbfs"], stats["rms_dbfs"],
             100 * stats["clipped_fraction"], stats["dc_offset"]))
    result = verdict(stats)
    print("Verdict: " + result)

    if args.save:
        save_wav(args.save, clip, args.rate)
        print("Saved to %s (do not commit recordings)" % args.save)
    if not args.no_playback and not result.startswith("SILENT"):
        print("Playing back...")
        sd.play(clip, args.rate)
        sd.wait()
        print("Playback finished. Did you hear your own voice clearly? Record yes/no in the log.")
    return 0 if result.startswith(("OK", "QUIET")) else 1


if __name__ == "__main__":
    sys.exit(main())

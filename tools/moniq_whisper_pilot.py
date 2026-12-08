"""Compare Whisper tiny.en with the existing MONIQ generated-speech pilot."""

import argparse
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

from tools.moniq_benchmark import score_asr
from tools.moniq_zipformer_pilot import PHRASES, make_fixture, sha256_file, tokens

TINY_EN_SHA256 = "921e4cf8686fdd993dcd081a5da5b6c365bfde1162e72b08d75ac75289920b1f"


def run_measured(command):
    """On macOS, wait4 reports peak child RSS in bytes."""
    with tempfile.TemporaryFile() as errors:
        start = time.perf_counter()
        with subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=errors) as process:
            _, status, usage = os.wait4(process.pid, 0)
            process.returncode = os.waitstatus_to_exitcode(status)
        elapsed = time.perf_counter() - start
        if process.returncode:
            errors.seek(0)
            tail = errors.read().decode("utf-8", errors="replace").strip().splitlines()[-3:]
            raise RuntimeError(f"Whisper exited with status {process.returncode}: {' '.join(tail)}")
    return elapsed, usage.ru_maxrss


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("whisper_cli", type=Path)
    parser.add_argument("model", type=Path)
    args = parser.parse_args()
    binary_hash = sha256_file(args.whisper_cli)
    model_hash = sha256_file(args.model)
    if model_hash != TINY_EN_SHA256:
        parser.error("model does not match the published tiny.en checksum")

    with tempfile.TemporaryDirectory(prefix="moniq-whisper-") as folder:
        fixtures = [make_fixture(folder, number, phrase)
                    for number, phrase in enumerate(PHRASES, start=1)]
        command = [
            str(args.whisper_cli.resolve()),
            "-m", str(args.model.resolve()), "-l", "en", "-t", "2",
            "-bs", "1", "-bo", "1", "-ng", "-nf", "-nt", "-otxt",
            *(str(wav) for wav, _, _ in fixtures),
        ]
        wall, rss = run_measured(command)
        records = []
        for phrase, (wav, _, item) in zip(PHRASES, fixtures):
            transcript = Path(f"{wav}.txt").read_text(encoding="utf-8")
            records.append({"id": item["id"], "condition": "TC-Q",
                            "reference": tokens(phrase), "hypothesis": tokens(transcript)})

    input_seconds = sum(item["frames"] for _, _, item in fixtures) / 16000
    print(json.dumps({
        "scope": "Synthesized quiet speech, whole-clip replay, no acoustic capture or display.",
        "voice": "macOS Samantha en_US at 175 wpm",
        "fixtures": [item for _, _, item in fixtures],
        "model_sha256": model_hash, "whisper_cli_sha256": binary_hash,
        "scores": score_asr({"schema_version": 1, "utterances": records})["conditions"]["TC-Q"],
        "input_seconds": input_seconds, "process_wall_seconds": wall,
        "process_wall_rtf": wall / input_seconds,
        "process_peak_rss_bytes": rss,
    }, indent=2))


if __name__ == "__main__":
    main()

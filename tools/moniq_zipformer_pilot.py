"""Run a small Mac-only Zipformer pilot on generated speech."""

import argparse
import hashlib
import json
import re
import resource
import struct
import subprocess
import tempfile
import time
import wave
from pathlib import Path

from tools.moniq_benchmark import score_asr

PHRASES = (
    "The baker put the fresh bread on the shelf.",
    "Please leave the blue umbrella by the door.",
    "We can meet outside the library after lunch.",
    "Turn the page when the bell rings.",
    "A small boat crossed the lake before sunrise.",
    "Did you hear the kettle in the kitchen?",
)
MODEL_STEM = "epoch-99-avg-1-chunk-16-left-128"


def tokens(text):
    return re.findall(r"[a-z]+(?:'[a-z]+)?", text.lower())


def sha256_file(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def make_fixture(folder, number, phrase):
    name = f"synthetic-{number:02d}"
    aiff = Path(folder) / f"{name}.aiff"
    wav = Path(folder) / f"{name}.wav"
    subprocess.run(["say", "-v", "Samantha", "-r", "175", "-o", str(aiff), phrase], check=True)
    subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16@16000", "-c", "1",
                    str(aiff), str(wav)], check=True)
    with wave.open(str(wav), "rb") as reader:
        if (reader.getnchannels(), reader.getsampwidth(), reader.getframerate()) != (1, 2, 16000):
            raise ValueError("expected 16 kHz mono signed 16-bit WAV")
        sample_count = reader.getnframes()
        pcm = reader.readframes(sample_count)
    metadata = {"id": name, "pcm_sha256": hashlib.sha256(pcm).hexdigest(),
                "frames": sample_count}
    return wav, pcm, metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model_dir", type=Path)
    args = parser.parse_args()
    import sherpa_onnx

    files = {
        part: args.model_dir / f"{part}-{MODEL_STEM}.int8.onnx"
        for part in ("encoder", "decoder", "joiner")
    }
    files["tokens"] = args.model_dir / "tokens.txt"
    digests = {path.name: sha256_file(path) for path in files.values()}
    start = time.perf_counter()
    recognizer = sherpa_onnx.OnlineRecognizer.from_transducer(
        **{key: str(value) for key, value in files.items()},
        num_threads=2, sample_rate=16000, feature_dim=80, provider="cpu",
        decoding_method="greedy_search",
    )
    load_seconds = time.perf_counter() - start
    records, fixtures = [], []
    total_input = total_decode = 0.0
    with tempfile.TemporaryDirectory(prefix="moniq-zipformer-") as folder:
        for number, phrase in enumerate(PHRASES, start=1):
            _, pcm, metadata = make_fixture(folder, number, phrase)
            samples = [sample / 32768 for (sample,) in struct.iter_unpack("<h", pcm)]
            fixtures.append(metadata)
            total_input += metadata["frames"] / 16000
            start = time.perf_counter()
            stream = recognizer.create_stream()
            for offset in range(0, len(samples), 320):
                stream.accept_waveform(16000, samples[offset:offset + 320])
                while recognizer.is_ready(stream):
                    recognizer.decode_stream(stream)
            stream.accept_waveform(16000, [0.0] * 4800)
            stream.input_finished()
            while recognizer.is_ready(stream):
                recognizer.decode_stream(stream)
            hypothesis = recognizer.get_result(stream)
            total_decode += time.perf_counter() - start
            records.append({"id": metadata["id"], "condition": "TC-Q",
                            "reference": tokens(phrase), "hypothesis": tokens(hypothesis)})
    scores = score_asr({"schema_version": 1, "utterances": records})["conditions"]["TC-Q"]
    print(json.dumps({
        "scope": "Synthesized quiet speech, accelerated replay, no acoustic capture or display.",
        "voice": "macOS Samantha en_US at 175 wpm",
        "fixtures": fixtures, "model_sha256": digests, "scores": scores,
        "model_load_seconds": load_seconds, "input_seconds": total_input,
        "decode_seconds": total_decode, "decode_rtf": total_decode / total_input,
        "process_peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    }, indent=2))


if __name__ == "__main__":
    main()

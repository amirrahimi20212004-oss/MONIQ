# MONIQ V1 — Software specification

| Item | Value |
|---|---|
| Version | 0.2 (2026-12-08) |
| Status | AP-D candidate shortlist and runtime plan for owner review. See [testing protocol](TESTING_PROTOCOL.md#4-ap-d-component-benchmark-plan). |

## 1. Repository conventions (in force)

| Rule | Detail |
|---|---|
| Packages | MONIQ code lives in `moniq_*` packages at the repository root (2.0 §3.1). A package is created when the first code that needs it is written, not before |
| Stable vs experimental | Stable code in `moniq_*` packages with tests. Experiments in `experiments/moniq/<YYYY-MM-DD>-<name>/` with a README stating question, method, result. Experimental code is never imported by stable code |
| Second Sight code | Unchanged (`second_sight_*`). MONIQ code must not import `second_sight.py` / `second_sight_v03.py`. Lab infrastructure may be moved into `moniq_eval` with history when needed |
| Tests | `python -m unittest discover` must pass. New code needs tests |
| Dependencies | Every new dependency recorded in §3 with licence and reason. Pinned in `requirements*.txt` |
| Data | Audio, recordings and model weights never committed (`.gitignore`) |
| Tools | Developer CLI scripts in `tools/` (stdlib where possible) |

## 2. Existing MONIQ software

| File | Purpose | Requirement |
|---|---|---|
| `tools/moniq_env_check.py` | Stage 0: report the development machine's chip, memory, OS, Python and audio inputs without serials or personal paths | Stage 0 A0.2 |
| `tools/moniq_trace_check.py` | Every requirement in `SYSTEM_REQUIREMENTS.md` is traced in `TECHNICAL_ARCHITECTURE.md` §10, and no undefined ID is cited. Run after any requirement or architecture change | Doc consistency (directive §9) |
| `tools/moniq_mic_check.py` | Stage 0: record a clip, report peak/RMS dBFS, detect digital silence (macOS permission failure) and clipping, play back. Saves nothing unless `--save` | Stage 0 A0.2 |
| `tools/moniq_benchmark.py` | AP-F initial harness: generated audio-activity replay, CPU/memory/frame timing, fixture fingerprints and condition-level ASR word-error scoring from normalized tokens | Stage 2 evidence preparation |

## 3. Dependency and model register

| Name | Version | Licence | Used for | Added | Reason |
|---|---|---|---|---|---|
| numpy | as installed (record in S0-06) | BSD-3-Clause | Audio arrays | 2026-12-08 | Already a repository dependency |
| sounddevice | as installed (record in S0-06) | MIT (bundles PortAudio, MIT) | Microphone capture and playback | 2026-12-08 | Smallest maintained PortAudio binding; no compiler needed on macOS |

**MacBook environment rule (8 GB RAM, low disk):** the MONIQ `.venv` gets only MONIQ dependencies. Do **not** install the Second Sight `requirements.txt` (PyTorch, Ultralytics, OpenCV: several GB) on the MacBook unless a MONIQ task needs it.

## 4. AP-D model and runtime shortlist

Sources checked 2026-12-08. Sizes are published artifact sizes or sums of the listed files. The runtime, peak RAM, working disk, latency, accuracy and energy columns for the actual hosts belong in the run record. All candidates are currently unmeasured by MONIQ. See [logical architecture](TECHNICAL_ARCHITECTURE.md) and [benchmark plan](TESTING_PROTOCOL.md#4-ap-d-component-benchmark-plan).

| Function | Candidate and published size | Runtime and role | Licence / access to verify at pinning |
|---|---|---|---|
| Shared front end and voice activity | Frame energy with adaptive noise floor and hang-over. No weights. | Native CPU baseline on both hosts. Compare quiet-speech and onset misses against Silero. | MONIQ implementation. |
| Shared front end and voice activity | Silero VAD v6.2 ONNX. Publisher reports approximately 260k parameters. Record the exact 16 kHz artifact byte count at pinning. | ONNX Runtime on both hosts. Compare activation cost and first-word clipping. | MIT. [Publisher and model variants](https://github.com/snakers4/silero-vad/wiki/Version-history-and-Available-Models) · [repository licence](https://github.com/snakers4/silero-vad) |
| Live captions | English streaming Zipformer, sherpa-onnx release 2023-06-26. About 70 MB across its three INT8 graphs in the publisher's listing. FP32 graphs total about 253 MB. | Native streaming transducer, sherpa-onnx CPU on both hosts. Test token timing, stable partials, end-of-turn lag, and the availability of usable word confidence. | Apache-2.0 upstream. Retain notices and verify export provenance. [Export and size listing](https://k2-fsa.github.io/sherpa/onnx/pretrained_models/online-transducer/zipformer-transducer-models.html) · [upstream checkpoint](https://huggingface.co/Zengwei/icefall-asr-librispeech-streaming-zipformer-2023-05-17) |
| Live captions | Whisper tiny.en, 75 MiB. | whisper.cpp on both hosts. Replay overlapping chunks at real-time input pace and stabilize partials with causal agreement. Score timestamps and low-confidence cues separately. | MIT model and runtime. [Build and file sizes](https://github.com/ggml-org/whisper.cpp) · [Whisper licence](https://github.com/openai/whisper/blob/main/LICENSE) |
| Live captions | Whisper base.en, 142 MiB. | Same chunk policy as tiny.en for the controlled size comparison. Profile CPU first, then Metal or Core ML as separate configurations if supported. | MIT. [Model files](https://github.com/ggml-org/whisper.cpp/tree/master/models) |
| Live anonymous speaker labels | 3D-Speaker CAM++ English VoxCeleb ONNX, about 28.2 MB in the sherpa demo listing. | Shared VAD, causal segmentation and online clustering on both hosts. Hold segmentation and clustering fixed when comparing embedding candidates. Record ambiguous overlap and label-revision delay. | 3D-Speaker code is Apache-2.0. Record the exact English checkpoint/export terms before use or redistribution. [Upstream project](https://github.com/modelscope/3D-Speaker) · [sherpa artifact listing](https://huggingface.co/spaces/k2-fsa/speaker-diarization/blame/da4b8f8ff6c50a2bd196cbaa87cfee5de428ddeb/model.py) |
| Live anonymous speaker labels | WeSpeaker English ResNet34-LM ONNX, about 26 MB in the same listing. | Same causal pipeline as CAM++. Compare embedding quality, delay and CPU load for short turns. | The upstream model wrapper cites CC BY 4.0 for the VoxCeleb checkpoint. Check notices and verify exact ONNX provenance. [Model terms](https://huggingface.co/pyannote/wespeaker-voxceleb-resnet34-LM#license) · [sherpa artifact listing](https://huggingface.co/spaces/k2-fsa/speaker-diarization/blame/da4b8f8ff6c50a2bd196cbaa87cfee5de428ddeb/model.py) |
| Environmental sound candidates | MediaPipe YAMNet, 4.13 MB TFLite artifact, 16 kHz mono and 521 AudioSet outputs. | Candidate for the continuous watcher. Local LiteRT/MediaPipe desktop and iOS builds subject to an operator and packaging smoke test. Map model labels to the project label set before scoring. | Apache-2.0 reported in packaged metadata. [Publisher package](https://huggingface.co/litert-community/MediaPipe-AudioClassifier-YAMNet/blob/main/README.md) · [YAMNet source](https://github.com/tensorflow/models/tree/master/research/audioset/yamnet) |
| Environmental sound candidates | PANNs Cnn6, 150.7 MB published training checkpoint. | Conditional MacBook reference or triggered-confirmation candidate. Start with isolated local CPU evaluation, then compare output parity for an inference-only export before any phone trial. Measure the export size. Evaluate the model's 32 kHz preprocessing alongside the 16 kHz path using native-rate fixtures. | MIT source and CC BY 4.0 checkpoint release. [Source](https://github.com/qiuqiangkong/audioset_tagging_cnn) · [publisher weights and terms](https://zenodo.org/records/3576403) |
| Keyword/name cues | Normalized whole-word matching over the locally generated transcript. No added weights. | Compare stable partials and final text under the same scorer. Uses the ASR model's compute and inherits its misses. | MONIQ logic plus ASR terms. |
| Keyword/name cues | sherpa-onnx English GigaSpeech Zipformer KWS, 3.3M parameters. Publisher's example directory is 19M with both precisions and example files. | Local ONNX Runtime alternative that hears audio directly. Pin one precision and measure added load and false alarms from similar-sounding terms. | Runtime Apache-2.0. Confirm checkpoint and training-data-related terms before use or packaging. [Model and files](https://k2-fsa.github.io/sherpa/onnx/kws/pretrained_models/index.html) · [runtime licence](https://github.com/k2-fsa/sherpa-onnx) |
| On-demand context | Extractive shortlist of source transcript spans. No additional weights. | Local deterministic baseline for factuality and time to first useful summary on both hosts. Keep transcript offsets. | MONIQ logic. |
| On-demand context | Qwen2.5-0.5B-Instruct Q4_K_M, 491 MB. | llama.cpp offline. Measure as optional work, with and without the core workload active. | Apache-2.0 weights and MIT runtime. [Model and size](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/tree/main) · [runtime](https://github.com/ggml-org/llama.cpp) |
| On-demand context | Qwen2.5-1.5B-Instruct Q4_K_M, 1.12 GB. | Same context input and output budget. Evaluate first in an isolated MacBook run. A phone trial depends on available memory and thermal headroom. Temporary local context under D-09 is optional. | Apache-2.0 weights and MIT runtime. [Model and size](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/tree/main) |

An optional offline diarisation reference is pyannote segmentation 3.0 via sherpa-onnx with one of the embedders above. Its published model takes 10-second inputs and the upstream model is access-gated under MIT. Use it only once model access and provenance are cleared. Its batch scores are reference scores. The online candidates must produce labels during playback and retain speaker embeddings only in volatile session memory. [Segmentation model and terms](https://huggingface.co/pyannote/segmentation-3.0) · [sherpa offline API](https://k2-fsa.github.io/sherpa/onnx/c-api/html/speaker_diarization.html)

### 4.1 Host integration

- Compare sherpa-onnx on CPU first for VAD, ASR, embeddings and keyword spotting. The publisher documents macOS and Swift/iOS builds. Confirm Xcode, signing, command-line tools and free development disk before the phone benchmark. [Supported hosts](https://k2-fsa.github.io/sherpa/intro.html) · [iOS build guide](https://k2-fsa.github.io/sherpa/onnx/ios/build-sherpa-onnx-swift.html)
- Keep all caption, speaker and sound computations on the iPhone in the portable-core trial. Compare the smallest viable set with alternatives one at a time. Keep the optional summary worker idle until requested. Record CPU/GPU placement, cold load, warmed throughput, peak concurrent memory and thermals for each configuration.
- Keep the deterministic DSP alarm path, priority rules, notification suppression, haptic mapping and presentation health checks as testable code. Replay coincident alarm and speech events through the arbiter. Models make candidate predictions, and the coordinator ranks them. The actual BLE event delivery and caption rendering are measured in the integrated tests.
- Begin audio integration with the owned wireless mic and USB-C receiver. Log the actual iOS input route and native sample format, resample to 16 kHz for the applicable models and retain native-rate data in memory only where the environmental model requires it. The owner's short lock-screen result is useful preflight evidence. [Apple audio route interface](https://developer.apple.com/documentation/avfaudio/avaudiosessionportdescription?changes=_8)

### 4.2 Stage 2 selection rule

Freeze a manifest of each tested artifact with source URL, upstream revision, SHA-256, exact bytes, precision, weights and runtime licences, and model settings. Clarify unresolved access and commercial redistribution terms before packaging. Compare candidates on the same predeclared inputs and apply the owner-approved gates in force at test time. Any required function with no passing candidate stays an open engineering gap. Among passing candidates, compare accuracy in the hardest relevant condition first, then latency, memory, energy and integration effort. Publish the alternatives and failed runs along with the selection rationale.

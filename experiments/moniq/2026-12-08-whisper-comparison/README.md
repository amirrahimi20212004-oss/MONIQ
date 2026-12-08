# Whisper tiny.en and Zipformer MacBook comparison

**Date:** 2026-12-08. **Host:** Apple M2 MacBook Air, 8 GB, macOS 15.0.1. **Starting MONIQ revision:** `092b1e52c0eee840aa150849b4f726d19fa516dc`. Both recognizers used two CPU threads.

All six generated PCM buffers match the hashes in the [Zipformer pilot](../2026-12-08-zipformer-pilot/README.md). A fresh Zipformer run after extracting the shared fixture helper reproduced 8 edits over 48 words. Both Whisper repeats decoded the same 12.794 seconds with zero edits. The speech is generated and clean. These measurements are a component smoke test. The tests in the approved acoustic conditions, live iPhone latency, and final model selection are pending.

| Measurement | Whisper tiny.en, run 1 / 2 | Zipformer INT8, repeat |
|---|---|---|
| Word errors | 0 / 0 (48 reference words per run) | 8 (4 substitutions, 4 deletions, no inserts, 48 reference words) |
| Word error rate | 0.0% / 0.0% | 16.7% |
| Process time including startup | 1.521 s / 1.516 s, includes model load and transcript file output | Zipformer logs model load (1.457 s) and decode after load (0.461 s) separately |
| Process peak RSS | 169.1 MiB / 170.7 MiB, measured on CLI child | 256.1 MiB, measured across the Python process |

Whisper ran whole clips. Zipformer used accelerated streaming frames. Startup, workload and memory boundaries differ, so keep times and memory as descriptive measurements. Caption delay must be measured through the app at real-time input pace. The initial macOS `time -l` wrapper failed because its host clock query was unavailable. The runner now measures the process using the operating system's per-child resource accounting and reports RSS in bytes.

## Reproduction

Whisper source v1.9.6, commit `96ec4d9823e9d0211944172da35f9f29134af990`. CMake 3.31.6. Build Release for Apple Silicon with `-DGGML_METAL=OFF -DWHISPER_BUILD_TESTS=OFF`. CLI uses the CPU, English, and greedy settings with fallback disabled. Use the model file from the publisher. [Source release](https://github.com/ggml-org/whisper.cpp/releases/tag/v1.9.6) · [tiny.en artifact](https://huggingface.co/ggerganov/whisper.cpp/blob/main/ggml-tiny.en.bin)

- tiny.en SHA-256: `921e4cf8686fdd993dcd081a5da5b6c365bfde1162e72b08d75ac75289920b1f`
- Built whisper-cli SHA-256: `abedb58f693d4204f2e921459d30527d2f13986b638c9bae8fdf32cd7cc7009b`

From the MONIQ repository root on macOS:

~~~sh
python3 -m tools.moniq_whisper_pilot /path/to/whisper-cli /path/to/ggml-tiny.en.bin
~~~

The comparison keeps generated audio and intermediate model text in a temporary directory. It reports aggregate scores and input fingerprints. It does not require the owner's recordings.

## iPhone caption-delay readiness

The Mac currently has Command Line Tools selected, and the iPhoneOS SDK and device deployment tool are unavailable in that toolchain. The Mac reports macOS 15.0.1. For example, Apple lists 15.6 as the minimum for Xcode 26.3. Select a development Mac and Xcode version that support the current iPhone OS before deploying the caption pilot. [Apple compatibility matrix](https://developer.apple.com/xcode/system-requirements) · [Sherpa iOS build guide](https://k2-fsa.github.io/sherpa/onnx/ios/build-sherpa-onnx-swift.html)

Once a signed local pilot runs on the iPhone, feed annotated fixtures at real-time pace and log word end and first rendered partial on one monotonic clock. Repeat via the owned USB-C receiver, verify the active input route, and report misses and finalization separately. The first test with the built-in fixture separates inference and rendering from wireless capture delay. See [testing protocol](../../../MONIQ/docs/TESTING_PROTOCOL.md#42-scorecards).

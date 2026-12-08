# Zipformer INT8 MacBook pilot

**Date:** 2026-12-08. **Question:** Can the shortlisted runtime decode generated English audio on the development host, and can the harness score it?

## Run configuration

- M2 MacBook Air, 8 GB RAM, macOS 15.0.1, Python 3.13.5. Starting MONIQ revision `a676e88cc1a5fbc73efb8288d0dcea8c89a952ae`.
- sherpa-onnx and sherpa-onnx-core 2.0.3. [Runtime release](https://pypi.org/project/sherpa-onnx/2.0.3/).
- Zipformer English 2023-06-26 INT8 variant, two CPU threads, greedy search. Frame feed: 20 ms, accelerated. A 300 ms silence pad precedes end-of-stream. [Publisher's release and model notes](https://k2-fsa.github.io/sherpa/onnx/pretrained_models/online-transducer/zipformer-transducer-models.html).
- Six fixed generated phrases in the runner, using macOS Samantha en_US at 175 wpm. Each was converted to signed 16-bit mono PCM at 16 kHz. The runner normalizes English word tokens and uses MONIQ's corpus WER scorer.

With the pinned packages installed in a local virtual environment and the published model unpacked outside Git, run from the repository root:

~~~sh
python -m tools.moniq_zipformer_pilot /path/to/sherpa-onnx-streaming-zipformer-en-2023-06-26
~~~

## Observations

| Metric | Run 1 | Run 2 |
|---|---:|---:|
| Reference words | 48 | 48 |
| Substitutions / deletions / insertions | 4 / 4 / 0 | 4 / 4 / 0 |
| WER | 16.7% | 16.7% |
| Audio duration (seconds) | 12.794 | 12.794 |
| Decode time after load (seconds) | 0.461 | 0.568 |
| Accelerated decode RTF | 0.0360 | 0.0444 |
| Model load (seconds) | 1.51 | 1.69 |
| Process peak RSS (MiB, includes harness and runtime) | 232.9 | 245.8 |

These six generated utterances are a smoke test outside the formal held-out acoustic conditions. Accelerated decode time measures processing, while live caption latency requires timestamped real-time input and a renderer. Both repeats reproduced the fixture fingerprints and word-error counts. The iPhone, microphone, display and battery life were outside this pilot.

## Fingerprints

| Model file | SHA-256 |
|---|---|
| encoder-epoch-99-avg-1-chunk-16-left-128.int8.onnx | `5022b2eca5b19d1bc104fcf33e26bc32604b7df553cd2e1f62e31dc7b05e9c87` |
| decoder-epoch-99-avg-1-chunk-16-left-128.int8.onnx | `780c63ee94c7cfa314211172e5d09b406c0da2beab5c40ea2f54cc95670b76a5` |
| joiner-epoch-99-avg-1-chunk-16-left-128.int8.onnx | `abd5e30f3f16fc510605c6029dba33f10e4386bd75c5bdc30cf94076864db10d` |
| tokens.txt | `49e3c2646595fd907228b3c6787069658f67b17377c60aeb8619c4551b2316fb` |

| Synthetic input | PCM samples | PCM SHA-256 |
|---|---:|---|
| synthetic-01 | 35109 | `08c3a0beed477b7c7456c3fa0c410adbe9d504f7baecf3968ffff3d58b746b33` |
| synthetic-02 | 32508 | `adfe7c5d09ec284d53c6ff51c4fcc9a188396eefcf691a30ff6b91ecff697416` |
| synthetic-03 | 41053 | `86635d178a98fb1f7add0d2bc9298aae0a790cb65ec6be21a9cf34686a54839f` |
| synthetic-04 | 27121 | `59602ba44102928d78c4715579ea183fb0c811b80bf5ce35a89f31054fe0575a` |
| synthetic-05 | 41053 | `85577426e6c5d72a02585a812b673b56e71ed5b054e65c4f91d6208a3db98d75` |
| synthetic-06 | 27864 | `0e185ff305924382b579bd941e86b4fbabb174f84b67f1f48c957b71c3438a26` |

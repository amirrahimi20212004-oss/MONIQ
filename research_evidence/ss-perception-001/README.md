# SS-PERCEPTION-001 research evidence archive (X1 and X3)

This is the preserved raw evidence of two completed experiments. The written
record, the frozen pre-registrations and the interpretation are in
[`docs/SS-PERCEPTION-001.md`](../../docs/SS-PERCEPTION-001.md). This archive
holds the machine-readable outputs behind them.

| Item | Value |
|---|---|
| Archive version | **v1** (2026-11-11) |
| Archive | [`v1/ss-perception-001-x1-x3-runs-v1.tar.xz`](v1/ss-perception-001-x1-x3-runs-v1.tar.xz), 1,275,884 B |
| Uncompressed | 62 files, 16,513,647 B (tar 16,578,560 B) |
| SHA-256 (tar.xz) | `8b73e7429bd46927fdeb17192ee957b3d954d9b33da747353ff372030a42cf93` |
| SHA-256 (uncompressed tar) | `9f30de84a450be3b1cdb8feb503615e1480b1dc677de4f78c173849ed96e1f0f` |
| Source | `lab_results/` of the GitHub Codespace, written 2026-11-10. `lab_results/` itself stays git-ignored |

**Status of the evidence.** This is development evidence on the public COCO
val2017 benchmark. It is not evidence about Second Sight's camera, homes or
users, and no runtime decision follows from it.

## 1. Experiments

| ID | Question | Outcome |
|---|---|---|
| **X1** | Does an OpenCLIP zero-shot crop verifier reject YOLO11n's confidently wrong labels? Stage A first had to reproduce the Mac detector path on Linux | Stage A **passed**: mAP 38.68 on Linux, identical to the Mac. Stage B **not promising**: V1–V3 failed and V4 passed |
| **X3** | Does a stronger detector of similar size find more missed objects without more wrong labels, at acceptable cost? | **YOLO11s and YOLO26s shortlisted** (G0–G3 pass). YOLO26n not shortlisted |
| X3 post hoc | Per-class breakdown and confident wrong labels, requested after the freeze | Descriptive only; computes no gate |

## 2. Source commits

All on branch `ss-perception-001-x1`. Every run's manifest records its commit
and a clean tree (`"dirty": false`, `"authoritative": true`).

| Commit | Role |
|---|---|
| `c557d00` | Research plan and X1 pre-registration. **All X1 runs** |
| `0afcff9` | X3 pre-registration (frozen; not yet approved to run) |
| `a346a2a` | X3 execution approval record. **All pre-registered X3 runs** |
| `c1b42d4` | X3 post hoc per-class stage. **The x3-per-class run** |
| `573f237`, `85cdcb1`, `65f59cd` | Run logs for X1, X3 and the X3 post hoc analysis (documents only) |

## 3. Models, data and software

**Detectors.** All are from the `ultralytics/assets` v8.4.0 release. The
SHA-256 values equal the release digests and are recorded in each run's
manifest.

| Arm | Weights | Bytes | SHA-256 |
|---|---|---|---|
| A0 (X1 and X3) | `yolo11n.pt` | 5,613,764 | `0ebbc80d4a7680d14987a577cd21342b65ecfd94632bd9a8da63ae6417644ee1` |
| A1 | `yolo11s.pt` | 19,313,732 | `85a76fe86dd8afe384648546b56a7a78580c7cb7b404fc595f97969322d502d5` |
| A2 | `yolo26n.pt` | 5,544,453 | `9b09cc8bf347f0fc8a5f7657480587f25db09b34bf33b0652110fb03a8ad4fef` |
| A3 | `yolo26s.pt` | 20,422,725 | `646f8bc3fe0a656803d95c294f7852321748cb29d13466a1af8862e2db384a1b` |

All four ran the default `Detect` head with `end2end = False`, so YOLO26 used
its NMS head.

**Verifier (X1 Stage B).** `laion/CLIP-ViT-B-32-laion2B-s34B-b79K` at
revision `1a25a446712ba5ee05982a381eed697ef9b435cf`, file
`open_clip_model.safetensors`, 605,143,316 B, SHA-256
`ac4f8c4b88af6d963118cbf40ad93176d092abbedfcb752601ae1866352656e6`. MIT
licence.

**Dataset.** COCO val2017 (images under per-image Flickr licences;
annotations CC BY 4.0). It was used as an already-used public benchmark,
never as a Second Sight holdout.

| Input | SHA-256 |
|---|---|
| `val2017.zip`, 815,585,330 B | `4f7e2ccb2866ec5041993c9cf2a952bbed69647b115d0f74da7ce8f4bef82f05` |
| `annotations_trainval2017.zip`, 252,907,541 B | `113a836d90195ee1f884e704da6304dfaaecff1f023f49b6ca93c4aaae470268` |
| Per-image aggregate (5,000 images) | `6f2a8142…dc5d`. The full per-image list is in the coco-prepare run's `image_sha256.json` |
| `instances_val2017.json` | `e8c7f790…10b6f` |

**Software.** Python 3.13.5, torch 2.15.0+cpu, ultralytics 8.4.192, numpy
2.5.4, OpenCV 5.0.0, pycocotools 2.0.11, scipy 1.18.1 and open_clip_torch
3.3.0 (X1 only; `requirements-x1.txt`).

**Machine.** GitHub Codespace, 4 vCPU (AMD EPYC 7763, 2 physical cores),
16 GB RAM, no swap, CPU only. All latencies are on this CPU, not the target
hardware.

## 4. Methodology in brief

Full detail is in `docs/SS-PERCEPTION-001.md`: section 8 is the X1
pre-registration, section 9 the X3 pre-registration, and the run logs follow.

- **Detector path.** The unchanged Second Sight path (SS-003 Phase 1): CPU,
  FP32, `imgsz` 640, single-label NMS.
  - **Cache:** conf 0.001, `max_det` 300.
  - **Live setting:** conf > 0.55, `max_det` 10.
  - **Check:** direct live inference must equal the cache rule bitwise (EXACT
    for every arm).
- **Claim categories.**
  1. **TP:** matched one-to-one to same-class ground truth at IoU ≥ 0.5.
  2. **IGNORED:** inside a crowd region.
  3. Otherwise a false positive, labelled with the first cause that applies:
     DUPLICATE, **CONFUSION** (another class's box at IoU ≥ 0.5, which gives
     an independent true label), LOCALISATION, or BACKGROUND.
- **Classes.** Gates use the 27 indoor COCO classes from Phase 1.
- **X1.** OpenCLIP zero-shot over the 80 COCO class names, using the E3 crop
  rule.
  - **Decision:** SUPPORTED at rank 1, UNCERTAIN at ranks 2–3, REJECTED at
    rank 4 or worse.
  - **Gates:** V1 (rejection of CONFUSION claims), V2 (rejection of TP
    claims), V3 (AUROC against the detector score) and V4 (resources).
- **X3.**
  - **Matched precision.** Each candidate's threshold is the lowest on the
    grid 0.05–0.95 that reaches A0's half-A precision at 0.55. Everything is
    then measured on half B; the halves come from a seed-0 permutation, 2,500
    images each.
  - **Statistics.** Paired image-level bootstrap, 2,000 resamples, seed 0.
  - **Gates:** G0 validity, G1 recall gain, G2 CONFUSION share, G3 cost.
- **Resource safety.** Every stage that loaded data or a model ran under the
  memory supervisor (`x1-supervisor` runs). The rule was SS-CLOUD-002's Linux
  rule with a 20% free-memory floor, approved for X1 and X3 only. There were
  no strikes and no aborts.

## 5. Archive layout

```text
research_evidence/ss-perception-001/
├── README.md                              this file
└── v1/
    ├── ss-perception-001-x1-x3-runs-v1.tar.xz   the evidence (xz -9e, lossless)
    ├── ARCHIVE.sha256                     SHA-256 of the uncompressed tar, the tar.xz, FILES.sha256 and INVENTORY.tsv
    ├── FILES.sha256                       SHA-256 of each of the 62 archived files (sha256sum format)
    └── INVENTORY.tsv                      path, bytes, SHA-256, experiment, stage, run id and source commit per file
```

Inside the tar, everything sits under `ss-perception-001-x1-x3-runs-v1/`:

- **21 run directories,** named `<UTC timestamp>-<stage>-<config hash>`.
  - **11 experiment stages:**
    - X1: coco-prepare, coco-infer, coco-evaluate, x1-gate, x1-verify;
    - X3: x3-infer A0–A3, x3-evaluate;
    - post hoc: x3-per-class.
  - **10 `x1-supervisor` runs:** one per supervised stage. x1-gate needed none,
    because it loads no data or model.
- **`access_log.jsonl`:** every COCO access (8 entries).

| File | Present in | Content |
|---|---|---|
| `manifest.json` | every run | Run id, start and end times, Git commit and cleanliness, config and its hash, dataset and model hashes, thresholds, seeds, environment, and the SHA-256 of each output |
| `provenance.json`, `image_sha256.json` | coco-prepare | Archive integrity, licence counts, per-image SHA-256 (file names and hashes only, no images) |
| `inference.json` | coco-infer, x3-infer | Live-equivalence result, detection counts, cache SHA-256, latency, peak RSS, head type, A0 reproduction check |
| `metrics.json`, `report.md` | coco-evaluate, x1-verify, x3-evaluate | Evaluation metrics and gates; the human-readable report |
| `household.csv`, `failure_examples.json` | coco-evaluate | Per-class operating point; example image ids and boxes per failure cause |
| `gate.json` | x1-gate | Stage A decision and the per-class comparison with the Mac |
| `claims.json` | x1-verify | **Per-claim record** for all 13,723 live-setting claims: image id, box, label, score, category, true label, verifier rank, `p_claim`, top 5 |
| `per_class.json` | x3-per-class | Post hoc per-class and confident-confusion tables |
| `supervisor.json`, `samples.json` | x1-supervisor | Exit code, abort status, duration; **every 1-second memory sample** (cgroup usage, available memory, PSI, OOM counters, child RSS) |

**Not archived.**
- The detection caches (`lab_cache/`, about 83 MB of `.npz`). Every
  `inference.json` records their SHA-256, so a regenerated cache can be checked
  bitwise.
- The COCO images, the model weights and the verifier weights. Their hashes
  are given above.

## 6. Audit (2026-11-11, before archiving)

- **Contents.** All 62 files are UTF-8 or ASCII text: 55 JSON, 5 Markdown,
  1 CSV, 1 JSONL. No binaries, `.pt`, `.npz` or other weights or caches.
- **Secrets and personal data.** No credential or token patterns (GitHub,
  Hugging Face, AWS, private keys, "password/secret/token/api key"
  assignments). No e-mail addresses, GitHub user names, Codespace names or
  host names. No IP addresses. No macOS home paths.
- **Images and recordings.** No image data (`data:image`, base64). No
  reference to Second Sight recordings or captures. The only `.jpg` strings
  are the 5,000 public COCO file names in `image_sha256.json`.
- **Paths.** The only absolute paths are the generic container paths
  `/workspaces/Second-Sight/...` and `/home/vscode/Second-Sight-data/...`, plus
  `/sys/fs/cgroup` in the memory samples.
- **Supervisor output.** The supervisor output tails contain only stage
  progress lines and run paths.
- **Manifests.** All 21 manifests are from clean Git trees and verify against
  their outputs.

## 7. Verify and reproduce

**Check and extract the archive:**

```bash
V=$PWD/research_evidence/ss-perception-001/v1      # run from the repository root
(cd $V && sed -n 2,4p ARCHIVE.sha256 | sha256sum -c)  # tar.xz, FILES.sha256, INVENTORY.tsv
xz -dc $V/ss-perception-001-x1-x3-runs-v1.tar.xz | sha256sum   # must equal line 1 of ARCHIVE.sha256
mkdir -p ../ss-evidence && (umask 0000 && tar -xpJf $V/ss-perception-001-x1-x3-runs-v1.tar.xz -C ../ss-evidence)
(cd ../ss-evidence && sha256sum -c $V/FILES.sha256)   # all 62 files OK
```

Extract with `umask 0000`, onto a filesystem that keeps file modes (the
Codespace's `/workspaces` disk does). Otherwise `access_log.jsonl` (mode 666)
may lose its group-write bit. That happens under umask 0022, and on this
Codespace's sandboxed `/tmp`, which strips group-write even with umask 0000.
File contents and every checksum in `FILES.sha256` are unaffected, but
re-creating the tar would then give a different hash. Verified 2026-11-11: on
`/workspaces`, the extracted modes and mtimes equal the originals, and
re-creating the tar reproduces `9f30de84…` exactly.

**Re-hash each run against its own manifest:**

```bash
cd /workspaces/Second-Sight
for d in ../ss-evidence/ss-perception-001-x1-x3-runs-v1/2026*/; do .venv/bin/python -m second_sight_lab verify "$d"; done
```

**Re-create the archive bit for bit** from an extracted copy (GNU tar, xz):

```bash
cd ../ss-evidence
tar --sort=name --format=pax --pax-option='exthdr.name=%d/PaxHeaders/%f,delete=atime,delete=ctime' \
    --owner=0 --group=0 --numeric-owner -cf - ss-perception-001-x1-x3-runs-v1 | sha256sum   # 9f30de84…
```

**Reproduce the experiments.** Check out the source commit, restore the
inputs, verify their hashes, and run the stage commands from the run logs in
`docs/SS-PERCEPTION-001.md`. The inputs are:
- the COCO archives (outside Git, at `~/Second-Sight-data/coco/downloads/`);
- the weights (project root, git-ignored);
- for X1, the verifier, plus `pip install --require-hashes --no-deps -r requirements-x1.txt`.

```bash
python -m second_sight_lab x1-run coco-prepare
python -m second_sight_lab x1-run coco-infer
python -m second_sight_lab x1-run coco-evaluate lab_results/<coco-infer run>
python -m second_sight_lab x1-gate lab_results/<infer supervisor> lab_results/<evaluate supervisor>
python -m second_sight_lab x1-run x1-verify lab_results/<x1-gate run>
python -m second_sight_lab x1-run x3-infer A0 --reference-infer lab_results/<X1 coco-infer run>   # then A1, A2, A3
python -m second_sight_lab x1-run x3-evaluate lab_results/<sup A0> lab_results/<sup A1> lab_results/<sup A2> lab_results/<sup A3>
python -m second_sight_lab x1-run x3-per-class lab_results/<x3-evaluate run>
```

On the same platform, inference is deterministic: X3's A0 reproduced X1's
cache bitwise. Run ids, timestamps and latencies will differ on any re-run.

## 8. Versioning

- **Immutable.** An archive version is never edited in place.
- **Adding evidence.** New evidence for SS-PERCEPTION-001 goes into `v2/`
  with its own checksums. This README then gains a row in the version table
  at the top.

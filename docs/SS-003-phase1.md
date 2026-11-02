# SS-003 Phase 1: YOLO11n baseline on COCO val2017

Date: 2026-11-02. Experimental system; **not validated for navigation or
mobility safety**. COCO val2017 is a public benchmark of Flickr photographs. It
is not Second Sight's camera, scenes or users, and it is never a Second Sight
holdout. Nothing was tuned on it: no threshold, model or tracker setting was
changed.

## 1. Dataset provenance

Data is stored outside Git at `~/Second-Sight-data/coco/`. Extracted files are
read-only.

| Archive | Official URL (fetched over HTTPS from the same S3 bucket) | Bytes | SHA-256 | MD5 / S3 ETag check |
|---|---|---|---|---|
| val2017.zip | http://images.cocodataset.org/zips/val2017.zip (https://s3.amazonaws.com/images.cocodataset.org/zips/val2017.zip) | 815,585,330 | `4f7e2ccb2866ec5041993c9cf2a952bbed69647b115d0f74da7ce8f4bef82f05` | MD5 `442b8da7639aecaf257c1dceb8ba8c80`; recomputed multipart ETag `d366be60…-98` matches; zip CRC OK |
| annotations_trainval2017.zip | http://images.cocodataset.org/annotations/annotations_trainval2017.zip (S3 HTTPS as above) | 252,907,541 | `113a836d90195ee1f884e704da6304dfaaecff1f023f49b6ca93c4aaae470268` | MD5 = ETag `f4bbac642086de4f52a3fdda2de5fa2c`; zip CRC OK |

The official host's own HTTPS certificate does not match its name, so the
path-style S3 HTTPS URL to the same bucket was used. Integrity rests on the
size, the recomputed ETag and the zip CRC.

What was extracted:
- **Images:** `raw/val2017/`, 5,000 images, 814,705,164 bytes. Aggregate of per-image SHA-256: `6f2a8142…dc5d`.
- **Annotations:** only `raw/annotations/instances_val2017.json` (SHA-256 `e8c7f790…10b6f`).
  - 36,781 annotations, 446 of them crowd regions, across 80 categories.
  - 48 images have no annotations.

**Licences.**
- Annotations: CC BY 4.0.
- Images: per-image Flickr licences. Counts: 3,475 of the 5,000 are NonCommercial variants (630 BY-NC, 1,414 BY-NC-ND, 1,431 BY-NC-SA); 857 BY; 417 BY-SA; 246 BY-ND; 5 have no known restrictions.
- Images are not redistributed, and failure crops stay outside Git.

All hashes were re-verified after every run. One derived file was found in
`raw/`: `val2017.cache`, written by Ultralytics during the first, defective
reference run. It was moved to `derived/stray/`. No source file changed.

## 2. Configuration verified

| Item | Value |
|---|---|
| Weights | `yolo11n.pt`, SHA-256 `0ebbc80d4a7680d14987a577cd21342b65ecfd94632bd9a8da63ae6417644ee1`, 5,613,764 B. Byte-identical to the official Ultralytics assets v8.4.0 release (GitHub digest), same size as v8.3.0. |
| Software | ultralytics 8.4.192, torch 2.15.0, Python 3.13.5, CPU (Apple M2), FP32 |
| Second Sight path | `YOLO.predict` on BGR arrays from `cv2.imread`. This is the detector stage of the live `model.track` call. imgsz 640, per-image letterbox (auto, stride 32), single-label class-aware NMS, IoU 0.7. |
| AP setting | conf 0.001, max_det 300, then COCO's 100 per image per class |
| Live setting | conf > 0.55 (strict), max_det 10 per image across classes |
| Class map | All 80 model names equal the COCO category names in id order (verified in code) |
| Metrics | pycocotools 2.0.11 `COCOeval` (bbox, standard parameters). Cross-checked by the lab scorer: 0 per-class differences > 1e-9. |
| Live equivalence | Direct live-setting inference was bitwise identical to the cache rule on 5,000 of 5,000 images |

## 3. Published reference vs measured

| Pipeline | mAP@0.5:0.95 | mAP@0.5 |
|---|---|---|
| Published, Ultralytics YOLO11n, 640 | **39.5** | — |
| Ultralytics `DetectionValidator`: rect batches of 32, multi-label NMS; pycocotools on its predictions | **39.45** | 55.3 |
| Same validator, Ultralytics' own metric (drops crowd regions) | 38.91 | 54.7 |
| Diagnostic: same validator with single-label NMS | 38.75 | 54.3 |
| **Second Sight detector path** (per-image predict, single-label NMS) | **38.68** | 54.1 |

The agreement tolerance (0.3 points) was fixed in code before the full run.
The reference pipeline reproduces the published value: the difference is
−0.05.

The Second Sight path scores 0.77 points lower, for these reasons:
- **Multi-label NMS (−0.69).** One box may be kept under several classes. This raises benchmark AP, but live it would mean announcing one object twice.
- **Per-image letterbox instead of the validator's batched rectangles with half-stride padding (−0.08).**

The YOLO11 documentation page does not state its evaluation settings. The
current task page says "Reproduce with `yolo detect val data=coco.yaml device=0`",
which is the validator path above.

## 4. Household classes at the live setting

Second Sight path; IoU 0.5; crowd regions ignored; 95% intervals are
image-level bootstrap.

| Class | GT inst. | GT img | AP50 | AP50:95 | Precision | Recall | Recall CI | FP | Missed |
|---|---|---|---|---|---|---|---|---|---|
| person | 10777 | 2693 | 76.8 | 52.9 | 96.1 | 46.8 | 45–48 | 203 | 5728 |
| chair | 1771 | 580 | 41.1 | 25.6 | 84.6 | 18.0 | 16–20 | 58 | 1453 |
| couch | 261 | 195 | 58.2 | 42.6 | 82.2 | 37.2 | 31–43 | 21 | 164 |
| bed | 163 | 149 | 65.4 | 47.6 | 87.8 | 44.2 | 36–52 | 10 | 91 |
| dining table | 695 | 501 | 44.7 | 31.1 | 80.0 | 22.4 | 19–26 | 39 | 539 |
| bottle | 1013 | 379 | 47.9 | 31.8 | 90.7 | 21.2 | 18–25 | 22 | 798 |
| cup | 895 | 390 | 48.9 | 35.3 | 81.0 | 25.7 | 22–30 | 54 | 665 |
| cell phone | 262 | 214 | 42.0 | 28.8 | 81.8 | 24.0 | 18–30 | 14 | 199 |
| laptop | 231 | 183 | 70.0 | 57.1 | 90.4 | 57.1 | 50–65 | 14 | 99 |
| keyboard | 153 | 106 | 62.4 | 46.6 | 86.8 | 43.1 | 35–51 | 10 | 87 |
| mouse | 106 | 88 | 75.3 | 55.2 | 88.9 | 60.4 | 50–70 | 8 | 42 |
| book | 1129 | 230 | 23.2 | 11.4 | 72.0 | 1.6 | 1–3 | 7 | 1111 |
| backpack | 371 | 228 | 20.4 | 11.1 | 68.4 | 3.5 | 2–5 | 6 | 358 |

Additional indoor classes, by-size results, miss and false-positive causes,
confusions and calibration are in `metrics.json`, `household.csv` and
`report.md` of run `20261102T084412243896Z-coco-evaluate-bf0956fb`.

**Recall by object size.** COCO area: small < 32², large ≥ 96².
- Small objects are almost never announced. Small-object recall: cell phone 5.4%, cup 5.5%, bottle 6.7%, chair 1.7%, book 0.4%.
- Large objects do much better. Large-object recall: cell phone 66.7%, cup 62.5%, bottle 66.7%, laptop 77.9%.
- Close-range tabletop use resembles the medium and large bins more than the COCO average does. This is an inference about relevance, not a measurement.

**Common confusions** (at the live setting, IoU ≥ 0.5 with another class):
- cup ↔ bowl, bottle, wine glass;
- chair ↔ couch;
- cell phone ↔ remote;
- tv and book → laptop;
- bed ↔ couch.

**Calibration of announced detections** (pooled requested classes):

| Score | Detections | Precision |
|---|---|---|
| 0.55–0.65 | 1,277 | 0.79 |
| 0.65–0.75 | 1,405 | 0.88 |
| 0.75–0.85 | 1,903 | 0.95 |
| 0.85–0.95 | 2,430 | 0.99 |

Scores are conservative, not over-confident: precision is above the score in
every bin. On COCO, about 1 in 5 announcements scoring 0.55–0.65 is wrong.

**Never trained (COCO has no category; no inference possible):** toilet roll
(the SS-002 test object), keys, wallet, glasses, door, stairs, medicine
packaging, chargers and cables, shoes, coats, pens, plates, light switches.
The visual review (section 5) shows that such objects are sometimes announced
as the nearest COCO class.

## 5. Failure analysis

Each missed object is assigned the first applicable cause:
1. dropped by the 10-detection cap;
2. low confidence (a same-class box at IoU ≥ 0.5 exists, scoring ≤ 0.55);
3. wrong class;
4. localisation;
5. small and undetected;
6. not recognised.

"Low confidence" is the largest cause in every class. Most of these objects
score far below the threshold (from `tools/coco_miss_scores.py`):

| Class | Missed | No same-class box | Score 0–0.10 | 0.10–0.25 | 0.25–0.40 | 0.40–0.55 |
|---|---|---|---|---|---|---|
| cell phone | 199 | 84 | 52 | 27 | 24 | 12 |
| cup | 665 | 200 | 192 | 103 | 86 | 77 |
| bottle | 798 | 232 | 239 | 144 | 108 | 73 |
| chair | 1453 | 358 | 541 | 253 | 169 | 119 |
| book | 1111 | 315 | 464 | 227 | 75 | 29 |
| backpack | 358 | 156 | 114 | 34 | 29 | 24 |

**Visual review.** 24 images across cell phone and cup background false
positives, missed phones, and bottle background false positives. Qualitative
only:
- **(1) Model unable to recognise.** Missed phones were occluded by a hand, stacked under another device, in a holster, seen edge-on, or small in a cluttered scene.
- **(2) Wrong class, including objects outside COCO.** A digital camera, an iPod, hair clippers and a black external device were each announced as "cell phone" at 0.57–0.79. Salt shakers, a spice jar and a cheese grater were announced as "cup" or "bottle".
- **(3) Low confidence.** See the table above.
- **(4) Small or occluded.** COCO does not annotate occlusion, so occlusion cannot be measured. Size is measured above.
- **(5) Annotation or category limits.**
  - Some "false positives" look like real but unannotated cups and bottles (a child's cup, a detergent bottle), so precision is somewhat underestimated.
  - One missed "phone" is a picture of a phone on a bus advert.
  - Jar vs bottle and bowl vs cup are ambiguous boundaries.

## 6. Latency and memory (CPU, FP32, M2 8 GB, sequential)

**Latency at the live setting**, per COCO image (mostly 640×480 and 640×427):
- inference median 37.5 ms, p95 49.0 ms;
- total median 38.5 ms, p95 50.5 ms;
- max 353 ms, a single outlier.

Live camera frames (1920×1080 letterboxed to 640×384) and the ByteTrack step
were not measured here.

**Peak memory:**
- inference stage: 603 MB, with both caches held;
- Ultralytics validator at batch 32: 1.6–1.7 GB;
- evaluation: 1.76 GB.

**Wall time:**
- inference stage: 422 s for 10,000 inferences;
- reference stage: 267 s;
- evaluation: 70 s.

## 7. Runs and access log

| Run | Purpose | Authoritative |
|---|---|---|
| `20261102T082655842468Z-coco-prepare-6188ea7d` | provenance | yes |
| `20261102T082705936278Z-coco-infer-fefb26ad` | cache, live equivalence, latency | yes |
| `20261102T083419974138Z-coco-reference-276fdd74` | first reference. Native metric invalid (no labels seen, symlink resolution bug); predictions and pycocotools value valid | yes (defect documented) |
| `20261102T083932858030Z-coco-reference-276fdd74` | reference after the fix: 36,335 labels; predictions byte-identical to the first run | yes |
| `20261102T084600884465Z-coco-reference-f2df8f64` | diagnostic, single-label NMS | yes |
| `20261102T084412243896Z-coco-evaluate-bf0956fb` | the single evaluation | yes |

Earlier runs on the first 50 images were code smoke tests; they are
non-authoritative, or aborted with no manifest. A 20-image smoke test of the
fixed reference stage ran in a scratch directory and is logged retroactively.
The supplementary score analysis is logged too.

In total, COCO val2017 has 12 access-log entries, every one for development
reporting or pipeline diagnosis. None selected a parameter.

## 8. Commands

```bash
cd ~/Second-Sight && source .venv/bin/activate && export YOLO_OFFLINE=1
python -m second_sight_lab coco-prepare
python -m second_sight_lab coco-infer
python -m second_sight_lab coco-reference                 # published-score replication
python -m second_sight_lab coco-reference --single-label-nms   # diagnostic
python -m second_sight_lab coco-evaluate lab_results/<coco-infer run>
python tools/coco_miss_scores.py lab_results/<coco-evaluate run>
python tools/coco_inspect.py lab_results/<coco-evaluate run> --class "cell phone" --cause fp_background
```

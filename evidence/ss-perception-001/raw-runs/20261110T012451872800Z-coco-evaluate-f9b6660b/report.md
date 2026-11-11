# Phase 1: YOLO11n on COCO val2017 (Second Sight detector path)

> Public benchmark (5,000 images, 80 classes). Not a Second Sight holdout, not Second Sight's camera,
> scenes or users. **Not evidence of safety or navigation fitness.**

Model `yolo11n.pt` sha256 `0ebbc80d4a7680d1…`, ultralytics 8.4.192, CPU, imgsz 640.

## Official COCO metrics (pycocotools, conf 0.001, max_det 300)

mAP@0.5:0.95 **38.7**, mAP@0.5 54.1, mAP@0.75 42.1, small/medium/large 19.5/42.4/56.1, AR@100 55.9

Lab scorer cross-check: 0 per-class differences > 1e-9 over 80 classes.

## Household classes at the live setting (conf > 0.55, max 10 per image, IoU 0.5)

| Class | GT inst. | GT img | AP50 | AP50:95 | Precision | Recall | Recall 95% CI | FP | Missed |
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
| remote * | 283 | 145 | 32.0 | 19.0 | 80.0 | 11.3 | 7–16 | 8 | 251 |
| tv * | 288 | 207 | 70.5 | 52.9 | 90.3 | 54.9 | 47–62 | 17 | 130 |
| toilet * | 179 | 149 | 81.9 | 66.5 | 92.6 | 63.1 | 53–73 | 9 | 66 |
| sink * | 225 | 187 | 54.9 | 37.2 | 85.2 | 30.7 | 24–37 | 12 | 156 |
| refrigerator * | 126 | 101 | 71.5 | 56.7 | 91.3 | 50.0 | 39–61 | 6 | 63 |
| microwave * | 55 | 54 | 66.0 | 53.1 | 88.5 | 41.8 | 29–55 | 3 | 32 |
| oven * | 143 | 115 | 52.6 | 34.8 | 85.2 | 32.2 | 24–41 | 8 | 97 |
| bowl * | 623 | 314 | 53.3 | 40.0 | 86.2 | 29.1 | 25–34 | 29 | 442 |
| handbag * | 540 | 292 | 16.1 | 8.8 | 73.3 | 2.0 | 1–3 | 4 | 529 |
| potted plant * | 342 | 172 | 39.8 | 23.2 | 76.6 | 17.3 | 13–22 | 18 | 283 |
| clock * | 267 | 204 | 64.1 | 45.5 | 88.5 | 52.1 | 45–60 | 18 | 128 |
| scissors * | 36 | 28 | 34.3 | 27.5 | 100.0 | 25.0 | 11–42 | 0 | 27 |
| toothbrush * | 57 | 34 | 25.0 | 16.1 | 64.3 | 15.8 | 7–28 | 5 | 48 |
| vase * | 274 | 137 | 44.4 | 30.1 | 79.8 | 24.5 | 18–32 | 17 | 207 |

\* additional indoor class, not in the requested list. † fewer than 20 instances: not interpretable. Percentages; CIs are 95% image-level bootstrap.

## Why objects were missed at the live setting (first applicable cause)

| Class | not recognised | small, not detected | low confidence | wrong class | localisation | 10-detection cap |
|---|---|---|---|---|---|---|
| person | 48 | 847 | 4649 | 2 | 60 | 122 |
| chair | 104 | 226 | 1082 | 20 | 8 | 13 |
| couch | 24 | 7 | 121 | 11 | 1 | 0 |
| bed | 16 | 0 | 69 | 5 | 1 | 0 |
| dining table | 56 | 87 | 390 | 0 | 2 | 4 |
| bottle | 37 | 184 | 564 | 7 | 4 | 2 |
| cup | 25 | 158 | 458 | 15 | 2 | 7 |
| cell phone | 13 | 69 | 115 | 1 | 1 | 0 |
| laptop | 19 | 13 | 61 | 0 | 5 | 1 |
| keyboard | 8 | 9 | 70 | 0 | 0 | 0 |
| mouse | 2 | 16 | 23 | 1 | 0 | 0 |
| book | 31 | 279 | 795 | 4 | 1 | 1 |
| backpack | 32 | 122 | 201 | 2 | 0 | 1 |
| remote | 10 | 60 | 178 | 3 | 0 | 0 |
| tv | 17 | 19 | 90 | 3 | 0 | 1 |
| toilet | 7 | 1 | 56 | 2 | 0 | 0 |
| sink | 9 | 23 | 121 | 2 | 1 | 0 |
| refrigerator | 11 | 1 | 50 | 1 | 0 | 0 |
| microwave | 4 | 3 | 24 | 1 | 0 | 0 |
| oven | 14 | 6 | 73 | 2 | 1 | 1 |
| bowl | 27 | 82 | 321 | 4 | 1 | 7 |
| handbag | 43 | 176 | 308 | 2 | 0 | 0 |
| potted plant | 28 | 39 | 213 | 0 | 2 | 1 |
| clock | 9 | 47 | 71 | 1 | 0 | 0 |
| scissors | 6 | 12 | 8 | 0 | 0 | 1 |
| toothbrush | 7 | 18 | 23 | 0 | 0 | 0 |
| vase | 15 | 51 | 138 | 3 | 0 | 0 |

## Pooled calibration of announced detections (requested classes)

| Score range | Detections | Mean score | Precision |
|---|---|---|---|
| 0.55–0.65 | 1277 | 0.600 | 0.792 |
| 0.65–0.75 | 1405 | 0.703 | 0.880 |
| 0.75–0.85 | 1903 | 0.803 | 0.953 |
| 0.85–0.95 | 2430 | 0.896 | 0.987 |
| 0.95–1.00 | 33 | 0.958 | 0.970 |

## Not represented in COCO (no inference possible)

toilet roll (SS-002 recordings), keys, wallet, glasses, door, stairs, medicine packaging, charger / cable, shoes, coat, pen, plate, light switch.

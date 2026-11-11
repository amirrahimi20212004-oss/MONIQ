# X3: stronger detectors at the live operating point (COCO val2017, 27 primary classes)

Development evidence on a public benchmark; latency is the Codespace CPU, not the M2.

A0 reproduces X1 Stage A bitwise: yes. Target precision (A0 at 0.55, half A): 92.2%.

| Arm | Weights | mAP (published) | Live P / R | Live confusion / 1000 img | Matched t | Half-B R gain (CI) | Confusion-share rise (CI) | Latency ratio | Shortlisted |
|---|---|---|---|---|---|---|---|---|---|
| A0 | yolo11n.pt | 38.68 (39.5) | 92.3% / 35.1% | 23.0 | 0.55 | baseline | — | 1.00 | — |
| A1 | yolo11s.pt | 45.66 (47.0) | 91.5% / 42.4% | 22.4 | 0.59 | +5.0 (+4.4, +5.7) | -0.30 (-0.66, +0.05) | 2.54 | yes |
| A2 | yolo26n.pt | 40.17 (40.9) | 93.6% / 34.3% | 20.6 | 0.53 | +0.1 (-0.4, +0.7) | +0.14 (-0.21, +0.52) | 0.94 | no |
| A3 | yolo26s.pt | 47.47 (48.6) | 91.3% / 44.1% | 29.8 | 0.6 | +6.0 (+5.3, +6.8) | -0.03 (-0.37, +0.31) | 2.53 | yes |

| Arm | G0 valid | G1 recall | G2 confusion | G3 cost |
|---|---|---|---|---|
| A1 | PASS | PASS | PASS | PASS |
| A2 | PASS | FAIL | FAIL | PASS |
| A3 | PASS | PASS | PASS | PASS |

Recall by size at the matched threshold, half B (small / medium / large):

- A0: 9.4% / 42.5% / 70.5%
- A1: 13.9% / 49.0% / 74.2%
- A2: 8.3% / 42.2% / 73.3%
- A3: 15.0% / 49.7% / 75.6%

Shortlist for SS-D1 development: A1, A3.

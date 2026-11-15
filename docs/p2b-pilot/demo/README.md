# P2-B single-observer pilot: synthetic demonstration (SYNTHETIC DATA ONLY — not a result)

> EXPLORATORY SINGLE-OBSERVER PILOT - NOT THE P2-B STUDY. Formal P2-B gates were not evaluated. One observer: no inter-annotator agreement and no independent ground truth.

A planted world of 80 synthetic images. Planted genuine-region rates: B1 0.45, C1 0.40, C2 0.55, C3 0.58.
One simulated observer (8% of objects missed) annotated 88 slots: 80 images plus 8 hidden repeats.
Phase 2 opened at 2026-12-12T18:00:00Z, 48 h after the Phase-1 lock. 1182 pooled regions
plus 60 hidden repeats were judged without model identity or confidence.

## Objects marked versus proposals judged genuine (kept apart)

- Objects the observer marked in Phase 1, before seeing any proposal (GT-O1): **687** (659 not ambiguous)
- Further objects the observer judged genuine among proposals in Phase 2: **83**

## Region precision (descriptive; every evaluated region in the denominator)

| Arm | Regions | Genuine: marked in Phase 1 | Genuine: judged in Phase 2 | Conservative precision | 95% interval* | Sens.: excl. unresolvable | Sens.: unresolvable as genuine |
|---|---|---|---|---|---|---|---|
| B0 | 272 | 219 | 29 | 0.912 | 0.872–0.946 | 0.912 | 0.912 |
| B1 | 800 | 307 | 51 | 0.448 | 0.414–0.484 | 0.450 | 0.453 |
| C1 | 800 | 295 | 44 | 0.424 | 0.390–0.456 | 0.427 | 0.431 |
| C2 | 800 | 409 | 55 | 0.580 | 0.547–0.614 | 0.581 | 0.583 |
| C3 | 800 | 412 | 53 | 0.581 | 0.552–0.609 | 0.585 | 0.588 |

| Arm | Added-region yield (new genuine ÷ added) | 95% interval* | Recall of Phase-1-marked objects by the union | 95% interval* |
|---|---|---|---|---|
| B1 | 0.383 | 0.346–0.425 | 0.649 | 0.607–0.694 |
| C1 | 0.332 | 0.295–0.370 | 0.622 | 0.579–0.666 |
| C2 | 0.485 | 0.443–0.527 | 0.728 | 0.693–0.768 |
| C3 | 0.498 | 0.463–0.531 | 0.742 | 0.709–0.775 |
| B0 alone | — | — | 0.334 | 0.298–0.372 |

\* 95% intervals are image-level percentile bootstrap intervals (2,000 resamples, seed 0) over these images given ONE observer's judgements. They exclude observer error, which a single observer cannot estimate. Differences between models are described, not tested.

## Self-consistency (one observer, hidden repeats — NOT inter-annotator agreement)

- Phase 1: 8 repeat images; object F1 between first and repeat viewing 0.980
- Phase 2: 60 repeat judgements; same category 0.833; same object-vs-not 0.967

## Pre-registered warning signs (descriptive; not pass/fail gates)

- W1_low_precision_everywhere: not raised — every candidate's conservative precision (point) is below 0.25
- W2_no_recall_beyond_low_threshold: not raised — no candidate union finds more Phase-1-marked objects than U(B1) (point)
- W3_no_yield_beyond_low_threshold: not raised — no candidate's added-region yield exceeds B1's (point)
- W4_many_unclear_regions: not raised — more than 25% of reviewed regions were judged ambiguous, unresolvable or left unlabelled
- W5_unstable_observer: not raised — Phase-1 repeat F1 below 0.75 or Phase-2 repeat agreement below 70%
- W6_incomplete: not raised — fewer than 72 of the 80 study images were confirmed complete in Phase 1

Union-added regions traced to their exact source rank: {'B1': 618, 'C1': 653, 'C2': 606, 'C3': 601}.
Locks P0 → P2 were recorded in order with times. Pooling verified the Phase-1 lock; scoring verified every locked
file's SHA-256, recomputed GT-O1, the pool (with repeats) and GT-O2, confirmed GT-O1 is unchanged inside GT-O2, and
confirmed Phase 2 started at least 48 h after the Phase-1 lock.

Not claimed: inter-annotator agreement; independent human-confirmed precision; statistical superiority of any model; real-world safety; performance on Second Sight's own camera; satisfaction of the P2-B acceptance gates.

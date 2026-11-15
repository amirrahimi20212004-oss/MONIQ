# P2-B synthetic demonstration (SYNTHETIC DATA ONLY — not a result)

A planted world of 80 synthetic images. Known truth: arm genuine-region rates B1 0.45, C1 0.40, C2 0.55,
C3 0.58; two simulated annotators (8% and 10% misses, 4% missed by both); a simulated adjudicator.

- Phase 1: object F1 0.904; class agreement 0.916; 618 matched of 687 (A) and 681 (B)
- Phase 2: 1112 pooled regions reviewed blind; kappa 0.788 (object vs not 0.763)
- Decision: **PASS**; passing ['C2', 'C3']; preferred: {'preferred': None, 'basis': 'tied: no candidate beats all others on both Y and E2', 'tied': ['C2', 'C3']}

| Arm | Regions | Genuine | Duplicate | Part | Background/stuff | Texture | Reflection/shadow | Depicted | Ambiguous | Unresolvable | Precision (conservative) | Sens.: excl. unresolvable | Sens.: unresolvable as genuine |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B0 | 272 | 251 | 0 | 5 | 10 | 3 | 1 | 2 | 0 | 0 | 0.923 | 0.923 | 0.923 |
| B1 | 800 | 365 | 173 | 87 | 123 | 12 | 16 | 23 | 0 | 0 | 0.456 | 0.456 | 0.456 |
| C1 | 800 | 340 | 38 | 231 | 137 | 16 | 21 | 17 | 0 | 0 | 0.425 | 0.425 | 0.425 |
| C2 | 800 | 469 | 60 | 113 | 109 | 13 | 20 | 16 | 0 | 0 | 0.586 | 0.586 | 0.586 |
| C3 | 800 | 470 | 91 | 116 | 86 | 10 | 13 | 14 | 0 | 0 | 0.588 | 0.588 | 0.588 |

| Candidate | Y (added-region yield) | Y − Y(B1): Holm LB | PB1 | E2 union gain: Holm LB | PB2 | Precision Holm LB (≥ 0.40) | PB3 | PB4 |
|---|---|---|---|---|---|---|---|---|
| C1 | 0.331 | -0.116 | False | -0.081 | False | 0.391 | False | True |
| C2 | 0.488 | +0.035 | True | +0.023 | True | 0.547 | True | True |
| C3 | 0.499 | +0.050 | True | +0.033 | True | 0.556 | True | True |

Y(B1) = 0.388. Recall on GT-P1: B0 0.331, U(B1) 0.650, U(C1) 0.616, U(C2) 0.723, U(C3) 0.730.

Locks were recorded in protocol order L0 → L4; inference was permitted only after L2.

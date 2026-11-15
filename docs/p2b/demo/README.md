# P2-B synthetic demonstration (SYNTHETIC DATA ONLY — not a result)

A planted world of 80 synthetic images. Known truth: arm genuine-region rates B1 0.45, C1 0.40, C2 0.55,
C3 0.58; two simulated annotators (8% and 10% misses, 4% missed by both); a simulated adjudicator.

- Phase 1: object F1 0.904; class agreement 0.916; 618 matched of 687 (A) and 681 (B)
- Phase 2: 1112 pooled regions reviewed blind; kappa 0.788 (object vs not 0.763)
- Decision: **PASS**; passing ['C2', 'C3']; preferred: {'preferred': None, 'basis': 'tied: no candidate beats all others on both Y and E2 (Holm over 3 pairs)', 'tied': ['C2', 'C3'], 'pairs_Y': {'C1-C2': {'p_two_sided': 0.0009995002498750624, 'holm_level': 0.016666666666666666, 'significant': True, 'direction': -1, 'adjusted_interval': [-0.21867486930325855, -0.10064695893630281]}, 'C1-C3': {'p_two_sided': 0.0009995002498750624, 'holm_level': 0.025, 'significant': True, 'direction': -1, 'adjusted_interval': [-0.21695882652071896, -0.12129818958566717]}, 'C2-C3': {'p_two_sided': 0.6736631684157921, 'holm_level': 0.05, 'significant': False, 'direction': 0, 'adjusted_interval': [-0.056784693286335425, 0.037814156517809706]}}, 'pairs_E2': {'C1-C2': {'p_two_sided': 0.0009995002498750624, 'holm_level': 0.016666666666666666, 'significant': True, 'direction': -1, 'adjusted_interval': [-0.16285461129270007, -0.05620680996843232]}, 'C1-C3': {'p_two_sided': 0.0009995002498750624, 'holm_level': 0.025, 'significant': True, 'direction': -1, 'adjusted_interval': [-0.15539995872154735, -0.07320599578616571]}, 'C2-C3': {'p_two_sided': 0.7636181909045477, 'holm_level': 0.05, 'significant': False, 'direction': 0, 'adjusted_interval': [-0.043493232722481706, 0.03438789546079779]}}}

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
Union-added regions traced to their exact source rank: {'B1': 618, 'C1': 653, 'C2': 606, 'C3': 601}.

Locks L0 → L4 were recorded in protocol order. Pooling verified L2 and scoring verified every locked file's
SHA-256 and recomputed GT-P1 and GT-ADJ from the locked exports (amendment P2-B.2, D1).

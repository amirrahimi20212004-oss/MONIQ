# P2-B approval checklist (a yes or no for each; nothing runs until all are yes)

**Scope and design**

- [ ] 1. P2-B question, endpoints E1/E2 and what it cannot establish (main
  document §1–§2).
- [ ] 2. Gates PB0–PB4 and their values:
  - completion 72 of 80;
  - object F1 ≥ 0.75;
  - κ ≥ 0.60;
  - unresolvable ≤ 15%;
  - Y(C) − Y(B1) lower bound > 0;
  - E2 lower bound > 0;
  - resolvable precision lower bound ≥ 0.40;
  - the familiar-retention check;
  - the no-winner rule.
- [ ] 3. Arms B0, B1, C1–C3 with the frozen P2-A settings and top-10 budget;
  B0 re-run at the live setting on the new images.

**Data**

- [ ] 4. COCO test2017, using the hash sampling rule: 5 pilot, 80 study and
  10 reserve images. Or choose the fallback (val2017 outside LVIS) or the
  alternative (Open Images V7).
- [ ] 5. Downloads: `image_info_test2017.zip` plus about 95 images
  (≈ 17 MB; cap 50 MB) from the already-reachable COCO S3 host.

**People and cost**

- [ ] 6. Annotators A and B, and adjudicator J: names or roles, confirmation
  that they have not seen P2-A region outputs, and agreement to the handbook,
  including no AI tools.
- [ ] 7. Budget option: A ($0), B (about £210–£240) or C (about £420–£480),
  or 60 images instead of 80.

**Build and integrity**

- [ ] 8. Build the offline annotation tool and the P2-B scorer, with
  synthetic tests, committed at L0 before any image download.
- [ ] 9. Lock sequence L0 → L5 and the blinding rules
  (`reproducibility-and-integrity.md`).

**Limits**

- [ ] 10. Execution limits:
  - CPU ≤ 30 min;
  - RAM ≤ 3 GB, with a 20% floor;
  - no paid compute or API;
  - no Codespaces, private recordings or new dependencies.
- [ ] 11. P2-TEST and the X4 holdout stay sealed; E3 stays blocked; no
  production change.

**After P2-B**

- [ ] 12. Continuing to a lab-only discovery shadow mode requires P2-B PASS
  **and** a separate approval. That approval would require:
  - no production change;
  - no speech from unverified regions;
  - no navigation;
  - no name inheritance on track re-association;
  - Second Sight's own recordings to stay local.

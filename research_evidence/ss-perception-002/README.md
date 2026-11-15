# SS-PERCEPTION-002 evidence

`p2a-v1/`: P2-A discovery headroom on P2-DEV (614 COCO val2017 / LVIS
images). The archive contains:
- every P2-A run directory (setup, four inference runs, scoring, supervisors),
  each with its manifest;
- the access log (P2-DEV only);
- the four arm caches (boxes, scores and mask-IoU matrices; no imagery);
- the P2-DEV ground-truth file, derived from LVIS v1 annotations (CC BY 4.0;
  Gupta, Dollár and Girshick, CVPR 2019);
- the post hoc per-category table.

tar.xz SHA-256 `f8a6364af519322077fb0fc908537516fbcaa7beb869dce5df278b61d4a3cd00`.

Verify with:

```bash
cd research_evidence/ss-perception-002/p2a-v1 && sha256sum -c --ignore-missing ARCHIVE.sha256
```

The uncompressed `.tar` is not committed.

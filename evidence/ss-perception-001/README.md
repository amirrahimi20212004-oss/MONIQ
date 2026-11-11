# SS-PERCEPTION-001 raw run evidence (X1 and X3)

These are byte-identical copies of the 21 lab run directories and the access
log that the X1 and X3 experiments wrote to `lab_results/` in the GitHub
Codespace on 2026-11-10. `lab_results/` stays git-ignored by project
convention. This copy was committed on 2026-11-11 by explicit decision, so the
evidence survives the Codespace. The written record and interpretation are in
`docs/SS-PERCEPTION-001.md`.

**Content.**
- Manifests, metrics, per-claim records, gate and report files, and the
  supervisor memory samples: JSON, Markdown and CSV only.
- Everything is derived from the public COCO val2017 benchmark.
- **No images, no Second Sight recordings, no private data.** The files were
  scanned for personal paths, credentials and embedded image data before
  committing.

**Not included.**
- The detection caches (`lab_cache/`, about 83 MB of `.npz`). Each
  `inference.json` records their SHA-256, so a regenerated cache can be
  checked against it.
- The COCO images and the model weights. Their hashes are in the manifests and
  in the document.

**Verify.** Every run directory can be re-hashed against its own manifest:

```bash
cd /workspaces/Second-Sight
for d in evidence/ss-perception-001/raw-runs/2026*/; do .venv/bin/python -m second_sight_lab verify "$d"; done
```

**Runs.**

| Experiment | Stage | Run directory |
|---|---|---|
| X1 | coco-prepare | `20261110T011247406833Z-coco-prepare-38cb5e63` |
| X1 | coco-infer (Stage A) | `20261110T011305915094Z-coco-infer-fefb26ad` |
| X1 | coco-evaluate (Stage A) | `20261110T012451872800Z-coco-evaluate-f9b6660b` |
| X1 | x1-gate (Stage A) | `20261110T012722481598Z-x1-gate-f5b1cf6d` |
| X1 | x1-verify (Stage B) | `20261110T012733557768Z-x1-verify-2e0b25c0` |
| X3 | x3-infer A0 YOLO11n | `20261110T152834835966Z-x3-infer-A0-51c63567` |
| X3 | x3-infer A1 YOLO11s | `20261110T154021994518Z-x3-infer-A1-3aa48957` |
| X3 | x3-infer A2 YOLO26n | `20261110T160703704524Z-x3-infer-A2-4185f86a` |
| X3 | x3-infer A3 YOLO26s | `20261110T161722610067Z-x3-infer-A3-81ce68bd` |
| X3 | x3-evaluate | `20261110T164353115107Z-x3-evaluate-9786ab9f` |
| X3 | x3-per-class (post hoc) | `20261110T203242780803Z-x3-per-class-27fbf4bb` |

Each of these 11 stages also has an `x1-supervisor` run directory holding its
memory samples and exit record. `access_log.jsonl` lists every COCO access.

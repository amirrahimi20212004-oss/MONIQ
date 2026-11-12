# SS-PERCEPTION-001 X4 evidence

`preflight-v1/`: the A3 technical preflight (engineering feasibility only).
It holds the supervisor and preflight run directories (`preflight.json`,
manifests, memory samples) and the `.venv-x4` package list. It contains no
images, detections or accuracy figures; the preflight detection cache was
deleted unopened.

tar.xz SHA-256 `387d2d15dbf3461c968dc70fbfaf70eda51f906c0c929a4e6e57e4e8d818c53f`.

Verify with:

```bash
cd research_evidence/ss-perception-001-x4/preflight-v1 && sha256sum -c --ignore-missing ARCHIVE.sha256
```

The uncompressed `.tar` is not committed.

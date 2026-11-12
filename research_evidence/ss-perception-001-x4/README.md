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

`dev-v1/`: the A4/A5 DEV evaluation. It holds the fetch, both embed attempts,
DEV inference and calibration run directories, the access log (DEV only), the
13 hash-ledgered DEV cache chunks (public COCO images only; no imagery), and
the frozen and recomputed prompt NPZ files. tar.xz SHA-256
`470c6fe2ecad5568d30c3ed9cd9c4b14b6a657f2f42dc17089249cdb724b7b0f`.

`calibration-v1.json`: the committed DEV calibration record (`qualifies:
false`; the HOLDOUT stays sealed).

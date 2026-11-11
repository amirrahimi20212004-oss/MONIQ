# SS-PERCEPTION-001 X2a research evidence archive

Raw outputs of the X2a run. The pre-registration, the run log and the
interpretation are in [`docs/SS-PERCEPTION-001-X2a.md`](../../docs/SS-PERCEPTION-001-X2a.md).

| Item | Value |
|---|---|
| Archive | `v1/ss-perception-001-x2a-run-v1.tar.xz`, 328,172 B, SHA-256 `17c8c2062e9461fc9a958689aca315f13869e3e7a80f3332b0fa1e9c24a5b1a4` |
| Uncompressed tar | 5,980,160 B, SHA-256 `d8ee1e737b76c813f33a72cac36ef346957398a256ec7a713b6ac6f3ab451f10` |
| Contents | 11 files (`FILES.sha256`, `INVENTORY.tsv`): the failed first supervisor attempt, the successful supervisor run and the `x2a-score` run (`metrics.json`, `claims_lvis.json`, `objects_lvis.json`, `report.md`, manifests, memory samples) |
| Source commit | `a472cc6` (all runs; clean tree) |
| Decision | **INCONCLUSIVE** (Q2 and Q3) |

**Attribution.** The per-claim and per-object statuses are derived from LVIS v1
validation annotations (Gupta, Dollár and Girshick, *LVIS: A Dataset for Large
Vocabulary Instance Segmentation*, CVPR 2019), licensed CC BY 4.0. The raw
LVIS annotation file is not redistributed here. No image or pixel data is
included.

Verify with:

```bash
cd research_evidence/ss-perception-001-x2a/v1 && sha256sum -c --ignore-missing ARCHIVE.sha256   # the uncompressed .tar is not committed
```

# P2-B reproducibility and data-integrity plan

## 1. Lock points (each a Git commit on `ss-perception-002`)

| Lock | Content | Before |
|---|---|---|
| L0 protocol | These documents, the scorer and the tool, with synthetic tests | Any image is downloaded |
| L-sel selection | `image_info_test2017.zip` SHA-256; the pilot, study and reserve ids; file names; licences; per-image SHA-256 and S3 ETag | Any annotator or model sees an image |
| L1 Phase 1 | A's and B's raw Phase-1 JSON (SHA-256 recorded) | Adjudication 1 |
| L2 consensus | GT-P1 JSON and the adjudication log | **Any P2-B inference** |
| L-inf proposals | Proposal caches per arm (hash-ledgered, P2-A code and settings), the pooled review list (arm-stripped, seed-0 shuffle) and the **hash only** of the arm key | Phase 2 |
| L3 Phase 2 | A's and B's Phase-2 JSON | Adjudication 2 |
| L4 adjudicated | GT-ADJ, the adjudication log and the arm key file (revealed) | Scoring |
| L5 results | Metrics, report and the evidence archive with checksums | — |

**Rules.**
- Locked files are **never edited**. Corrections are new files with a
  reason.
- Scoring refuses unless every lock exists in Git history and its hashes
  match.

## 2. Inputs and integrity

- **Images.**
  - Each is downloaded once from the COCO S3 source and its SHA-256 recorded.
  - The single-part S3 ETag (MD5) is kept as an independent second check.
  - Images are **not** committed or redistributed; annotators fetch them
    from the public URL and verify the SHA-256 in the tool.
- **Models.** Exactly the P2-A files and owner-verified digests, re-hashed
  before load, with the same `.venv-x4`. No new dependency.
- **Code.** Lab-only: a P2-B scorer reusing `p2a.py`'s matching, union,
  bootstrap and Holm functions unchanged, plus the offline HTML tool.
  Synthetic tests cover:
  - every status rule;
  - the lock checks;
  - blinding (no arm field in the review export);
  - CLI routing (never E3, X4 or P2-A stages);
  - the A3 and D1 regression guards.

## 3. Blinding

- **No model before lock 2.** No model output exists for the P2-B images
  until GT-P1 is locked. This is enforced by the scorer and inference refusing
  without L2 in history.
- **The Phase-2 review list contains:** image id, box, and a random
  review id.
- **It omits:** arm, score, rank and the number of arms that proposed the
  region. Regions with IoU ≥ 0.9 across arms are merged for display, and the
  mapping is kept in the sealed key.
- **The arm key** is committed as a hash at L-inf and revealed at L4.

## 4. Splits and access

- The P2-B access log records every read of P2-B images and annotations.
- **P2-DEV, P2-TEST and every X4 image are refused by id.** The id sets are
  checked by the scorer.
- **P2-TEST and the X4 holdout stay sealed.**

## 5. Privacy

- Public COCO photographs only.
- Annotators record "person" boxes with no identity or attributes.
- No private or Second Sight recording is involved.
- Nothing is sent to an external service. The tool is offline.

## 6. Resource limits (proposed)

| Limit | Value |
|---|---|
| Downloads | 50 MB cap |
| CPU | 30 min cap; CPU only |
| Process memory | ≤ 3 GB, with the 20% free-memory floor (X4 supervisor and rule) |
| Money | No paid compute or API |

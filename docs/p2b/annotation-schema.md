# P2-B annotation data schema (v1)

Validated by `second_sight_lab/p2b.py` (`validate_manifest`, `validate_participants`, `validate_phase1`,
`validate_review`, `validate_phase2`, `validate_adjudication`, `validate_proposals`). Every raw export goes
through `validate_export(raw_bytes, kind, ...)`, which returns `{"ok", "errors": [{"path", "error"}], "doc"}`
and **fails closed**: non-JSON, wrong types, missing or unexpected fields, malformed arrays, NaN or boolean
coordinates all give `ok: false` and no document (amendment P2-B.2, D3). All coordinates are original-image pixels, `[x1, y1, x2, y2]`, with x2 > x1 and
y2 > y1. Every annotated or drawn box must be at least 8 × 8 px and inside the image.

## Manifest (`p2b-manifest-v1`), written at lock L-sel

```json
{"schema": "p2b-manifest-v1",
 "images": [{"image_id": 123, "file_name": "000000000123.jpg", "width": 640, "height": 480,
             "sha256": "<64 hex>", "licence": 4, "etag_md5": "<32 hex>", "part": "study"}]}
```

## Participant registry (`p2b-participants-v1`), locked at L-sel (D6)

```json
{"schema": "p2b-participants-v1",
 "participants": [{"participant_id": "P2B-K7M4QR", "role": "A"},
                  {"participant_id": "P2B-W9T3HC", "role": "B"},
                  {"participant_id": "P2B-N5FD8V", "role": "J"}]}
```

- Exactly one participant per role A, B and J, with three **distinct** pseudonymous IDs matching
  `^P2B-[A-HJ-NP-Z2-9]{6}$` (no 0, 1, I or O). The IDs above are the synthetic test registry.
- Placeholders (`P2B-XXXXXX`, `P2B-AAAAAA`, `P2B-ABCDEF`, `P2B-TESTAB`, `P2B-SAMPLE`, …) and IDs made of one repeated character are refused.
- **No other field**: names, e-mails or other personal data are rejected. The mapping from ID to person is
  kept by the owner outside the repository.
- Every export carries `participant_id`; it must be registered for the export's role. The display label
  (`annotator`, `adjudicator`) alone is never trusted.

## Phase 1, one file per annotator (`p2b-phase1-v1`), locked at L1

```json
{"schema": "p2b-phase1-v1", "annotator": "A", "participant_id": "P2B-K7M4QR",
 "images": [{"image_id": 123, "sha256": "<must equal the manifest>", "scene": "indoor|outdoor|mixed",
             "exhaustive": true, "note": "",
             "objects": [{"oid": "a1", "box": [x1, y1, x2, y2],
                          "type": {"kind": "coco|household|other|unknown", "value": "cup"},
                          "flags": {"occluded": false, "truncated": false, "ambiguous": false, "group": false}}]}]}
```

**Field rules.**
- **`type.value`:**
  - one of the 80 COCO names when `kind` is `coco`;
  - one of the 9 household items (toilet roll, keys, wallet, glasses,
    medicine, shoe, coat, pen, plate) when `kind` is `household`;
  - free text when `kind` is `other`;
  - empty when `kind` is `unknown`.
- **`oid`:** unique within its image.

## Adjudication 1 (`p2b-adj1-v1`), by J only

```json
{"schema": "p2b-adj1-v1", "adjudicator": "J",
 "decisions": [{"item_id": "<from phase1_disputes>", "decision": "object|not_object|ambiguous",
                "box": [optional replacement], "type": {optional}}]}
```

- Item ids are deterministic: `<image>:p:<oidA>:<oidB>` for a matched pair,
  `<image>:a:<oid>` for an object only A marked, and `<image>:b:<oid>` for one
  only B marked.
- **Every dispute needs a decision.** `build_gt_p1` refuses otherwise.

## Ground truth (`p2b-gt-v1`): GT-P1 at L2; GT-ADJ at L4

```json
{"schema": "p2b-gt-v1", "set": "GT-P1|GT-ADJ",
 "images": {"123": [{"gid": "...", "box": [...], "type": {...}, "ambiguous": false,
                     "source": "agreed|adjudicated|phase2"}]}}
```

## Review list (`p2b-review-v1`), at L-inf: blinded

```json
{"schema": "p2b-review-v1", "items": [{"review_id": "r3f9c0a1b2d4e", "image_id": 123, "box": [...]}]}
```

**Exactly these three fields.** `validate_review` rejects any extra field
(arm, score, rank, count).

## Sealed key (`p2b-key-v1`): hash only at L-inf, revealed at L4

```json
{"schema": "p2b-key-v1", "items": {"r3f9c0a1b2d4e": [{"arm": "C2", "rank": 3}, {"arm": "C3", "rank": 1}]}}
```

## Phase 2, one file per annotator (`p2b-phase2-v1`), locked at L3

```json
{"schema": "p2b-phase2-v1", "annotator": "B", "participant_id": "P2B-W9T3HC",
 "labels": [{"review_id": "r3f9c0a1b2d4e", "category": "part"},
            {"review_id": "r7...", "category": "missed_object", "box": [x1, y1, x2, y2]}]}
```

- **`category`** is one of: `missed_object`, `poor_fit`, `part`, `group`,
  `background_stuff`, `texture`, `reflection_shadow`, `depicted`,
  `ambiguous`, `unresolvable`.
- **`missed_object`** requires a box.
- **No model information:** a label carrying `arm`, `score` or `rank` is
  rejected.

## Adjudication 2 (`p2b-adj2-v1`), by J only

```json
{"schema": "p2b-adj2-v1", "adjudicator": "J",
 "decisions": [{"review_id": "...", "category": "...", "box": [required for missed_object]}]}
```

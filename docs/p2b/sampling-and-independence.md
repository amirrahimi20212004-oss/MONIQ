# P2-B sampling and dataset-independence report

All checks below are HEAD requests or local metadata, made 2026-11-15.
Nothing was downloaded.

## 1. Why not P2-DEV, P2-TEST or the X4 images

| Set | Status | Why not |
|---|---|---|
| P2-DEV (614) | Used | P2-A developed and scored the candidates on it |
| P2-TEST (631) | Sealed | It is P2-A's protected test split; opening it for P2-B would spend it on a different question. It stays sealed |
| X4 HOLDOUT (3,564) | Sealed | X4's protected split (NOT PROMISING; never opened) |
| LVIS minival in general | Published | It is YOLOE's published zero-shot benchmark; checkpoint selection on it is possible (X4 A1.4) |

## 2. Candidate sources

| Source | Licence and provenance | Existing annotations | Overlap with our earlier work | Access and size | Verdict |
|---|---|---|---|---|---|
| **COCO test2017** (40,670 images) | Flickr images under per-image licences, listed in `image_info_test2017.json` (CC BY variants, about 1.1 MB zip, [observed] ETag `85da7065…`); COCO terms of use | **None public.** Labels are withheld for the challenge server, so no supervised detector learned them | **None.** Never downloaded or used in X1–X4 or P2-A | Single images from `s3.amazonaws.com/images.cocodataset.org/test2017/…` [observed: 200 OK, 159–231 KB]; 80 + 15 images ≈ 16 MB | **Recommended** |
| COCO val2017 outside LVIS (191) | as above | COCO 80-class only | YOLO11n scored on them in X1 and X3 (313 archived live claims); no P2 candidate ran on them | Single images, same host | Fallback: weaker independence, and too few for a random 80 plus reserves on a content-blind rule |
| Open Images V7 validation | CC BY 2.0 images, Google, human-verified image labels; boxes for 600 classes, not exhaustive | partial | None | Bucket reachable [observed: 200]; needs the image-list CSV (size not checked) and new attribution handling | Alternative if COCO test2017 is rejected |
| ADE20K | Dense, near-exhaustive object annotation by one expert | dense | None | Host and licence **not checked** [unverified]; research-only terms expected | Possible future cross-check, not proposed |

## 3. Independence of COCO test2017, honestly stated

**What holds.**
- No experiment of ours has ever touched these images.
- No P2-B setting is tuned on them.
- Their ground-truth labels are not public, so none of B0, B1 or C1–C3 was
  trained on their labels.

**What is not guaranteed.**
- **Domain.** They come from the same Flickr distribution as COCO
  train/val. So test2017 measures generalisation within that domain, not to
  Second Sight's camera.
- **Self-supervised exposure.** The images themselves were public from 2017.
  Web-scale data behind some components could contain them [unverified]:
  YOLOE's text encoder was trained on web image-text pairs; FastSAM was
  trained on SA-1B. Exposure to *images without labels* is a weak
  contamination route, but it is documented.
- **Same source as P2-A.** COCO and Flickr is the same source family as P2-A,
  which aids comparability but not breadth.

## 4. Sampling rule (frozen with approval; outcome-blind)

1. Download `image_info_test2017.zip`, record its SHA-256, and read the
   `images` list (ids, file names, licences).
2. **Ordering.** For each id compute
   SHA-256(`"ss-perception-002-p2b-v1:<id>"`) and sort ascending.
3. **Assignment.**
   - the first 5 ids are the **pilot** set;
   - the next 80 are the **study** set;
   - the next 10 are the **reserve**.
4. **Licences.** Each image's licence is recorded, and no image is excluded
   for it. Images are **never redistributed**: only ids, hashes and
   annotations are committed, and annotators fetch the images themselves from
   the public source. There is no content-based exclusion of any kind.
5. **Replacement.** Only for a decode failure or an exact duplicate SHA-256,
   using the next reserve id. Every replacement is logged.
6. **Commit before viewing.** The selected ids, file names, licences, SHA-256
   and S3 ETags (MD5 for single-part objects, kept as a second check) are
   committed **before** any annotator or model sees an image.

**No stratification.** Test2017 has no labels to stratify on, and
model-based stratification would bias the sample. Annotators record
`indoor`, `outdoor` or `mixed` per image in Phase 1, so results can be shown
by scene type descriptively.

**Expected composition.** COCO images are about 40% indoor, and household
objects are rarer than in a home recording [hypothesis]. Household results
will therefore be descriptive only.

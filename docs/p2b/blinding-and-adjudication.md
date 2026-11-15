# P2-B blinding and adjudication workflow (v1)

**Roles.**

| Role | Who | Must not |
|---|---|---|
| **A, B** | Two independent annotators | Have seen P2-A region outputs; adjudicate |
| **J** | A **separate** adjudicator | Be A or B. An annotator never adjudicates their own disagreements |
| **Operator** | The assistant | Annotate or adjudicate. Runs the selection, the inference after L2, pooling and scoring, and records the locks |

**Identities (amendment P2-B.2, D6).** Each role has a pseudonymous ID in the participant registry locked
at L-sel (`annotation-schema.md`). The scorer requires A ≠ B, J ≠ A and J ≠ B by ID, the same A and B IDs in
Phase 1 and Phase 2, and the same J for both adjudications.

**Locked entry points (D1).** `pool_regions(locks, files, proposals)` refuses without a valid L0 → L2
history whose file bytes match the recorded SHA-256. `score(locks, files)` refuses without L0 → L4. Both
recompute GT-P1 (and `score` also the pool and GT-ADJ) from the locked exports and decisions and refuse if
the locked copies differ. A stage may not repeat, run out of order or re-lock a file locked earlier.

## Sequence (enforced by locks; see `reproducibility-and-integrity.md`)

1. **L0.** Protocol, tool, scorer and tests committed.
2. **L-sel.**
   - Download `image_info_test2017.zip` and the 95 selected images.
   - Record their SHA-256 and ETag.
   - Run `independence_problems` against all 5,000 val2017 ids and hashes.
   - Commit the manifest and the participant registry.
   - *Not approved yet.*
3. **Pilot.** A and B annotate the 5 pilot images; J debriefs. Handbook
   clarifications are committed with a date, before any study image is
   opened. Pilot data is excluded.
4. **Phase 1.** A and B each annotate all 80 study images alone, with the
   offline tool. No model output exists for these images yet. **L1:** both
   raw exports are hashed and committed.
5. **Agreement 1.** `phase1_agreement`, which reports F1 and class agreement.
6. **Adjudication 1.** `phase1_disputes` lists every pair or single item
   needing J. J decides each one, seeing only the image and the two
   annotations. `build_gt_p1` refuses while any item is undecided. **L2:**
   GT-P1 and J's decisions are committed.
7. **Inference.** The only point where models touch P2-B images. It refuses
   without L2 in history. Proposals are hash-ledgered.
8. **Pooling.** `pool_regions` takes every top-10 region of B1 and C1–C3,
   every union-added region and every B0 claim. Regions matching a GT-P1
   object at IoU ≥ 0.5 are resolved by script. The rest are merged at
   IoU ≥ 0.9 for display, shuffled with seed 0 and given random review ids.
   **L-inf:** the review list is committed; the key is committed **as a hash
   only**.
9. **Phase 2.** A and B each classify every pooled region alone, blind to
   arm, score and rank. **L3:** both exports committed.
10. **Agreement 2.** `phase2_agreement`, which reports κ.
11. **Adjudication 2.** Agreement stands. A `missed_object` agreement also
    needs the two boxes to match at IoU ≥ 0.5. Everything else goes to J.
    `adjudicate_phase2` refuses while any item is undecided.
    `build_gt_adj` adds the confirmed missed objects. **L4:** GT-ADJ, J's
    decisions and the revealed key are committed.
12. **Scoring.** One run of `score`. **L5:** results and the evidence
    archive.

## Agreement statistics: exact definitions

### Object F1 (gate PB0b ≥ 0.75)

| Element | Definition |
|---|---|
| Scope | The 80 study images that **both** A and B completed, using their raw L1 exports |
| Matching | Per image, one-to-one between A's and B's objects: greedy by descending box IoU (ties by lower index), only pairs with IoU ≥ 0.5. Every marked object counts, including ambiguous and group ones |
| Formula | **F1 = 2M ÷ (n_A + n_B)**, pooled over images (M = matched pairs; n = objects marked) |
| Class agreement | The share of matched pairs with the same type key: `coco:<name>`, `household:<item>`, `other` or `unknown`. **Reported, not gated** |
| Disagreements | Unmatched objects, matched pairs with box IoU < 0.7, an ambiguity-flag mismatch or a type mismatch all go to J (step 6). They lower F1 as computed; J's decisions do not change it |

### Cohen's κ (gate PB0c ≥ 0.60)

| Element | Definition |
|---|---|
| Scope | Pooled review items from the 80 study images, after L3 and before adjudication 2 |
| Items | Those labelled by **both** A and B. Items labelled by only one are counted and reported, and go to J |
| Formula | Unweighted Cohen's κ over the 10 Phase-2 categories: κ = (p_o − p_e) ÷ (1 − p_e), with p_e from each annotator's marginal category shares |
| Edge case | If p_e = 1: κ = 1 if p_o = 1, else 0 |
| Secondary (reported) | κ on the binary object (`missed_object`, `poor_fit`) against not-object; raw agreement |

### Unresolvable (gate PB0d ≤ 15%)

Per arm: adjudicated `unresolvable` regions ÷ that arm's evaluated regions.
For B1 and C1–C3 that is the top 10; for B0, all its claims.

### Completion (gate PB0a ≥ 72 of 80)

Images with both L1 exports, adjudication 1 done, and both Phase-2 exports.
An incomplete image is dropped from every arm (paired analysis).

# P2-B statistical analysis plan (frozen with approval)

## 1. Units and arms

- **Unit of resampling:** the image (80 study images).
- **Arms:** B0, B1, C1, C2 and C3, with the frozen P2-A settings, plus the
  unions U(B1)+10, U(C1)+10, U(C2)+10 and U(C3)+10.
- **Primary budget:** the top 10 regions per arm. The unions keep B0 and add
  up to 10.

## 2. Ground truth sets

| Set | Contents | Used for |
|---|---|---|
| **GT-P1** (Phase-1 consensus) | Whole objects agreed in adjudication 1, before any proposal was seen | **Recall** (E2, PB2, PB4, size and type) |
| **GT-ADJ** (adjudicated) | GT-P1 plus `missed_object` regions confirmed in adjudication 2 | **Precision** and **Y** (E1, PB1, PB3) |
| Ambiguous | Objects or regions flagged ambiguous in either phase | Excluded from numerators and denominators (§5) |

## 3. Matching and region status (frozen)

**Matching.**
- Box IoU in original pixels.
- **One-to-one greedy in rank order within each arm:** each region, highest
  score first, takes the unmatched object with the highest IoU ≥ 0.5.
- An object is credited **at most once** per arm, and a region is credited
  to at most one object.

**Region status, top 10 of each arm.** The first rule that applies:

| # | Status | Rule |
|---|---|---|
| 1 | **GENUINE** | Matched one-to-one to a GT-ADJ object |
| 2 | **DUPLICATE** | IoU ≥ 0.5 with a GT-ADJ object already matched by a higher-ranked region of the same arm |
| 3 | **AMBIGUOUS** | IoU ≥ 0.5 with an ambiguous object, or judged `ambiguous` in Phase 2 |
| 4 | Phase-2 category | One of `poor_fit`, `part`, `group`, `background_stuff`, `texture`, `reflection_shadow`, `depicted`, `unresolvable`, as adjudicated |

**Precision.**
- ~~**Resolvable precision** = GENUINE ÷ (all − AMBIGUOUS − unresolvable).~~
  *[SUPERSEDED as the PB3 measure by amendment B.1.1 / B.2.5 of the main
  protocol. Kept only as sensitivity (a), unresolvable removed from the
  denominator.]*
- **Strict precision** = GENUINE ÷ all. *[This is the frozen **conservative
  precision**, the PB3 measure, for each candidate separately. A zero
  denominator gives an undefined value, which fails the gate (B.2.6).]*
- **Unresolved regions never count as correct.**

**Added-region yield (E1).**
- **Numerator:** regions that U(C)+10 added beyond B0 and that are matched
  one-to-one to a GT-ADJ object **not** matched by B0.
- **Denominator:** all added regions, minus AMBIGUOUS and unresolvable.

## 4. Endpoints

**Primary (per candidate):**

| ID | Endpoint |
|---|---|
| E1 | Y(C), and the paired difference Y(C) − Y(B1) |
| E2 | Recall(U(C)+10) − Recall(U(B1)+10) on GT-P1 |

**Secondary (reported; no gate unless listed in the decision table):**
1. conservative (= strict) precision of each arm at 10, with sensitivities
   (a) unresolvable excluded and (b) unresolvable counted as genuine
   *["resolvable" SUPERSEDED, B.2.5]*;
2. the rate of every status category;
3. additional genuine objects per image beyond B0;
4. the precision–recall curve for K = 1–10;
5. recall by size (COCO bins on the box area) and by type (COCO-familiar,
   household, other or unknown);
6. C@10 familiar recall against B1@10;
7. by scene (indoor, outdoor, mixed);
8. inter-annotator agreement: Phase-1 object F1 and Phase-2 κ.

## 5. Disagreement, ambiguity and missing data

- **Disagreement.** Resolved by the adjudicator with the handbook rules
  (§6–§7), with every decision recorded.
- **Sensitivity analyses:**
  - (a) ground truth = objects marked by **both** annotators only
    (conservative);
  - (b) ground truth = the **union** of both annotators (liberal).
  - Each is reported for E1 and E2. Gates use the adjudicated sets.
- **Ambiguous objects.**
  - Primary rule: excluded from both numerator and denominator.
  - Sensitivity: counted as genuine, and counted as non-objects. Both are
    reported.
- **Missing data.** An image not completed by both annotators is excluded
  from every arm (paired). If more than 8 are excluded, PB0 fails and the
  result is INCONCLUSIVE.
- **Exhaustiveness.** Images flagged not exhaustive by either annotator are
  kept, but analysed separately in a sensitivity analysis.

## 6. Precision, power and the limits of 80 images

**Proxy.** P2-DEV with the P2-A caches (already used data; this is not P2-B
data). LVIS is incomplete, so these figures are **pessimistic lower bounds**
for yield and precision. The real P2-B values are unknown.

| Quantity | Proxy mean | SD over 80-image resamples | Approximate 95% half-width at 80 images |
|---|---|---|---|
| Added-region yield, C1 / C2 / C3 | 0.130 / 0.178 / 0.198 | 0.017 / 0.020 / 0.024 | ±3.4 / ±3.9 / ±4.6 points |
| Union gain over U(B1)+10 (all objects), C1 / C2 / C3 | −0.5 / +4.8 / +6.2 points | 2.0 / 1.8 / 1.9 points | about ±3.7 points |
| Recall difference C2 − C3 | −1.3 points | 1.4 points | ±2.8 points |
| Yield difference C3 − C2 | +1.9 points | 1.4 points | ±2.7 points |

The clustering design effect for the yield is about 2.8 (SD 0.024 against a
binomial 0.0143).

**Minimum detectable effect.** The Holm-adjusted one-sided bound for the
first candidate is at α/3, about 2.4 SD. So at 80 images, P2-B can detect:
- a candidate-versus-control difference of about **5–6 points** with
  reasonable power;
- whether a yield or precision is clearly above or below 40%, when the true
  value is more than about 6 points away from it.

**What 80 images cannot do: reliably distinguish C2 from C3.** The expected
difference is 1–2 points against an SD of about 1.4, so a tie is the
expected outcome. The protocol therefore names no single winner without
Holm-adjusted paired evidence.

**C1 caveat.** On all objects (not only non-COCO), the proxy suggests C1's
union may not beat the low-threshold union. PB2 may fail for C1 even though
it passed P2-A's non-COCO gates.

**No significance claims from small subgroups.** Household, per-type and
per-scene results with fewer than 30 objects, or from fewer than 10 images,
are shown as counts only.

## 7. Intervals and multiplicity

- **Intervals:** paired image-level percentile bootstrap, 2,000 resamples,
  seed 0, using the same resampled images for every arm.
- **Holm across the three candidates for each of PB1, PB2 and PB3,** one-sided
  α = 0.025:
  - the one-sided p is (1 + #{d ≤ margin}) ÷ 2,001;
  - ties in p are ordered by arm name;
  - candidate *i* passes if its α/(m − i) percentile clears the margin and
    every earlier candidate passed.
- **PB0 thresholds** are point checks.
- **PB4** is a per-image construction check.
- **The no-winner rule:** pairwise C-versus-C differences in Y and E2 are
  Holm-corrected over 3 pairs. *[Made exact by B.2.4: the family is always the
  fixed pairs C1–C2, C1–C3, C2–C3, whichever candidates pass; two-sided
  p = min(1, 2·min(p≤0, p≥0)) with p = (1 + count) ÷ 2,001; Holm step-down at
  α = 0.05 over m = 3, levels α/3, α/2, α. A preferred candidate must beat
  every other passing candidate significantly on both Y and E2.]*
- **Undefined metrics (B.2.6):** a ratio with a zero denominator is undefined
  (reported as `null`), never 0 or 1. In bootstrap resamples it is `NaN` and
  is treated as −∞ for lower-bound gates, so it can only fail a gate.

## 8. One scoring run

Scoring runs once, after lock 3 and adjudication 2. Any crash is fixed only
with unchanged rules, and every rerun is logged.

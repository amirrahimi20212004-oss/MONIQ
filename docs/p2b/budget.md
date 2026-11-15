# P2-B budget and timeline (estimates [hypothesis]; none measured)

## 1. Annotation hours

**Basis.** LVIS annotates about 9 objects per P2-DEV image, and it is
incomplete. Exhaustive annotation is assumed at about **20–30 objects per
image** (boxes only), at about 15–20 s per box including flags, plus about
1.5 min of scanning per image.

| Step | Per annotator | A + B | J |
|---|---|---|---|
| Read the handbook, plus 5 pilot images and the debrief | about 2 h | 4 h | 1 h |
| Phase 1: 80 images × about 9 min | about 12 h | 24 h | — |
| Adjudication 1: about 4 disputed items per image × 30 s | — | — | about 2.7 h |
| Phase 2: about 15–20 unmatched pooled regions per image × about 5 s | about 2 h | 4 h | — |
| Adjudication 2 | — | — | about 1 h |
| **Total** | **about 16 h** | **about 32 h** | **about 4–5 h** |

**Grand total: about 36–37 person-hours.**

The two largest uncertainties are objects per image (±50% hours) and
Phase-2 region counts.

## 2. Cost options

| Option | Who | Cost | Independence |
|---|---|---|---|
| **A (recommended if available)** | Two unpaid volunteers who have not seen P2-A region outputs (for example the owner plus one other sighted person); a third person, or the owner if not annotating, as J | **$0** | Good, if the volunteers follow the handbook and never use AI tools |
| B | The owner as annotator A; one paid annotator B; J = a third person or the owner (then the owner adjudicates their own disagreements, which is weaker and recorded as a limitation) | about **£210–£240** (16 h × £13–£15) [rate unverified] | Moderate |
| C | Two paid annotators; the owner as J | about **£420–£480**, plus J time | Best |
| Not recommended | Crowd platforms without qualification, or any AI-assisted labelling | — | Independence and quality not assured |

**Ways to cut cost without losing independence.**
- **Fewer images (60).** About −25% hours, with intervals about 15% wider.
  PB0's completion count would be re-frozen at 54 of 60.
- **Do not** drop the second annotator, or let either annotator see
  proposals before lock 2.

## 3. Compute, downloads and disk

| Item | Estimate |
|---|---|
| Downloads | `image_info_test2017.zip` 1.14 MB; 95 images ≈ 16 MB; models already local and hash-pinned; **≈ 17 MB** (cap 50 MB) |
| CPU | B0, B1 and C1–C3 on 95 images ≈ 95 × about 1.0 s, plus loads: **under 5 min**. Scoring under 1 min. **Cap 30 min** |
| RAM | ≤ 1.6 GB (P2-A peak), against a 3 GB cap and the 20% floor |
| Disk | under 30 MB |
| Money | $0 |

## 4. Calendar

| Stage | Duration |
|---|---|
| Build and test the offline tool and scorer (synthetic) | 1–2 days |
| Pilot and debrief | 1–2 days |
| Phase 1 | 1–2 weeks (part-time annotators) |
| Adjudication 1, inference, Phase 2, adjudication 2, scoring | about 1 week |
| **Total** | **about 2–4 weeks** |

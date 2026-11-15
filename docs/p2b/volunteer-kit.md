# P2-B volunteer recruitment kit

**Status: volunteer availability is NOT verified.** Only the owner can recruit
and confirm people. The assistant cannot contact anyone, and must not act as
an annotator or adjudicator. No paid annotation is approved, and no paid
quote has been requested.

## People needed (all unpaid)

| Role | Count | Time | Requirements |
|---|---|---|---|
| Annotator A | 1 | about 16 h over 1–3 weeks (2 h training) | Sighted; comfortable with a computer; has **not** seen P2-A region outputs; agrees to the handbook and the declaration below |
| Annotator B | 1 | about 16 h | Same as A. Independent of A: they do not discuss images before each lock |
| Adjudicator J | 1 | about 5 h, after A and B finish each phase | **Not A or B**; careful; follows the rules; can be the owner if the owner annotates nothing |

**A workable zero-cost configuration:** two volunteers as A and B, and the
owner as J.

**If only one volunteer is available,** P2-B cannot run as designed. Do not
let one person both annotate and adjudicate. Options:
- (a) wait for a second volunteer;
- (b) request approval to obtain verified quotes for one paid annotator;
- (c) re-plan with 60 images (consequences below). This needs explicit
  approval, and still needs two annotators and a separate J.

## Volunteer brief (to send)

> I am running a small research study on whether computer methods can find
> everyday physical objects in photographs. You would mark every object you
> can see in 80 public COCO photographs, using a simple offline web page on
> your own computer. Nothing is uploaded. It takes about 16 hours in total
> across one to three weeks, including a 2-hour practice. You will not see
> any computer predictions while you mark objects. Later, you would classify
> about 1,000 highlighted regions. Participation is voluntary and unpaid.
> Please do not use AI tools, search engines or the COCO website for these
> images.

## Independence and conduct declaration (each person signs; copy kept with the lock records)

- [ ] I have not seen model outputs (P2-A region proposals) for any image in
  this study.
- [ ] I will not use AI tools, search engines or the COCO website to
  annotate.
- [ ] I will not discuss specific images with the other annotator before the
  relevant lock.
- [ ] I will record people only as "person", with no identity or
  description.
- [ ] I understand my exported files are locked and will not be edited after
  submission.

Name or role, date, and the role taken (A, B or J).

## Availability record (owner fills in before approval)

| Role | Person (initials or role) | Confirmed by | Date | Available weeks | Declaration signed |
|---|---|---|---|---|---|
| A | | | | | |
| B | | | | | |
| J | | | | | |

## If the sample were reduced to 60 images (not recommended; consequences)

Interval half-widths scale with about √(80 ÷ 60) ≈ 1.15:

| Quantity | 80 images | 60 images |
|---|---|---|
| Added-region yield | ±3.4 to ±4.6 points | **±3.9 to ±5.3 points** |
| Union gain | about ±3.7 points | **about ±4.3 points** |
| Minimum detectable candidate-versus-control difference | about 5–6 points | **about 6–7 points** |
| PB0a completion | ≥ 72 of 80 | **≥ 54 of 60** |
| Annotation hours | about 36 | about 28 (−8) |

The precision floor test would also lose power near 40%. A true precision
within about 7 points of the floor could no longer be resolved.

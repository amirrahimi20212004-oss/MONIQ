# P2-B annotation handbook (v1, frozen with approval)

For two independent human annotators (A and B) and one adjudicator (J). The
assistant is never an annotator or adjudicator.

**Annotators must not see:**
- any model output for these images, until lock 2;
- which arm produced any region, until scoring;
- each other's work, before the relevant lock.

**Training.** Annotators train on the 5 **pilot** images first (excluded from
analysis). A and B annotate them, then compare with J and this handbook.
Questions raised there may clarify this handbook **before** any study image
is opened. Every clarification is dated and committed.

## 1. What counts as one physical object

A **distinct physical object** is a single tangible thing you could pick up,
touch or walk around, and that a person would count as one item. Examples: a
mug, a chair, a phone, a shoe, a bag, a plant in its pot, a bicycle, a person.

| Situation | Rule |
|---|---|
| A pair that forms one item | The pair is **one** object if it is functionally single (glasses, scissors). A pair of shoes is **two** objects |
| Sets | Each item separately (each book on a shelf, each cup). If more than about 15 identical items are packed together (a crowd, a pile of apples), draw each visible item up to 15, then one `group` box around the rest, flagged `group` |
| Containers and contents | Both, separately (a bowl and the fruit in it; a vase and its flowers as one "flowers" object) |
| Furniture with attached items | The furniture is the object. A drawer or cushion that is a separate removable item is **also** an object; a fixed handle is a **part** |
| Plant in a pot | One object ("potted plant"). Annotate the pot separately only if clearly a distinct item, such as a pot next to the plant |

## 2. Boxes

- **Shape.** Axis-aligned, tight around the **visible** extent of the object.
- **Occlusion.** Box only what is visible. Tick `occluded` if more than about
  half is hidden. Do not guess hidden extent.
- **Truncation.** For objects cut by the image border, box the visible part
  and tick `truncated`.
- **Minimum size.** Annotate every object whose visible box is at least
  **8 × 8 px**. Smaller things are not annotated, and regions on them are
  scored as unresolvable, not wrong. Zoom is allowed and expected.
- **Masks are not required in P2-B.** Segmentation quality is therefore
  **not** an endpoint.

## 3. Parts, wholes and things that are not objects

| Category | Rule |
|---|---|
| **Part** | A component that is not a separate item: a wheel of a car, a chair leg, a person's hand, a lid attached to its pot. **Not annotated** in Phase 1. In Phase 2, a region on a part is classed `part` |
| **Stuff / background** | Floor, wall, ceiling, sky, road, grass, water, table surface seen as a plane, curtain backgrounds. **Not objects** |
| **Texture / pattern** | Prints, tiles, wood grain, fabric pattern. **Not objects** |
| **Reflections and shadows** | The reflection of an object in a mirror, window or shiny surface, and shadows, are **not** objects (Phase 2: `reflection_shadow`). The mirror itself **is** an object |
| **Depicted objects** | Things shown on a screen, poster, photo, painting, book cover or packaging are **not** physical objects (Phase 2: `depicted`). The screen, poster or book itself **is** |
| **Ambiguous object** | When it is unclear whether something is one object, part of another, or stuff (a rug, a built-in cupboard, a light fixture in the ceiling, a heap of clothes), annotate it and tick `ambiguous`. Ambiguous objects are excluded from scoring in both directions (SAP §5) |
| **People and animals** | Each person or animal is one object. Clothing worn by a person is **part** of the person, unless it is a separately held or carried item (a bag in the hand, a hat in the hand) |

## 4. Per-object fields (Phase 1)

| Field | Values |
|---|---|
| `box` | x1, y1, x2, y2 in original pixels |
| `type` | one COCO category from a fixed list of 80, **or** `household:` plus one of the 9 X2a household items (toilet roll, keys, wallet, glasses, medicine, shoe, coat, pen, plate), **or** `other` with free text, **or** `unknown thing` |
| Flags | `occluded`, `truncated`, `ambiguous`, `group` |

**The image-level flag** is `exhaustive`: "I have marked every physical object
≥ 8 px, yes or no". If no, add a note.

## 5. Phase-1 workflow

1. Look at the whole image, then scan it systematically: left to right, top to
   bottom, zooming in on the background, shelves, tables and edges.
2. Box every object meeting §1–§3.
3. Before submitting, do one final pass looking only for small objects.
4. Each annotator works alone. When finished, the file is exported, hashed and
   committed (**lock 1**). It is never edited after that.

## 6. Adjudication 1 (J, before any model output exists)

**Matching.** The script matches A's and B's objects one-to-one at IoU ≥ 0.5.

| Case | Consensus |
|---|---|
| Matched pair, same "object or not" decision | Kept, with the box as the mean of the two boxes |
| Matched pair, `type` disagreement | J chooses; record kept |
| Found by only one annotator | J decides: **object**, **not an object** (part, stuff and so on) or **ambiguous**. J sees both annotations and the image only |
| Disputed box extent (matched but IoU < 0.7) | J redraws or picks one |

The consensus file is hashed and committed (**lock 2**).

The **Phase-1 consensus** set is the primary ground truth for recall. It was
fixed before any proposal was seen, so it cannot be biased towards a method.

## 7. Phase 2: classifying unmatched proposals (blind to arm)

**What reviewers see.** Each pooled region that matches no consensus object
(one-to-one, IoU ≥ 0.5, done by script) is shown on its image. A and B each
classify it independently into exactly one category:

| Category | Meaning |
|---|---|
| `missed_object` | A genuine whole object that Phase-1 consensus missed. Draw its tight box |
| `poor_fit` | It is on a genuine consensus object, but the box is too loose or too tight (IoU < 0.5) |
| `part` | Part of an object, per §3 |
| `group` | Covers several separate objects |
| `background_stuff` | Background or stuff |
| `texture` | Texture or pattern |
| `reflection_shadow` | A reflection or a shadow |
| `depicted` | An object on a screen or picture |
| `ambiguous` | Matches a §3 ambiguous case |
| `unresolvable` | Too small or blurred, or cannot be decided |

**What reviewers never see:** arm identity, scores or how many arms proposed
a region.

**Locks.** Each annotator's Phase-2 file is committed (**lock 3**). J resolves
disagreements using the same rules. A `missed_object` confirmed by J is added
to the **adjudicated ground truth**, which is used for precision and Y. It
**never** enters the Phase-1 consensus set used for recall.

## 8. Things annotators must not do

- Use any model, search engine or AI tool to label.
- Look at the COCO website for these images.
- Discuss specific images with the other annotator before lock 1, or lock 3
  for Phase 2.
- Change a file after its lock.
- Annotate faces or identities. People are annotated as "person" only; no
  personal attributes are recorded.

## 9. Tool

A self-contained offline HTML page, to be built and tested before approval
of execution. It:
- loads images from a local folder and writes JSON;
- runs on the annotator's own computer;
- needs no install, network or upload.

The same tool serves Phase 2, with pooled regions in randomised order.

# MONIQ research coding and decision framework (draft)

| Item | Value |
|---|---|
| Status | Draft, fixed **before** any interview is authorised. To be reviewed independently and then frozen (dated, hashed) before the first interview |
| Date | 2026-12-06 |

---

## 1. Neutral problem framework

### 1.1 Problem families (top level)

These are equal-status families. The six original MONIQ areas are sub-codes, and new families can be added from the data.

| Family | Definition | Sub-codes (examples; open list) |
|---|---|---|
| **P1 Spoken or signed exchanges** | Information in conversation or direct communication | P1a group conversation and comprehension; P1b one-to-one; P1c **who is speaking and where speech originates** (original area); P1d **whether someone is addressing me** (original area) |
| **P2 Notifications in shared spaces** | Information broadcast or called out to people in a space | P2a being called (waiting rooms, counters); P2b announcements (transport, venues); P2c **missing important information in everyday environments** (original area) |
| **P3 Non-speech sounds and warnings** | Sounds and alarms | P3a household and appliance sounds; P3b alarms and warnings; P3c **environmental sounds and events** (original area) |
| **P4 Remote and mediated communication** | Phone, video, broadcast, online services | P4a phone-only services; P4b video and media |
| **P5 Institutional communication** | Organisations' processes and provision | P5a healthcare communication; P5b work and education; P5c public services |
| **P6 Social and attitudinal** | Others' behaviour, awareness, stigma | — |
| **P7 Other (emergent)** | Anything not covered | Named from data |

**Group conversation** and **knowing who is speaking** are both original areas. P1 contains more original sub-codes than other families. To avoid that inflating P1, **analysis and decisions use families, not sub-codes**. Sub-codes are descriptive only.

### 1.2 Settings (recorded separately, never used as a problem category)

home · healthcare · education · employment · transport · public services · social · public spaces · emergencies · independent living · other

### 1.3 Problem record (one per incident)

These are the ten required questions. No composite score is calculated.

| # | Field | Source |
|---|---|---|
| 1 | What happened | Participant account (excerpt reference) |
| 2 | What information was inaccessible; how it was delivered | Participant |
| 3 | Consequences | Participant |
| 4 | Frequency: exposure and problem rate | Participant's own bins; `NS` if not stated |
| 5 | What they currently do | Participant |
| 6 | Whether an existing solution addresses it | Participant plus analyst note |
| 7 | Why solutions are insufficient (price / awareness / inconvenience / stigma / compatibility / availability / performance / other) | Participant; spontaneous vs prompted flag |
| 8 | Distinct or disproportionate hearing-related disadvantage (distinct / amplified / not hearing-related / unclear) | Analyst, with the reason quoted |
| 9 | Avoidance | Participant |
| 10 | Unknowns | Analyst |

---

## 2. Coding layers: keeping the participant's voice separate

| Layer | Content | Who |
|---|---|---|
| **L0 Source record** | Verbatim text-chat log; verbatim transcript of a consented recording; or a qualified translation of BSL video (with the video retained until checked). Participant-verified notes **only** where no verbatim record exists. These are flagged and reported separately | — |
| **L1 Excerpts** | Segments of L0 that describe an incident. Each has an ID and character offsets | Both coders, independently |
| **L2 Descriptive codes** | The fields in §1.3 and §3. Must quote L1 | Both coders, independently |
| **L3 Interpretation** | Analyst judgements: distinct or amplified disadvantage, institutional vs individual cause, technology plausibility. Labelled as interpretation | Coders separately, then compared |

The participant's account (L0 and L1) is never edited. Interpretations (L3) always cite the excerpts they rest on.

## 3. Codebook fields (L2)

| Field | Values | Rule |
|---|---|---|
| Problem family and sub-code | §1.1 | Primary family = the information gap the participant identifies as central. One optional secondary family |
| Setting | §1.2 | Factual |
| Spontaneous / prompted / avoided / normalised | Tag | From interview part |
| Consequence type | social · occupational/educational · health · safety · financial · practical · emotional · none stated | Multiple allowed |
| Severity (coder-assessed) | minor · moderate · serious · critical · unclear | Anchored to magnitude, with a **mandatory quote**. Minor: brief inconvenience. Moderate: a task or plan disrupted or changed. Serious: a lasting loss (opportunity, care, money or time beyond the day) or significant harm to wellbeing in the participant's words. Critical: actual or plausible physical harm, or actual health, legal or substantial financial harm |
| Participant-rated mattering | Their bin plus their words | Never overwritten by severity |
| Frequency | Exposure bin; problem-rate bin | Never inferred |
| Existing solution and effectiveness | none · worked · partly · failed · not used (+ reason code) | — |
| Unmet need remaining | yes · partly · no · unclear | Per the participant |
| Interpretation confidence | high (explicit, specific, recent) · medium · low (generalised, second-hand, translated with uncertainty) | — |
| Contradictory evidence | Free text: conflicts within the participant's account, or with other participants or the literature | — |

## 4. Independent second coding

| Requirement | Rationale |
|---|---|
| Coder 2 codes from **L0 source records**, not from the founder's notes or summaries | Otherwise the founder's filtering precedes coding |
| Coder 2 sees the codebook, but **not** the founder's expectation memos, hypotheses, desk-scan conclusions, or the founder's codes until their own coding is complete | Prevents anchoring |
| Coder 2 trains on **mock transcripts** written for training, using only the codebook text | Avoids verbal framing by the founder |
| Coder 2 declares prior exposure to MONIQ material | If exposed, independence is described as **limited**, not claimed |
| Coder 2 has data-protection terms in place (Legal R13) | — |
| The AI assistant does **not** code, rank or interpret participant data | Same-system bias; earlier lesson |

## 5. Disagreements

- Log every disagreement, with fields: incident, field, coder 1 code and quote, coder 2 code and quote, rationale, resolution, method (discussion / third reviewer / left disputed), date.
- Resolve by discussion with reference to L0.
- If still unresolved: a third reviewer if available; otherwise mark **DISPUTED**.
- DISPUTED items are **reported under both codes** in sensitivity tables, not dropped.
- Agreement is reported as percent agreement per field, with counts, plus a confusion table for the problem family. Cohen's κ is optional and descriptive only, with a caveat about small numbers. Intercoder reliability is contested in qualitative research (O'Connor & Joffe 2020, *IJQM* 19; PARTIALLY VERIFIED).
- **No pass mark is set.** A systematic disagreement on a leading family blocks conclusions about that family until resolved.

---

## 6. Decision framework

No numerical thresholds and no priority scores. Each problem family receives an **evidence profile** that combines interviews and the verified literature. Each family is then classified by the definitions below. Several classes can apply to one family.

| # | Class | Evidence that supports it | Evidence that argues against it |
|---|---|---|---|
| 1 | **Genuine unmet accessibility need** | Serious consequences, reported by participants across **more than one** priority group and/or corroborated by independent published evidence; distinct or amplified by hearing loss; existing solutions absent, failing or inaccessible | Consequences mostly minor; solutions adequate and used; not hearing-related |
| 2 | **Serious but isolated experience** | A severe consequence reported by one or very few participants, without corroboration | — It is not discarded: it is recorded, and the question of whether it affects a small group with high need is investigated further |
| 3 | **Frequent but minor inconvenience** | Frequent exposure, but consequences minor and mattering low | It is not promoted on frequency alone |
| 4 | **Adequately addressed** | Participants have and use solutions that work reliably and are accessible | Gaps among people without access → see 5 |
| 5 | **Poorly addressed by existing solutions** | Solutions exist but fail on performance, availability, cost, compatibility, stigma or awareness | — |
| 6 | **Primarily institutional failure** | The information exists but the organisation does not provide it accessibly (no visual call, no interpreter, phone-only contact) | — |
| 7 | **Technology could plausibly help** | The information gap is something a person-side or environment-side tool could bridge **and** the barrier is not mainly organisational or social | Labelled INFERENCE; requires later feasibility work |
| 8 | **Technology may be the wrong intervention** | The cause is attitudinal, organisational or legal, or participants reject technological fixes for reasons a better product would not change | — |

### Safeguards in interpretation

- **Severity is not market size.** Serious needs in small groups (e.g. BSL users, deafblind people) are classified on their own terms, and reported with "population size not assessed".
- **Frequency does not erase importance.** A family can be classified as class 1 with low frequency if its consequences are serious.
- **Commonness is not accessibility need.** A problem shared equally by hearing people (e.g. noisy station announcements) is class 1 only if hearing loss makes it distinct or amplified.
- **Reproducibility.** The evidence-profile table plus written reasoning is the decision record. A reader who did not write it checks whether the reasoning follows from the table. Disagreements are recorded, not overwritten.

### What would justify *further investigation* (not building)

A family classified as **1** (or as **2** with a plausible small high-need group), and **5 or 6**, with the open questions stated. Next steps would be a targeted follow-up: more interviews in the specific group or setting, observation, or a survey designed with an organisation. **No classification authorises product development.** Commercial viability, demand and feasibility are separate later questions.

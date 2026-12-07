# MONIQ Phase 0.7: adversarial audit of the Phase 0.6 research-readiness protocol

| Item | Value |
|---|---|
| Document audited | `MONIQ-PHASE0.6-RESEARCH-READINESS.md` (651 lines, sha256 prefix `aefaea7f`, unchanged by this audit) |
| Date | 2026-12-06 |
| Status | **Audit only.** Nothing has been executed, contacted, registered, downloaded, recorded, built or purchased. No earlier MONIQ document has been modified. |
| Author | The same AI assistant that wrote Phase 0.6 |

## Independence disclosure (read first)

**This is an adversarial second-pass review by the same AI system that drafted Phase 0.6. It is not an independent external audit.**

The limits are real:

- I share the framing, category structure and blind spots of the document I wrote. In particular, the codebook categories descend from earlier MONIQ documents that began with a conversation and speaker-awareness hypothesis. I may fail to see assumptions I made.
- I cannot test the interview questions with deaf or hard-of-hearing people, which is the only real test of question wording.
- I am not a lawyer, data-protection officer or ethics committee. The legal analysis is general information, not advice.
- Most primary sources could not be opened from this environment. The hosts were unreachable (DNS failure): ico.org.uk, legislation.gov.uk, bmj.com, doi.org, casp-uk.net, prisma-statement.org, psycnet.apa.org. Legal and citation facts therefore come from **search-engine excerpts** of those pages and of secondary commentary. They are classed as EXTERNAL EVIDENCE or UNVERIFIED, **never** as VERIFIED FACT.

Findings that **need a genuinely independent human** are marked **[HUMAN: …]** throughout and collected in §15.

### Claim classes

| Tag | Meaning |
|---|---|
| **[VF]** VERIFIED FACT | Checked directly in this session. Limited here to the content of the Phase 0.6 document itself and file hashes |
| **[EE]** EXTERNAL EVIDENCE | Reported by an external source, seen through search excerpts or secondary commentary, not the primary text |
| **[INF]** INFERENCE | My reasoning from the evidence |
| **[HYP]** HYPOTHESIS | A testable estimate or guess |
| **[UNV]** UNVERIFIED | From memory, or a source that could not be accessed |
| **[OD]** OWNER DECISION | For the founder, not for me |

---

## 1. Executive verdict

**Verdict: REVISE.** Recruitment stays on hold until the critical legal, ethics and independence conditions in §14 are met by qualified humans.

Phase 0.6 is a reasonable skeleton. Its central safeguards are sound in intent:

- neutral domain blocks in the search;
- spontaneous and prompted incidents tagged separately;
- frozen codebook and decision criteria;
- double coding;
- PAUSE conditions;
- an explicit list of what 10 interviews can never show.

However, this audit found **four critical defects** that would bias the study's central output, which is *which everyday problem matters most*, or expose the founder to avoidable legal risk:

| # | Critical defect | Why it is critical |
|---|---|---|
| C1 | The core recall question (item 6) names *"being said or communicated"* and *"hard to follow"*. | It primes speech and conversation in the very section whose answers are the "spontaneous" evidence that PROCEED depends on. The protocol's main neutrality claim fails at its most important point [INF]. |
| C2 | The decision rules are frequency-led, and the categories have unequal granularity. | A rare but severe problem (e.g. a missed alarm or evacuation) cannot reach PROCEED. Category boundaries partly decide the winner before any data exist [INF]. |
| C3 | Coding independence is partly illusory under the notes-only default. | For spoken interviews, coder 2 would code the interviewer's notes, so the founder's filtering enters before any independent coding [INF]. |
| C4 | The legal basis is unresolved. | Controller identity, Art. 6 and Art. 9 grounds, the ICO fee, the DPIA, and agreements with coder 2, the second screener and interpreters are all unsettled. The protocol also asserts the "research condition" as an option without noting that it probably requires a public-interest test [UNV] that private product discovery may not meet [INF]. **[HUMAN: data-protection professional]** |

**No fatal flaw was found.** Section 2.1 records the fundamental-flaw tests. One structural tension could become fatal: **a £0 budget versus integrity requirements that depend on unpaid independent people** (coder 2, the second screener, the ethics reviewer and, if Option A, BSL interpreters). If those people cannot be secured, the study should PAUSE rather than run without them.

**Why the other verdicts were rejected**

- *PROCEED TO OWNER REVIEW*: rejected because owner review of a protocol with C1–C3 would freeze known biases into the analysis plan.
- *PAUSE*: unnecessary at the design level, since nothing is executing and the amendments can be written.
- *STOP*: unjustified. The research question remains worth answering cheaply.

---

## 2. Critical findings

### 2.1 Fundamental-flaw tests

| Question | Answer | Class |
|---|---|---|
| Can 10 interviews identify *the* most important problem? | **No.** They can surface candidate problems, show their consequences and falsify assumptions. They cannot rank problems for a population. Phase 0.6 §11 says this ("can never establish… prevalence"). Even so, the PROCEED rule (≥ 5/10 share a primary category) behaves like a prevalence test. Interviews should be framed as **hypothesis generation and falsification**, with ranking left to the literature plus later larger-sample work. | [INF] |
| Does existing evidence already answer RQ1–RQ2 better than 10 interviews? | Possibly in part. National charity surveys and published qualitative syntheses may have larger samples [HYP]. Phase 0.6 lets the literature review run *in parallel* with recruitment (§14 D). It should run **first**, so the interviews test what the literature leaves open. | [INF] |
| Is the founder's dual role (interviewer, coder 1, decision-maker, commercial interest) fatal? | Not fatal if mitigated. It is the largest single bias source, and the mitigations in Phase 0.6 are partly undermined by C3. | [INF] |
| Is "neutrality" coherent for a company exploring a *technology* product? | Neutrality across **problem domains** is achievable. Neutrality across **solution types** is not, because the disclosure mentions technology and RQ5 asks about "current technology". This must be stated, and a "not technology-addressable" outcome must remain legitimate (it is in REVISE, which is good). | [INF] |
| Is £0 compatible with the integrity requirements? | Only if unpaid independent people are found. This is the main execution risk (§11). | [INF] |

### 2.2 Critical findings table

| ID | Finding | Evidence | Consequence if uncorrected | Fix (see §13) | Class |
|---|---|---|---|---|---|
| **C1** | The item 6 opener is speech-primed: *"something important was happening around you, **or being said or communicated**, and you missed it, found out late, **or found it hard to follow**"*. "Follow" is a conversational verb. "Important" pre-filters for salience, so routine or normalised problems go missing. | Phase 0.6 §5.2 item 6 [VF] | The spontaneous incidents, which carry the weight in PROCEED (1), are biased towards CONV-* codes. This confirms the founder's original hypothesis by construction. | A1: neutral replacement wording, avoidance and normalisation probes, and a cognitive pre-test | [INF] |
| **C2a** | PROCEED requires one category to be primary for ≥ 5/10 participants. A problem that is severe (4) for 2–3 people can only reach INCONCLUSIVE. | §11 [VF] | Safety-critical but less frequent problems (emergencies, alarms, health appointments) are structurally excluded from PROCEED. | A2: add a "severe-minority" pathway | [INF] |
| **C2b** | Unequal category granularity. Conversation is **split** (CONV-GROUP and CONV-ONE). EVENT **lumps** announcements, emergencies, commotion and "changes in surroundings". SERVICE is very broad. EFFORT and ATTITUDE are cross-cutting rather than "missed information", so the primary-code rule ("core missed information") makes them unlikely primaries. | §7.2 [VF] | Whether any category reaches 5/10 depends partly on where the boundaries were drawn. A broad category reaches the threshold more easily. | A3: pre-specify a two-level code (domain → subdomain) and apply thresholds at **both** levels, reported side by side; treat EFFORT and ATTITUDE as attribute codes, not competing primaries | [INF] |
| **C3** | Under the notes-only default, video and in-person interviews produce interviewer notes, not transcripts. Coder 2 codes the founder's filtered notes. | §9 item 11, §7.3 [VF] | Double coding gives an appearance of independence that does not exist for spoken modes. Agreement statistics are inflated. | A4: either consented local audio with prompt deletion, or participant-verified notes, **and** mode-stratified reporting with notes-based incidents flagged | [INF] |
| **C4** | The legal set-up is unresolved, and the protocol contains an under-qualified option (the Art. 9 "research condition"). There is no provision for agreements with people who will receive personal data (coder 2, second screener if extracts include participant data, interpreters, note-takers). | §9 items 2–6, 19 [VF]; §9 of this audit | Recruiting without a documented lawful basis, Art. 9 condition, privacy notice, fee assessment and DPIA screening risks non-compliance. Coder 2 sharing is an undocumented disclosure. | A5–A9. **[HUMAN: data-protection professional]** | [INF]/[EE] |

---

## 3. Major findings

| ID | Finding | Class | Fix |
|---|---|---|---|
| M1 | **No pilot or cognitive pre-test** of the interview guide with deaf or hard-of-hearing people. The calibration step tests coders, not questions. | [INF] | A10: 1–2 pilot interviews, excluded from data, with a debrief question on how each question was understood. **[HUMAN: participants + Deaf-led or experienced qualitative reviewer]** |
| M2 | **Normalised and avoided problems** are not elicited. People who stop going to the pub, stop answering the door or avoid meetings report no recent "missed" incident. The eligibility wording (*"hearing loss that affects everyday communication"*) also screens out people who do not perceive an effect. | [INF] | A1 (avoidance probes); A11 (eligibility wording) |
| M3 | **Simplified GRADE-CERQual in a scoping review is a methodological mismatch.** CERQual was designed to assess confidence in findings from *qualitative evidence syntheses* [EE: Lewin et al. 2018]. Scoping reviews typically map evidence rather than grade confidence. A "CERQual-informed" label invites readers to treat the map as a synthesis. | [INF]/[EE] | A12: drop CERQual. Use plain descriptors (number of sources, designs, populations, consistency), **or** relabel the review as a qualitative evidence synthesis with full CERQual (much more work). **[HUMAN: methodologist]** |
| M4 | **AMSTAR 2 is mismatched.** It appraises systematic reviews of randomised or non-randomised studies of **healthcare interventions** [EE: Shea et al. 2017]. The reviews MONIQ will include are mostly of experiences and needs. | [EE]/[INF] | A13: remove AMSTAR 2; describe review-level sources descriptively, or use a review-appraisal tool designed for qualitative or mixed reviews after verifying one exists and fits [UNV] |
| M5 | **CASP licence.** The 2024 CASP qualitative checklist is reported to be CC BY-NC-SA 4.0 [EE]. Phase 0.6 called it "free". Use by a commercially motivated project may fall outside "non-commercial" use; I cannot say [UNV]. | [EE]/[UNV] | A13: drop CASP (MMAT already covers qualitative studies) or confirm the licence position. **[HUMAN: licence check]** |
| M6 | **Second screening on a 20% random sample is weak for rare domains**, the very domains neutrality is meant to protect. A random 20% probably contains few or no studies on, for example, emergencies, so mis-exclusions there go undetected. An "80% raw agreement" threshold is near-meaningless when about 95% of records are excluded: two screeners who exclude everything agree about 95% of the time. | [INF] | A14: dual-screen **all full texts** plus all "unsure" and all title/abstract *includes*; report agreement on includes (or positive agreement), not raw agreement |
| M7 | **Missing search domains and terms.** There is no healthcare-communication, education, workplace, emergency-access (999/text relay), transport, family or home, or deafblind block. Block P lacks "age-related hearing loss", "presbycusis", "hearing difficult*" and "auditory". D4 "traffic" will retrieve traffic-*noise* studies. D5 (`need* OR access* …` with P AND S) will return very large result sets. The known-item set is all HCI and technology. | [INF] | A15: add domain blocks D7–D10, refine P, add non-technology known items, per-block known-item recall |
| M8 | **Extraction is one row per source**, but sources report many findings across domains. A source-level row cannot hold finding-level severity, consequence and population. | [INF] | A16: two-level extraction (source table and finding table) |
| M9 | **Pandemic-period confound.** Masks and remote working (2020–2022) changed lipreading and remote-communication experiences. Data collection year is extracted (E3), but there is no rule for interpreting it. | [INF] | A16: add a field and a sensitivity note |
| M10 | **Agreement statistics are overclaimed.** With about 20–40 incidents and 10+ categories, Cohen's κ will have a very wide confidence interval and is affected by category prevalence [INF]. "κ ≥ 0.6 **or** ≥ 80% raw" lets the easier criterion pass. Intercoder reliability is itself contested in qualitative research [EE: O'Connor & Joffe 2020]. | [INF]/[EE] | A17: report percent agreement with the count, a confusion table and the disagreement log; κ descriptive only; the gate becomes "no unresolved systematic disagreement on the leading categories" |
| M11 | **Severity anchors are subjective and mix type with magnitude.** "Significant distress" and "embarrassment" are subjective. Level 4 lists "health" as a type, so a minor health consequence would score 4. | [INF] | A18: magnitude-based anchors with a required transcript quotation per rating |
| M12 | **Recruitment channels are skewed** (detail in §7). Lipreading classes skew towards acquired, older and spoken-language users [HYP]. Online communities skew towards the digitally confident. Text-only modes exclude people with low literacy and many BSL users. Deafblind people and people with additional needs have no route in. | [HYP]/[INF] | A19 |
| M13 | **Six purposive dimensions for 10 people cannot be satisfied.** First-come selection with founder discretion ("prioritise people who add an unfilled dimension") is itself a bias. | [INF] | A20: prioritise three dimensions; write selection rules in advance |
| M14 | **The workload is underestimated** (§11). The literature-review hours are probably too low by a factor of about 1.5–3 [HYP]. Learning time, coder 2 recruitment and training, ethics revisions, participant support and a second round are omitted. Coder 2's unpaid 12–20 h is optimistic. | [HYP] | A21 |
| M15 | **No safeguarding escalation rule.** Questions about missed emergencies may reveal current risk (e.g. a person who cannot hear smoke alarms living alone). Signposting alone may not be enough. | [INF] | A22: a pre-agreed response, including fire-service home safety visit signposting [UNV availability]. **[HUMAN: ethics reviewer]** |
| M16 | **The disclosure wording primes technology.** *"It may later lead to a technology product"* attracts technology enthusiasts and frames answers as technology-addressable. Disclosure is ethically required, but its wording can be neutral about solution type. | [INF] | A1 (item 1 replacement) |

---

## 4. Minor findings

| ID | Finding | Fix |
|---|---|---|
| m1 | §4.1 contains "(as I recall)". Inappropriate in a protocol. MMAT no-overall-score guidance is now supported by an excerpt [EE]. "Recommends two independent reviewers" remains [UNV]. | Remove the phrase; reclassify |
| m2 | Flanagan 1954 is marked [UNV] in §5. Its bibliographic details are now supported via PubMed excerpts [EE]. | Upgrade the classification |
| m3 | Sweep item (c) is double-barrelled (*getting your attention **or** talking about you*). | Split (§6) |
| m4 | Sweep item (e) is the only item with examples (*"such as announcements or something unexpected"*). This breaks equal brevity. | Remove the examples |
| m5 | "Dinner table syndrome" is in D2, but it is a conversation-exclusion term and arguably belongs in D1. Either placement is defensible, but the choice should be recorded. | Note it in the search log |
| m6 | Google Scholar "first 200 per string" × 7 strings is about 1,400 records from one platform, with heavy overlap. | Keep, but record de-duplication counts |
| m7 | The Bristol City Council BSL rates are one council's published rates, not a national benchmark [EE]. | Label as a single local example |
| m8 | §9 item 6 says DUAA provides "broad consent for research areas". This comes from secondary summaries [EE] and is not verified against the enacted text. | Mark [EE/UNV] |
| m9 | There is no lone-working or venue-safety note for in-person sessions. | Add |
| m10 | §6.1 excludes people "unable to give informed consent in their chosen mode" but gives no procedure for assessing this. | Add a short note: offer support first; exclusion is a last resort |
| m11 | The emergent-code threshold (≥ 2 participants) is fine, but each new code triggers a re-code of **all** transcripts by both coders. That cost is not in the budget. | Budget it (§11) |
| m12 | The §5.1 "trained in deaf awareness" requirement names no training source or cost. | Owner to identify; free options [UNV] |

---

## 5. Research-methodology audit

### 5.1 Review type and reporting

| Element | Assessment | Class |
|---|---|---|
| "Structured scoping review" label | Appropriate for mapping. It must not then claim confidence grading (M3). | [INF] |
| PRISMA-ScR use | Appropriate as a reporting guide. **Item 12 (critical appraisal) applies "if done"**, and needs a rationale and a description of how appraisal informed synthesis. Item 16 is conditional on item 12 [EE: PRISMA-ScR checklist excerpts]. So Phase 0.6 may appraise, but must say **why** and **how it is used**. Currently it says neither. | [EE]/[INF] |
| Single reviewer | Acceptable for a scoping review only if stated as a limitation and mitigated where errors matter most (inclusion decisions). | [INF] |
| 20% second screening | Weak (M6). The **smallest effective fix** is to have the second screener double-check all full-text decisions, plus all title/abstract includes and unsures. That concentrates scarce second-screener time where errors change the evidence map. | [INF] |
| Stopping rule | Good: pre-specified and not result-driven. | [INF] |

### 5.2 Search streams (D1–D5, plus D6 supports and S7 reviews)

| Stream | Problem | Replacement or addition | Class |
|---|---|---|---|
| P (population) | Misses age-related and acquired-loss vocabulary, so it under-retrieves older adults. | Add `"age-related hearing loss" OR presbycusis OR "hearing difficult*" OR "hearing problem*" OR "hearing disabilit*"`. Add `NOT (child* OR pediatric OR paediatric)` **only as a sensitivity run**, not the main run | [INF] |
| S (study type) | `review` and `"user stud*"` make S nearly non-restrictive. | Keep (sensitivity matters more than precision), but record counts and expect large result sets | [INF] |
| D1 conversation | 9 terms; well covered. | None | [INF] |
| D2 addressed | Narrow vocabulary; "talked about" and "left out" are ambiguous. | Add `"social exclusion" OR "incidental information" OR "overhear*"` (incidental learning is a recognised concept [UNV]) | [INF] |
| D3 environmental sound | Reasonable. | Add `"smoke alarm*" OR "fire alarm*" OR "baby monitor*"` | [INF] |
| D4 events | `traffic` retrieves noise-exposure studies; emergency access underspecified. | Replace `traffic` with `"traffic safety" OR "road safety"`; add `"emergency communication" OR "999" OR "emergency service*" OR "public warning*"` | [INF] |
| D5 domain-free | Very broad. That is its purpose, but the volume may be unmanageable. | Keep; if the volume exceeds a pre-set ceiling, apply a pre-specified date or design limit **recorded before running**, not after seeing the results | [INF] |
| **Missing D7** healthcare communication | Deaf patients' communication barriers in healthcare are a substantial literature [HYP]. Absent. | `("health care" OR healthcare OR hospital OR GP OR "primary care" OR appointment* OR pharmac*) AND communicat*` | [INF] |
| **Missing D8** work and education | ERIC is listed but has no block. | `(workplace OR employment OR job OR "higher education" OR universit* OR training)` | [INF] |
| **Missing D9** transport and public spaces | Partly in D4. | `(transport OR train* OR bus OR airport OR station OR "public space*")` | [INF] |
| **Missing D10** deafblind and dual sensory loss | Excluded by omission. | `(deafblind OR "dual sensory" OR "combined vision and hearing")` with a note that the population is out of scope for interviews but relevant for context | [INF] |
| Known items | All four are HCI and technology papers (Phase 0.6 admits it) [VF]. | Add ≥ 3 non-technology known items (e.g. a healthcare-communication study, a charity survey report, a workplace study). The owner or an independent reviewer selects them; I have not verified specific titles, so I name none [UNV] | [INF] |

### 5.3 Date cut-offs and language

| Element | Assessment | Class |
|---|---|---|
| 2005 for needs studies | Defensible but arbitrary; smartphones became widespread after about 2007 [UNV]. The risk is losing seminal qualitative work. | **Fix:** include pre-2005 *reviews* and seminal studies as context (flagged), as §2.3 already allows; record how many [INF] |
| 2015 for technology studies | Defensible as a judgement about automatic captioning; no source provided [INF]. | Keep as [OD]; state it as a judgement |
| English only | Acceptable for UK-focused discovery; excludes substantial European and Asian work [INF]. | Keep; report as a limitation; optionally screen English abstracts of non-English papers to count what was missed |

### 5.4 Appraisal tools

| Tool | Fit | Recommendation | Class |
|---|---|---|---|
| MMAT 2018 | Good fit for mixed primary studies. 25 criteria rated yes / no / can't tell; an overall score is discouraged (per CASRAI's summary of the developers' guidance). A catalogue entry (NCCMT) describes an overall score, a conflict to resolve against the guide itself. | **Keep**, with per-criterion reporting and no total. Verify the guide's wording and licence | [EE]/[UNV] |
| CASP qualitative | Fit is fine, but it duplicates MMAT; NC licence (M5); not designed for scoring. | **Drop** or confirm the licence | [EE] |
| AMSTAR 2 | Mismatch (M4). | **Remove** | [EE]/[INF] |
| AACODS-style judgement | Reasonable for grey literature. The AACODS citation (Tyndall, Flinders University) is not verified [UNV]. | Keep as "AACODS-style", cite only after verification | [UNV] |
| GRADE-CERQual (simplified) | Mismatch (M3). | **Drop** in a scoping review | [EE]/[INF] |

### 5.5 Extraction fields (E1–E20)

| Field | Issue | Fix |
|---|---|---|
| E6 sample characteristics | Lacks the mode in which data were collected (BSL, spoken or written). | Add E6b, "data-collection language and mode" |
| E8/E9 domains and problems | Source-level; many findings per source (M8). | Move to a **finding table**: finding ID, source ID, domain, verbatim quote or page, population subgroup, consequence, severity evidence |
| E12 severity evidence | No scale. | Record as reported; do not convert |
| E15 technology-addressable | The founder's judgement at extraction stage introduces solution bias into evidence mapping. | **Defer** to a separate, later analysis step, blind to source domain counts if possible |
| E16 funding and conflicts | Good. | — |
| Missing | Deaf or hard-of-hearing researcher involvement; data-collection period (pre-, during or post-2020); whether participants were recruited through a technology study. | Add E21–E23 |

---

## 6. Interview-question audit

Each item is assessed against bias, comprehension, burden and data minimisation. **Replacement wording is my proposal and is untested.** It requires cognitive pre-testing with deaf and hard-of-hearing people **[HUMAN]**.

| Item | Current wording (Phase 0.6) [VF] | Problem | Proposed replacement | Class |
|---|---|---|---|---|
| 1 | *"…exploring everyday accessibility… It may later lead to a technology product, and I have a commercial interest in it…"* | "Technology" primes solution type (M16). "Accessibility" may frame answers towards formal access issues. | *"Thank you for taking part. I'm [name]. This is a small, early-stage project to understand everyday situations where people who are deaf or have hearing loss miss out on things that matter to them. It may later lead to a product or service, and I have a commercial interest in it. Nothing has been built. There are no right or wrong answers, and it's completely fine if your answers suggest that no product would help."* | [INF] |
| 2 | Confirm consent, mode, recording, skipping, stopping and identity terms | Good. Add a confirmation that **health-related questions are optional** and why they are asked. | Add: *"Some questions are about your hearing. They're optional. We ask only so we can compare different people's experiences."* | [INF] |
| 3 | *"How would you describe your hearing, and how you usually communicate?"* | Special-category data; open-ended invites medical detail beyond need (minimisation, §9). Double-barrelled. | 3a *"If you're happy to say: how would you describe your hearing, in your own words? A few words is fine, or you can skip this."* 3b *"How do you usually prefer to communicate? For example, spoken English, BSL, text, or a mix."* (Mode examples are needed for comprehension and are not problem-domain primes.) | [INF] |
| 4 | *"Do you use any devices, apps or support day to day?"* | Health data (implants, hearing aids). It also previews technology before the incident section, which primes technology-focused stories. | **Move to the end of Section C** (after incidents), as optional: *"Earlier you mentioned [x]. Apart from that, is there anything you use day to day to help with hearing or communication? You can skip this."* | [INF] |
| 5 | *"Roughly what does a typical week look like for you: places you go, people you spend time with?"* | Privacy-intrusive (routines, relationships) and beyond what is needed. It also prompts mental rehearsal of social and conversation settings. | *"Roughly, are you mainly at home, at work or studying, or a mix? Broad answers are fine."* Drop "people you spend time with" | [INF] |
| **6** | *"…a recent time when something important was happening around you, or being said or communicated, and you missed it, found out late, or found it hard to follow?"* | **C1.** Speech-primed; "important" pre-filters; "follow" is conversational. | *"I'd like to hear about real times, not hypothetical ones. Think about the last few weeks. Was there a time when something went on that you didn't know about, only found out about later, or couldn't take part in the way you wanted? It could be anything, big or small, at home, out and about, anywhere."* | [INF] |
| 6-fallback | *"Was there a time in the last few months?"* | Fine. | Keep | — |
| **6b (new)** | — | Avoidance and normalisation are missed (M2). | *"Are there things you've stopped doing, or places or situations you now avoid or plan around, because of your hearing?"* then *"Are there things you're so used to dealing with that you don't really think of them as problems any more?"* Each yes is treated as an incident, tagged **avoided/normalised** | [INF] |
| 7 What happened / Where / Who | Neutral. | "Who else was there" may collect third-party data; already roles-only. | Keep | — |
| 7 Missed information | *"What was it you missed, or found hard to follow?"* | "Follow" again. | *"What was it that you missed or couldn't take part in?"* | [INF] |
| 7 Understanding | Fine. | — | Keep | — |
| 7 Consequences | Fine. | — | Keep; add *"Did it affect anyone else?"* (catches family and carer burden) | [INF] |
| 7 Discovery | Fine. | — | Keep | — |
| 7 Workaround | Fine. | — | Keep | — |
| 7 Available support | *"Was any technology, person or support available?"* | Technology listed first. | *"Was anyone or anything available that could have helped, such as a person, a service, a device or an app, or anything else? Did you use it? How did it go?"* | [INF] |
| 7 Frequency | *"How often does something like this happen to you?"* | Confuses exposure with failure rate; "like this" is vague. | 7f-i *"How often are you in this kind of situation?"* 7f-ii *"When you are, how often does this kind of problem happen?"* Bins for each: daily / weekly / monthly / less often / first time / not sure | [INF] |
| 7 Importance | *"How important was it to you that this got resolved?"* | "Resolved" is ambiguous (this incident, or the problem?) and invites solution thinking. | *"How much did this matter to you?"* Optional bins: not much / somewhat / a lot / a great deal | [INF] |
| 7 Still unresolved | *"Is there anything about this kind of situation that still isn't solved for you?"* | Presupposes it is solvable. | *"Does this kind of situation still cause you difficulty now?"* | [INF] |
| 8 | *"Is there another recent time, maybe of a different kind…"* | Acceptable. | Keep | — |
| **8b (new)** | — | There is no evidence on **solved** problems, which the STOP criterion needs ("already adequately solved"). | *"Is there a situation that used to be a problem for you but isn't any more? What changed?"* | [INF] |
| 9 Sweep intro | Fine. | — | Keep | — |
| 9(a)–(h) | (c) double-barrelled; (e) has examples; no explicit healthcare, home or family, or learning items. | Unequal prompts. | (a) *being with several people at once*; (b) *talking with one person*; (c1) *someone trying to get your attention*; (c2) *people talking about you or near you*; (d) *sounds around you that aren't speech*; (e) *things happening nearby*; (f) *phone, video or TV*; (g) *dealing with services or organisations, including health appointments*; (h) *at work or while studying*; (i) *at home or with family*; (j) *anything else*. All equally brief; rotated | [INF] |
| 9 time | 5–8 min for 8–11 prompts with probes is unrealistic if several are answered yes. | Cap prompted-incident probing at what happened, how often and how much it mattered; full probes only for spontaneous incidents | [INF] |
| 10 | *"…which one, if any, would make the biggest difference to your life if it were resolved? Why?"* | Hypothetical; invites solution speculation and social-desirability answers. | *"Of the situations you've told me about, which one matters most to you, and why?"* Optionally: *"Which one happens most often?"* (kept separate) | [INF] |
| 11 | *"Is there anything important… that I haven't asked?"* | Fine. | Keep | — |
| 12 | Next steps | Fine. Add the safeguarding information (M15). | — | [INF] |
| 13 | *"We genuinely haven't decided. That's why we're asking."* | Fine only while true. | Keep; add an instruction that if it is no longer true, the protocol must be revised | [INF] |

**Excluded questions** (would-you-use, price, features): the exclusion is **correct** [INF]. Decision 21 (current spending) should stay out of round 1. Past spending is legitimate behavioural data, but it adds burden, financially sensitive data and commercial framing [INF].

---

## 7. Recruitment audit

| Risk | Mechanism | Likely direction | Mitigation | Class |
|---|---|---|---|---|
| Lipreading-class channel | Classes serve mainly adults with acquired loss who use spoken language [HYP] | Over-represents older, acquired, spoken-language users; under-represents Deaf BSL users and young people | Use only as one of ≥ 3 channels; cap per channel (e.g. ≤ 4) | [HYP] |
| Online communities | Members are digitally confident and engaged | Over-represents technology users and enthusiasts, the people most likely to want a technology product | Cap; record the channel in analysis | [HYP] |
| Charity research panels | Members volunteer for research repeatedly | "Professional participants"; articulate; possibly experienced with technology trials | Record prior-research participation (yes/no) | [HYP] |
| University partner | Students and staff | Younger, higher-education bias | Cap | [HYP] |
| Founder network | Friendly respondents and social-desirability effects | Inflates enthusiasm and conversation-domain bias | Existing cap of 3 + sensitivity analysis (good) [VF]; also **exclude snowball referrals from network participants**, or count them as network | [INF] |
| Gatekeeper filtering | Gatekeepers forward to people they think are "suitable" | Unknown, possibly the most articulate | Ask gatekeepers to forward to all members; record how it was distributed | [INF] |
| Age and communication | Older adults may prefer phone or in person; text modes exclude some | Under-represents the oldest and people with low literacy | Offer in-person or video with a note-taker and participant verification | [INF] |
| BSL users | Option B excludes them; Option A costs £ | A known gap | Decide (decision 15); label outputs | [OD] |
| Digital literacy and devices | Remote modes need a device, connectivity and literacy | Excludes digitally excluded people | Offer one in-person or postal-question route, if safe and feasible [OD] | [INF] |
| Environments | No urban/rural or occupation dimension | Rural transport and public-announcement contexts may be missed | Record urban/rural (broad) as an optional variable, not a quota | [INF] |
| Additional needs | Learning disability, cognitive impairment, visual impairment and deafblindness have no route | Excludes groups with potentially severe needs | State explicitly as out of scope for round 1, with reasons; offer reasonable adjustments | [INF] |
| Other languages | People whose first language is not English or BSL | Excluded by mode | State as a limitation | [INF] |
| Incentive (decision 6) | £0 recruits the motivated; £10 vouchers broaden somewhat [HYP] | Motivation bias | Owner decision; record it | [OD] |
| Eligibility wording | *"…affects everyday communication or awareness of sounds"* excludes people who have normalised their loss | Hides normalised problems (M2) | Replace with *"…describes themselves as deaf, Deaf, deafened, hard of hearing, or having hearing loss"* | [INF] |

**Purposive matrix** (M13). Ten participants cannot cover onset × communication × devices × age × context × degree. Pre-specify **three priority dimensions**: onset (early or acquired), communication (spoken-language-reliant or text-reliant, plus BSL if Option A), and age band (< 40, 40–64, 65+). Record the other dimensions descriptively. **Write the selection rule before recruitment.** Example: take eligible respondents in order of response, skipping any who would make a priority cell exceed ⌈10/n_cells⌉+1 [INF].

---

## 8. Coding audit

| Element | Issue | Operationalisation proposed | Class |
|---|---|---|---|
| **Severity anchors** (M11) | Subjective terms; type mixed with magnitude | **1 Minor:** inconvenience; resolved quickly; no lasting effect. **2 Moderate:** a task or plan delayed or changed, or a social awkwardness the participant mentions as bothering them. **3 Serious:** a lasting loss: missed opportunity, exclusion from a decision affecting them, money or time lost beyond the day, or the participant says it significantly affected their wellbeing (their words, quoted). **4 Critical:** actual or plausible risk of physical harm, or actual health, legal or substantial financial harm. Each rating must cite a transcript quotation. If health or safety is mentioned but the magnitude is minor, use the magnitude, not the type | [INF] |
| **Importance vs severity** | Kept separate (good) [VF]; but §11 uses only coder severity | The decision matrix shows **both**. A discordance flag is set where participant importance is "a great deal" but severity ≤ 2, or the reverse. Discordant cases are reported qualitatively; neither overrides the other | [INF] |
| **Frequency** | Confuses exposure and failure; normalised problems get under-reported | Two fields (exposure, failure rate) per §6; plus the avoided/normalised tag | [INF] |
| **Conflicting accounts** | A participant's specific incident may conflict with their generalisation ("it's always like this" vs a single example) | Code the incident as told; record the generalisation in a separate field; never upgrade frequency from a generalisation without the participant's bin | [INF] |
| **Avoided or normalised incidents** | Not in the codebook | Add a tag `AVOID`/`NORM`. They count towards PROCEED criterion (1) as spontaneous only if raised in Section C (6b), and are reported separately | [INF] |
| **Emergent themes** | ≥ 2 participants (reasonable) | Keep; budget the re-coding; the codebook version log is mandatory | [INF] |
| **Category granularity** (C2b) | Unequal | Two-level hierarchy: domain (Communication; Attention and reference; Non-speech sound; Nearby events and announcements; Remote and media; Services; Other) → subdomain. Apply thresholds at both levels and report both; a PROCEED at one level only is noted as **level-dependent** | [INF] |
| **Independent coding** (C3) | Notes-based input; coder 2 trained by the founder | Coder 2 trains from the written codebook alone first, then calibrates; the founder does not explain the categories verbally beyond the codebook. Notes-based incidents flagged | [INF] |
| **Disagreement** | Third reviewer often unavailable; DISPUTED excluded | Excluding DISPUTED may systematically drop ambiguous incidents, which are likely in less-researched domains [HYP]. **Report decisions with DISPUTED incidents counted under each coder's code (two sensitivity runs)**, not excluded | [INF] |
| **Agreement reporting** (M10) | κ unstable; "or" criterion | Report: number of incidents, percent agreement per field, a confusion table for the primary domain, and the disagreement log. κ descriptive only, and never with a decimal precision implying stability. The gate becomes "coders agree on the leading domain(s) after discussion, with no unresolved systematic disagreement" | [INF]/[EE] |
| **Assistant use** | Phase 0.6 already bans the assistant from coding (good) [VF] | Keep. This audit adds that the assistant must not draft codebook v1 refinements from real transcripts | [INF] |

### Revised decision rules (proposal for owner decision 7; not adopted by me)

| Pathway | Proposed rule (thresholds remain [OD]) |
|---|---|
| **PROCEED-frequent** | As Phase 0.6 (1)–(6), with (1) evaluated at **domain** level, reported also at subdomain level |
| **PROCEED-severe (new)** | One domain has severity 4 in ≥ ⟨2⟩ participants (spontaneous or avoided/normalised), unresolved, supported or not contradicted by the literature. Leads to a focused investigation of that risk, **not** a product |
| **REVISE / INCONCLUSIVE / PAUSE / STOP** | As Phase 0.6, plus: PAUSE if > ⟨30%⟩ of incidents in spoken modes are notes-only without participant verification |

---

## 9. Legal and regulatory audit

> **This is general information from search excerpts and secondary commentary, not legal advice.** Every conclusion here needs confirmation by a qualified data-protection professional **[HUMAN]**. None of the primary pages (ico.org.uk, legislation.gov.uk) could be opened from this environment.

### 9.1 Sources available to this audit

| Source | What it reportedly says | Class |
|---|---|---|
| DUAA 2025 s.67 (via legislation.gov.uk excerpts; UEA, Kennedys, Stephenson Harwood, Osborne Clarke commentary) | Inserts into UK GDPR Art. 4 a statement that "scientific research" includes "any research that can reasonably be described as scientific, whether publicly or privately funded and whether carried out as a commercial or non-commercial activity". In force **5.2.2026** by **SI 2026/82 reg. 2(a)**. Commentators disagree on whether this *broadens* the concept: Kennedys says it does not, while Osborne Clarke and Stephenson Harwood present it as clarifying or broadening. The paragraph numbering is reported inconsistently (4(2) vs new 4(3)(a)). | [EE]; full text [UNV] |
| ICO research provisions guidance (updated; LexisNexis news dated 20/11/2026 reports an update) | Offers a four-criteria framework for whether processing is scientific research, including that it aims at a "meaningful improvement in science or technology". Commercial research can qualify. Product or AI development needs careful case-by-case assessment. Consent is usually **not** the most appropriate Art. 9 condition for scientific research. Sch. 2 para 27 provides research exemptions. | [EE] |
| ICO special category guidance | Art. 4(15): "data concerning health" means personal data related to physical or mental health which reveal information about health status. Inferred data may count. No hearing-specific example was found. | [EE] |
| ICO fee exemptions page | Exempt **only** if processing is *purely* for: staff administration; advertising, marketing and PR for own goods and services; accounts and records; not-for-profit purposes; personal or household affairs; maintaining a public register; judicial functions. Exemption from the fee does not remove other duties. | [EE] |
| Fee amount | Tier 1 reported as **£52** (from £40). Effective date **not verified**. Penalty for non-payment not verified this session. | [EE]/[UNV] |
| DPA 2018 Sch. 1 para 4 (research condition) | From memory: requires processing necessary for research, carried out under Art. 89(1) safeguards, **and in the public interest**. | **[UNV]** (memory; must be checked) |

### 9.2 The eight questions

| # | Question | Assessment | Confidence | Class |
|---|---|---|---|---|
| 1 | **Is this "scientific research"?** | **Uncertain.** The statutory wording explicitly allows commercial research [EE]. But founder interviews to choose a product resemble market research or product discovery, and the ICO frames such cases as case-by-case against criteria including "meaningful improvement in science or technology" [EE]. A structured, pre-registered, ethically reviewed study with a published method strengthens the argument; a founder's discovery interviews weaken it [INF]. **Recommendation:** design the study so it is lawful **without relying on** the research provisions or exemptions (Sch. 2 para 27), unless a professional confirms they apply. | Low | [EE]/[INF] |
| 2 | **Is special-category data processed?** | **Very likely yes.** Self-described hearing loss, cochlear implant or hearing-aid use, and incident narratives that reveal hearing status all relate to physical health and reveal health status [INF from the Art. 4(15) definition, EE]. Inference also counts [EE]. A cultural "Deaf" identity statement may or may not be health data; treat it as special category conservatively [INF]. Third parties' health may also appear in narratives [INF]. | High (that some is) | [EE]/[INF] |
| 3 | **Lawful basis and Art. 9 condition** | **Art. 6:** consent (6(1)(a)) or legitimate interests (6(1)(f)) with a documented legitimate interests assessment [INF]. **Art. 9:** explicit consent (9(2)(a)) appears the most practical for a small, voluntary study without power imbalance [INF]. The research condition (9(2)(j) with DPA Sch. 1 para 4) probably requires a public-interest element [UNV], which a private product-discovery study may not satisfy [INF]. The ICO view that consent is usually not the most appropriate condition for *research* [EE] matters mainly where research conditions are available; it is not a prohibition. Ethics consent to participate is separate from the GDPR lawful basis [INF]. **Phase 0.6 §9 item 5 should not list the research condition as an equal alternative without this caveat.** | Medium | [INF]/[UNV] |
| 4 | **Field-level minimisation** | See 9.3. Main reductions: no exact age (bands); hearing description optional and brief; devices optional and after the incidents; drop "people you spend time with"; UK residency yes/no only; no town or postcode; third parties as roles; audio deleted promptly if used. | Medium | [INF] |
| 5 | **Who is the controller?** | Whoever determines the purposes and means. If there is no company, the founder as an individual (acting in a business capacity) is likely the controller [INF]. A university partner that shapes the study could become a joint or separate controller [INF]. **Coder 2, the second screener (if they see participant data), interpreters and note-takers** receive personal data; each needs a defined role (processor under a written Art. 28 contract, or acting under the founder's instructions with confidentiality) [INF]. **Phase 0.6 omits this entirely.** | Medium | [INF] |
| 6 | **Is the ICO fee payable?** | **Probably payable.** Research interviews do not appear on the exemption list, and exemptions apply only to *purely* listed purposes [EE]. A not-for-profit exemption would not obviously fit a commercially motivated founder [INF]. I recall an exemption for processing without automated means [UNV]. It is unlikely to apply where data are held on a computer [INF]. **Use the ICO self-assessment; budget £52** [EE amount, UNV effective date]. | Medium | [EE]/[INF] |
| 7 | **Audio-recording risk** | Recording increases identifiability (voice), volume and breach impact, and captures bystanders [INF]. Voice is special category only if processed as biometric data for unique identification [INF/UNV]. The biggest added risk is **cloud transcription** (a processor, possibly outside the UK) [INF]. **But** notes-only harms validity (C3). **Option:** local-only recording, local transcription, deletion within ⟨14–30⟩ days, no cloud ASR without DPA review. | Medium | [INF] |
| 8 | **Before recruitment** | Controller determined; fee assessed or paid; Art. 6 and Art. 9 grounds documented; appropriate policy document if any Sch. 1 condition is relied on [UNV]; privacy notice (accessible formats); DPIA (or documented screening concluding one is not needed); record of processing; security measures; agreements with coder 2, screener, interpreters and note-takers; retention schedule; subject-rights and breach procedures; check of tools (email, video platform, storage) for data location; ethics opinion; safeguarding plan. Also check any new DUAA duties now in force (e.g. complaints handling) [UNV]. | — | [INF]/[UNV] |

### 9.3 Field-by-field minimisation table

| Field | Needed for | Special category? | Proposal | Class |
|---|---|---|---|---|
| Name, contact details | Scheduling, consent, findings summary | No | Collect; store separately from data; delete at the stated date | [INF] |
| Exact age | — | No | **Replace with band** (18–39 / 40–64 / 65+) | [INF] |
| UK residency | Eligibility | No | Yes/no only | [INF] |
| Town or postcode | — | No | **Do not collect** | [INF] |
| Hearing self-description | Profile comparison | **Yes** | Optional; prompt for brevity; coded into broad profile bands, verbatim not retained beyond transcript | [INF] |
| Onset (early or acquired) | Priority dimension | **Yes** | Optional, broad | [INF] |
| Devices | Profile, workaround analysis | **Yes** | Optional; after the incidents | [INF] |
| Communication preference | Mode, profile | Possibly | Collect (needed for access) | [INF] |
| Typical week / social contacts | Context | No, but intrusive | **Drop** social contacts; broad context only | [INF] |
| Incident narratives | Core data | Often yes | Collect; roles not names; redact identifiers in quotations | [INF] |
| Third-party details | — | Possibly | Roles only; redact | [INF] |
| Audio or video | Accuracy | Voice is personal data | Only if decision 16 chooses it; local; prompt deletion | [INF] |
| Employment status | Context dimension | No | Broad (working or studying / not) | [INF] |

---

## 10. Citation register

Status reflects **this session's** ability to check. "Supported via excerpt" means search excerpts or indexes match the bibliographic details; the full primary text was not read.

| # | Citation as used in Phase 0.6 | Used for | Status | Does it support the claim? | Action |
|---|---|---|---|---|---|
| 1 | Tricco et al. 2018, PRISMA-ScR, *Ann Intern Med*, doi:10.7326/M18-0850 | Reporting guide | [EE] Supported via excerpts of the checklist; doi.org unreachable | **Yes** for reporting. Shows appraisal is conditional ("if done") | Keep; add the item 12 rationale |
| 2 | Hong et al. 2018, MMAT, *Education for Information* 34(4):285–291, doi:10.3233/EFI-180221 | Appraisal tool | [EE] Bibliographic details from earlier sessions; no-overall-score guidance supported by a [CASRAI summary](https://casrai.org/guides/mixed-methods-appraisal-tool-mmat), conflicting with an [NCCMT listing](https://www.nccmt.ca/resources/search/232) | Partly. "Recommends two independent reviewers" **[UNV]** | Keep; remove "as I recall"; verify in the user guide |
| 3 | CASP qualitative checklist | Optional appraisal | [EE] [2024 checklist](https://casp-uk.net/casp-checklists/CASP-checklist-qualitative-2024.pdf) reportedly CC BY-NC-SA 4.0; 10 questions; no scoring intended | Yes as a tool; "free" understates the licence | Drop or confirm the licence |
| 4 | Shea et al. 2017, AMSTAR 2, *BMJ* 358:j4008, doi:10.1136/bmj.j4008 | Appraising systematic reviews | [EE] Bibliographic details supported via [PMC](https://pmc.ncbi.nlm.nih.gov/articles/5833365) and [Bond University](https://research.bond.edu.au/en/publications/amstar-2-a-critical-appraisal-tool-for-systematic-reviews-that-in/) listings | **No** for this use: the scope is reviews of healthcare interventions | **Remove from the method**; the citation itself is accurate |
| 5 | Lewin et al. 2018, GRADE-CERQual, *Implement Sci* 13(Suppl 1):2 | Confidence in findings | [EE] from earlier sessions; not re-checked | **No** for use in a scoping review (designed for qualitative evidence syntheses) | **Remove the claim** of CERQual-informed confidence |
| 6 | Flanagan 1954, "The critical incident technique", *Psychol Bull* 51(4):327–358, doi:10.1037/h0061470 | Interview method | [EE] Supported via [PubMed 13177800](https://pubmed.ncbi.nlm.nih.gov/13177800) (no abstract) | Yes as the origin of the method | Upgrade from [UNV] to [EE] |
| 7 | O'Connor & Joffe 2020, *IJQM* 19:1–13, doi:10.1177/1609406919899220 (**new**; not in Phase 0.6) | Contested status of intercoder reliability | [EE] [UCL Discovery](https://discovery.ucl.ac.uk/10091273/1/1609406919899220.pdf) | Yes | Add |
| 8 | Bristol City Council BSL interpreting guide | Interpreter cost and two-interpreter rule | [EE] from earlier sessions; not re-checked | Yes for Bristol only | Relabel as a local example |
| 9 | SRA ethics appraisal service | Ethics route | [EE] from earlier sessions; fee unknown | Yes that the service exists | Keep |
| 10 | UKRIO advice for independent researchers | Ethics route | [EE] from earlier sessions | Yes | Keep |
| 11 | gov.uk DUAA 2025 data-protection changes page | Current law | [EE] [gov.uk](https://www.gov.uk/guidance/data-use-and-access-act-2025-data-protection-and-privacy-changes) | Yes for the existence of changes | Keep; "broad consent" detail → [EE/UNV] |
| 12 | DLA Piper on commencement | In-force date | [EE] from earlier sessions; consistent with the SI 2026/82 reg. 2(a) excerpt on [legislation.gov.uk](https://www.legislation.gov.uk/ukpga/2025/18/section/67) | Yes | Keep; cite the SI as well |
| 13 | ICO data protection fee pages | Fee and exemptions | [EE] via excerpts of the [exemptions page](https://ico.org.uk/for-organisations/data-protection-fee/data-protection-fee/exemptions); £52 effective date [UNV] | Yes for the exemption list | Keep; verify the date |
| 14 | ICO research provisions | Research status, Art. 9 | [EE] via excerpts of [the research provisions](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/the-research-provisions/); an update reported by [LexisNexis (20/11/2026)](https://www.lexisnexis.co.uk/legal/news/ico-updates-guidance-on-research-archiving-statistics-provisions) | Yes, but the Phase 0.6 link may point to a superseded page structure [UNV] | Re-check the link and the current guidance |
| 15 | DPA 2018 Sch. 1 | Research condition | **[UNV]** (content from memory) | Unknown until checked | Verify; add the public-interest caveat |
| 16 | ICO special category guidance (**new**) | Health-data definition | [EE] via excerpts of [What is special category data?](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/lawful-basis/special-category-data/what-is-special-category-data) | Yes for the definition | Add |
| 17 | Commentary on DUAA s.67 (**new**) | Disagreement on scope | [EE] [Kennedys](https://kennedyslaw.com/en/thought-leadership/article/2025/the-uk-dua-act-s-reform-pillars-divergence-from-the-eu-gdpr-scientific-historical-and-statistical-purposes); [Stephenson Harwood](https://www.stephensonharwood.com/insights/duaa-2025-key-changes-to-scientific-research-in-uk-data-law/); [UEA](https://www.uea.ac.uk/about/law-school/research/research-blog/what-the-data-use-and-access-act-2025-means-for-researchers-and-universities-dr-karen-mc-cullagh) | Yes, that the experts disagree | Add |
| 18 | Known items: SpeechCompass (arXiv 2502.08848); McDonnell et al. 2021 (arXiv 2109.10412); Huang et al. 2023; Goodman et al. 2019 | Search sensitivity only | From earlier MONIQ documents; not re-checked this session → [UNV this pass] | Yes for their limited use | Keep; add non-technology items |
| 19 | AACODS (Tyndall) | Grey literature appraisal | **[UNV]** | Unknown | Verify before citing |
| 20 | ICO DPIA template | DPIA | **[UNV]** | Unknown | Verify |

**No citation was found to be fabricated.** Two are retained bibliographically but **removed as method support** (AMSTAR 2, CERQual). One claim is downgraded ("as I recall" MMAT reviewer guidance).

---

## 11. Budget and workload audit

| Activity | Phase 0.6 founder h [VF] | Audit estimate [HYP] | Reason |
|---|---|---|---|
| Learning methods (scoping reviews, the critical incident technique, coding) | — (omitted) | 10–30 | A founder new to formal research |
| Protocol finalisation and decisions | 6–10 | 10–20 | 22 decisions plus the amendments in this audit |
| Ethics route and revisions | 10–25 | 15–40 | Revisions and committee queries are common; timeline possibly months [HYP] |
| Data protection (notice, consent, DPIA, LIA, agreements, fee) | 6–12 | 12–25 | Adds agreements and advice-seeking |
| Literature review | 30–60 | **60–150** | Ten domain blocks × ~10 platforms; screening at roughly 1 min per title/abstract over several thousand records takes 50–100 h alone [HYP]; plus finding-level extraction |
| Recruiting coder 2, screener and reviewer | — (omitted) | 5–15 | |
| Recruitment | 10–20 | 15–30 | ≥ 3 channels, gatekeeper liaison, selection log |
| Pilot interviews (new) | — | 4–8 | M1 |
| Interviews | 15 | 15–20 | |
| Notes, verification, transcripts | 5–15 | 10–25 | Participant verification of notes |
| Coder training and calibration, coding, disagreements, emergent re-coding | 15–25 | 25–40 | |
| Participant support, safeguarding and summaries | — (omitted) | 5–10 | |
| Synthesis and write-up | 10–15 | 15–25 | Two-level thresholds; sensitivity runs |
| **Total (one round)** | **107–197** | **≈ 190–440** | |
| Second round if INCONCLUSIVE | — | +40–80 | |

At about 10 h per week, that is **≈ 4.5–10 months** for one round [HYP]. The range is wide because the literature volume is unknown until the searches run. **Recommendation:** run the searches first, record the counts, then re-estimate [INF].

| External hours | Phase 0.6 [VF] | Audit estimate [HYP] |
|---|---|---|
| Coder 2 | 12–20 | 20–35 (training, calibration, coding 10 transcripts, emergent re-codes) |
| Second screener | 5–10 | 10–25 (all full texts plus includes) |
| Independent reviewer | 3–5 | 3–8 |

| Cash | Phase 0.6 [VF] | Audit view |
|---|---|---|
| ICO fee | £0–£52 | **Probably £52** [EE amount; INF payable] |
| SRA appraisal | unknown | still unknown [UNV] |
| BSL interpreters (Option A) | ≈ £290–£400 | Unchanged [EE, Bristol example]; + travel |
| Data-protection advice | £0 assumed | **Unbudgeted.** Free routes may exist (university law clinics, ICO small-business helpline [UNV]); professional advice costs money [HYP] |
| Coder 2 | £0 | If no volunteer: a paid option (e.g. 30 h × £15–£25 ≈ £450–£750) [HYP] as an [OD] fallback; otherwise PAUSE |
| Pilot participants | — | £0–£20 if vouchers are used [OD] |
| Insurance for in-person sessions | — | Unknown; may be needed [UNV] |

**Single points of failure:** coder 2; the ethics route; data-protection advice. Each maps to a PAUSE condition [INF].

---

## 12. Owner-decision register (all 22; none decided, merged or removed)

"Before recruitment?" means it must be settled before the first participant is contacted. "Recommendation" is my advice only. **The owner decides.**

| ID | Decision | Why it matters | Consequences of each choice | Before recruitment? | Deferrable? | Recommendation | Uncertainty |
|---|---|---|---|---|---|---|---|
| 1 | Accept the Phase 0.5 verdict and withdrawals | Sets the scope; withdraws earlier experiments and purchases | Accept: work stays on evidence plus interviews. Reject: reopens hardware and experiments without the evidence base | Yes | No | Accept, together with this audit's amendments | Low |
| 2 | Keep the first-product decision open | Neutrality depends on it; also item 13's truthfulness | Open: the study can redirect. Closed: the study becomes confirmatory and the neutral design is pointless | Yes | No | Keep open | Low |
| 3 | Approve the literature review | First activity; may answer much of RQ1–2 | Approve: 60–150 h [HYP]. Reject: interviews lack context | No (but should precede) | No (it is the first step) | Approve the amended protocol (§13 A12–A16); run it **before** recruitment | Medium (workload) |
| 4 | Ethics route | Legitimacy; participant protection; publishability | University REC: rigorous, slow. SRA: advisory, fee unknown. None: unacceptable for health data with potentially vulnerable participants [INF] | Yes | No | Obtain an external ethics opinion; owner chooses the route | High (cost and time) |
| 5 | Outreach channels and wording | Determines the sample | Fewer channels → stronger skew (§7) | Yes | No | ≥ 3 channels with per-channel caps; neutral invitation (A1/M16) | Medium |
| 6 | Vouchers (£0 or £100) | Motivation bias; fairness | £0 → more motivated/enthusiast sample [HYP]. £100 → broader, costs cash | Yes | No | Owner; if £0, record as a limitation | Medium |
| 7 | Thresholds | Decide the outcome | Must be frozen before data. Phase 0.6 thresholds favour frequent, broad categories (C2) | Yes (before the first interview) | No | Adopt the two-level and severe-minority pathways (§8), then set numbers | Medium |
| 8 | S2-T offline benchmarks | Carried over from Phase 0.5; unrelated to this study | Approve: diverts hours. Defer: no effect here | No | Yes | Defer | Low |
| 9 | EasyCom permission | Dataset licensing for later technical work | Unrelated to this study | No | Yes | Defer | Low |
| 10 | Independent second coder / reviewer | Integrity of coding; PAUSE condition | Without one, the study should not run (PAUSE) | Yes | No | Identify before recruitment; written confidentiality or processor terms; consider the paid fallback | High (availability) |
| 11 | BSL session or partner | Inclusion of BSL users | Linked to 15 | Yes | No | Decide together with 15 | Medium |
| 12 | Data-protection and ethics advice | Legal compliance (§9) | Without advice, C4 remains | Yes | No | Obtain qualified advice; look for free routes first [UNV availability] | High |
| 13 | Data controller and ICO fee | Responsibilities; £52 | Individual or company changes liability and fee tier [INF] | Yes | No | Decide the controller; complete the ICO self-assessment; budget £52 | Medium |
| 14 | Eligibility: UK only, 18+ | Jurisdiction; consent | UK only simplifies the law [INF]; 18+ avoids child-specific requirements | Yes | No | UK, 18+, with the revised self-identification wording (§7) | Low |
| 15 | BSL Option A or B | Validity and scope of claims | A: £290–£400+ per interview [EE]. B: findings exclude BSL users and must say so | Yes | No | No preference imposed. If B, label every output "excludes BSL users" and do not generalise to "deaf people" | Medium |
| 16 | Recording policy | Validity (C3) vs privacy risk (§9 Q7) | Notes-only: lower privacy risk, lower validity. Local audio: better validity, more risk | Yes | No | Text mode preferred where chosen by the participant; spoken modes either local audio with prompt deletion, or participant-verified notes; decide with advice | Medium |
| 17 | Who interviews; who is coder 1 | Interviewer and commercial bias | Founder: cheaper, more bias. Other person: less bias, needs training and data-sharing terms | Yes | No | A non-founder interviewer if feasible; otherwise the founder with expectation memos and second-person review of leading prompts | Medium |
| 18 | Date limits and language | Literature coverage | Narrower → misses older work; broader → more hours | Before the literature search | Until the search starts | Keep 2005/2015 and English as judgements; include pre-2005 reviews as context | Low |
| 19 | Public protocol registration | Credibility; protects against post-hoc change | Registration needs an account; a hash only is weaker evidence of timing | Before the literature search | Until the search starts | Owner; registration is stronger if acceptable | Low |
| 20 | Retention and withdrawal deadline | Consent text; legal | Shorter retention → less risk; less re-analysis | Yes | No | Set with advice; state them in the consent form | Medium |
| 21 | Questions about current spending | Burden; commercial framing | Adds behavioural data; adds financial sensitivity | Yes (script freeze) | Yes, to round 2 | Exclude from round 1 | Low |
| 22 | STOP after one round or two | Cost vs false negatives | One: faster, risk of premature STOP. Two: more hours | Yes (freeze before data) | No | Two, as drafted, unless the budget forbids it | Low |

**New decisions raised by this audit** (numbered separately so the original 22 are untouched):

| ID | Decision | Before recruitment? |
|---|---|---|
| 23 | Adopt the replacement interview wording (§6) after a pilot | Yes |
| 24 | Adopt the two-level coding and severe-minority pathway (§8) | Yes |
| 25 | Run the literature review fully before recruitment | Yes |
| 26 | Paid fallback for coder 2 (amount) or PAUSE | Yes |
| 27 | Drop CERQual, AMSTAR 2 and CASP from the method | Before the literature review |
| 28 | Safeguarding escalation plan content | Yes |

---

## 13. Required amendments

These are proposed amendments to be made **in a new Phase 0.6 revision (e.g. v0.6.1)** if the owner approves. Phase 0.6 itself is not modified by this audit.

| ID | Amendment | Addresses |
|---|---|---|
| A1 | Replace items 1, 3–7, 9, 10 per §6; add 6b (avoidance/normalisation) and 8b (solved problems) | C1, M2, M16 |
| A2 | Add the PROCEED-severe pathway | C2a |
| A3 | Two-level codebook; EFFORT and ATTITUDE as attribute codes; thresholds reported at both levels | C2b |
| A4 | Recording and verification rule for spoken modes; flag notes-based incidents; mode-stratified reporting; new PAUSE trigger | C3 |
| A5 | Controller determination and documentation | C4 |
| A6 | Art. 6 and Art. 9 grounds documented; remove the unqualified research-condition option or add the public-interest caveat | C4 |
| A7 | ICO fee self-assessment; budget £52 | C4 |
| A8 | DPIA (or a documented screening outcome) | C4 |
| A9 | Written terms with coder 2, the screener, interpreters and note-takers; field-level minimisation per §9.3 | C4 |
| A10 | 1–2 pilot or cognitive pre-test interviews, excluded from data | M1 |
| A11 | Eligibility self-identification wording | M2 |
| A12 | Remove CERQual; descriptive confidence indicators only | M3 |
| A13 | Remove AMSTAR 2; drop CASP or confirm its licence; state the PRISMA-ScR item 12 rationale | M4, M5 |
| A14 | Second screener on all full texts plus title/abstract includes and unsures; agreement on includes | M6 |
| A15 | Add D7–D10; refine P and D4; add non-technology known items; per-block known-item recall | M7 |
| A16 | Two-level extraction; add E6b and E21–E23; defer E15 | M8, M9 |
| A17 | Agreement reporting as §8 | M10 |
| A18 | Magnitude-based severity anchors with a mandatory quotation | M11 |
| A19 | ≥ 3 channels, per-channel caps, snowball rule, gatekeeper instructions | M12 |
| A20 | Three priority dimensions; written selection rule | M13 |
| A21 | Revised hours and cash; a re-estimate after search counts | M14 |
| A22 | Safeguarding escalation plan | M15 |
| A23 | Minor fixes m1–m12 | Minor |
| A24 | Literature review sequenced **before** recruitment | §2.1 |

---

## 14. Revised pre-execution conditions

All must be ✔ before **any participant is contacted**. Items marked † must also be ✔ before the **literature search** starts.

**Governance**
- [ ] † Owner decisions 1–3, 7, 18, 19, 22 and 23–27 made and recorded
- [ ] † Phase 0.6.1 written with amendments A1–A24 accepted or explicitly rejected (with reasons); dated and hashed
- [ ] Literature review complete and its map written (A24)

**Independence**
- [ ] Coder 2 identified, with written confidentiality or processor terms (decision 10, A9)
- [ ] Second screener and independent reviewer identified
- [ ] Interviewer decided (decision 17)

**Law and ethics** **[HUMAN]**
- [ ] Qualified data-protection advice obtained on the §9 questions
- [ ] Controller, Art. 6 basis, Art. 9 condition, ICO fee status and DPIA all documented
- [ ] Privacy notice and consent forms in accessible formats
- [ ] External ethics opinion or approval obtained
- [ ] Safeguarding plan agreed (A22)

**Instrument**
- [ ] Revised script cognitively pre-tested with ≥ 1–2 deaf or hard-of-hearing people; changes logged
- [ ] Codebook v1 frozen (two-level, revised anchors) after calibration on mock or pilot material
- [ ] Decision rules and thresholds frozen

**Practical**
- [ ] Recruitment channels confirmed, with caps, selection rule and log template
- [ ] BSL Option A or B decided and labelled
- [ ] Recording policy decided; tools checked for data location
- [ ] Hours re-estimated after literature counts; owner confirms capacity

---

## 15. Remaining uncertainties

| Uncertainty | Why it remains | Who can resolve it |
|---|---|---|
| Whether the interviews are "scientific research" under UK GDPR as amended | The statutory text and current ICO guidance were not read in primary form; experts disagree | **Data-protection professional** |
| Exact wording and numbering of DUAA s.67 insertions | legislation.gov.uk unreachable | Owner (browser) or professional |
| Whether the DPA Sch. 1 para 4 research condition requires public interest | From memory only | Professional / legislation.gov.uk |
| ICO fee: £52 effective date, penalty, exemptions for non-automated processing | ICO pages unreachable | Owner via the ICO self-assessment |
| Whether CASP's NC licence restricts this use | Licence interpretation | Owner / CASP |
| MMAT guidance on reviewers and scoring | User guide not read | Owner (browser) |
| Whether the replacement wording works for deaf and hard-of-hearing people | Never tested | **Pilot participants; Deaf-led or experienced qualitative reviewer** |
| Whether the coding scheme is fit for purpose | Designed by the same AI that is auditing it | **Independent qualitative researcher** |
| Recruitment channel skews | Hypotheses, not data | Recruitment log after the fact |
| Literature volume and hence hours | Unknown until searches run | The search log |
| Ethics route timelines and costs | Not checked | Owner |
| Safeguarding signposting options (e.g. fire-service home visits) | Not verified | **Ethics reviewer** |
| My own blind spots | Same-AI review | Any genuinely independent reviewer |

**Findings that need a genuinely independent human before they can be relied on:**
- **Data-protection professional:** C4; all of §9; decisions 12, 13, 16, 20.
- **Ethics reviewer (ideally including Deaf or hard-of-hearing perspective):** consent, distress, safeguarding (M15), BSL decisions (11, 15), additional-needs exclusions (§7).
- **Independent qualitative or evidence-synthesis methodologist:** C1, C2, C3, M3, M4, M6, M10, M11, and the revised decision rules in §8.
- **Deaf and hard-of-hearing pilot participants:** every replacement question in §6.

---

## 16. Final recommendation

**REVISE.** Recruitment remains on hold until the §14 conditions are met.

1. **Do not approve Phase 0.6 as written.** Its core recall question (C1), frequency-only decision rule with unequal categories (C2), and notes-based "independent" coding (C3) would bias the answer towards the conversation-first hypothesis that the study is meant to test neutrally. Its legal set-up (C4) is incomplete.
2. **Owner review should consider** the 22 original decisions (§12, untouched) and six new ones (23–28), then commission a **Phase 0.6.1 revision** applying the amendments the owner accepts.
3. **Sequence:** amended protocol → literature review → re-estimate hours → legal and ethics set-up with human professionals → pilot → recruitment.
4. **Low-cost route preserved:** the only probable unavoidable cash is the ICO fee (£52 [EE]). The real cost is founder hours (≈ 190–440 h [HYP]) and securing unpaid independent people. If they cannot be secured, **PAUSE** rather than run without them.
5. **Repeat the caveat:** this audit was produced by the same AI system that wrote Phase 0.6. It is not independent, and its legal content is not advice.

*No earlier document was modified. Awaiting the founder's approval.*

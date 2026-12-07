# MONIQ Phase 0.6: research readiness and interview protocol design

| | |
|---|---|
| Date | 2026-12-06 |
| Status | **DESIGN ONLY. NO EXECUTION AUTHORISED. AWAITING OWNER APPROVAL** |
| Builds on | `MONIQ-PHASE0.5-PRE-EXECUTION-AUDIT.md` (read in full; verdict REVISE + PAUSE; surviving activities: structured literature review, then a 10-person interview pilot). **No earlier document was modified** |
| Author caveat | Written by the same assistant that wrote all earlier MONIQ documents. The protocols are designed to be neutral, but an independent reviewer, ideally a deaf or hard-of-hearing researcher, should check them before use |
| Restrictions honoured | Nobody was contacted. No account was created. Nothing was downloaded, recorded, built or purchased. No ethics application was made |

**Claim classes**

| Tag | Meaning |
|---|---|
| **[VF] VERIFIED FACT** | Checked directly in this work against a primary source or project file |
| **[EE] EXTERNAL EVIDENCE** | External source, linked (secondary, or primary seen via search excerpt) |
| **[INF] INFERENCE** | Methodological or technical reasoning |
| **[HYP] HYPOTHESIS** | Untested proposition |
| **[UNV] UNVERIFIED** | Not yet checked, including citations given from memory |
| **[OD] OWNER DECISION** | The founder decides; not resolved here |

Thresholds written **⟨…⟩** are proposals requiring owner approval. **None are validated.**

---

## 0. Carry-over from the Phase 0.5 audit (not silently resolved)

| Item | Phase 0.5 position | Status here |
|---|---|---|
| Executive verdict | REVISE + PAUSE all execution | Unchanged. This document is preparation, not execution [VF] |
| Surviving activities | Structured literature review → 10 critical-incident interviews; offline benchmarks optional and parallel | This document designs the first two only. The offline benchmarks are **out of scope**: they answer a secondary question |
| §12 owner decisions | 12 decisions, including ethics route, outreach, vouchers, thresholds, second coder, BSL session, data-protection advice | **All still open.** Listed again in §12 with new ones added |
| §13 unverified claims | U1–U15 (licences, device capability, costs) | Unaffected; none are needed for this phase except U13 (SRA fee) and U15 (founder hours) |
| Phase 0.5 interview success thresholds (e.g. "≥ 6 of 10 report a group-conversation incident") | Conversation-specific | **Replaced** by category-neutral criteria (§11). The earlier criteria implicitly privileged conversation, which this phase must not do [INF] |

---

## 1. Research objectives

**Overarching question.** Among deaf and hard-of-hearing adults, which everyday situations most often lead to missing important information? What happens as a result, how are those situations currently handled, and which remain unresolved? [INF]

| ID | Objective | Method |
|---|---|---|
| O1 | Map what published research already shows about the frequency, severity and unmet nature of access problems across **all** candidate domains (conversation, being addressed or referred to, environmental sounds, events nearby, other) | Literature review (§2–4) |
| O2 | Collect specific, recent, first-hand incidents from 10 adults with diverse hearing and communication profiles, without steering towards any domain | Interviews (§5) |
| O3 | Identify which problems are **recurring, consequential and unresolved** by current technology or support | Coding (§7) + decision criteria (§11) |
| O4 | Identify problems outside the candidate domains (e.g. institutional, attitudinal, fatigue) and record whether technology could plausibly address them | §7.5 |
| O5 | Decide which **single problem area** merits a more focused investigation, or that none does yet | §11 |

**Explicitly not objectives** (cannot be established by this phase) [INF]:
- market size;
- prevalence;
- product-market fit;
- willingness to pay;
- technical feasibility;
- whether any MONIQ feature would help.

---

## 2. Structured literature review protocol

### 2.1 Type of review and honest label

- **Label:** *structured scoping review*. Reporting follows the PRISMA-ScR checklist where feasible ([Tricco et al. 2018, Ann Intern Med, doi:10.7326/M18-0850](https://doi.org/10.7326/M18-0850)) [EE].
- **Not** a systematic review:
  - no paid bibliographic databases (Scopus, Web of Science);
  - probably a single primary reviewer;
  - English-language only;
  - no meta-analysis.
  
  It must **not** be described as systematic or comprehensive [INF].
- **Protocol registration:** a dated, hashed copy of this protocol is kept before searching starts. Public registration (e.g. OSF) requires an account, so it is an owner decision [OD].

### 2.2 Review questions

| ID | Question |
|---|---|
| RQ1 | Which everyday situations do deaf and hard-of-hearing adults report as causing them to miss important information? |
| RQ2 | For each situation, what is reported about frequency, consequences (social, occupational, safety, wellbeing) and severity? |
| RQ3 | What workarounds, assistive technologies and human supports are used, and where do they fail? |
| RQ4 | How do experiences differ by communication preference (BSL, spoken language with lipreading or captions, mixed), onset (early versus acquired), device use (none, hearing aids, cochlear implants, remote microphones) and age? |
| RQ5 | Which problems are reported as unresolved by current technology? |
| RQ6 | Where does the evidence conflict, and why might it conflict? |

### 2.3 Eligibility criteria

| Criterion | Include | Exclude | Rationale |
|---|---|---|---|
| Population | Adults (≥ 18) who are deaf, hard of hearing, deafened, or have hearing loss (any degree, any communication mode), or mixed samples reporting deaf and hard-of-hearing results separately | Studies only of children or adolescents; only of hearing people; only clinical audiometric outcomes | MONIQ's initial users are adults [OD]; childhood education is a different context [INF] |
| Phenomenon | Reported experiences, needs, barriers, problems, or use and failure of supports in everyday situations | Studies reporting only device performance or engineering metrics with no user data | Experience evidence, not engineering [INF] |
| Domains | **All** situations: conversation (group or one-to-one), being addressed or referred to, environmental and non-speech sounds, events nearby (announcements, emergencies, commotion), media and remote communication, services and institutions, social and attitudinal, effort and fatigue, other | None excluded by domain | Neutrality [INF] |
| Study design | Primary empirical studies (qualitative, survey, mixed methods, diary, field or observational, user evaluations reporting needs); systematic, scoping and other evidence reviews; credible grey literature from national deaf and hearing-loss organisations or public bodies with stated methods | Opinion pieces, product marketing, vendor white papers, studies with no stated method | Quality [INF] |
| Setting | Any country (record it) | — | Context recorded rather than excluded [INF] |
| Language | English (a limitation, recorded) | Non-English | Resources [INF] |
| Dates | **Needs and experience studies: 2005 to the search date.** Studies evaluating specific technologies: 2015 to the search date | Earlier, unless a seminal source is cited for context only (flagged) | Experience research older than about 20 years predates smartphones, captioning apps and current hearing devices, changing which problems remain unresolved. Technology studies before about 2015 predate widely available automatic captioning [INF]. Both limits are judgements, so the owner may change them [OD] |

### 2.4 Sources and platforms (free access)

| Platform | Why | Class |
|---|---|---|
| PubMed / Europe PMC | Audiology, health and wellbeing studies | [INF] |
| ACM Digital Library (search is free) | HCI and accessibility (CHI, ASSETS, CSCW) | [INF] |
| IEEE Xplore (search is free) | Assistive technology studies with user components | [INF] |
| ERIC | Post-school education and workplace-learning contexts | [INF] |
| Google Scholar | Broad coverage; results ranked opaquely, so only the first ⟨200⟩ results per string are screened and the limit is recorded | [INF] |
| Semantic Scholar, OpenAlex, CORE, BASE | Open-access discovery; preprints flagged as non-peer-reviewed | [INF] |
| arXiv (cs.HC, eess.AS) | Recent HCI and audio preprints, marked as not peer-reviewed | [INF] |
| Grey literature | Reports from national deaf and hearing-loss organisations (e.g. RNID, Hearing Link, NDCS, British Deaf Association), WHO, UK government. Included only if methods are stated | [INF] |
| Citation chasing | Backward and forward citations of included studies and reviews (one round) | [INF] |

**Access limitation** [INF]: paywalled full texts may be unavailable. Record "full text unavailable", and do not infer content from abstracts beyond what the abstract states.

### 2.5 Screening process

1. Export or record every search result (title, source, year, URL or DOI) into a screening sheet (spreadsheet on the founder's encrypted device).
2. De-duplicate.
3. **Title and abstract screening** against §2.3; record include, exclude or unsure, with a reason code.
4. **Full-text screening;** record the exclusion reason.
5. **Second screener** (if one is available [OD]): independently screens a random ⟨20%⟩ sample at both stages. Report agreement. If agreement is poor (e.g. below ⟨80%⟩ raw agreement), refine the criteria and re-screen.
6. Produce a PRISMA-style flow diagram (counts at each stage).
7. **Stopping rule:** the search ends when all planned strings are run and one round of citation chasing is done. **Not** when enough supporting studies have been found [INF].

---

## 3. Search strategy

### 3.1 Concept blocks

Search syntax must be adapted per platform; record the exact string used.

**Block P (population):**
```
(deaf OR "hard of hearing" OR "hard-of-hearing" OR "hearing loss" OR "hearing impair*" OR deafened
 OR "late-deafened" OR "cochlear implant*" OR "hearing aid user*" OR "d/Deaf" OR DHH)
```

**Block S (study type):**
```
(interview* OR survey* OR questionnaire* OR "focus group*" OR diary OR "diary study" OR ethnograph*
 OR qualitative OR "lived experience" OR "field study" OR "critical incident*" OR "user stud*" OR review)
```

**Domain blocks.** Each is run separately and **equally**; this is the neutrality device:

| Block | String |
|---|---|
| D1 Conversation | `(conversation* OR "group communication" OR "group conversation*" OR meeting* OR "multi-talker" OR "multi-party" OR "turn-taking" OR "speech in noise" OR "communication breakdown*")` |
| D2 Being addressed or referred to | `("being addressed" OR "name call*" OR "called by name" OR "getting attention" OR "attention-getting" OR "talked about" OR "referred to" OR "left out" OR "dinner table syndrome")` |
| D3 Environmental sound | `("environmental sound*" OR "non-speech sound*" OR "sound awareness" OR "sound recognition" OR alarm* OR doorbell* OR "household sound*")` |
| D4 Events nearby | `("situational awareness" OR announcement* OR "public address" OR emergenc* OR evacuat* OR traffic OR "pedestrian safety" OR "what is happening")` |
| D5 Domain-free needs | `(need* OR barrier* OR challenge* OR difficult* OR "unmet need*" OR "everyday li*" OR "daily li*" OR "access*" OR participation)`. **Run with P AND S only, to catch problems outside D1–D4** |
| D6 Supports (for RQ3) | `(caption* OR "speech-to-text" OR "live transcri*" OR "remote microphone*" OR interpreter* OR "assistive technolog*" OR "hearing assistive" OR "alerting device*")` |

**Combinations to run:**

| Search | String |
|---|---|
| S1 | P AND D1 AND S |
| S2 | P AND D2 AND S |
| S3 | P AND D3 AND S |
| S4 | P AND D4 AND S |
| S5 | P AND D5 AND S (domain-free) |
| S6 | P AND D6 AND S |
| S7 | P AND ("systematic review" OR "scoping review" OR "meta-synthesis" OR "evidence review") |

### 3.2 Search log (one row per string per platform)

| Field | Content |
|---|---|
| Date run | |
| Platform | |
| Exact string | |
| Filters (date, language) | |
| Results returned | |
| Results screened (e.g. first 200 on Google Scholar) | |
| Exported file name and hash | |
| Notes | |

Reproducibility depends on this log. Google Scholar results vary over time and by location, so record that limitation [INF].

### 3.3 Known-item check (to test search sensitivity, not to seed conclusions)

Before screening, list ⟨5–8⟩ studies already known to the team and check whether the strings retrieve them. These come from earlier MONIQ documents:
- SpeechCompass ([arXiv 2502.08848](https://arxiv.org/abs/2502.08848v1)) [EE];
- small-group captioning ([McDonnell et al. 2021](https://arxiv.org/abs/2109.10412)) [EE];
- mobile sound recognition field study ([Huang et al. 2023](https://soundability.eecs.umich.edu/img/portfolio/Huang_MobileSoundRecog_ASSETS2023.pdf)) [EE];
- head-mounted displays and social tension ([Goodman et al. 2019](https://soundability.eecs.umich.edu/img/portfolio/Goodman_SocialTensionsWithHMDS_2019.pdf)) [EE].

**Bias warning.** These known items lean towards technology and HCI work, and towards conversation and sound awareness. They are used **only** to test retrieval. Their findings carry no extra weight [INF].

---

## 4. Evidence extraction template

One row per included source.

| Field | Content |
|---|---|
| E1 ID, citation, DOI or URL | |
| E2 Source type | peer-reviewed / preprint / grey literature / review |
| E3 Country, setting, year of data collection | |
| E4 Design and method | interviews, survey, diary, field, mixed, review |
| E5 Sample size and recruitment route | |
| E6 Sample characteristics | age, onset, degree (self-reported or audiometric), communication mode (BSL / spoken / mixed), devices, employment |
| E7 Are deaf and hard-of-hearing subgroups reported separately? | yes / no |
| E8 Situations or domains reported | D1–D5 codes plus free text |
| E9 Problem described (verbatim or paraphrase, with page number) | |
| E10 Frequency evidence | type: measured / self-reported / none |
| E11 Consequences reported | social, occupational, safety, health, wellbeing |
| E12 Severity or importance evidence | how measured |
| E13 Workarounds and supports used; reported failures | |
| E14 Unresolved needs stated by the authors or participants | |
| E15 Technology-addressable? | reviewer judgement: yes / partly / no / unclear, with reason. Labelled [INF] |
| E16 Funding and conflicts of interest | e.g. company-authored, product evaluation |
| E17 Quality appraisal | §4.1 |
| E18 Relevance to UK adults | high / medium / low |
| E19 Contradicts other sources? | IDs + note |
| E20 Extractor, date; second-extractor check (yes/no) | |

### 4.1 Quality and bias appraisal

| Source type | Tool | Class |
|---|---|---|
| Primary qualitative, quantitative or mixed studies | **MMAT 2018** ([Hong et al. 2018, Education for Information 34(4):285–291, doi:10.3233/EFI-180221](https://doi.org/10.3233/EFI-180221)) [EE]. Its guidance recommends two independent reviewers, and it advises against reducing the appraisal to a single score (as I recall; [UNV], to check in the MMAT user guide) | [EE]/[UNV] |
| Qualitative studies (optional detail) | CASP qualitative checklist (free) | [UNV] (not re-checked) |
| Systematic reviews | AMSTAR 2 ([Shea et al. 2017, BMJ, doi:10.1136/bmj.j4008](https://doi.org/10.1136/bmj.j4008)) | [UNV] (citation from memory) |
| Grey literature | Authority, accuracy, coverage, objectivity, date, significance (AACODS-style judgement) | [UNV] |

**Bias checklist recorded per source** [INF]:
- recruitment of technology-enthusiast samples (common in HCI prototype studies);
- sponsor or vendor involvement;
- whether hearing researchers interpreted deaf participants' data without deaf involvement;
- language barriers in data collection (e.g. BSL users interviewed in written English);
- self-report versus observation;
- small or single-site samples.

### 4.2 Synthesis and confidence

- **Method.** A descriptive evidence map (domain × consequence × population). Then a narrative synthesis per domain. **No vote counting** (counting studies "for" a domain is invalid, because study numbers reflect research fashion, not user need) [INF].
- **Confidence per finding.** A simplified application of **GRADE-CERQual's** four components: methodological limitations, coherence, adequacy, relevance ([Lewin et al. 2018, Implementation Science 13(Suppl 1):2](https://www.doi.org/10.1186/S13012-017-0688-3)) [EE]. Label it "CERQual-informed", not a formal CERQual assessment, unless the full guidance is followed [INF].
- **Contradictory findings** [INF]:
  - record both;
  - compare populations, settings, methods and dates;
  - state plausible explanations;
  - **never** discard the finding that disagrees with the team's expectations;
  - present unexplained conflicts as unresolved.
- **Research-attention bias.** Report separately how many studies address each domain. Low volume means **under-researched**, not unimportant [INF].

---

## 5. Ten-person interview protocol (semi-structured, critical-incident based)

**Method basis.** The critical incident technique (Flanagan 1954, *Psychological Bulletin* 51(4)) [UNV citation from memory]. Questions anchor on specific recent events, avoid hypothetical product questions, and keep domain prompts neutral and rotated [INF].

### 5.1 Format and accessibility

| Item | Specification | Class |
|---|---|---|
| Duration | About 45–60 min, with breaks offered; may be split over two sessions | [INF] |
| Modes (participant chooses) | Live text chat; asynchronous email exchange; video call with captions (and a human note-taker if available); in person with written support; **BSL with a qualified interpreter, only if funded or provided by a partner** [OD] | [INF]/[OD] |
| Mode as a variable | Record mode. Text responses are shorter and more edited, so compare richness across modes in the analysis | [INF] |
| Interviewer | Trained in deaf awareness and in avoiding leading prompts. If the founder interviews, note founder involvement in the analysis (a bias source) | [INF] |
| Materials | Plain-English information sheet, consent form and question outline sent in advance, so participants can prepare. The outline lists topics, **not** domain examples that could prime | [INF] |

### 5.2 Script

The *italic* text is said or typed verbatim. Probes are used only when the participant has not already covered the point.

**Section A: opening (≈ 5 min)**
1. *Thank you for taking part. I'm [name]. This is a small, early-stage project exploring everyday accessibility for people who are deaf or have hearing loss. It may later lead to a technology product, and I have a commercial interest in it. Nothing has been built. There are no right or wrong answers, and I'm not testing you or any product.*
2. Confirm consent, mode, recording or notes choice, the right to skip any question, and the right to stop at any time. Confirm how they would like their hearing or deaf identity described (use their words throughout).

**Section B: communication profile (≈ 5 min).** Self-described; every item optional.
3. *How would you describe your hearing, and how you usually communicate?*
4. *Do you use any devices, apps or support day to day?* (Record without evaluating.)
5. *Roughly what does a typical week look like for you: places you go, people you spend time with?* (This gives context for the frequency questions later.)

**Section C: critical incidents (≈ 25–30 min).** Up to three incidents.

6. **Open recall (neutral):** *I'd like to hear about real recent times, not hypothetical ones. Think about the last few weeks. Can you tell me about a recent time when something important was happening around you, or being said or communicated, and you missed it, found out late, or found it hard to follow?*
   - If they cannot recall one: *That's fine. Was there a time in the last few months?*
   - If still none: record "no incident recalled" and **do not push**. Move on to item 9.
7. **Probes for each incident** (ask only as needed; no leading examples):

| Probe topic | Wording |
|---|---|
| What happened | *What happened, from the beginning?* |
| Where | *Where were you?* |
| Who | *Who else was there or involved?* (Roles only; no names of third parties) |
| Missed information | *What was it you missed, or found hard to follow?* |
| Understanding at the time | *What did you think was going on at the time?* |
| Consequences | *What happened as a result?* *How did it affect you?* |
| Discovery | *How did you find out what you'd missed, if you did?* |
| Workaround | *What did you do about it, at the time or afterwards?* |
| Available support | *Was any technology, person or support available? Did you use it? How did it work out?* |
| Frequency | *How often does something like this happen to you?* Record their words, then ask them to choose: daily / weekly / monthly / less often / not sure |
| Importance | *How important was it to you that this got resolved?* Record their words; optionally they may choose: not important / somewhat / very / extremely |
| Still unresolved | *Is there anything about this kind of situation that still isn't solved for you?* |

8. *Is there another recent time, maybe of a different kind, that comes to mind?* Repeat item 7. Stop at three incidents, or earlier if the participant has no more. **Never ask them to invent examples.**

**Section D: neutral situation sweep (≈ 5–8 min).** Catches domains not volunteered.

9. *People tell us about all sorts of situations. I'll mention some broad areas. For each, just say whether anything comes to mind. It's completely fine if nothing does.*
   - **Rotate the order** using a pre-generated random sequence per participant, recorded in the log.
   - Areas, all neutral and equally brief:
     - (a) *being with several people at once*;
     - (b) *talking with one person*;
     - (c) *someone trying to get your attention, or talking about you*;
     - (d) *sounds around you that aren't speech*;
     - (e) *things happening nearby, such as announcements or something unexpected*;
     - (f) *phone, video or broadcast*;
     - (g) *dealing with services, organisations or workplaces*;
     - (h) *anything else*.
   - For any "yes": a brief incident (*what happened, how often, how important*) using the item 7 probes. Tag it as "prompted" (versus "spontaneous" from Section C). [INF]

**Section E: participant's own prioritisation (≈ 3–5 min)**

10. *Looking back at the situations you've described, which one, if any, would make the biggest difference to your life if it were resolved? Why?* The participant ranks **their own** incidents, not the researcher's categories. "None" is a valid answer.

**Section F: close and debrief (≈ 3 min)**

11. *Is there anything important about your experience that I haven't asked?*
12. Explain the next steps: data handling, the withdrawal deadline, and whether they would like a summary of findings.
13. Do not pitch any product. If asked what MONIQ will do: *We genuinely haven't decided. That's why we're asking.* [INF]

**Questions deliberately excluded** [INF]:
- "Would you use / buy…?"
- Any product description, price question or feature list.
- Questions naming MONIQ's candidate features.

These would bias the incident data and cannot validly measure intention in 10 interviews. Factual questions about **current** spending on support may be added only if the owner wants them, recorded as past behaviour [OD].

### 5.3 Interviewer neutrality rules [INF]

- No reactions that signal interest in particular domains (no "great example" for conversation stories).
- Use participants' terms.
- Follow-up probes only from the list.
- Write a post-interview memo **separately** from the notes, recording the interviewer's own impressions and expectations, so analysts can see possible influence.

---

## 6. Recruitment criteria and representation

### 6.1 Eligibility (all require owner confirmation [OD])

| Include | Exclude |
|---|---|
| Aged 18+ | Under 18 |
| Self-identifies as deaf, Deaf, deafened, hard of hearing, or having hearing loss that affects everyday communication or awareness of sounds | People the founder employs, manages or depends on financially (power imbalance) |
| Lives in the UK ⟨proposed: simplifies data-protection jurisdiction⟩ [OD] | People unable to give informed consent in their chosen mode |
| Can take part in a mode MONIQ can provide (§5.1) | — |

### 6.2 Purposive variation, not representativeness

With 10 participants the aim is **variation**, so that different experiences can surface. It is not representativeness, and the findings **cannot** be generalised to any population [INF].

| Dimension | Aim to include (as recruitment allows) |
|---|---|
| Onset | Early or pre-lingual, and acquired in adulthood |
| Communication | Spoken English with lipreading; caption or text reliance; mixed; BSL (only if properly supported, §6.4) |
| Devices | None; hearing aids; cochlear implant; remote microphone |
| Age | At least two of 18–39, 40–64, 65+ |
| Daily context | Working or studying; not working or retired |
| Degree (self-described) | A range from moderate to profound |

**Selection matrix.** Track this as recruits arrive. If several respondents fit the same cell, prioritise people who add an unfilled dimension. **Document the gaps** in the final report [INF].

### 6.3 Avoiding network bias and misleading recruitment

- **Cap** founder-network participants at ⟨3 of 10⟩. Flag them in analysis, and test whether conclusions change without them [INF].
- **Use ≥ 2 independent recruitment channels** [OD]. Candidates:
  - lipreading classes;
  - hearing-loss or deaf community groups;
  - charity research-participation channels;
  - online communities, posting only with moderator permission;
  - a university partner.
- **Invitation text** must state:
  - an early-stage project that may lead to a commercial technology;
  - **nothing has been built**;
  - the aim of understanding everyday experiences;
  - time required, mode options, data handling, voluntary participation;
  - any thank-you (or that none is offered);
  - a contact for questions.
  
  It must **not** describe candidate features, which would prime participants and pre-select enthusiasts [INF].
- **Convenience-sample documentation.** A recruitment log records the channel, invitation version, number reached (if known), responses, eligibility outcome, selection reason, and declines or withdrawals (no names) [INF].

### 6.4 BSL users and communication support

- **Do not** interview a BSL user in written English when BSL is their preferred language. That is inaccessible and produces invalid data [INF].
- **Option A** [OD]: one or more BSL-interpreted interviews.
  - Requires qualified interpreters; two for ≥ 1 hour of continuous work (Bristol City Council guidance) [EE].
  - Approximate minimum: £144–£201.60 per interpreter for up to 3 hours ([Bristol](https://www.bristol.gov.uk/people-communities/guide-to-our-bsl-interpreting-service)) [EE].
  - Alternatively, a partner (a university deaf-studies department or a Deaf-led organisation) provides support [HYP].
- **Option B** [OD]: exclude BSL users from this round **explicitly**. State in every output that the findings do not cover BSL users, and plan a separate, properly supported round.
- **Treating deaf and hard-of-hearing people as one group is not allowed** [INF]:
  - analyse by profile;
  - never pool findings into "deaf people say";
  - report each incident with the participant's profile code.

---

## 7. Interview coding framework (fixed before any interview)

### 7.1 Unit of analysis

The **incident**: one described event, or a recurring situation if no specific event was recalled (flagged as "generalised"). Each incident is tagged **spontaneous** (Section C) or **prompted** (Section D).

### 7.2 Codebook v0

| Field | Codes / scale | Definition and coding rule |
|---|---|---|
| **Problem category (primary + secondary)** | `CONV-GROUP` several people talking · `CONV-ONE` one-to-one · `ADDRESS` someone trying to get attention, calling the person, or referring to them · `ENV-SOUND` non-speech sounds (alarms, appliances, knocks, vehicles) · `EVENT` happenings nearby (announcements, emergencies, commotion, changes in surroundings) · `REMOTE` phone, video, broadcast · `SERVICE` organisational or institutional barriers · `ATTITUDE` others' behaviour or stigma · `EFFORT` fatigue or cognitive load as the main issue · `NEW-x` emergent (§7.5) | The primary code is what the participant identifies as the core missed information. Up to two secondary codes. Use `UNCLEAR` when the coders cannot tell |
| **Situation** | Setting (home, work or study, transport, public place, healthcare, social venue, other) + number of people + noise (participant's description) | Factual, from the account |
| **Frequency** | Participant's words (verbatim) + their chosen bin (daily / weekly / monthly / less / not sure) | **Never** inferred by the coder. If not stated, record `NS` |
| **Severity (coder-assessed, from consequences)** | 1 minor inconvenience · 2 moderate (task delayed, embarrassment) · 3 serious (lost opportunity, significant distress, exclusion from a decision) · 4 critical (safety risk, health, legal or financial harm) · `U` unclear | Based **only** on the consequences described, not on coder sympathy. Anchors are illustrative |
| **Consequence type** | social · occupational/educational · safety · health/wellbeing · financial · practical · none stated | Multiple allowed |
| **Discovery** | found out later from others / noticed self / never found out / not stated | |
| **Existing workaround** | Free text + code: ask others · lipreading or positioning · avoidance · technology · human support · none | |
| **Current technology** | Named or described technology used, or available but not used, + outcome: worked / partly / failed / not used (+ reason) | Record names as stated; no evaluation by the coder |
| **Unresolved need** | Free-text summary in the participant's terms + `Y/N/partly` | "Unresolved" means the participant says the problem still occurs or is not solved |
| **Participant-reported importance** | Verbatim + optional bin + whether the participant chose this incident in Section E | Kept **separate** from coder-assessed severity |
| **Evidence confidence** | **High:** specific, recent (≤ ⟨3 months⟩), detailed, first-hand · **Medium:** specific but older or less detailed · **Low:** generalised or second-hand | Governs how much weight the incident carries in §11 |
| **Technology-addressable?** | yes / partly / no / unclear + reason | **Analyst inference [INF]**, reported separately from participants' data |

### 7.3 Two independent coders

1. **Coder selection** [OD]: coder 1 may be the founder (disclosed as a bias). Coder 2 must be independent of the founder's commercial interest and must **not** be this assistant.
2. **Calibration** on 2 practice transcripts, either mock ones written for training or the first real transcript coded jointly and then excluded from agreement statistics. Refine definitions, then **freeze codebook v1** (dated, hashed).
3. **Independent coding** of every transcript by both coders, blind to each other's codes.
4. **Agreement reporting:**
   - percent agreement per field;
   - Cohen's κ for the primary problem category only, with a caveat that κ is unstable at small n and for rare categories.
   
   Some qualitative traditions (e.g. reflexive thematic analysis) reject inter-coder agreement metrics. **This study uses a structured, codebook-based (framework-style) approach because its purpose is a decision.** That choice is stated as a methodological limitation [INF].
5. **Proposed acceptance** ⟨κ ≥ 0.6 on the primary category, or ≥ 80% raw agreement⟩. If not met: revise definitions, re-code and report both rounds.

### 7.4 Disagreement log and resolution

| Incident ID | Field | Coder 1 | Coder 2 | Rationale 1 | Rationale 2 | Resolution | Method (discussion / third reviewer / left disputed) | Date |
|---|---|---|---|---|---|---|---|---|

- Resolve by discussion with reference to the transcript.
- If unresolved, a third reviewer decides ⟨if available [OD]⟩, otherwise the incident is marked **DISPUTED** and excluded from decision counts (reported separately).
- **No silent overwriting** [INF].

### 7.5 Emergent problems (not fitting the categories)

1. Code `NEW-candidate` with a memo describing the problem in the participant's terms.
2. If it appears in incidents from ≥ ⟨2⟩ participants, propose a new code with a definition. Both coders re-code **all** transcripts for it, and the codebook version is incremented.
3. Single-occurrence emergent problems are reported qualitatively, never discarded.
4. The analysis explicitly asks whether any `NEW` code is **more** recurring, severe or unresolved than the candidate domains. If so, that goes to REVISE (§11) [INF].

### 7.6 Limits on numbers [INF]

- Report **counts of participants** (e.g. "4 of 10 participants described…"). Never percentages generalised to populations, and never composite "importance scores".
- Ordinal bins for frequency and severity are **descriptive aids**. They are not interval measures, and they will not be summed or averaged across participants.
- Display results as a **participant × category matrix** with severity, frequency, confidence and unresolved status, plus quotations. Decisions use patterns in the matrix, with stated reasoning.

---

## 8. Bias-control procedure

| Bias | Control | Class |
|---|---|---|
| Founder hypothesis (conversation-first) | Neutral opening; rotated domain sweep; no feature mention; category-neutral decision criteria (§11); independent coder 2 | [INF] |
| Interviewer leading | Scripted probes; post-interview expectation memo; second person reviews a sample of transcripts for leading prompts ⟨2 of 10⟩ | [INF] |
| Recruitment (network, enthusiasts) | Cap ⟨3⟩; ≥ 2 channels; recruitment log; sensitivity analysis excluding network recruits | [INF] |
| Recall bias (memorable failures) | Recent incidents; confidence coding; spontaneous versus prompted tags | [INF] |
| Order effects in the sweep | Random rotation per participant | [INF] |
| Mode effects (text versus video versus BSL) | Record mode; compare incident richness by mode | [INF] |
| Coder bias | Blind double coding; frozen codebook; disagreement log | [INF] |
| Confirmation in synthesis | Analysis plan frozen before the first interview; all categories reported, including null and unexpected ones | [INF] |
| Literature-research fashion | Volume per domain reported separately from importance (§4.2) | [INF] |
| Assistant involvement | The assistant must not code, rank or interpret participant data as a substitute for human coders. Any assistant-drafted summary is labelled and checked against the transcripts | [INF]; lesson from Second Sight's assistant-judged S1 [VF] |

---

## 9. Ethics, privacy and data-protection checklist (to resolve **before** recruitment)

Items marked **ADVICE** need approval from an ethics body or qualified data-protection advice. This document provides **general guidance only** and approves nothing.

| # | Requirement | Notes | Type |
|---|---|---|---|
| 1 | **Ethics review obtained** for this specific study | A university affiliation **does not** automatically provide approval. Each study needs its own review by the relevant committee. Options: a university REC through a student or staff project (often a lengthy lead time) [INF]; SRA ethics appraisal (advisory, fee unknown) ([SRA](https://the-sra.org.uk/SRA/SRA/Ethics/Ethics-appraisal-service.aspx)) [EE]. UKRIO advice for independent researchers notes that, without a sponsor, review may be limited to an ethics opinion ([UKRIO](https://ukrio.org/?p=9136)) [EE] | **ADVICE / approval** |
| 2 | **Data controller identified** (founder as an individual, or a company) | Affects responsibilities and whether a data-protection fee applies | **ADVICE** [OD] |
| 3 | **ICO data protection fee** | Many controllers must pay unless exempt. Tier 1 (micro organisations) is reported as **£52**, after an increase from £40 ([gov.uk response](https://gov.uk/government/consultations/data-protection-fee-regime-proposed-changes/outcome/data-protection-fee-regime-government-response); [ICO](https://ico.org.uk/for-organisations/data-protection-fee/data-protection-fee)) [EE]. Exemptions exist; use the ICO self-assessment. **Possibly an unavoidable cost** | **ADVICE** |
| 4 | **Lawful basis** for processing personal data | E.g. consent or legitimate interests; must be chosen and documented | **ADVICE** |
| 5 | **Special-category data** | Hearing status is health data. It needs an Art. 9 condition: explicit consent, or the research condition with safeguards ([ICO research provisions](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/the-research-provisions/what-are-the-research-provisions); [DPA 2018 Sch. 1](https://www.legislation.gov.uk/ukpga/2018/12/schedule/1)) [EE] | **ADVICE** |
| 6 | **Current law check** | The **Data (Use and Access) Act 2025** amended UK GDPR research provisions: a statutory definition of scientific research covering commercial research, broad consent for research areas, and changed safeguards. The main Part 5 changes are reported in force from **5 Feb 2026** ([gov.uk](https://www.gov.uk/guidance/data-use-and-access-act-2025-data-protection-and-privacy-changes); [DLA Piper](https://privacymatters.dlapiper.com/2026/02/uk-commencement-of-the-data-protection-provisions-in-the-data-use-and-access-act/)) [EE]. **Whether an early-stage product-discovery interview counts as "scientific research" is a legal question** | **ADVICE** |
| 7 | **Privacy notice** in accessible formats | Plain English; BSL video if BSL users are invited; easy-read option | Guidance |
| 8 | **Informed consent** | Separate consent items: participation; notes versus recording; quotations (anonymised); contact for a findings summary; future contact (optional). Consent recorded in the participant's mode | Guidance + ethics body |
| 9 | **Voluntary participation and no coercion** | No relationship of dependency; thank-you is not conditional on answers | Guidance |
| 10 | **Withdrawal** | At any time during the interview. After the interview, until a stated date ⟨e.g. 2 weeks after the interview, before analysis⟩; after that, data already anonymised and aggregated may not be removable (stated up front) | Ethics body |
| 11 | **Notes versus audio recording** | **Default proposal: no audio or video recording.** Text-mode interviews produce their own transcript. For video or in-person sessions, written notes are typed and then read back or sent for participant check ⟨optional⟩. If recording is used: separate consent, encrypted storage, deletion after transcription ⟨≤ 30 days⟩ | [OD]/ethics |
| 12 | **Third-party information** | Participants will mention others (family, colleagues). Record roles only; redact names | Guidance |
| 13 | **Pseudonymisation** | Participant codes (P01…P10); the key linking codes to contact details is held separately and encrypted; quotations stripped of identifiers | Guidance |
| 14 | **Secure storage** | Founder's existing device with full-disk encryption and a strong password; no personal data in free cloud tools without checking the data location and terms; no email attachments of transcripts | Guidance + **ADVICE** for any cloud tool |
| 15 | **Retention and deletion** | Contact details deleted at study end ⟨+ 3 months if a findings summary was requested⟩; pseudonymised transcripts kept ⟨≤ 24 months⟩ unless participants consent otherwise; a deletion log | [OD]/ethics |
| 16 | **Sensitive disclosures** | Plan for distress (e.g. discrimination, safety incidents): pause, offer to stop, signpost to support organisations. No counselling | Ethics body |
| 17 | **Accessibility of participation** | Mode choice; materials in advance; breaks; reimbursement of any expenses | Guidance |
| 18 | **Commercial-interest disclosure** | In the invitation and at the start | Guidance |
| 19 | **DPIA** | Likely advisable (health data, potentially vulnerable participants); a short DPIA template exists on the ICO site [UNV] | **ADVICE** |

---

## 10. Budget and founder-hours estimate

All hours are **[HYP]** estimates for a founder new to formal research. Track actual hours and revise.

### 10.1 Realistic £0 version

| Activity | Founder hours | External (unpaid) hours | Cash |
|---|---|---|---|
| Finalise protocols; owner decisions; dated hash | 6–10 | — | £0 |
| Ethics route (application or appraisal, revisions) | 10–25 | Reviewer time | £0 if university or volunteer; **unknown** if SRA |
| Data-protection set-up (privacy notice, consent forms, DPIA, ICO self-assessment) | 6–12 | — | **£0 or £52** (fee, if not exempt) [EE] |
| Literature review: searching, logging, screening, extraction, appraisal, synthesis | **30–60** | Second screener 5–10 | £0 |
| Recruitment (channels, permissions, scheduling, log) | 10–20 | Gatekeepers' time | £0 |
| 10 interviews (≈ 1 h each + 0.5 h admin) | 15 | Participants' 10 × ~1 h | £0 |
| Note clean-up and transcripts (text mode is nearly zero; video notes take longer) | 5–15 | — | £0 |
| Coding (coder 1), calibration, disagreements | 15–25 | **Coder 2: 12–20** | £0 |
| Synthesis, decision write-up | 10–15 | Independent reviewer: 3–5 | £0 |
| **Total** | **≈ 107–197 h** | **≈ 30–45 h + participants** | **£0–£52 (+ SRA fee if used)** |

This is **not free.** At part-time capacity of about 10 h per week, it is roughly **3–5 months** of founder effort [HYP]. That opportunity cost is real.

### 10.2 Cost categories

| Category | Items | Avoidable? |
|---|---|---|
| **Cash: unavoidable if applicable** | ICO data protection fee (£52 tier 1) **unless exempt** [EE]; expenses reimbursement for any participant who incurs costs (e.g. travel) | Fee: depends on the exemption assessment [OD]. Expenses: avoid with remote modes |
| **Accessibility: unavoidable if that participant is included** | BSL interpreters (about £290–£400 for two, ≤ 3 h, plus travel [EE]); CART or a note-taker if a participant needs live captioning beyond free tools | Only by **explicitly** not including that group in this round (documented limitation), or through a partner |
| **Optional** | Thank-you vouchers (e.g. 10 × £10 = £100); SRA appraisal fee [UNV] | Yes |
| **Founder hours** | ≈ 107–197 h | No: they can only be reduced by narrowing scope |
| **External support (unpaid)** | Coder 2; second screener; independent reviewer; ethics reviewers; gatekeepers | Coder 2 is **not** optional for integrity [INF] |
| **Not needed** | Paid recruitment panels; transcription services; specialist consultants (at this stage); software or subscriptions | — |

---

## 11. Decision criteria

Applied to the **combined** evidence: the literature map (§4) and the interview matrix (§7). Evaluated by the founder **and** coder 2 or the independent reviewer, with written reasoning. **No outcome authorises the next phase automatically** [OD].

| Outcome | Evidence required ⟨all thresholds proposed⟩ |
|---|---|
| **PROCEED** (to a more focused investigation of **one** problem area, not to a product) | (1) One problem category (any, including an emergent one) is the **primary** category in spontaneous incidents from ≥ ⟨5 of 10⟩ participants, at medium or high confidence; **and** (2) at least ⟨3⟩ of those participants describe coder-assessed severity ≥ 3; **and** (3) the problem is reported as **unresolved** by current technology or support in most of those incidents; **and** (4) the pattern holds when founder-network participants are excluded; **and** (5) the literature does not contradict it, or explains the disagreement; **and** (6) coder agreement meets §7.3 |
| **REVISE** | Criteria (1)–(3) are met, but for a **different** problem, user subgroup or setting than currently assumed (e.g. events nearby among acquired-loss adults, or service barriers); **or** the problem is real but predominantly **not technology-addressable**, which points to a different product concept; **or** the evidence concentrates in a subgroup (e.g. only hearing-aid users), which narrows the target |
| **INCONCLUSIVE** | No category meets (1); **or** problems are spread across many categories with low confidence; **or** spontaneous and prompted incidents disagree sharply; **or** coder agreement is below threshold after revision. **Next step:** refine the guide and run ⟨5–8⟩ more interviews targeted at the most informative profile, **or** move to PAUSE |
| **PAUSE** | Ethics review not obtained; data-protection set-up unresolved; < ⟨8⟩ interviews completed; > ⟨3⟩ network participants; coder 2 unavailable; BSL inclusion decision unmade but needed for interpretation; literature review incomplete |
| **STOP** (for the current hypothesis of a technology-led awareness product) | After the literature review **and** two interview rounds (original + follow-up): no recurring, consequential, unresolved problem that technology could plausibly address; **or** recurring problems are already adequately solved by tools participants have and use. STOP applies to the **hypothesis tested**; the wider MONIQ vision is an owner decision |

**What this phase can never establish, whatever the outcome** [INF]:
- market size or prevalence;
- product-market fit;
- willingness to pay;
- technical feasibility;
- that any feature would help;
- generalisation beyond the 10 participants and the reviewed literature.

---

## 12. Unresolved owner decisions

From Phase 0.5 §12, still open:

1. Accept the Phase 0.5 verdict and withdrawals.
2. Keep the first-product decision open.
3. Approve the literature review.
4. Ethics route.
5. Outreach channels and wording.
6. Vouchers (£0 or £100).
7. Thresholds.
8. Offline benchmarks (S2-T).
9. EasyCom permission.
10. Independent second coder or reviewer.
11. BSL session or partner.
12. Data-protection and ethics advice.

New in this phase:

13. Data controller identity (individual or company), and whether the ICO fee applies.
14. Eligibility: UK-only? Age 18+ confirmed?
15. BSL Option A (interpreted interviews) or Option B (explicit exclusion this round).
16. Recording policy: notes-only default, or audio/video with consent.
17. Who interviews (the founder, or someone else) and who is coder 1.
18. Literature date limits (2005 / 2015) and the language restriction.
19. Whether to register the protocol publicly (needs an account) or keep a dated hash only.
20. Retention periods and the withdrawal deadline.
21. Whether to add factual questions about current spending on support.
22. Whether STOP criteria require one follow-up round or two.

---

## 13. Sources and verification status

| Source | Used for | Status |
|---|---|---|
| `MONIQ-PHASE0.5-PRE-EXECUTION-AUDIT.md` | Carry-over items, §12/§13 | [VF] read in full |
| [Tricco et al. 2018, PRISMA-ScR](https://doi.org/10.7326/M18-0850) | Reporting standard | [EE] (search-confirmed citation) |
| [Hong et al. 2018, MMAT](https://doi.org/10.3233/EFI-180221) | Quality appraisal | [EE]; the claim of "no overall score" is [UNV] |
| [Lewin et al. 2018, GRADE-CERQual](https://www.doi.org/10.1186/S13012-017-0688-3) | Confidence in findings | [EE] |
| Shea et al. 2017 (AMSTAR 2), CASP, AACODS | Appraisal of reviews, qualitative studies and grey literature | [UNV] (citations from memory) |
| Flanagan 1954 (critical incident technique) | Interview method basis | [UNV] (citation from memory) |
| [Bristol City Council BSL rates](https://www.bristol.gov.uk/people-communities/guide-to-our-bsl-interpreting-service) | BSL costs | [EE] (search excerpt; earlier phase) |
| [ICO data protection fee](https://ico.org.uk/for-organisations/data-protection-fee/data-protection-fee); [gov.uk fee response](https://gov.uk/government/consultations/data-protection-fee-regime-proposed-changes/outcome/data-protection-fee-regime-government-response) | £52 tier 1 | [EE]; effective date [UNV] |
| [ICO research provisions](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/the-research-provisions/what-are-the-research-provisions); [DPA 2018 Sch. 1](https://www.legislation.gov.uk/ukpga/2018/12/schedule/1) | Special-category research condition | [EE]. **May be superseded** by the DUAA 2025 amendments |
| [gov.uk DUAA 2025 guidance](https://www.gov.uk/guidance/data-use-and-access-act-2025-data-protection-and-privacy-changes); [DLA Piper commencement note](https://privacymatters.dlapiper.com/2026/02/uk-commencement-of-the-data-protection-provisions-in-the-data-use-and-access-act/) | Current research provisions | [EE]; commencement of each research provision [UNV] |
| [SRA ethics appraisal](https://the-sra.org.uk/SRA/SRA/Ethics/Ethics-appraisal-service.aspx); [UKRIO advice](https://ukrio.org/?p=9136) | Ethics routes | [EE]; fee and turnaround [UNV] |
| Known-item studies (SpeechCompass, McDonnell 2021, Huang 2023, Goodman 2019) | Search sensitivity check only | [EE] |
| Founder-hour estimates | §10 | [HYP] |

---

## 14. Pre-execution checklist (all must be ✔ before any participant is contacted)

### A. Decisions and governance

- [ ] Owner has approved this document, or an amended version [OD]
- [ ] Owner decisions §12 #1–#22 recorded in writing
- [ ] Protocol and codebook v0 frozen (dated, hashed); analysis plan frozen
- [ ] Independent coder 2 confirmed (not the founder, not the assistant)
- [ ] Independent reviewer for the decision write-up identified

### B. Ethics and law

- [ ] Ethics review obtained for **this** study (written confirmation)
- [ ] Data controller identified; ICO fee paid or exemption documented
- [ ] Qualified data-protection advice obtained on the lawful basis, the Art. 9 condition and the DUAA 2025 position
- [ ] Privacy notice, information sheet and consent forms finalised in accessible formats
- [ ] DPIA completed (if advised)
- [ ] Distress and signposting procedure written

### C. Practicalities

- [ ] Recruitment channels approved; gatekeeper permission obtained (no contact before this)
- [ ] Invitation text approved (commercial interest disclosed; no feature descriptions)
- [ ] Recruitment log and selection matrix prepared
- [ ] BSL decision taken (Option A funded or partnered / Option B documented)
- [ ] Secure storage verified (encryption on; no unvetted cloud tools)
- [ ] Rotation sequences for the Section D sweep generated and stored
- [ ] Interviewer briefed on neutrality rules; mock interview completed

### D. Literature review (can start before C is complete, after A is complete)

- [ ] Search log template ready
- [ ] Known-item sensitivity check done
- [ ] Second screener arranged (or the limitation documented)

**Final status: DESIGN ONLY. NO EXECUTION AUTHORISED. Awaiting explicit owner approval.**

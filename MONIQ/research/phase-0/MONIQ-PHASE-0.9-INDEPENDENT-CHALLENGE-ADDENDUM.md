# MONIQ Phase 0.9: independent-challenge addendum to the issue register

| Item | Value |
|---|---|
| Date | 2026-12-06 |
| Applies to | `MONIQ/research/phase-0/MONIQ-PHASE-0.9-DEFINITIVE-ISSUE-REGISTER.md` at commit `fc280a9831554ef5d7f033bffe29e41028831887` (branch `moniq/research-document-handover`), and the seven source documents at the same commit |
| Status | **Proposed amendments only.** The register is **not** replaced or edited. No source document is changed. Nothing is committed. No one was contacted |
| Author | The same AI system that wrote the seven documents, the previous review and the register. **Not independent.** |

## Important limitation: the ChatGPT comments were not available

The founder's request refers to "independent audit comments from ChatGPT", but **the text of those comments was not provided in this session**.

- This addendum therefore treats the **five investigation points in the founder's request** as the challenges. They appear to summarise ChatGPT's criticisms.
- Where a criticism is only implied (e.g. "R17 should not be Tier A"), it is assessed on its merits.
- Any ChatGPT argument not reflected in those five points has **not** been assessed.
- I cannot quote or rebut ChatGPT's actual wording or reasoning.

## Evidence labels

| Label | Meaning |
|---|---|
| **STATUTE** | Primary legislation or a statutory instrument, read this round on legislation.gov.uk |
| **STATUTORY CODE** | The Mental Capacity Act 2005 Code of Practice (gov.uk PDF, the 2007 Code). The Act requires certain people to have regard to it; it is not itself law. Whether a revised Code has replaced it is **UNVERIFIED** |
| **GUIDANCE** | ICO guidance (ico.org.uk), read earlier this session |
| **DOC** | Text of a MONIQ document |
| **REPO** | The Second Sight repository's `main` branch, read-only |
| **INFERENCE** | My judgement |
| **UNVERIFIED** | Not checked |
| **ADVICE** | Needs a qualified professional |

**Requirement types used in this addendum** (the founder's categories):

| Code | Type |
|---|---|
| **S** | Statutory requirement |
| **G** | Regulatory guidance |
| **P** | Professional advice needed |
| **F** | Founder-imposed safeguard |
| **D** | Documentation improvement |

---

## 1. Why the register's Tier A needs restructuring

The register defined Tier A as "blocks **any** participant contact, including the cognitive pre-test". In practice it mixed five different things:

1. legal prerequisites;
2. founder decisions;
3. safeguards that are wise but not required;
4. documentation tidy-ups;
5. one informational item.

That inflated the blocker count. Two items in it (R17, R18) cannot block anything.

**Proposed split of Tier A** (the founder decides whether to adopt this):

| New tier | Meaning | What closes it |
|---|---|---|
| **A-L** (legal prerequisite) | Contact without it would breach, or very likely breach, a statutory duty | A documented decision, normally after qualified advice |
| **A-F** (founder-imposed pre-contact safeguard) | Not shown to be legally required, but recommended as a condition of first contact. Blocks **only if the founder adopts it** | Founder decision |
| **A-P** (pre-test design prerequisite) | Must be settled **before** the pre-test because the pre-test tests it. Changing it afterwards would void the pre-test | Document amendment and methodologist input |

---

## 2. Tier A: every item reassessed

| ID | Register finding | Requirement type | Conclusion | Evidence | Proposed severity | Proposed tier |
|---|---|---|---|---|---|---|
| R01 | No Art. 6 basis or Art. 9 condition | **S** (Arts 6 and 9); **P** to choose them; **G** (ICO four criteria) | **Upheld.** Processing health data without both is unlawful. The register's correction ("written advice") goes beyond the statute: the law requires a documented basis and condition, and advice is a strong professional recommendation | STATUTE Art. 9(2): "the processing is based on Article 6(1) and…" | Critical (unchanged) | **A-L** |
| R02 | Withdrawal, anonymisation, key and deadline arrangements are incoherent | **S** if consent or explicit consent is used (Art. 7(3)); **G** (pseudonymised data is personal data) | **Upheld, conditional on R01.** If neither consent nor explicit consent is relied on, Art. 7(3) does not apply to the data-protection basis. Participation-consent withdrawal is then an ethics matter (F) | STATUTE Art. 7(3); GUIDANCE | Critical (unchanged) | **A-L** |
| R03 | No controller | **S** (Art. 13(1)(a)) | **Upheld** | STATUTE | Critical (unchanged) | **A-L** |
| R04 | Retention periods not set | **S** (Art. 13(2)(a): period "or… the criteria") | **Upheld**, but stating *criteria* satisfies the Article. Exact periods are not required. **The same correction as R02** (one data-lifecycle section) | STATUTE | Major | **A-L** (counted with R02 as one correction) |
| R05 | Screening data not covered | **S** (Arts 6, 9 and 13 apply to screening) | **Upheld.** Distinct data flow | DOC Recruitment §6 | Major | **A-L** |
| R06 | Mental capacity | **S** (MCA ss. 30–33), with interpretation needing **P** | **Partially upheld; the register's wording was too categorical.** See §3 | §3 | Major | **A-L** (exclusion rule); **P** for Scotland and Northern Ireland |
| R07 | Ethics route undecided | **F**; **S** only in specific situations (NHS-linked recruitment: UNVERIFIED, HRA unreachable; adults lacking capacity: MCA s. 30) | **Not a Tier A blocker.** No statutory requirement for ethics review of private, non-NHS interviews with adults who have capacity was found (UNVERIFIED: not a finding that none exists). The design avoids the NHS route and (after R06) excludes adults lacking capacity, so the statutory triggers are designed out. **Caveat:** if the founder pursues the research (RAS) route, the ICO lists ethics approval as indicative evidence of "scientific method", so R07 interacts with R01. **Agree with the challenge** | DOC Legal R15; GUIDANCE (scientific method criterion) | Major | **B** (the founder may choose to make it A-F) |
| R08 | No DPIA | **S** only if processing is "likely to result in a high risk" (Art. 35(1)); **G** (screening; "best practice") | **Partially upheld.** Whether Art. 35 is triggered is unresolved: one clear WP29 indicator (sensitive data); "vulnerable data subjects" is not established (the register already corrected this). ICO guidance: if no DPIA is done, "document your reasons". So **G** requires at least a documented screening decision. A full DPIA is an **F** safeguard. It is also the cheapest way to close R02, R04, R05 and R16 together | STATUTE Art. 35(1); GUIDANCE | Major | **A-F** (full DPIA); **A-L(G)** for the documented screening decision |
| R09 | Consent types not distinguished | **S** if consent is a lawful basis: Art. 7(2) requires the request to be "clearly distinguishable from the other matters"; **G** (ICO: research consent ≠ GDPR consent) | **Upheld, conditional on R01.** If consent is not the basis, the form still needs to avoid implying it is (Art. 13 transparency, INFERENCE) | STATUTE Art. 7(2) | Major | **A-L** |
| R10 | Processors and transfers | **S** (Art. 28 contracts; transfer rules), **only if** processors are used | **Conditionally upheld.** An English-only pre-test run by the founder or controller's own staff with no transcription service may involve no processor. Interpreters, translators or cloud tools trigger it | DOC Legal R8, R13 | Major | **A-L if the pre-test uses processors; otherwise B** |
| R11 | Pre-test data handling | **S** (same obligations) | **Duplicate.** This is the scope of R01–R05 (all processing, including the pre-test), not a separate correction | — | — | **Merge into R01, R04 and R05** (remove as a separate blocker) |
| R12 | Disclosure accuracy | **F** and ethics (honesty, informed consent); **S** only indirectly (Art. 13 purposes) | **Upheld, but reframed.** See §4 | §4 | Major | **A-F** |
| R13 | Safeguarding contact | **F** (no statutory duty identified; Legal R17 UNVERIFIED) | **Upheld as a recommended founder safeguard.** It is already listed as an open action in Legal §6, so it is not a newly found defect | DOC Legal §6 | Major | **A-F** |
| R14 | Interviewer undecided | Operational necessity | **Downgrade.** Someone must run the pre-test, so this cannot remain open in practice; but it is a decision, not a defect. It is already in Protocol §2 | DOC Protocol §2 | **Minor** | **A-F** |
| R15 | Access budget for BSL and deafblind participants | **F** | **Partially agree with the challenge.** An English-only pre-test is a legitimate alternative, so the budget is not a pre-test blocker. **Against the challenge:** an English-only pre-test does not validate the BSL opening question. Protocol §3.2 already requires the BSL version to be tested separately. So the budget question moves to **before BSL interviews** and does not disappear. The pre-test language decision itself is an A-P item | DOC Protocol §3.2 | Major | **B** (budget); **A-P** (pre-test languages decided) |
| R16 | Third-party redaction | **S** principle (Art. 5(1)(c) minimisation; text not re-read this round, UNVERIFIED); the procedure is **F** | **Move.** A think-aloud pre-test of one question may not produce verbatim third-party narratives. It is a DPIA and transcription item for the main study | DOC | Minor | **B** |
| R17 | Regulator name and fee | Fee: **S**. Name: **D** | **Agree with the challenge.** It does not block contact. The statute requires the charge to be paid "within the first 21 days of each charge period", and the first period begins "on the date on which the person becomes a data controller". So the fee is due within 21 days of starting processing, not before contact. The name change ("Information Commission", from 30.9.2026) is a documentation correction | STATUTE SI 2018/480 reg. 2(2) and the charge-period definition | Minor | **C** (with a diary note: pay within 21 days of first processing) |
| R18 | Recording Arts 84B and 84C | **D** | **Agree with the challenge.** An informational item cannot be Tier A. Relevant only if the RAS route is chosen under R01 | STATUTE | Informational | **C** |

---

## 3. R06 (mental capacity) in detail

### What the statute says (STATUTE, read this round)

| Section | Content |
|---|---|
| **s. 30(1)** | "Intrusive research carried out on, or in relation to, a person who lacks capacity to consent to it is unlawful unless it is carried out" as part of an approved project, and in accordance with ss. 32–33 |
| **s. 30(2)** | Research is intrusive "if it is of a kind that would be unlawful if it was carried out (a) on or in relation to a person who had capacity to consent to it, but (b) without his consent" |
| **s. 31(2)** | Approval requires the research to be "connected with (a) an impairing condition affecting P, or (b) its treatment". s. 31(3) defines an impairing condition as one affecting "the mind or brain" |
| **s. 31(4)–(7)** | Further conditions: research of comparable effectiveness cannot be done with people who have capacity; benefit or knowledge tests; negligible risk; ss. 32–33 arrangements |
| **s. 32** | The researcher must identify and consult a carer, or a nominated person, about whether P should take part, and must not involve P, or must withdraw P, on their advice |
| **s. 33** | Nothing may be done to which P appears to object; "the interests of the person must be assumed to outweigh those of science and society"; withdrawal "without delay" |
| **s. 1(2)–(3)** | Capacity is presumed. A person is "not to be treated as unable to make a decision unless all practicable steps to help him to do so have been taken without success" |
| **s. 3(1)(d), s. 3(2)** | Inability includes inability "to communicate his decision (whether by talking, **using sign language** or any other means)". A person is not unable to understand if they can understand "an explanation… given… in a way that is appropriate to his circumstances (using simple language, visual aids or any other means)" |

### What the statutory Code says

Para 11.6 describes intrusive research as research where, "if a person taking part had capacity, the researcher would need to get their consent to involve them". It notes the Act "can cover more than just medical and social care research", and para 11.18 refers to "research related to observations or interviews".

### Is this interview study "intrusive"?

**Not settled from the text alone (INFERENCE).**

- s. 30(2) turns on whether involving a capable person **without consent** would be **unlawful**. Recording and processing a person's health information for a study without consent could be unlawful under data-protection law if consent is the relied-on basis or condition. Under a different basis it might not be.
- Conducting an interview with someone who has not agreed is not obviously unlawful in itself.
- The Code's paraphrase ("would need to get their consent to involve them") reads more broadly and points towards interview studies being covered.
- **Most likely reading (INFERENCE, moderate confidence):** a consent-based interview study involving health information is intrusive in the Code's sense. **ADVICE** is needed for a definitive answer.

### Is the exclusion legally necessary or a conservative project decision?

- **If the study is intrusive,** involving adults who lack capacity is unlawful unless the project is approved. Approval requires a connection with an impairing condition of the **mind or brain** (s. 31(2)–(3)). A study of hearing-related information barriers is very unlikely to meet that (INFERENCE, high confidence). So exclusion would be **legally necessary** in England and Wales.
- **If it is not intrusive,** exclusion is a **conservative project decision**, justified by ethics: participants cannot meaningfully agree.
- **Either way, the recommended rule is the same:** do not involve adults who lack capacity to consent.
- The register's "cannot lawfully take part" is correct only on the intrusive reading. It should be restated conditionally.

### A risk the register missed: the capacity rule itself could discriminate against deaf people

ss. 1(3), 3(1)(d) and 3(2) make communication support part of the test: sign language and "visual aids or any other means". A routine "capacity-assessment procedure" (the register's R06 correction) risks treating communication barriers as incapacity.

**Correct design (INFERENCE grounded in STATUTE):**

1. Presume capacity.
2. Provide information in the participant's language and format.
3. Only if, **after** that support, a person evidently cannot understand, retain, weigh or communicate a decision about taking part, do not proceed.
4. No routine assessment of everyone.

This is consistent with Recruitment §5 ("handled supportively, with an accessible process and adjustments first"). That wording is **already partly right**. What is missing is the explicit end-point: not proceeding if capacity is still lacking after support.

### Scotland and Northern Ireland: what advice is needed

| Jurisdiction | What was read | What remains for ADVICE |
|---|---|---|
| **Scotland** | AWI (Scotland) 2000 s. 51(1): "No surgical, medical, nursing, dental or **psychological** research shall be carried out on any adult who is incapable…" unless conditions are met, including Ethics Committee approval (s. 51(3)(c)) | Whether experience interviews count as "psychological research". Whether the same exclusion rule suffices |
| **Northern Ireland** | Mental Capacity Act (NI) 2016 s. 132: the same "intrusive research… unlawful unless" structure (age 16 or over) | The approval criteria (s. 134 not read) and commencement status. Whether NI residents are in scope (eligibility says "UK residence", an owner decision) |

**Proposed revision to R06:**

- Severity: Major (unchanged).
- Tier: A-L for the exclusion rule.
- Assessment: **partially confirmed**. Exclusion is very probably legally necessary in England and Wales, and is advisable everywhere. The capacity procedure must be presumption-based and communication-supported.
- Verification test: the recruitment and consent texts contain (a) the presumption, (b) communication support in the participant's language, and (c) the not-proceeding end-point; the adviser confirms the position for Scotland and NI or the study is restricted to England and Wales.
- Approval owners: legal adviser (law), plus a person with expertise in deaf communication or supported decision-making (procedure). Previously the owner was "adviser (ethics or legal)".

---

## 4. R12 (existing technology disclosure) in detail

### The facts, separated

| Item | What the evidence shows | Source |
|---|---|---|
| **MONIQ's development status** | No MONIQ product, prototype or software exists. The 2026-12-03 architecture proposal says: "Nothing is implemented; no MONIQ repository exists yet". The hearing-integration research says: "Nothing built, bought or tested" | DOC (scratchpad Phase 0 documents, **not** in the handover package) |
| **Prior MONIQ concepts** | The early Phase 0 documents describe a definite concept: "MONIQ: environmental awareness and communication for deaf and hard-of-hearing users"; "Audio first" (alarms, horns, sirens, someone calling the user, speech); hearing-aid integration via LE Audio "implemented **on the glasses themselves**"; a parallel "MONIQ Vision" track | DOC (same) |
| **Second Sight** | A separate project: "a cautious object-awareness prototype for macOS" using a camera, an object-detection model and spoken announcements. The README does **not** state its target users. The MONIQ audit describes it as for "blind and low-vision users". `main` has no hearing, deaf or MONIQ content | REPO README; DOC (MONIQ audit, AI-authored) |
| **Relationship** | The MONIQ architecture proposal says MONIQ "never edits Second Sight" but "consumes Second Sight components only through pinned versions and adapters". **That is a proposal, not an implementation** | DOC |
| **Intellectual property** | Unknown. No patents, filings or IP assignments are recorded anywhere I can see | **UNVERIFIED; founder must state** |

### Reassessment

- **"Nothing has been built" (Protocol A1)** is **literally accurate for MONIQ**. The register's framing ("accuracy… unconfirmed") overstated the problem.
- **The register's suggested wording was also flawed.** It described Second Sight as "a prototype for blind and partially sighted people". That relied on an AI-authored document; the README does not say so. It needs founder confirmation.
- **The real issues are:**
  1. **G3 ("We genuinely haven't decided").** It is true only if the founder has genuinely set aside the earlier glasses-based, audio-first concept as a default. The protocol itself makes this conditional ("only while it is true"). Only the founder can confirm it.
  2. **Completeness of the commercial-interest disclosure.** Participants are told there is a commercial interest, but not that the person leading the study has prior concepts and a related prototype. This is a judgement about informed consent: ethics, not statute.
  3. **A neutrality trade-off.** Naming "smart glasses" or "sound awareness" in the information sheet would prime exactly what the protocol works to avoid (Protocol §2 avoids "glasses", "device" and "technology" before Part E). Honest disclosure and neutrality pull in opposite directions.

### Proposed disclosure wording (for founder and ethics-reviewer approval)

Every bracket is a fact only the founder can confirm.

> *"MONIQ is at the research stage. No MONIQ product, prototype or software has been built. The person leading MONIQ [has had early ideas for a wearable device, which are on hold while this research is done / has no fixed idea of what, if anything, should be built]. The research may show that no product is needed, and that would be a useful result. Separately, [they have built an early camera-based prototype called Second Sight for a different purpose. It is not part of this study.] [Some of its technology could be reused in future.] MONIQ is a commercial project, and [name] has a financial interest in it."*

**Neutrality handling:**

- Use this general wording in the information sheet and at A1.
- Give specifics (e.g. the earlier glasses concept) **on request**, or in a debrief **after** Part F.
- Record in the expectation memo that this was done.
- The founder and ethics reviewer decide whether deferring the specifics is acceptable.

**Proposed revision to R12:**

- Severity: Major (unchanged).
- Tier: **A-F**.
- Assessment: **partially confirmed** (the issue is completeness and G3 truthfulness, not falsity of A1).
- Verification test: a founder-signed fact list (MONIQ status, prior concepts, Second Sight's purpose, any IP, any intended reuse), checked line by line against A1, G3 and the invitation.
- Approval owners: founder (facts); ethics reviewer, if appointed (adequacy).

---

## 5. R22 and Part 5 (research scope) in detail

### Does the current research object exclude the listed experiences?

"Current research object" means Protocol §2: "missing something that mattered"; IQ1: "situations involving inaccessible information"; O-A: "missed something… or found out about it later".

| Experience | Where the current protocol can capture it | Assessment |
|---|---|---|
| Inaccessible information | B1, B2, IQ1, IQ5, C1 | **Core**: fully in scope |
| Being misunderstood (expressive) | Not elicited by O-A or C1 ("missed something"). Could appear only incidentally in a B2 story, or in G1 | **Largely excluded** |
| Inability to participate | Partly, where taking part fails because information was missed (e.g. group conversation). Participation itself is not elicited | **Partly excluded** |
| Communication fatigue | Not asked anywhere. D2 ("so used to dealing with") or G1 might surface it | **Largely excluded** |
| Social exclusion | Partly, through missed social information. Attitudes and exclusion by others are not asked, **although the framework has a P6 "Social and attitudinal" family**: a framework–protocol mismatch the register did not record | **Largely excluded** (new consistency issue NI-4) |
| Dependence on other people | D4 asks explicitly | **In scope** (secondary module) |
| Loss of independence | D1 (avoidance) and D4 partly; not explicit | **Partly in scope** |

### Trade-offs

| Option | Advantages | Disadvantages |
|---|---|---|
| **1. Keep the current scope (receiving information)** | Focused; fits the critical-incident method (discrete events); incidents are comparable; manageable length and coding; matches the founder's earlier "scope drift" decision | IQ1 ("which situations cost them most") becomes a comparison **within** information problems only. A "first problem" chosen from that set may not be the most important unmet need. It aligns with the memo's own hypothesis, so confirmation risk is higher |
| **2. Broad neutral scope ("anything hard about everyday life with hearing loss")** | Least prior framing; most able to surface unexpected needs | Unbounded; well-established psychosocial findings would be re-collected; incidents become diffuse and hard to code; longer interviews (already tight); weak link to any intervention decision |
| **3. Bounded middle option (communication and information barriers, three named facets)** | Covers receiving information, being understood, and taking part, all still incident-based; adds one short chronic-burden item (effort or fatigue, dependence) in Part D; keeps the critical-incident method | Longer interview; codebook must handle three facets (interacts with R23); the opening question must be redesigned and pre-tested; it moves away from the founder's earlier decision |

**Conclusion (INFERENCE):**

- The register's R22 is **upheld as Major**. The current object does largely exclude three or four of the seven listed experiences.
- **The register was right not to recommend option 2.** It should not have implied that broadening is the default either.
- This is a **founder decision with methodologist input**. Option 1 is defensible **if** every output states that the study compares information-reception problems only, and cannot say whether they are the most important unmet needs.

**Tier correction:** the register put R22 in Tier B, but its own dependency plan required the scope decision **before** the pre-test, because the opening question embodies the scope. Proposed tier: **A-P**.

### Part 5 (neutrality challenge) reassessed

| Part 5 claim | Reassessment |
|---|---|
| "Scope" pressure | Upheld (above) |
| "Evidence circularity" | Upheld as INFERENCE. The mechanism (literature corroboration rule plus survey availability) is documented; its effect size is unknown |
| "Recruitment overlap" | Upheld as a risk, not a finding |
| "Legacy hypothesis" (B3) | Upheld. B3 is prompted-coded and placed after the open account, which limits but does not remove the effect |
| "Language equity" | Upheld |
| "Authorship… prior concepts known to that system" | Upheld, and **sharpened**: the earlier concept documents (glasses-based, audio-first) are **not in the handover package**. An independent reviewer of the seven documents cannot see the prior concept whose influence they are meant to judge (new issue NI-5) |
| "Most point the same way" | **Partly overstated.** Recruitment overlap and language equity bias *who* is heard, not *which problem*. Scope, circularity and B3 all favour information-reception and notification problems |

---

## 6. Internal consistency of the register

### 6.1 Tier classification errors

| ID | Register tier | Problem | Proposed |
|---|---|---|---|
| R17, R18 | A | They cannot block contact (§2) | C |
| R11 | A | Duplicate of the R01–R05 scope | Merge |
| R07, R15 (budget), R16 | A | Not pre-contact requirements (§2) | B |
| R10 | A | Conditional on processors | A-L if processors are used, else B |
| R21 ("hear"), R22 (scope) | B | The register's own plan (Part 4, step 6) requires them **before** the pre-test, contradicting their tier | A-P |
| R45 (null or institutional outcomes) | C | Part 5 says the founder "should decide in advance that they are acceptable results". A decision "in advance" belongs before the main interviews | Split: the founder's acceptance decision → **B** (with the R31 and R37 pre-registration); the institutional evidence plan → C |
| R42 (log update) | B | An audit-trail tidy-up that does not affect validity | C |
| R41 (in-person safety) | B | It would block the pre-test only if the pre-test is held in person | B (A-F if the pre-test is in person) |

### 6.2 Duplicates, and one correction counted as several blockers

| Group | Register IDs | One correction |
|---|---|---|
| Data lifecycle | R02, R04, R11 | A single lifecycle section: collection, pseudonymisation, key, contact list, anonymisation, deletion, retention criteria, withdrawal |
| DPIA contents | R08, R16, R40, (R41) | DPIA sections |
| Recall and frequency | R28 (recall-period part), R29 | One recall-design change |
| Capacity | R06, R34 | One recruitment and consent rule |
| Opening question | R20, R21 | One protocol B1 and §3.1 edit (they remain distinct findings) |
| Codebook structure | R23, R27 | R27 depends on R23. Fix together |

### 6.3 Items already tracked in the source documents

These are **open actions already recorded** by the package, not newly discovered defects. They remain valid gates, but the register should label them "already tracked":

| Register ID | Already tracked in |
|---|---|
| R03 | Legal R1 |
| R04 | Legal R7 |
| R07 | Legal R15 |
| R08 | Legal R11 ("Recommend doing one") |
| R10 | Legal R8, R13 |
| R13 | Legal §6 |
| R14 | Protocol §2 |
| R15 | Log U14; Recruitment §7 |
| R26 | Log U2 |
| R32 | Log U3 |
| R35 | Log U15; Framework status |
| R36 | Log U13 |
| R58 | The memo already contains it |

**Genuinely new in the register:** R05, R06, R11, R12, R13 (as a gate), R19, R20, R24, R44, R45, plus all of the register's re-assessments.

### 6.4 Verification tests that do not demonstrate closure

| ID | Register test | Problem | Better test |
|---|---|---|---|
| R01 | "Written advice on file; Legal document names one basis" | It shows documentation, not adequacy | The adviser's opinion expressly addresses: the Art. 6 basis, the Art. 9 condition, the RAS four criteria (if RAS is relied on), withdrawal, and the pre-test and screening. The Legal document quotes the conclusions |
| R12 | Founder approval of text | No fact check | A signed fact list compared line by line (§4) |
| R23 | "A pilot… disagreements are reviewed" | No closure criterion | The methodologist confirms in writing that each decision category is defined on one dimension, and that pilot multi-assignments are explained by the rules |
| R26, R28, R30 | "Pre-test paraphrases… / pre-test timing log" | **The cognitive pre-test (Protocol §3.2) tests only the opening question.** B3, the frequency items and the full-interview timing are not in it | A **pilot run of the full interview guide** (new issue NI-1) |
| R33 | "A coverage matrix shows routes for each group" | It shows a plan, not reach | Pre-data: the plan. Post-recruitment: the coverage matrix against the plan, reported with gaps |
| R06 | "Recruitment §5 states the exclusion and the assessment steps" | It would accept a routine assessment that could discriminate | See the §3 test |

### 6.5 Approval owners

| ID | Register owner | Problem | Proposed |
|---|---|---|---|
| R06 | "Adviser (ethics or legal)" | Capacity law needs a **legal** adviser; the procedure needs communication expertise | Legal adviser, plus a supported-decision-making or Deaf communication specialist |
| R07 | "Founder; adviser" | A data-protection adviser is not a research-ethics adviser | Founder; research-ethics adviser (if appointed) |
| R16 | "Founder; methodologist" | Redaction is a data-protection control | Founder (controller); data-protection adviser |
| R19 | Includes a "Deaf adviser" | This person does not exist until R36 is decided | Add a dependency: R36 before R19 |
| R35 | "Founder" | The founder commissions the review, but does not approve its adequacy | Founder commissions; the independent methodologist delivers |
| R47–R56 | Founder | Acceptable for document edits, but the evidence re-wording should be re-checked by the independent reviewer (R35) | Founder approves; R35 reviewer checks |

---

## 7. New issues discovered

| ID | Finding | Source and evidence | Type | Severity | Tier |
|---|---|---|---|---|---|
| **NI-1** | No full pilot interview is planned. The cognitive pre-test covers only the opening question, yet the register relies on "pre-test" evidence for B3, frequency items and timing | DOC Protocol §3.2 ("Think-aloud… *what is this question asking?*"); register R26, R28 and R30 tests | Methodological | Major | B (before the main interviews; needs its own authorisation and the same Tier A conditions) |
| **NI-2** | The register omits the Art. 30 record of processing, a confirmed statutory duty | STATUTE Art. 30(5) exceptions do not apply to special-category data; DOC Legal L5, R10: "To prepare" | S | Major | **A-L** |
| **NI-3** | The capacity procedure proposed in R06 could itself exclude deaf people by confusing communication barriers with incapacity | STATUTE MCA s. 1(3), s. 3(1)(d), s. 3(2) | S and ethics | Major | A-L (part of the R06 correction) |
| **NI-4** | The framework's P6 "Social and attitudinal" family has no corresponding protocol question | DOC Framework §1.1 P6; Protocol B–G | Consistency | Minor | B (resolve with R22 and R23) |
| **NI-5** | The prior concept documents (glasses-based, audio-first MONIQ; Second Sight component reuse) are not in the handover package, so an independent reviewer cannot assess their influence | DOC scratchpad: `MONIQ-INTEGRATION-ARCHITECTURE.md`, `MONIQ-HEARING-INTEGRATION-RESEARCH.md` | Independence | Major | B (before R35). The founder decides whether to share the documents or a summary |
| **NI-6** | The register's Tier A definition mixed legal, founder, design and documentation items, inflating the blocker count | Register header and Part 2 | Register quality | Minor | — (addressed by this addendum) |
| **NI-7** | The register's R12 suggested wording asserted Second Sight's target users from an AI-authored source | REPO README is silent on target users | Register quality | Minor | — (A-F wording to be founder-confirmed) |
| **NI-8** | The MCA Code consulted is the 2007 version; whether a revised Code is in force is unverified | STATUTORY CODE | Verification gap | Informational | — |
| **NI-9** | The register's R12 said A1 "Nothing has been built" was unconfirmed. For MONIQ it is accurate (no MONIQ implementation exists) | DOC architecture proposal | Register correction | Informational | — |

---

## 8. Revised counts (if the founder adopts this addendum)

### 8.1 Findings by tier

| | Register | Proposed | Change |
|---|---|---|---|
| **A-L** (legal prerequisite) | — | R01, R02, R03, R04, R05, R06, R09, NI-2, NI-3; R10 if the pre-test uses processors; R08's documented screening decision | 9 findings (+R10 conditional) |
| **A-F** (founder-imposed pre-contact safeguard) | — | R08 (full DPIA), R12, R13, R14; R41 if the pre-test is in person | 4 findings |
| **A-P** (pre-test design) | — | R21, R22, and R15's pre-test language decision | 2 findings, plus one decision |
| **Tier A total** | **18** | **15** (9 A-L + 4 A-F + 2 A-P). Of these, **9 are legal prerequisites**; the 4 A-F items block only if the founder adopts them | −3 |
| **Tier B** | 24 | Register IDs: 24 − R21 − R22 − R42 + R07, R15 (budget), R16, R45 (decision part) = 25; plus new NI-1, NI-4, NI-5 = **28 findings**. Counting the merged pairs (R28/R29; R40 in R08) once gives **26 corrections**. Add R10 if the pre-test uses no processors | +4 findings |
| **Tier C** | 21 | 21 + R17 + R18 + R42 = **24** (R45 is split, with its evidence-plan part staying here) | +3 |
| Removed as duplicate | — | R11 (and the merges above) | — |

### 8.2 Distinct corrections that block any participant contact

Counted as corrections, not findings:

1. Art. 6 basis and Art. 9 condition (R01, R09).
2. Data-lifecycle section (R02, R04, R11).
3. Controller (R03).
4. Screening data flow (R05).
5. Capacity rule (R06, NI-3, R34).
6. Art. 30 record (NI-2).
7. DPIA screening, or a full DPIA (R08).
8. Disclosure (R12).
9. Safeguarding contact (R13).
10. Interviewer (R14).
11. Opening-question wording (R21).
12. Scope decision (R22).

That is **12 distinct corrections**, of which **6 are legal prerequisites** (1–6), plus the DPIA screening record under guidance. The register's **18 Tier A items** overstated the work.

### 8.3 Severity changes proposed

| ID | Change |
|---|---|
| R14 | Major → Minor |
| R18 | Stays Informational, moves to C |
| R11 | Removed (duplicate) |

All other severities are unchanged. The **new issues** add 4 Major (NI-1, NI-2, NI-3, NI-5), 3 Minor (NI-4, NI-6, NI-7) and 2 Informational (NI-8, NI-9). R45 is counted once, although it is split across Tiers B and C. NI-6 to NI-9 are about the register itself and carry no tier. Net totals if adopted, with R11 removed and the new issues added:

| Severity | Count |
|---|---|
| Critical | 3 |
| Major | 27 − 1 (R14) − 1 (R11) + 4 = **29** |
| Minor | 25 + 1 (R14) + 1 (NI-4) + 2 (NI-6, NI-7) = **29** |
| Informational | 8 + 2 (NI-8, NI-9) = **10** |
| **Total** | **71** findings (63 − 1 + 9) |

The *blocking* workload falls (12 distinct pre-contact corrections). The *total* number of findings rises, because new issues were found.

---

## 9. Corrected dependency order

| Step | Action | Route | Depends on |
|---|---|---|---|
| 0 | Founder accepts, amends or rejects the register **and** this addendum | Founder | — |
| 1 | **Founder facts and decisions:** controller (R03); interviewer (R14); fact list for disclosure (MONIQ status, prior concepts, Second Sight's purpose, IP, intended reuse) (R12); safeguarding contact (R13); pre-test languages (R15a); whether to seek an ethics opinion (R07, informs R01 if RAS is considered); whether jurisdictions beyond England and Wales are in scope (R06) | Founder | 0 |
| 2 | **Scope decision** (R22) and the **opening-question wording** (R21, NI-4 noted) | Founder + methodologist | 1 |
| 3 | **Qualified legal and data-protection advice:** R01 (incl. RAS four criteria and the ethics interplay); data lifecycle (R02, R04, R11); screening (R05); capacity in England and Wales, plus Scotland and NI if in scope (R06, NI-3); consent structure (R09); processors if the pre-test uses them (R10) | Adviser | 1 (controller, processing description, jurisdictions) |
| 4 | **Documents:** Art. 30 record (NI-2); DPIA screening or full DPIA (R08); Legal and consent and notice texts; Recruitment §5 capacity wording; Protocol A1, G3 and invitation disclosure; pre-test plan with the problem-type coverage check | Founder (D) + adviser review | 2, 3 |
| 5 | **Gate: cognitive pre-test** (founder authorisation; not authorised here) | Founder | 4 |
| 6 | Pre-test | — | 5 |
| 7 | **Methodologist redesign** (Tier B): R19 (after R36), R20, R23–R33, NI-4; plan a **full pilot interview** (NI-1); a BSL pre-test if BSL interviews are planned (R15) | Methodologist → D | 6 |
| 8 | **Gate: pilot interview** (founder authorisation; same legal conditions; processors if used, R10) | Founder | 7 |
| 9 | Pilot. Closes the R26, R28 and R30 tests | — | 8 |
| 10 | **Independent human review** (R35), given the prior concept documents or a summary (NI-5); pre-study expectation memo (R37); founder's advance acceptance of null or institutional outcomes (R45 decision part); DPIA update (R16, R40, R41); freeze (dated, hashed) | Methodologist + founder | 9 |
| 11 | **Gate: main interviews** | Founder | 10 |
| Parallel | Tier C documentation corrections, including R17 and R18; R44 desk follow-up if authorised; **pay the fee within 21 days of first processing** (R17, statutory) | Founder | 0 |

---

## 10. Decisions that must stay with the founder or qualified humans

| Decision | Owner |
|---|---|
| Accept or reject the tier restructuring (A-L, A-F, A-P) and each reclassification | Founder |
| Controller entity; interviewer; safeguarding contact; pre-test languages; access budget; jurisdictions | Founder |
| The facts for disclosure (prior concepts, intended reuse of Second Sight, IP) and whether specifics are deferred to the debrief | Founder (facts); ethics reviewer (adequacy) |
| Study scope: option 1, 2 or 3 (§5) | Founder, with independent methodologist input |
| Whether to adopt the A-F safeguards (full DPIA, safeguarding gate) | Founder |
| Whether to seek an ethics opinion | Founder |
| Whether to share the prior concept documents with the independent reviewer | Founder |
| Advance acceptance of null or institutional outcomes | Founder |
| Art. 6 basis; Art. 9 condition; whether the RAS route is available | Qualified data-protection adviser |
| Whether interviews are "intrusive" under MCA s. 30; the Scotland s. 51 and NI s. 132–134 positions | Qualified legal adviser |
| Withdrawal and anonymisation design; processor roles; transfers | Qualified data-protection adviser |
| Codebook structure; pilot design; adequacy of the corrected package | Independent methodologist |
| Authorisation of the pre-test, pilot and interviews | Founder only |

---

## 11. Summary of where the challenge was right, and where it was not

| Investigation point | Verdict on the challenge |
|---|---|
| R17 and R18 not Tier A | **Agree.** R18 is informational. R17's fee is a timed statutory duty (within 21 days of first processing), not a pre-contact gate |
| R15 English-only alternative | **Partly agree.** It removes the budget as a *pre-test* blocker, but does not remove BSL validation. The cost moves to before BSL interviews |
| R07 ethics route | **Agree** it is not a statutory pre-contact requirement on the verified evidence (HRA unverified). **But** it interacts with R01 if the research route is pursued |
| R08 DPIA | **Partly agree.** A full DPIA is not shown to be mandatory. A documented screening decision is expected by ICO guidance, and a full DPIA is the efficient way to close several real legal gaps |
| R06 capacity | **The register was too categorical.** The exclusion is very probably legally necessary in England and Wales (if interviews are intrusive, which the Code's wording supports), and advisable everywhere. **New:** the capacity procedure must not penalise communication barriers |
| R12 disclosure | **The register misframed it.** A1 is literally accurate for MONIQ. The real issues are the truthfulness of G3, the completeness of the commercial-interest disclosure, and a neutrality trade-off. The register's own suggested wording contained an unverified assertion |
| R22 scope | **Upheld**, but as a founder decision among three options, not an implied expansion. Moved to A-P |
| Internal consistency | **Several real defects in the register:** tier mismatches with its own plan; duplicates; items already tracked; tests relying on a pre-test that does not test those items; ownership mismatches |

**Readiness verdict (unchanged): REVISE.**

- Participant research of any kind remains blocked until the **A-L** items are closed, plus any **A-F** items the founder adopts and the **A-P** items.
- If qualified advice for R01, R02 and R06 cannot be obtained, the status becomes **PAUSE**.

*This addendum was written by the same AI system as the documents, the review and the register. Agreement or disagreement with ChatGPT's points is my assessment on the evidence cited, not an independent adjudication.*

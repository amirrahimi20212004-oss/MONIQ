# MONIQ Phase 0.9: definitive adversarial issue register

| Item | Value |
|---|---|
| Date | 2026-12-06 |
| Source documents | The seven files in `MONIQ/research/phase-0/` at commit `f47c97d8939046bb7e20685a5e4485c8a3630889` (branch `moniq/research-document-handover`), all read in full. They are identical by SHA-256 to the handover copies |
| Also reassessed | `MONIQ-PHASE-0.9-ADVERSARIAL-REVIEW.md` (the previous review, scratchpad copy) |
| Author | The same AI system that wrote the seven documents **and** the previous review. **Not independent. Not human validation.** |
| Status | For founder review. **No correction may start until this register is accepted.** Nothing was edited, committed or sent to anyone |

## Evidence labels used in this register

| Label | Meaning |
|---|---|
| **PRIMARY** | Read this round in a primary source: legislation text on legislation.gov.uk, or the research report PDF itself (page or section given) |
| **ICO-GUIDANCE** | Read this round on ico.org.uk. This is regulatory guidance, not law |
| **DOC** | The quoted text of a MONIQ document. It shows what the document says, not that it is true |
| **INFERENCE** | This reviewer's judgement |
| **UNVERIFIED** | Not checked, or could not be checked |
| **ADVICE** | Can only be settled by a qualified professional |

**Primary sources consulted this round** (all accessed 2026-12-06):

- **legislation.gov.uk:**
  - UK GDPR Arts 6, 7, 9, 13, 28, 30, 35, 84A–84D and 89;
  - DPA 2018 s. 3 and Sch. 1 Part 1 (paras 1–4);
  - Mental Capacity Act 2005 ss. 30–31;
  - Adults with Incapacity (Scotland) Act 2000 s. 51;
  - SI 2018/480 reg. 2.
- **ICO:**
  - the research, archiving and statistics (RAS) guidance pages: overview; scientific research; requirements and safeguards; principles, lawful basis and consent;
  - DPIA screening guidance and the list of processing likely to be high-risk;
  - legitimate interests;
  - special-category conditions;
  - valid consent.
- **Research reports** (local copies made in the earlier verification round): RNID *Clear Signals* report text; RNID and SignHealth *Still Ignored* text.

**Could not be checked:** the Health Research Authority (hra.nhs.uk and hra-decisiontools.org.uk were refused by this environment's network policy). Every HRA-related point below is UNVERIFIED.

## Assessment and severity scales

**Assessment:**

| Term | Meaning |
|---|---|
| Confirmed | Directly supported by the documents or by verified evidence |
| Partially confirmed | The problem exists, but its explanation or severity needs correcting |
| Disputed | The evidence does not adequately support it |
| Incorrect | An error in the previous review |
| Unresolved | Needs information or qualified advice |

**Severity:**

| Term | Meaning |
|---|---|
| Critical | Participant research would be unlawful, or its core output invalid, if this is not fixed |
| Major | Materially weakens validity, fairness or lawfulness |
| Minor | Limited effect |
| Informational | No correction required |

**Tiers:**

| Tier | Meaning |
|---|---|
| **Tier A** | Blocks **any** participant contact, including the cognitive pre-test |
| **Tier B** | Blocks the main interviews (in practice, before the framework is frozen and before the first interview) |
| **Tier C** | Improvement. Does not block participant research, and can wait |

---

## Part 1. Reassessment of the previous review

Mapping from the previous finding ID to its new assessment and register ID (R##).

| Previous | Previous severity | New assessment | New severity and tier | Reason | Register |
|---|---|---|---|---|---|
| C1 withdrawal deadline | Critical | **Partially confirmed** | Critical, A | The contradiction is real. Pseudonymised data is personal data (ICO-GUIDANCE: "Pseudonymous information is still personal information"). **But** "unlawful as designed" was overstated: the Art. 6 basis and Art. 9 condition are not yet chosen, and Legal R5 already contemplates a cut-off *after anonymisation*. The problem is that the anonymisation point, method and key handling are undefined | R02 |
| C2 RAS route "probably unavailable" | Critical | **Partially confirmed / Unresolved** | Critical, A | The ICO exclusion ("The only uncertainty is commercial…") is guidance, not law. Interviews about which problems deaf people face may involve genuine knowledge uncertainty, not only market demand. The Legal document **already** calls the route "doubtful" and requires ADVICE, so "under-states" was overstated. What remains: the basis is unresolved, and the ICO four-criteria test was not applied | R01 |
| C3 opening question | Critical | **Split.** The literal "hear" breach is confirmed but **minor**. The frame bias is **partially confirmed**, and its severity drops to Major | Minor B; Major B | "Missing something that mattered" is the study's **declared object** (Protocol §2), and the founder rejected a broader wording as "scope drift" (Revision log §3). So this is a scope decision, not a hidden bias. My earlier claim that the pre-test "cannot catch this" was **partly incorrect**: the §3.2 decision rule does test whether a candidate "consistently cue[s] one channel". It does **not** test problem-type coverage | R21, R22 |
| C4 families mix dimensions | Critical | **Confirmed** | **Major**, B | Interview data collection does not depend on the codebook, so Critical overstated it. It still blocks because the framework must be "frozen… before the first interview" | R23 |
| M1 94% vs 77% "more severe" | Major | **Partially confirmed** | Minor, C | The RNID report itself says "The impact is particularly severe for: BSL users" (PRIMARY). It also reports BSL users being "often or always unable to access information" at between two fifths and half, across modes. So "more severe" has author-interpretation support, but the memo cites the wrong measure (the "at least some of the time" prevalence). My statement that the 77% "includes" BSL users is INFERENCE: the report says "Overall… whereas for BSL users specifically", which is consistent with the subgroup being included, but this is not stated |
| M2 healthcare subgroup "not supported" | Major | **Incorrect in substance** | Minor, C | *Still Ignored* Table 10 has sign-language and communication-support-professional columns, and the text says these groups "report experiencing significantly more barriers" (PRIMARY). The only defect is that the memo gives no figures. Whether "significantly" means a statistical test is UNVERIFIED | R48 |
| M3 "best-verified, highest-consequence" | Major | **Confirmed** | Major, C | The wording is in the document. The effect on direction is INFERENCE | R43 |
| M4 personal-product caveat | Major | **Largely incorrect** | Informational, C | Memo §6 already says: "Much of it is institutional failure, where non-technical fixes… compete with any personal device", and "This memo does not establish demand…" | R58 |
| M5 recall window | Major | **Partially confirmed** | Minor, B | My correction "ask F1 across all incidents" was **unnecessary**: F1 already says "Of everything you've told me about". Part C has no recall window, so rare events can be recalled there. What remains: rare, serious events enter mainly as *prompted* incidents | R29 |
| M6 interview timing | Major | **Partially confirmed / Unresolved** | Minor, B | The parts sum to 49–56 minutes, inside the stated "45–60 min", and the protocol already permits splitting and lists this as §7 Q3. Realism is an empirical question for the pre-test | R30 |
| M7 B3 card | Major | **Partially confirmed** | Major, B | "Social proof the study does not have" was partly incorrect: published studies did report interest in speaker identification (McDonnell 2021; Findlater 2019, both VERIFIED earlier). But "tell **us**" implies MONIQ's own data, which does not yet exist. Option imbalance is confirmed. This is already logged as U2 | R26 |
| M8 setting sweep | Major | **Partially confirmed** | Minor, B | "Emergencies" **is** a framework setting (§1.2), so that part of my claim was wrong. "Alarms" and "by phone or online" still mix dimensions | R27 |
| M9 / X4 frequency contradiction | Major | **Incorrect** (the contradiction) | Minor, B (residual) | "Participant's own bins" (Framework §1.3) most plausibly means bins *chosen by the participant*, consistent with §3 "Never inferred" and with the protocol's fixed bins. What remains: vague quantifiers, and recall periods that differ between parts | R28 |
| M10 severity "plausible harm" | Major | **Confirmed** | Major, B | — | R25 |
| M11 decision framework | Major | **Partially confirmed** | Major, B | "No disconfirmation criteria" was **incorrect**: §6 has an "Evidence that argues against it" column. It is populated for classes 1 and 7 only; classes 2, 5, 6 and 8 show "—" there; class 3 and class 4 entries are not disconfirming evidence. The corroboration advantage for classes is confirmed | R31 |
| M12 cause attribution | Major | **Partially confirmed** | Minor, C | The framework already labels cause as L3 interpretation and class 7 as INFERENCE requiring feasibility work | R46 |
| M13 coverage "present" | Major | **Confirmed** | Major, B | — | R32 |
| M14 consent types | Major | **Partially confirmed** | Major, A | The Legal document does not conflate the consent types explicitly; it fails to distinguish them. The ICO distinction is ICO-GUIDANCE (RAS pages) | R09 |
| M15 third parties | Major | **Partially confirmed** | Minor, A | A procedural fix (redaction at transcription) suffices | R16 |
| M16 DPIA and retention | Major | **Split.** Retention: **confirmed** (Art. 13(2)(a), PRIMARY). DPIA: **partially confirmed** | Major A; Major A | "Vulnerable data subjects plausibly applies" was **overstated**. Deafness does not of itself make a person vulnerable in the ICO's sense ("circumstances may restrict their ability to freely consent… or to understand its implications"). Treating it as automatic is also a deficit framing. Sensitive data applies; a second indicator is not established | R04, R08 |
| M17 VERIFIED label | Major | **Partially confirmed** | Minor, C | The memo defines the label and states plainly that the verification is not independent | R49 |
| M18 log omissions | Major | **Confirmed** | Minor, B | It is a consequence of other findings | R42 |
| M19 memo framework claim | Major | **Confirmed** | Minor, C | — | R50 |
| m1 / X9 D5 status | Minor | **Disputed** | Informational, C | D5 was the founder's decision: "Interviews and their associated legal, privacy and ethics preparation remain deferred". Listing it as a Phase 0.8 decision is accurate. The wording is merely ambiguous | R59 |
| m2–m7, m9–m13 | Minor | **Confirmed** | Minor or Informational | — | R56, R53, R54, R55, R60, R61, R37, R62, R38, R39, R40 |
| m8 regulator name | Minor (UNVERIFIED) | **Confirmed, now PRIMARY** | Minor, A | SI 2018/480 reg. 2(2) now requires payment "to the Information Commission" (substituted 30.9.2026 by SI 2026/386, commenced by SI 2026/1015) | R17 |
| E1–E6 | — | E1 → R47 (partially confirmed); E2 → R48 (incorrect); E3 and E4 → R43 (confirmed); E5 → R51 (confirmed); E6 → R52 (confirmed) | — | — | — |
| LE8 legitimate interests ≠ Art. 9 | Presented as a correction | **Overstated** | Informational | The Legal document never claimed otherwise. No correction is needed | — |
| LE4 Arts 84B and 84C | — | **Confirmed** | Informational, A | — | R18 |
| Previous §10: "institutional accessibility… **the strongest-supported reading**" | — | **Partially incorrect (self-inconsistent)** | — | That conclusion rests on the same advocacy-survey base the previous review criticised under M3. Institutions are surveyed because advocacy organisations campaign about them. The correct statement: institutional failure is **well evidenced where surveyed**, and how it compares with other areas is unknown | Part 5 |
| Previous §8 risk ratings ("very high", etc.) | — | **Disputed as stated** | — | Unquantified judgements presented as ratings. The underlying exclusion mechanisms are confirmed from document text | R33 |
| Previous M1 arithmetic ("non-BSL near 74%") | — | **Unverified** | — | Depends on the unconfirmed inclusion assumption above | R47 |

**Summary of the previous review's errors:**

- **Incorrect:** M2, M9/X4, the "no disconfirmation criteria" part of M11, and M4 (largely).
- **Overstated:** C1 ("unlawful as designed"), C2 ("probably unavailable", "under-states"), C3 (Critical severity; the pre-test claim), C4 (Critical), M1 (severity), M5 (the F1 correction), M6, M8 (emergencies), the "vulnerable" part of M16, M17 (severity), LE8, and the §10 "strongest-supported" claim.
- **Disputed:** m1, and the §8 rating labels.

---

## Part 2. Definitive issue register

### Tier A: blocks any participant contact, including the cognitive pre-test

| ID | Finding | Source | Evidence | Assessment | Severity | Why it matters | Required correction | Verification test | Approval owner |
|---|---|---|---|---|---|---|---|---|---|
| **R01** | No Art. 6 lawful basis or Art. 9 condition is established. The RAS research route is doubtful and has not been tested against the ICO's four criteria | Legal L3, L4, R2, R3; Log U5, U6 | DOC: "Consent vs legitimate interests… Open"; "Explicit consent appears most practical. The research condition needs public interest…"; L3: "doubtful (INFERENCE), so ADVICE is needed". PRIMARY: Sch. 1 para. 4(c) "is in the public interest"; Art. 9(2)(j) requires processing "carried out in accordance with Article 84B"; Art. 9(2) applies only if "the processing is based on Article 6(1)". ICO-GUIDANCE: four criteria (scientific objective, method, uncertainty, transferability); exclusionary evidence "The only uncertainty is commercial, such as market demand"; "commercial and charity organisations are more likely to use legitimate interests" (for RAS) | Unresolved (partially confirmed) | **Critical** | Without a basis and a condition, processing health data is unlawful. The choice also determines consent wording, withdrawal (R02) and transparency (R04) | Obtain written ADVICE choosing (a) the Art. 6 basis and (b) the Art. 9 condition, with reasons, including an explicit four-criteria analysis if RAS is considered. Then rewrite Legal L3, L4, R2 and R3 to record the decision and its reasoning | Written advice on file; the Legal document names one basis and one condition, with the reasoning cited | Qualified data-protection adviser; founder accepts |
| **R02** | Withdrawal, anonymisation, key file and retention arrangements are mutually undefined. A "withdrawal deadline" sits alongside pseudonymised retention | Legal §3, §4, R5; Protocol A2, G2; Framework §2 L0 | DOC: "Withdrawal deadline"; "Practical withdrawal cut-off after anonymisation"; "Incident narratives… Pseudonymised"; "Name and contact details… Encrypted key file; deleted at the stated date"; consent items "Contact for a findings summary" and "Future contact (optional)". PRIMARY: Art. 7(3) "withdraw… at any time". ICO-GUIDANCE: "Pseudonymous information is still personal information"; on withdrawal: "stop processing… or anonymise it" | Partially confirmed | **Critical** | If explicit consent is the Art. 9 condition, a deadline that falls while the key exists is incompatible with Art. 7(3). Keeping contact details for findings or future contact may keep data linkable indefinitely | (1) Define the anonymisation event: what is removed, when, and destruction of the linkage key. (2) Separate the contact list (for findings and future contact) from the linkage key. (3) Make any "deadline" coincide with real anonymisation, or remove it, depending on R01. (4) State it identically in Legal §3–§4 and Protocol A2 and G2 | A side-by-side check of Legal §3–§4, Protocol A2 and G2, and the consent form shows one consistent rule; the adviser confirms it fits the R01 basis | Adviser; founder |
| **R03** | No controller is identified | Legal R1 | DOC: "Founder as an individual or a company; joint-controller risk… Open" | Confirmed | **Critical** | PRIMARY: Art. 13(1)(a) requires "the identity and the contact details of the controller" at collection. Nothing can be issued to participants without it | The founder decides the controlling entity. The adviser assesses joint-controller risk with any partner organisation | The Legal document and the privacy notice name the controller | Founder; adviser |
| **R04** | No retention periods are set | Legal R7, §3 | DOC: "Retention: owner decision with advice"; R7 "Open" | Confirmed | Major | PRIMARY: Art. 13(2)(a) requires "the period… or… the criteria" **at the time of collection** | Set periods (or criteria) for each data type in Legal §3 | Every row of Legal §3 has a period; the privacy notice states them | Founder; adviser |
| **R05** | Screening data is not covered. The selection rule needs priority-group information (hearing status, BSL use, disability, living alone, technology use) from respondents **before** consent to participate, including from people who are not selected | Recruitment §6; Legal §3 | DOC: "Respondents are accepted in order of response, **except** where a priority group is uncovered"; log fields "responses; eligibility; selection reason; declines". Legal §3 has no row for screening or non-selected respondents | Confirmed (new) | Major | Special-category data processed at screening without a stated basis, notice or retention | Add a screening data flow: minimal questions, basis, notice at the point of screening, and deletion for people not selected | Legal §3 has a screening row; the screening form contains only the fields the selection rule needs | Adviser; founder |
| **R06** | The approach to mental capacity is unclear. Adults who may lack capacity are not clearly excluded | Recruitment §2, §5; Legal R15 | DOC: "Consent capacity: handled supportively, with an accessible process and adjustments first"; priority group "Additional needs (learning disability, cognitive…)"; R15: "No legal requirement identified". PRIMARY: MCA 2005 s. 30(1): intrusive research on a person lacking capacity "is unlawful unless" approved by the appropriate body; s. 31(2): the research "must be connected with" an impairing condition of mind or brain. AWI (Scotland) 2000 s. 51 sets separate rules for certain research categories | Confirmed (new) | Major | INFERENCE: MONIQ's research is unlikely to meet s. 31(2). So people lacking capacity to consent cannot lawfully take part in England and Wales without approval, which this project probably could not obtain. Whether s. 51 applies to interviews in Scotland is UNVERIFIED | Add a capacity procedure: a supported-decision-making step, then exclusion if capacity is lacking. Correct R15. ADVICE for Scotland (and Northern Ireland, if UK-wide) | Recruitment §5 states the exclusion and the assessment steps; R15 cites the MCA | Adviser (ethics or legal); founder |
| **R07** | The ethics review route is undecided. HRA requirements are unverified | Legal R15; Recruitment §3 | DOC: "Whether to seek an external ethics opinion (good practice): owner decision"; "NHS recruitment would bring Health Research Authority requirements (UNVERIFIED)". ICO-GUIDANCE lists "has approval from an ethics committee" as indicative evidence of scientific method | Unresolved | Major | It affects participant protection, the legal route (R01) and credibility. The HRA could not be reached this round | The founder decides on an external ethics opinion. If the NHS is ever involved, check HRA requirements directly (UNVERIFIED now) | A written decision with its rationale; HRA guidance read and cited if relevant | Founder; adviser |
| **R08** | No DPIA has been done. Whether one is mandatory is unresolved | Legal L6, R11 | DOC: "Recommend doing one". PRIMARY: Art. 35(1). ICO-GUIDANCE: "In most cases, a combination of two of these factors indicates the need for a DPIA"; "sensitive data" applies; "in some cases you may need to do a DPIA if only one factor is present – and it is good practice to do so" | Partially confirmed | Major | It is the vehicle for R02, R10, R16, R17 and the safety items. It must exist before processing to be useful | Complete a DPIA before any processing, including the pre-test. Document the screening decision | Signed DPIA on file, dated before first contact | Founder (controller); adviser reviews |
| **R09** | Research-participation consent and UK GDPR consent are not distinguished | Legal §4; Protocol A2 | DOC: one list of "Consent items (separate ticks)". ICO-GUIDANCE: "these types of consent are both distinct from consent as a UK GDPR lawful basis… Don't confuse"; explicit consent "should be separate from any other consents" | Partially confirmed | Major | The legal role of each tick is unclear. A withdrawal of participation could be confused with withdrawal of a lawful basis, or the other way round | After R01, label each item by its function: participation (ethics), lawful basis (if consent), Art. 9 explicit consent (if used), recording, quotations, contact | The consent form shows labelled sections; the adviser signs off | Adviser |
| **R10** | Processor status, contracts, recording, transcription and transfers are all unresolved | Legal R8, R13 | DOC: "Processors (coder 2, interpreters, transcribers) need a written contract under Art. 28 (UNVERIFIED this round)"; "Whether cloud transcription is acceptable; international transfers… Open". PRIMARY: Art. 13(1)(f) refers to the "regulations under Article 45A" transfer regime | Unresolved | Major | Interpreters and coder 2 handle special-category data. The BSL pre-test needs translators | Determine each role (processor or controller), put contracts in place, and choose tools with known data location | A role table and executed contracts before first contact | Adviser; founder |
| **R11** | The pre-test's data handling is not addressed | Protocol §3.2; Legal (absent) | DOC: "Pre-test data is not used as study data" | Confirmed (new) | Major | Pre-test think-aloud data is still personal data. It may include health and incident details. The pre-test is the **first** participant contact | Extend R01–R10 explicitly to the pre-test (basis, notice, retention, deletion) | Legal and DPIA documents name the pre-test as a processing activity | Adviser; founder |
| **R12** | The accuracy of the participant disclosure is unconfirmed. The founder's repository contains Second Sight, a wearable-camera object-awareness prototype with spoken announcements, and earlier MONIQ work included integration-architecture documents | Protocol A1, G3; Recruitment §4 | DOC: "Nothing has been built"; "We genuinely haven't decided… This may be said only while it is true"; invitation must state "that nothing has been built". PRIMARY (repository README): "Second Sight is a cautious object-awareness prototype for macOS" | Unresolved (new) | Major | Participants must not be misled about the founder's existing product work or prior concept. That would undermine honest disclosure, informed consent and the neutrality claim | The founder decides what accurately describes existing work (e.g. "the founder has built a prototype for blind and partially sighted people; nothing has been built for deaf people"). Disclose any prior concept the founder still favours | Revised A1, G3 and invitation text, approved by the founder and ideally by the ethics reviewer (R07) | Founder; ethics reviewer |
| **R13** | No safeguarding escalation contact is named | Legal §6 | DOC: "A named escalation contact must be decided (owner)" | Confirmed (new) | Major | Disclosures of risk are possible (alarms, living alone, distress). Safety procedures are a precondition of contact | Name the contact; write a one-page procedure | Procedure exists with a named person before first contact | Founder |
| **R14** | The interviewer has not been decided (founder or someone else) | Protocol §2, A1 | DOC: "A non-founder interviewer is preferred (owner decision)"; "[I / the person leading it]" | Confirmed | Major | It affects bias, disclosure wording, training and processor or contract status (R10) | Decide who interviews (including for the pre-test); train them on §5 | Named interviewer; A1 wording fixed | Founder |
| **R15** | The access budget for BSL and deafblind participants is not set, but the pre-test itself requires translation and back-translation | Protocol §3.2, §6; Recruitment §7; Log U14 | DOC: "The question is translated by a qualified translator and back-translated independently"; "Interpreter and communication-support costs: cost estimates need fresh quotes" | Confirmed | Major | Without a budget, BSL and deafblind people are excluded in practice. If the pre-test proceeds without BSL, the opening question is fixed without testing in BSL | Set a budget, or decide explicitly that the pre-test is English-only and record the limitation | A budget decision recorded; the pre-test plan matches it | Founder |
| **R16** | Third-party information: "roles only" cannot be guaranteed in verbatim records, and D4 draws out third parties | Legal §3; Framework L0; Protocol B2, D4 | DOC: "third parties as roles only"; L0 "Verbatim… transcript"; D4 "Do you rely on anyone else…?" | Partially confirmed | Minor | Third parties' personal data, possibly health data, ends up in records | Redaction rule applied at transcription, before coder 2 sees anything; an interviewer prompt to use roles; covered in the DPIA | A redaction step appears in the data-flow description; test transcripts show no third-party names | Founder; methodologist |
| **R17** | The regulator's name and fee route are out of date | Legal L7, R12 | PRIMARY: SI 2018/480 reg. 2(2) "pay a charge to the [Information Commission]", substituted 30.9.2026 | Confirmed | Minor | Registration and the fee are owed to the renamed body. Whether the £52 amount or the exemptions changed was **not** re-checked (UNVERIFIED) | Update the names; re-check the fee amount and self-assessment on the regulator's site | Legal L7 cites the current regulation text and amount, with an access date | Founder |
| **R18** | The content of Arts 84B and 84C is now verified, and Art. 89 is omitted | Legal R3; Log U5 | PRIMARY: 84B(1)(a)–(c), 84B(2); 84C(2) "substantial damage or substantial distress"; 84C(3) "measures or decisions"; 84C(4) data-minimisation measures "such as… pseudonymisation"; Art. 89 "omitted (5.2.2026)" | Confirmed | Informational | Feeds R01 | Record in Legal R3 and close the relevant part of U5 | Legal R3 cites the 84B and 84C text | Founder |

### Tier B: blocks the main interviews (fix after or alongside the pre-test, before the framework is frozen and the first interview held)

| ID | Finding | Source | Evidence | Assessment | Severity | Why it matters | Required correction | Verification test | Approval owner |
|---|---|---|---|---|---|---|---|---|---|
| **R19** | BSL data is systematically downgraded. A verbatim record for BSL needs video, but recording is optional; without it, BSL accounts become "participant-verified notes", flagged and reported separately, with "low" confidence for translated material | Framework §2 L0, §3; Legal §3, §4; Protocol §6 | DOC: "a qualified translation of BSL video (with the video retained until checked). Participant-verified notes **only** where no verbatim record exists. These are flagged and reported separately"; "low (… translated with uncertainty)"; consent item "Recording (if any)" | Confirmed (new) | Major | BSL users, the group the evidence says faces the most barriers, would systematically generate lower-confidence data. They could then be down-weighted in decisions | Decide a BSL-specific approach: a consented video for translation, or a Deaf researcher interviewing in BSL with a contemporaneous translated record. State that confidence ratings must not penalise translation done to an agreed standard | Framework and Legal state the BSL record type; a mock BSL case can be coded at medium or high confidence | Methodologist; founder; Deaf adviser |
| **R20** | The adopted script contradicts the candidate status of the opening question. B1 pre-adopts O-A, and the O-B fallback is missing from B1 | Protocol §3.1, B1 | DOC §3.1: "Both are to be pre-tested; **neither is adopted yet**"; "O-B may be used as a second opening probe if O-A produces nothing". B1: "The opening question selected in pre-testing **(O-A)**"; fallbacks are only "last few months" then "none recalled" | Confirmed (new) | Major | It pre-judges the pre-test and leaves the B1 sequence ambiguous | B1 should read "[question selected in pre-test]". Specify the full fallback sequence, including whether O-B is used | B1 has no candidate pre-selected; the fallback order is written out | Methodologist |
| **R21** | O-A uses a word the protocol bans | Protocol §2, §3.1 | DOC §2 avoided words: "hear, listen…"; O-A: "I'd like to **hear** about real times" | Confirmed | Minor | The literal rule was not checked against the script; it is a mild cue to the hearing frame | Replace "hear about" (e.g. "I'd like to know about") and re-check all pre-Part-E wording against the list | A search of interviewer wording before Part E finds no banned word | Methodologist |
| **R22** | The study's scope is "missing information" (receiving information). Expressive communication (being understood), participation, effort, fatigue and attitudes are reachable only through probes and the sweep. The pre-test checks channel cueing, not problem-type coverage | Protocol §1 IQ1, §2, §3.1, §3.2, A1; Log §3 | DOC: "It asks about *missing something that mattered*, which is the study's object"; IQ1 "situations involving inaccessible information"; A1 "miss out on things"; decision rule "does not consistently cue one channel"; Log: "…couldn't take part in the way you wanted…" Rejected: "Scope drift" | Partially confirmed | Major | If the most important unmet need is about being understood or taking part, this frame under-samples it. The memo's leading hypothesis (notifications) fits the frame (INFERENCE) | **Founder decision**, informed by a methodologist: either (a) keep the scope and state the limitation in every output, or (b) broaden the object. In both cases, add a pre-test check recording the **kind** of problem each candidate produces | The decision is recorded; the pre-test protocol includes the coverage check | Founder; methodologist |
| **R23** | Problem families mix channel (P1–P4), setting (P5) and cause (P6), contradicting the framework's own rule. Decisions are taken at family level | Framework §1.1, §1.2, §3, §6 | DOC: P5 sub-codes "P5a healthcare communication; P5b work and education; P5c public services"; §1.2 "Settings (recorded separately, **never used as a problem category**)"; "analysis and decisions use families" | Confirmed | Major | A waiting-room call fits P1d, P2a, P5a and class 6 at once, so family assignment is unstable between coders | Methodologist redesign. One option: crossed dimensions (information gap × channel × setting × attributed cause), with decisions on one declared dimension. Remove P5 as a family | A pilot on mock transcripts: two coders assign the decision dimension, and disagreements are reviewed | Methodologist |
| **R24** | The framework needs solution fields for every incident, but the protocol collects them for only one or two | Framework §1.3 fields 6–7, §6 classes 4–5; Protocol Part E | DOC: the ten "required questions" include 6 "Whether an existing solution addresses it" and 7 "Why solutions are insufficient". Protocol E: "For the one or two incidents the participant rated as mattering most" | Confirmed (new) | Major | Classes 4 and 5 (adequately or poorly addressed) cannot be assessed for most incidents. Structural missing data looks like an "unknown solution" | Either a brief solution question on every incident, or mark fields 6–7 "not asked" and restrict classes 4–5 to incidents with Part E data | The framework and protocol agree; a coding sheet shows the "not asked" code | Methodologist |
| **R25** | The severity rule inflates hypothetical harm | Framework §3 | DOC: "Critical: actual **or plausible** physical harm" | Confirmed | Major | Alarm and emergency incidents can be coded "critical" without any harm, which feeds class 1 "serious consequences" | Code actual and potential harm separately; base severity on actual consequences | Revised §3; pilot agreement on severity reported | Methodologist |
| **R26** | The B3 card leads: false "us" social proof, and options weighted towards MONIQ's original hypotheses | Protocol B3; Log U2 | DOC: "*Some people tell us the hard part can be different things*"; four specific options, three of them the original areas (who, where, whether meant for me) | Partially confirmed | Major | It creates prompted, count-like support for the founder's earlier hypothesis | Remove "Some people tell us". Balance the options with equally specific alternatives, or drop B3 and rely on open IQ5 probes | The reviewer judges the card balanced; pre-test paraphrases show no single-option pull | Methodologist |
| **R27** | The setting sweep mixes in a problem type and a channel, and differs from the framework's settings | Protocol §2, C1; Framework §1.2 | DOC: "organised by **setting**… not by problem type"; C1: "warnings, alarms or emergencies", "dealing with things by phone or online"; framework lists "education", "employment" and "independent living" separately | Partially confirmed | Minor | Inconsistent prompts and categories reduce comparability | Align C1 with §1.2, or justify each difference | A one-to-one mapping table between C1 and §1.2 | Methodologist |
| **R28** | Vague frequency quantifiers, and recall periods that differ between parts | Protocol B1, B2, C1 | DOC: "always / often / sometimes / rarely"; B1 "last few weeks"; C1 has no period | Partially confirmed (the earlier contradiction is withdrawn) | Minor | The problem rate cannot be compared between people or between parts | Use concrete anchors for the problem rate ("the last time you were in that situation…"); state the recall period for each part | Revised wording; pre-test paraphrase check | Methodologist |
| **R29** | Rare, serious events enter mainly as **prompted** incidents | Protocol B1, C1, F1; Framework §3 tags | DOC: B1 "last few weeks", then "last few months" only if nothing; C tags "prompted" | Partially confirmed | Minor | If analysis gives spontaneous incidents more weight, serious rare events are disadvantaged, which conflicts with Framework §6 "Frequency does not erase importance" | Either add an explicit long-window serious-event probe, or state in the analysis plan that the spontaneous/prompted tag must not be used to rank importance | An analysis-plan clause, or a new probe | Methodologist |
| **R30** | Interview length is realistic only on paper, especially for interpreted and text modes | Protocol §4, §7 Q3 | DOC: "about 45–60 min… It may be split across two sessions" | Unresolved | Minor | Truncation would fall on Parts E and F (solutions; prioritisation) | Measure timing in the pre-test; set a split-session default rule by mode | Pre-test timing log; written rule | Methodologist |
| **R31** | Decision framework: corroboration from published evidence favours families that charities have surveyed, and disconfirming evidence is defined only for classes 1 and 7 | Framework §6 | DOC class 1: "corroborated by independent published evidence"; "argues against" column is "—" for classes 2, 5, 6 and 8 | Partially confirmed | Major | Survey availability, not need, could tip classification. That is circular with the memo's hypothesis | Make literature corroboration supporting context only, never a tie-breaker; add disconfirming evidence for every class; pre-register expected and disconfirming patterns before data collection | Revised §6; a dated pre-registration | Methodologist; founder |
| **R32** | "Coverage = present" allows single-person subgroup claims; sample size and designed contrasts are undecided | Recruitment §1; Log U3 | DOC: "each priority group below should be **present**"; "Total sample size is an owner decision" | Confirmed | Major | Statements such as "BSL users said…" could rest on one person | Name two or three designed contrasts; forbid group-level claims without stated support; set a staged sample plan | Recruitment §1 and the analysis plan contain the reporting rule | Founder; methodologist |
| **R33** | Recruitment reach: no offline or non-organisational route; the eligibility rule excludes people who do not identify as deaf or as having hearing loss; no route to people who rejected assistive technology; working-age, younger, ethnic-minority, cochlear-implant and single-sided-loss groups are not considered | Recruitment §2, §3, §5 | DOC: channels are all organisational or online except "Older-people and community services… Requires gatekeeper co-operation"; eligibility "describes themselves as deaf… or having hearing loss" | Confirmed (mechanisms); likelihood is INFERENCE | Major | The sample is likely to mirror the charity-survey population and then look like "independent corroboration" | Add an offline route (e.g. community venues, local notices; options only, no contact). Add a screening item that does not require identity. Address the missing groups or state their absence | A coverage matrix shows routes for each group; eligibility text revised | Founder; methodologist |
| **R34** | A priority group is "excluded by default" | Recruitment §2 vs §1 | DOC: "Additional needs… Excluded by default unless the method is adapted" vs "each priority group should be present" | Confirmed | Minor | Internal contradiction; links to R06 | Reconcile: adapted inclusion within the capacity rules, or a stated exclusion | The text is consistent | Founder |
| **R35** | No independent human review has been done. Every document and every review is AI-authored | Framework status; Log U15 | DOC: "To be reviewed independently and then frozen (dated, hashed) before the first interview"; U15 "all documents were written by the same AI system" | Confirmed | Major | It is the package's own precondition. Same-system blind spots remain | Commission an independent qualitative methodologist (ideally with experience in Deaf research) to review the corrected package | A written review; responses logged | Founder |
| **R36** | Deaf involvement in design and analysis has not been decided | Log U13; Legal §5 | DOC: "recommended (owner decision)" | Confirmed | Major | Validity and trust within BSL communities; translation quality (R19) | Decide before the framework is frozen | Decision recorded; named role if yes | Founder |
| **R37** | Expectation memo only after interviews | Protocol §5 | DOC: "Write a post-interview expectation memo" | Confirmed | Minor | Prior expectations are not recorded before data, so confirmation bias is not traceable | Add a dated pre-study expectation memo, frozen with the framework | The memo exists with a hash | Founder |
| **R38** | Authorship of the mock transcripts is unspecified | Framework §4 | DOC: "Coder 2 trains on mock transcripts written for training" | Confirmed | Minor | Founder- or AI-written mocks carry MONIQ's framing into coder training | Specify neutral authorship or a review step | Named author | Methodologist |
| **R39** | "Systematic disagreement" is undefined | Framework §5 | DOC: "A systematic disagreement on a leading family blocks conclusions" | Confirmed | Minor | The blocking rule cannot be applied consistently | Define it (e.g. disagreement in the same direction across several incidents) | Definition present | Methodologist |
| **R40** | The founder's network is treated as a bias issue only | Recruitment §3 | DOC: "Limit, flag, and run a sensitivity analysis without them" | Confirmed | Minor | It also raises power and confidentiality issues | Add to the DPIA and to the consent considerations | DPIA item exists | Founder |
| **R41** | Safety procedures for in-person interviews are not defined | Protocol §6 | DOC: "In-person option (with safety procedures)" | Confirmed (new) | Minor | Participant and interviewer safety (older people living alone) | Write a lone-working and visit procedure | Procedure on file | Founder |
| **R42** | The revision log does not capture this register's issues | Log §4 | DOC: U1–U15 only | Confirmed | Minor | The audit trail is incomplete | After acceptance, add or close the issues by register ID | Each register ID appears in the log with a disposition | Founder |

### Tier C: improvements that can wait (not blockers for participant research)

| ID | Finding | Source | Evidence | Assessment | Severity | Why it matters | Required correction | Verification test | Approval owner |
|---|---|---|---|---|---|---|---|---|---|
| **R43** | The memo frames the most-surveyed area as "best-verified, highest-consequence" and treats it as supporting its hypothesis | Memo §6, §0 row 10; Search log §2 | DOC: "The best-verified, highest-consequence evidence concerns information delivered only by sound…"; "Now supported by two separate healthcare surveys plus transport findings"; log: "T3 received more queries" | Confirmed | Major | It shapes the founder's and interviewer's expectations, and none of the measures isolates "spoken-only" as the cause | Re-word as "most-surveyed in UK grey literature; no cross-area comparison of consequences is possible"; re-label the support as INFERENCE | Revised §6 and §0 wording | Founder |
| **R44** | Existing solutions are not evaluated: no evaluations found for call systems, health communication, alarms or emergency routes. Mainstream built-in phone features are not reviewed. Retrieved RNID audiology and attitudes reports are not used | Memo §4; Search log row 5 | DOC: "**No evaluation found**"; "UNKNOWN"; log row 5 lists "RNID audiology 2024 (n = 1,204)" and "*It Does Matter* 2024" | Confirmed (new) | Major | The "adequately addressed" class cannot be judged; the risk is building what already exists | A bounded desk follow-up on solution effectiveness and uptake (needs founder authorisation) | A solutions table with evaluated sources or explicit "none found" | Founder |
| **R45** | No evidence plan exists for institution-side interventions; institutional failure is noted but not treated as a possible MONIQ direction with its own evidence needs | Memo §6; Framework §6 "What would justify further investigation" | DOC: "Much of it is institutional failure…"; "a survey designed with an organisation" | Partially confirmed (new) | Major | A personal product may be the wrong intervention, and an institutional route (for organisations as customers) is untested | Add an explicit option and evidence questions for institutional intervention, and for "no product" | The options list includes institutional and null outcomes, with their evidence needs | Founder |
| **R46** | Cause attribution relies on participants' accounts | Protocol IQ6, B2; Framework L3, class 7 | DOC: "How was that information being given out, if you know?"; class 7 "Labelled INFERENCE; requires later feasibility work" | Partially confirmed | Minor | Classes 6–8 are provisional | State the provisional status in outputs | Output template includes it | Methodologist |
| **R47** | The 94% vs 77% comparison is cited as severity | Memo §3 Q2; Recruitment §1 | DOC: "consistently **more severe** for BSL users: 94% vs 77%". PRIMARY (*Clear Signals*): "at least some of the time… for BSL users specifically, this figure is 94%"; "The impact is particularly severe for: BSL users"; BSL users more often report being "often or always unable to access information" | Partially confirmed | Minor | Wrong measure for the word "severe"; whether 77% includes BSL users is not stated (INFERENCE that it does) | Cite the often/always measure for severity; describe 94% vs 77% as prevalence; attribute "severe" to RNID | Revised text cites the pages | Founder |
| **R48** | The healthcare subgroup claim has no figures in the memo | Memo §3 Q2 | DOC: "the healthcare subgroup tables also show this (VERIFIED)". PRIMARY: *Still Ignored* Table 10, with sign-language and communication-support-professional columns; "report experiencing significantly more barriers" | Partially confirmed (the previous review was incorrect) | Minor | A traceability gap only | Cite Table 10 figures and page; note that significance testing is UNVERIFIED | Figures and page present | Founder |
| **R49** | "VERIFIED" means AI-checked fidelity to the source, and the founder spot-check has not been done | Memo labels; Search log header | DOC: "Founder hours used so far: 0" | Partially confirmed | Minor | It can be read as validation | Rename the label, or add "(AI, source-fidelity)". Founder spot-check of the figures the hypothesis rests on | Spot-check record | Founder |
| **R50** | The memo claims to use the framework but uses areas A–K | Memo §1 | DOC: "organised by the neutral framework… §1" | Confirmed | Minor | Misleading cross-reference | Map A–K to the (revised) framework, or remove the claim | Mapping present | Founder |
| **R51** | "Probably general" cognitive load is unsupported | Memo §1 area K | DOC: "Transport, and probably general" | Confirmed | Minor | Generalisation beyond the source | Remove, or label HYPOTHESIS | — | Founder |
| **R52** | "Well documented" overstates self-reported "ever" data | Memo §3 Q3 | DOC: "Consequences are well documented" | Confirmed | Minor | Overstatement | "Reported in self-selected surveys" | — | Founder |
| **R53** | A precise odds ratio comes from an excerpt only | Memo §2.1 | DOC: "OR 1.47 (95% CI 1.31–1.65)… PARTIALLY VERIFIED" | Confirmed | Minor | False precision | Mark the figure UNVERIFIED | — | Founder |
| **R54** | Section heading overstates | Memo §2 | DOC: "Verified evidence by area" | Confirmed | Minor | — | "Evidence by area" | — | Founder |
| **R55** | An inference is unlabelled | Memo §3 Q4 | DOC: "**Yes** where information is delivered only by sound…" | Confirmed | Minor | — | Label INFERENCE | — | Founder |
| **R56** | Search log row 21 is not annotated | Search log §4 row 21 | DOC: "about 2022; > 900 respondents"; "35% of trusts fully compliant" | Confirmed | Minor | Superseded figures left unmarked | Annotate with pointers to V6 and V7 | — | Founder |
| **R57** | The Auracast result is asserted without a citation | Memo §4 | DOC: "Auracast trial positive in a small sample". PRIMARY: *Clear Signals* case study, with participant quotes (e.g. "crystal clear") | Partially confirmed | Informational | Supported, but qualitative and small | Add page; label as participant report | — | Founder |
| **R58** | The memo's personal-product caveat already exists | Memo §6 | See Part 1, M4 | Informational | Informational | — | None (optionally make it explicit) | — | — |
| **R59** | The D5 listing is ambiguous | Search log header | DOC: "(D1…; D2; D3; D5)"; D5 = "Interviews and their associated legal, privacy and ethics preparation remain deferred" | Disputed | Informational | — | Optional: "D5 (interviews deferred)" | — | Founder |
| **R60** | Legal L4 cites DUAA s. 67 only | Legal L4 | ICO-GUIDANCE locates the definition in UK GDPR Art. 4(2)–(3) | Confirmed | Informational | Citation precision | Cite both | — | Founder |
| **R61** | Art. 30(5) has further triggers | Legal L5 | PRIMARY: also "not occasional" or "likely to result in a risk" | Confirmed | Informational | Strengthens the existing conclusion | Optional note | — | — |
| **R62** | "Mode analysed as a variable" | Protocol §6 | DOC | Confirmed | Informational | With a small n, this is descriptive only | State it | — | Methodologist |
| **R63** | Source limitations already disclosed: non-user exclusion in *Clear Signals* (so avoidance is under-captured); unknown Deaf base in the AIS review; weighting unknown (U9); URL path anomaly | Memo §2.2, §2.3 | DOC | Confirmed | Informational | Already disclosed. Keep the caveats visible | None | — | — |

---

## Part 3. Counts

| Severity | Tier A | Tier B | Tier C | Total |
|---|---|---|---|---|
| Critical | 3 | 0 | 0 | **3** |
| Major | 12 | 12 | 3 | **27** |
| Minor | 2 | 12 | 11 | **25** |
| Informational | 1 | 0 | 7 | **8** |
| **Total** | **18** | **24** | **21** | **63** |

**Genuine blockers:** Tier A (18) and Tier B (24). Tier C (21) can wait.

---

## Part 4. Dependency-ordered correction plan

**Route codes:**

| Code | Route |
|---|---|
| **D** | Document amendment that the founder can approve |
| **L** | Needs qualified legal or data-protection advice |
| **M** | Needs independent human methodological judgement |
| **F** | Founder-only decision |

| Step | Contents | Route | Depends on |
|---|---|---|---|
| 0 | Founder reviews and accepts, amends or rejects this register | F | — |
| 1 | Founder decisions with no external input needed: controller entity (R03, provisional); interviewer (R14); disclosure of existing work (R12); safeguarding contact (R13); access budget (R15); Deaf involvement (R36); whether to seek an ethics opinion (R07) | F | 0 |
| 2 | Scope decision on what counts as the study's object (R22), with methodologist input | F + M | 1 |
| 3 | Legal advice: Art. 6 basis and Art. 9 condition (R01); withdrawal, anonymisation and key design (R02); retention (R04); screening (R05); capacity (R06); consent structure (R09); processors and transfers (R10); pre-test (R11); regulator and fee (R17). Ethics route (R07) if an opinion is sought | L | 1 (needs a controller and a description of the processing) |
| 4 | DPIA (R08), incorporating R02, R10, R16, R40 and R41 | D + L review | 3 |
| 5 | Legal and ethics document rewrite; consent and notice texts; Recruitment §5 capacity and eligibility; Protocol A1, A2, G2 and G3 aligned (R02, R03, R04, R05, R06, R09, R12, R18) | D | 3, 4 |
| 6 | **Gate for the pre-test** (founder authorisation needed; not authorised here): Tier A closed. The pre-test plan includes the problem-type coverage check (R22) and timing (R30). R20 and R21 corrected in the pre-test materials | F | 5 |
| 7 | Methodologist work: codebook structure (R23, R24, R25); B3 (R26); sweep and frequency (R27, R28, R29); decision framework (R31); BSL record (R19); recruitment design and reporting rule (R32, R33, R34); coder logistics (R38, R39) | M then D | 2; pre-test results (6) for R20, R22, R30 |
| 8 | Independent review of the corrected package (R35); pre-study expectation memo (R37); log update (R42); freeze (dated, hashed) | M + F | 7 |
| 9 | **Gate for the main interviews** (founder authorisation; not authorised here) | F | 8 |
| Parallel, any time | Tier C memo and log corrections (R43–R63); bounded desk follow-up on solutions (R44) if authorised; institutional-option framing (R45) | D, F | 0 |

**What must not happen:**

- No change to the methodology to make the documents *look* consistent. Each change above is tied to a stated reason.
- Where two documents disagree (R19, R20, R24, R27, R34), the fix is a decision, not a silent edit to one side.

---

## Part 5. Challenge to the research direction

**Is the framework still neutral enough to discover the most important unmet needs? Not yet.** There are six non-neutral pressures, most of which point the same way:

1. **Scope** (R22). The object is "missing information". Being understood, taking part, effort and fatigue, relationships and attitudes are outside the opening frame.
2. **Evidence circularity** (R31, R43). The literature corroboration rule favours healthcare and transport, because charities survey them. The memo's hypothesis already sits there.
3. **Recruitment overlap** (R33). The likely channels are the same organisations whose panels produced those surveys. Interview "corroboration" may not be independent.
4. **Legacy hypothesis** (R26). The B3 card gives the founder's original three areas (who, where, addressed) privileged, prompted airtime.
5. **Language equity** (R19, R15). BSL data risks being lower-confidence or absent, for the very group with the highest reported barriers.
6. **Authorship** (R35). Every document, the previous review and this register come from one AI system. The founder's prior concepts (Second Sight; a smart-glasses direction in earlier MONIQ documents) are known to that system.

**Not assumed:**

- Conversation comprehension, environmental sound awareness, transport announcements, healthcare communication and smart glasses are **all unestablished as MONIQ's first product**.
- The evidence shows that accessibility problems exist, mainly among engaged, self-selected respondents. It does not show which problem matters most within people, how often problems occur, whether existing solutions fail, or whether any person-side product is the right intervention.

**The null outcome must stay live.** Possible legitimate conclusions of Phase 1 include:

- (a) no personal technology product is justified;
- (b) the right intervention is institutional (organisations as customers, or as advocacy targets);
- (c) the most important need lies outside the current frame (R22) and needs a different study.

The decision framework should record these outcomes explicitly (R45). The founder should decide in advance that they are acceptable results, not failures.

**What would be needed before choosing a first problem and intervention** (from the previous review, re-affirmed):

1. Within-person priority with serious consequences, captured spontaneously and on a long recall window.
2. Failure of existing solutions for reasons a new intervention could change.
3. A cause located with evidence beyond participants' attributions.
4. Behavioural (not stated) adoption evidence.
5. Feasibility in real conditions.
6. A known payer.
7. Disconfirming evidence considered.

Phase 1 can contribute only to points 1 and 2, and partly to point 3.

---

## Part 6. What remains unknown (precisely)

| Unknown | Why it cannot be resolved here | Who resolves it |
|---|---|---|
| Whether MONIQ's study meets the ICO four criteria, or the Sch. 1 para. 4 public-interest test | Application to facts; guidance, not law | Adviser |
| Which Art. 6 basis and Art. 9 condition apply | Depends on the above and on the controller | Adviser |
| Whether AWI (Scotland) s. 51 or Northern Ireland capacity law applies to interviews | Category scope ("psychological research") not analysed; NI not checked | Adviser |
| HRA requirements for any NHS-linked recruitment | Site unreachable this round | Founder (read) or adviser |
| The current fee amount and exemptions after the regulator change | Not re-checked | Founder |
| Transfer rules for any cloud tool | Tool not chosen; Art. 45A regime not analysed | Adviser |
| Whether *Clear Signals*' 77% includes BSL respondents, and whether it was weighted | Not stated in the pages read | RNID (contact not authorised) |
| Whether *Still Ignored*'s "significantly" denotes a statistical test | Not determined | Re-read the source |
| Whether O-A or O-B under-samples some kinds of problem | Empirical | Pre-test (once authorised) |

---

## Part 7. Closing summary

**1. Total findings:** **63** register entries.

**2. By severity:**

| Severity | Count |
|---|---|
| Critical | **3** |
| Major | **27** |
| Minor | **25** |
| Informational | **8** |

**3. Previous-review findings that were incorrect or overstated:**

- **Incorrect:**
  - M2 (the source does support the healthcare subgroup claim);
  - M9/X4 (no frequency contradiction);
  - M11's "no disconfirmation criteria" (the framework has an "argues against" column);
  - M4 (largely: the memo already carries the personal-product caveat).
- **Overstated:**
  - C1 ("unlawful as designed");
  - C2 ("probably unavailable"; "under-states");
  - C3 (Critical severity; "pre-test cannot catch this");
  - C4 (Critical severity);
  - M1 (severity; arithmetic presented as fact);
  - M5 (the F1 correction was already met);
  - M6;
  - M8 (emergencies is a framework setting);
  - M16 ("vulnerable data subjects");
  - M17;
  - LE8;
  - §10's "strongest-supported reading";
  - the §8 rating labels.
- **Disputed:** m1/X9 (D5).

**4. Five highest-priority blockers:**

1. **R01:** no established Art. 6 basis or Art. 9 condition; the RAS route is untested against the ICO criteria.
2. **R02:** withdrawal, anonymisation, key-file and retention arrangements are incoherent.
3. **R03:** no controller identified.
4. **R12:** the participant disclosure ("Nothing has been built") is unconfirmed against the founder's existing Second Sight prototype and prior concept.
5. **R22:** the study's scope (missing information) may exclude the most important unmet needs. This is a founder decision before the opening question is pre-tested.

R06 (capacity) and R19 (BSL data equity) are next.

**5. Exact corrections required before any participant research (Tier A, including the pre-test):**

- **Legal and data protection:**
  - R01: written advice fixing the Art. 6 basis and Art. 9 condition;
  - R02: a single coherent withdrawal, anonymisation, key, contact-list and deadline rule across Legal and Protocol;
  - R03: controller named;
  - R04: retention periods set;
  - R05: screening data flow added;
  - R06: capacity procedure and exclusion, with R15 corrected;
  - R07: ethics-route decision recorded;
  - R08: DPIA completed;
  - R09: consent form split by legal function;
  - R10: processor roles and contracts, and tool data location;
  - R11: pre-test covered as a processing activity;
  - R16: redaction rule;
  - R17: regulator and fee updated;
  - R18: Arts 84B and 84C recorded.
- **Founder and operational:**
  - R12: accurate disclosure text;
  - R13: named safeguarding contact and procedure;
  - R14: interviewer decided;
  - R15: access budget, or an explicit English-only pre-test limitation.

For the main interviews, all of Tier B is also required, notably R19, R20, R22, R23, R24, R25, R26, R31, R32, R33, R35 and R36.

**6. Decisions only the founder or qualified humans can make:**

- **Founder:**
  - controller entity (R03);
  - interviewer (R14);
  - disclosure wording about existing work (R12);
  - safeguarding contact (R13);
  - access budget (R15);
  - Deaf involvement (R36);
  - whether to seek an ethics opinion (R07);
  - study scope (R22, with a methodologist);
  - sample size and designed contrasts (R32);
  - acceptance of null or institutional outcomes (R45);
  - authorisation of any desk follow-up (R44);
  - authorisation of the pre-test and interviews (gates 6 and 9).
- **Qualified data-protection or legal adviser:** R01, R02, R04 (with founder), R05, R06, R09, R10, R11; HRA and capacity questions in Scotland and Northern Ireland.
- **Independent methodologist:** R19–R33 design questions, and the independent review before freezing (R35).

**7. Readiness verdict: REVISE.**

- The documents can be corrected once this register is accepted.
- **Participant research of any kind, including the cognitive pre-test, stays blocked** until Tier A is closed.
- The main interviews stay blocked until Tier B is closed and an independent human review is done.
- If qualified advice (R01, R02, R06) cannot be obtained, the correct status becomes **PAUSE**.

*This register was produced by the same AI system that wrote the documents and the previous review. It is not independent, and it does not replace qualified legal advice or independent human methodological review.*

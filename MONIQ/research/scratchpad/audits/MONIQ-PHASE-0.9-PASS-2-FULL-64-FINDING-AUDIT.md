# MONIQ Phase 0.9, Pass 2: full audit of the 64 active findings

| Item | Value |
|---|---|
| Date | 2026-12-06 |
| Status | **Working document, for founder review. Not approved.** Proposes dispositions only; changes no other document |
| Purpose | Test every active finding in the reconciled founder decision register against the published source documents, and search for missing, duplicated, misclassified and mis-scoped findings |
| Source documents | The nine documents in `MONIQ/research/phase-0/` (byte-identical at `6cb574a`, `d2042f3`, `6b028fc` and `c501f76`); `MONIQ/research/scratchpad/MONIQ-PHASE-0.9-RECONCILED-FOUNDER-DECISION-REGISTER.md`; `MONIQ/research/scratchpad/audits/MONIQ-PHASE-0.9-PASS-1-PRETEST-BLOCKER-AUDIT.md` (corrected version) |
| Relevant Git commit | `c501f7647e9a60f4438a0808b59c8fc5f1b8bf64` on `moniq/research-document-handover` |
| Author | An AI system (Claude), the same system that wrote every document audited here. **AI analysis. Not independent human validation. Not legal advice.** |
| MONIQ verdict | **REVISE.** Nothing here authorises invitation, data collection, pre-testing, recruitment or any other research activity |

---

## 1. Executive verdict

**The register's 64 findings are, with few exceptions, real defects in the published documents.** Of the 64:

| Outcome | Count | Findings |
|---|---|---|
| Accept as stated | 30 | Listed in §9.4 |
| Amend (wording, stage, owner or closure test) | 29 | Listed in §9.4 |
| Downgrade severity | 3 | R20 and R43 (Major → Minor); R53 (Minor → Informational) |
| Merge into another finding | 1 | R61 → NI-2 |
| Withdraw (no defect) | 1 | R63 |
| **Total** | **64** | |

The register's 64 also needed several additions, and its treatment of a few items is inconsistent:

1. **Eight findings are missing** (§4). The most important:
   - **M1:** nothing owns the privacy notice itself (UK GDPR Art. 13).
   - **M2:** merging R11 into R01, R04 and R05 lost the non-data parts of the pre-test plan.
   - **M7:** the downloaded source files that support every "VERIFIED" label are kept only in temporary local storage, not in the repository.
2. **The withdrawn and "no action" items are treated inconsistently** (§5). R58 was withdrawn for having no defect, while R61 and R63 were kept as active findings despite having none.
3. **Several closure tests would not prove closure** (§3). Examples:
   - R08 requires a signed DPIA in every case.
   - R13 and R10 are timed "before first contact".
   - R26, R28 and R30 rely on a pre-test that tests only the opening question.
   - R35 has no test of the reviewer's independence.
4. **Several statements in the formal documents present inference or guidance as settled law** (§7.1). Examples: LEGAL R8 and R13 on processor roles; LEGAL L5 and REV on the Art. 30 record.

**Proposed revised count: 70 active findings** (3 critical, 29 major, 32 minor, 6 informational). This is a proposal, not a replacement for the register's count; the arithmetic is in §9.

**Before an English-only cognitive pre-test, 21 findings must be closed** on Pass 2's stage assignments. This remains a conditional checklist, not a fixed number (Pass 1 §2).

---

## 2. Method and sources

### 2.1 Method

1. **Sources fetched.** The nine formal documents were fetched from GitHub and confirmed byte-identical across the four branch commits listed above.
2. **Line-by-line check.** Every finding's cited section was read against its claim. Citations below give the file line at commit `c501f76`.
3. **Register columns.** The register's "Required correction", "Verification test" and "Approval owner" columns (REG Part 2) were extracted and tested for whether they would actually close each finding.
4. **Treatments compared.** The treatments in REG, ADD, the reconciled register (RFDR) and the corrected Pass 1 audit were compared item by item.
5. **Missing findings.** A search for missing findings went through every open item in LEGAL §2 (R1–R17), REV §4 (U1–U15), and every "owner decision" phrase in the formal documents.

### 2.2 Document abbreviations

| Short | Document |
|---|---|
| MEMO | `MONIQ-DESK-SCAN-DECISION-MEMO.md` |
| LOG | `MONIQ-DESK-SCAN-SEARCH-LOG.md` |
| PROT | `MONIQ-INTERVIEW-PROTOCOL-DRAFT.md` |
| LEGAL | `MONIQ-LEGAL-AND-ETHICS-READINESS.md` |
| RECR | `MONIQ-RECRUITMENT-AND-REPRESENTATION-PLAN.md` |
| FRAME | `MONIQ-RESEARCH-CODING-AND-DECISION-FRAMEWORK.md` |
| REV | `MONIQ-REVISION-AND-UNRESOLVED-ISSUES-LOG.md` |
| REG | `MONIQ-PHASE-0.9-DEFINITIVE-ISSUE-REGISTER.md` |
| ADD | `MONIQ-PHASE-0.9-INDEPENDENT-CHALLENGE-ADDENDUM.md` |
| RFDR | Reconciled founder decision register (scratchpad) |
| P1 | Pass 1 pre-test blocker audit (scratchpad, corrected) |

Citation format: `PROT:54` = line 54 of the protocol.

### 2.3 Evidence labels

| Label | Meaning |
|---|---|
| **SOURCE** | What a published document says (with line) |
| **LAW** | Primary legislation read on legislation.gov.uk on 2026-12-06 (P1 §7 lists what was and was not read) |
| **GUIDANCE** | ICO guidance read on 2026-12-06 |
| **AI** | This audit's analysis or inference |
| **OPEN** | Cannot be settled from available material |

### 2.4 Codes used in the tables

| Column | Codes |
|---|---|
| **Exists?** | **Y** = defect confirmed in the source; **P** = partly (the source is partly correct, or the finding overstates); **N** = no defect |
| **Type** | **LEG** legal · **METH** methodological · **ETH** ethical · **OPS** operational · **GOV** governance · **EDIT** editorial |
| **Stage** (first blocked) | **INV** issuing an invitation · **PD** first receipt of personal data · **PT** cognitive pre-test session · **BSL** any BSL-mode activity · **PL** full pilot · **MI** main interviews · **AN** analysis/decision · **DOC** documentation only (recommended before the independent review) |
| **Advice** | **L** qualified legal or data-protection advice · **M** research methodologist · **DA** Deaf/BSL access specialist · **—** none |
| **Disposition** | accept · amend · merge · split · downgrade · upgrade · withdraw · unresolved |

The stage column shows **RFDR → Pass 2**. RFDR's single "ALL" stage is split into INV / PD as in P1 §3. "Severity" shows **RFDR → Pass 2**; "=" means unchanged.

---

## 3. Finding-by-finding audit

### 3.1 Findings that block invitation, data collection or the pre-test (RFDR "ALL", "PT", "PROC")

| ID and finding (REG wording, abridged) | Source | Exists? | Classification / duplication | Severity | Stage | Owner | Would the fix close it? | Missing evidence / assumption | Type | Advice | Disposition |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **R01** No Art. 6 basis or Art. 9 condition; RAS route untested (REG:124) | LEGAL:14–16, :26–27 | Y | Correct. Owns R11's processing-scope part | Critical = | ALL → **PD** (decide before INV) | REG: adviser; founder accepts. **Amend:** the founder decides, as controller, on advice. An adviser cannot choose for the controller | **Partly.** The REG test covers "the Legal document". It must also name the basis for screening and pre-test processing | Whether self-describing as "Deaf" is health data (P1 §6 Q2) | LEG | L | **amend** (owner; test scope) |
| **R02** Withdrawal, anonymisation, key file, deadline undefined (REG:125) | LEGAL:47, :67; PROT:86, :192 | Y | Correct. Shares its correction with R04 | Critical = (conditional) | ALL → **PD** | Founder + adviser: OK | **Partly.** The REG test is a side-by-side text check. It also needs a stated anonymisation test for narratives that can identify people by content (AI) | R01 choice; what "anonymous" means for narratives | LEG / ETH | L | **amend** (separate the statutory part, which exists only if consent is the basis, from the ethical withdrawal rule: P1 R02) |
| **R03** No controller identified (REG:126) | LEGAL:25 | Y | Correct | Critical = | ALL → **INV** | Founder; adviser: OK | **No.** The REG test ("names the controller") does not cover joint control or role allocation (Art. 4(7) "purposes and means"; Art. 26(1); P1 [C1]) | Whether partner organisations "partner on design" (RECR:37) amounts to joint control | LEG | L (limited) | **amend** (test) |
| **R04** No retention periods (REG:127) | LEGAL:31, :47, :57 | Y | Correct | Major = | ALL → **PD** | OK | **Yes**, if "every row" includes screening data from people not selected | Periods are a founder choice | LEG | L (helpful) | **accept** |
| **R05** Screening data not covered (REG:128) | RECR:84, :86; LEGAL:45–53 | Y | Correct. **Its scope depends on design** (P1 R05: three screening designs) | Major = | ALL → **PD** | REG: adviser; founder. **Amend:** founder + methodologist design what to select on; adviser checks | **Yes**, if a pre-test screening design is included | How pre-test participants are selected (PROT:63) is not defined | LEG / METH | L | **amend** (owner; design dependency) |
| **R06** Capacity approach unclear (REG:129) | RECR:78, :24; MCA 2005 s. 30 | Y | Correct. Owns NI-3, NI-8 and the jurisdiction question | Major = | ALL → **PD** (if consent used at screening), else PT | REG: "adviser (ethics or legal)". **Amend:** legal adviser + DA | **No.** REG's test asks for "assessment steps". That risks routine capacity assessment of Deaf participants (contrary to MCA s. 1(2), s. 3(1)(d)), and does not require per-jurisdiction advice | Intrusiveness under s. 30(2) (OPEN); AWI s. 51; MCA (NI) commencement | LEG / ETH | L, DA | **amend** (test; owner) |
| **R07** Ethics route undecided (REG:130) | LEGAL:39; RECR:44 | Y | Correct. RFDR and P1 split it into decision / opinion / statutory route / RAS evidence | Major = | PT → **INV** (decision, as a **project gate chosen by the founder, not law**; P1 [C2]) | Founder: OK | **Yes** for the decision. "HRA guidance read if relevant" cannot be done from this environment | HRA requirements (UNVERIFIED) | ETH / GOV | L (limited) | **amend** (stage basis stated as founder gate) |
| **R08** No DPIA; whether mandatory unresolved (REG:131) | LEGAL:18, :35; Art. 35(1) | Y | **Misclassified in REG**: its fix "Complete a DPIA before any processing" treats a conditional duty as unconditional. ADD's "A-L(G)" mixed guidance with law. RFDR and P1 [C3] are correct | Major = | PT → **PD** | Founder; adviser: OK | **No.** REG's test ("Signed DPIA on file") over-requires. A dated screening record with reasons closes it **if** the screening finds no likely high risk | The high-risk judgement (OPEN) | LEG | L | **amend** (closure test) |
| **R09** Research consent vs GDPR consent not distinguished (REG:132) | LEGAL:59–69; PROT:80–87; ICO RAS page | Y | Correct | Major = | ALL → **PD** | REG: adviser only. **Amend:** add founder approval | **Yes** | R01 | LEG / ETH | L (if consent) | **amend** (owner) |
| **R10** Processors, recording, transcription, transfers (REG:133) | LEGAL:32, :37, :53; PROT:63, :223 | Y | Correct as a finding. **The source itself overstates**: LEGAL:32 "any transcription service is a processor" and LEGAL:37 list coder 2 and interpreters as processors without analysis (P1 R10) | Major = | PROC → **PD** (form, email or video tools), PT | Adviser; founder: OK | **No.** REG's test requires contracts "before first contact" for every party. Contracts are needed before each party first processes data, and not at all for relay services the participant chooses | Which tools are used (OPEN) | LEG | L | **amend** (test; role table) |
| **R12** Disclosure accuracy unconfirmed (REG:135) | PROT:76, :196; RECR:56 | Y | Correct. Owns NI-7 and NI-9. **REG's own suggested wording** ("built a prototype for blind and partially sighted people") **asserts a fact not in the package** | Major = | ALL → **INV** | Founder; ethics reviewer: OK | **Yes**, provided the wording is built from the founder's answers, not from REG's example | Every fact in RFDR FD-2 | ETH | — | **amend** (strike REG's example wording) |
| **R13** No safeguarding contact (REG:136) | LEGAL:86; PROT:216 | Y | **Stage misclassified in RFDR** ("ALL"). Founder safeguard already adopted in the drafts (P1 R13) | Major = | ALL → **PT** | Founder: OK | **Partly.** REG's test is timed "before first contact"; it should be before the first live session | Whether any legal duty exists (LEGAL:41, UNVERIFIED) | ETH / OPS | — | **amend** (stage; test) |
| **R14** Interviewer undecided (REG:137) | PROT:38, :76 | Y | Correct | Minor = (ADD downgrade accepted) | PT = | Founder: OK | **Yes** | — | OPS | — | **accept** |
| **R21** O-A uses a banned word (REG:149) | PROT:40, :54, :95 | Y (literal; P1 R21) | Correct | Minor = | PT = | Methodologist: OK | **Yes** | — | METH | M | **accept** |
| **R22** Scope = missing information (REG:150) | PROT:18, :33, :66 | Y | Correct. A founder decision is required before the pre-test (P1 R22) | Major = | PT = (also affects invitation wording) | Founder + methodologist: OK | **Yes** | — | METH / GOV | M | **accept** |
| **NI-2** Art. 30 record omitted (ADD §7) | LEGAL:17, :34 | Y | **RFDR classified it as unconditional statute.** It is conditional on Art. 30(5) (P1 [C4]). Absorbs R61 | Major = | ALL → **PD** (prudent timing) | Founder + DP: OK | **Yes** | Whether any Art. 30(5) condition is established | LEG | — | **amend** (conditional; absorb R61) |

### 3.2 BSL, pilot and main-interview findings

| ID and finding | Source | Exists? | Classification / duplication | Severity | Stage | Owner | Would the fix close it? | Missing evidence / assumption | Type | Advice | Disposition |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **R15** No access budget, though the pre-test needs translation (REG:138) | PROT:63–65, :222; RECR:97 | Y | Correct. Overlaps R36 and R19 (all BSL); distinct actions | Major = | BSL = | Founder: OK | **Yes** (budget, or a recorded exclusion) | Cost quotes are not authorised (REV:57) | OPS / ETH | — | **accept** |
| **R16** "Roles only" not guaranteed in verbatim records (REG:139) | LEGAL:50; PROT:161 (D4) | Y | Correct | Minor = | MI = (**PT if the pre-test is recorded**) | REG: founder; methodologist. **Amend:** add the DP adviser | **Yes** | Whether the pre-test is recorded | LEG / ETH | L | **amend** (owner; conditional stage) |
| **R19** BSL accounts downgraded (REG:147) | FRAME:55, :75; LEGAL:52 | Y | Correct. Contradicts LEGAL:78 ("Language justice") | Major = | BSL = | Methodologist; founder; Deaf adviser: OK | **Partly.** A mock case proves the rule allows medium confidence, not that real BSL accounts receive it. Add a pilot check | — | METH / ETH | M, DA | **amend** (test) |
| **R20** B1 pre-adopts O-A; no O-B fallback (REG:148) | PROT:50 vs :95, :57 | Y | Correct | Major → **Minor**: a one-line fix, and the pilot would catch it; the consequence is limited because PROT:50 already states the candidate status | PL = | Methodologist: OK | **Yes** | — | METH / EDIT | M | **downgrade** |
| **R23** Families mix channel, setting, cause (REG:151) | FRAME:18–23 vs :28 | Y | Correct. REG's "remove P5" is a **methodological preference**, not a requirement | Major = | MI = | Methodologist: OK | **Partly.** Mock-transcript agreement tests consistency, not validity. Add written methodologist confirmation | — | METH | M | **amend** (label the fix as one option) |
| **R24** Solution fields per incident vs Part E for 1–2 (REG:152) | FRAME:43–44; PROT:165 | Y | Correct | Major = | PL = | Methodologist: OK | **Yes** | — | METH | M | **accept** |
| **R25** Severity inflates plausible harm (REG:153) | FRAME:70 | Y | Correct. "Base severity on actual consequences" is a preference; separate coding of actual and potential harm is the defensible core | Major = | MI = | Methodologist: OK | **Partly.** "Pilot agreement reported" sets no standard; the methodologist should state the criterion | — | METH | M | **amend** (test) |
| **R26** B3 card leads (REG:154) | PROT:117–131; REV:45 | Y | Correct | Major = | PL = | Methodologist: OK | **No.** REG's test relies on "pre-test paraphrases", but the pre-test does not include B3 (PROT:59–66). Must be the pilot (NI-1) | — | METH | M | **amend** (test → pilot) |
| **R27** Sweep mixes setting, channel, problem (REG:155) | PROT:141–150 vs FRAME:30 | Y | Correct. Overlaps R23 (same root) | Minor = | PL = | Methodologist: OK | **Yes** | — | METH | M | **accept** |
| **R28** Vague quantifiers; recall periods differ (REG:156) | PROT:97, :113–114, :137 | Y | Correct. **Add a missed element:** FRAME:41 says frequency uses "Participant's own bins", but PROT:113–114 and FRAME:72 use fixed bins (M9, merged here) | Minor = | PL = | Methodologist: OK | **No.** Its test is a "pre-test paraphrase check", but the pre-test covers only the opening question. Must be the pilot | — | METH | M | **amend** (absorb M9; test → pilot) |
| **R29** Rare serious events mainly prompted (REG:157) | PROT:95–98, :137 | Y | Correct. Owns the recall-period element (RFDR) | Minor = | PL = | Methodologist: OK | **Yes** | — | METH | M | **accept** |
| **R30** Timing realistic only on paper (REG:158) | PROT:72, :235 | Y | Correct | Minor = | MI (measured at PL) = | Methodologist: OK | **No.** REG's fix says "measure timing in the pre-test", which tests one question. Only the pilot can measure it | — | METH / OPS | M | **amend** (fix → pilot) |
| **R31** Corroboration bias; disconfirmation partial (REG:159) | FRAME:104–113 | P | **Slightly misstated.** REG says disconfirming evidence is defined "only for classes 1 and 7". The column has text for classes 1, 2, 3, 4 and 7, but only 1 and 7 contain genuine counter-evidence; 2–4 contain handling rules. Substance holds. Pre-registration is good practice, not mandatory | Major = | MI = | Methodologist; founder: OK | **Yes** | — | METH | M | **amend** (wording) |
| **R32** "Present" coverage; sample undecided (REG:160) | RECR:12–13; REV:46 | Y | Correct (already tracked) | Major = | MI = | Founder; methodologist: OK | **Yes** | Depends on FD-10 | METH / GOV | M | **accept** |
| **R33** Recruitment reach (REG:161) | RECR:17–27, :31–44, :76 | Y | Correct. The mechanisms are SOURCE; the likely effects are AI inference | Major = | MI = | Founder; methodologist: OK | **Yes** | — | METH | M | **accept** |
| **R34** Priority group excluded by default (REG:162) | RECR:24 vs :12 | Y | Correct. Overlaps R06 (capacity) but is distinct (adaptation) | Minor = | MI = | Founder: OK | **Yes** | — | METH / ETH | — | **accept** |
| **R35** No independent human review (REG:163) | FRAME:5; REV:58 | Y | Correct | Major = | MI = (whether it must precede the pilot is OPEN: FRAME:5) | Founder commissions: OK | **No.** "A written review; responses logged" lacks a **declaration of the reviewer's independence and prior exposure**, which FRAME:85 already requires of coder 2 | — | GOV / METH | M | **amend** (test) |
| **R36** Deaf involvement undecided (REG:164) | REV:56; LEGAL:79 | Y | Correct (already tracked) | Major = | BSL = (also MI) | Founder: OK | **Yes** | — | ETH / GOV | DA | **accept** |
| **R37** Expectation memo only after interviews (REG:165) | PROT:215 | Y | Correct. A pre-study memo is **good practice, not mandatory** | Minor = | MI = | Founder: OK | **Yes** | — | METH | — | **accept** |
| **R38** Mock-transcript authorship unspecified (REG:166) | FRAME:84 | Y | Correct | Minor = | AN = | Methodologist: OK | **Partly.** "Named author" should be "an author not exposed to the founder's hypotheses" | — | METH | M | **amend** (test) |
| **R39** "Systematic disagreement" undefined (REG:167) | FRAME:96 | Y | Correct | Minor = | MI = | Methodologist: OK | **Yes** | — | METH | M | **accept** |
| **R40** Founder network treated as bias only (REG:168) | RECR:43 | Y | Correct. Overlaps the direct-invitation question (M5) | Minor = | MI = (PT if the founder's network is used for the pre-test) | Founder: OK | **Partly.** "DPIA item exists" fails if no DPIA is required (R08). Use the DPIA **or** the screening record | — | ETH / LEG | — | **amend** (test) |
| **R41** In-person safety undefined (REG:169) | PROT:227 | Y | Correct. **Conditional** on in-person sessions | Minor = | MI = (first in-person activity) | Founder: OK | **Yes** | Whether any session is in person | OPS | — | **accept** |
| **R45** No institutional or null-outcome evidence plan (REG:178) | MEMO:196; FRAME:111, :122–124 | P | **Partly overstated.** MEMO:196 already names institutional failure and FRAME class 6 exists. What is missing is a stated evidence plan and advance acceptance of null outcomes | Major = | Decision: MI; plan: AN = | Founder: OK | **Yes** | FD-11 | GOV / METH | — | **accept** (as one finding with two closure steps; no split) |
| **NI-1** No full pilot (ADD §7) | PROT:59–66 | Y | Correct. Becomes a stage of its own | Major = | PL = | Methodologist → founder: OK | **Yes**, if the pilot plan states its data status | Whether pilot data are study data (OPEN) | METH | M | **accept** |
| **NI-4** P6 has no protocol question (ADD §7) | FRAME:23; PROT:156–173 | P | **Slightly overstated.** E4 (PROT:172) prompts "how it looks to others" as an adoption barrier, and D4 covers dependence. There is no **direct** question on others' behaviour or attitudes | Minor = | PL = | Methodologist: OK | **Yes** | — | METH | M | **amend** (wording) |
| **NI-5** Prior concept documents not in package (ADD §7) | ADD §4 sources | Y | Correct | Major = | MI (before R35) = | Founder: OK | **Yes** | — | GOV | — | **accept** |

### 3.3 Analysis-stage and documentation findings

| ID and finding | Source | Exists? | Classification / duplication | Severity | Stage | Owner | Would the fix close it? | Type | Advice | Disposition |
|---|---|---|---|---|---|---|---|---|---|---|
| **R17** Regulator name and fee route out of date (REG:140) | LEGAL:19 | Y | Correct. A **timed statutory duty** (fee within 21 days of first processing), not a gate | Minor = | DOC = | Founder: OK | **Yes**; fee amount after 30.9.2026 needs re-checking | LEG / EDIT | — | **accept** |
| **R18** Arts 84B/84C now verified (REG:141) | LEGAL:27 ("Art. 84B content UNVERIFIED"); REV:48 | Y (editorial) | Correct: the defect is that LEGAL still says UNVERIFIED | Info = | DOC = | Founder: OK | **Yes** | EDIT | — | **accept** |
| **R42** Revision log not updated (REG:170) | REV §4 | Y | Correct | Minor = | DOC = | Founder: OK | **Yes** | GOV | — | **accept** |
| **R43** "Best-verified, highest-consequence" framing (REG:176) | MEMO:196 | Y | Correct as wording. MEMO:194 labels the recommendation INFERENCE and MEMO:199 calls the hypothesis "Not a build recommendation" | Major → **Minor**: editorial overstatement; does not affect fieldwork design, which PROT §2 makes neutral | DOC = | Founder: OK | **Yes** | EDIT | — | **downgrade** |
| **R44** Existing solutions not evaluated (REG:177) | MEMO:172–181; LOG:69 | Y | Correct | Major = | AN = | Founder: OK | **Yes** | METH | — | **accept** |
| **R46** Cause attribution from participants' accounts (REG:179) | FRAME:58; PROT:23 | Y | Correct | Minor = | AN = | Methodologist: OK | **Yes** | METH | M | **accept** |
| **R47** 94% vs 77% cited as severity (REG:180) | MEMO:158; MEMO:117 | Y | Correct | Minor = | DOC = | Founder: OK | **Yes** | EDIT | — | **accept** |
| **R48** Healthcare subgroup without figures (REG:181) | MEMO:158 | Y | Correct | Minor = | DOC = | Founder: OK | **Yes** | EDIT | — | **accept** |
| **R49** "VERIFIED" = AI-checked; no founder spot-check (REG:182) | MEMO:13; LOG:13 | Y | Correct. Overlaps M7: a spot-check needs the source files | Minor = | DOC = | Founder: OK (a human check) | **Yes** | GOV | — | **accept** |
| **R50** Memo claims framework, uses A–K (REG:183) | MEMO:47 vs :51–61 | Y | Correct | Minor = | DOC = | Founder: OK | **Yes** | EDIT | — | **accept** |
| **R51** "Probably general" unsupported (REG:184) | MEMO:61 | Y | Correct | Minor = | DOC = | Founder: OK | REG gives no test. **Amend:** a diff shows the label or removal | EDIT | — | **amend** (test) |
| **R52** "Well documented" overstates (REG:185) | MEMO:160 | Y | Correct | Minor = | DOC = | Founder: OK | No test. As for R51 | EDIT | — | **amend** (test) |
| **R53** Odds ratio from excerpt (REG:186) | MEMO:75 | P | **Largely already disclosed.** MEMO:75 labels the row PARTIALLY VERIFIED, which MEMO:14 defines as "some elements confirmed; others unresolved" | Minor → **Info** | DOC = | Founder: OK | No test | EDIT | — | **downgrade** |
| **R54** Heading overstates (REG:187) | MEMO:67 | Y | Correct (the section contains PARTIALLY VERIFIED and UNVERIFIED rows, e.g. MEMO:138–149) | Minor = | DOC = | Founder: OK | No test. As for R51 | EDIT | — | **amend** (test) |
| **R55** Unlabelled inference (REG:188) | MEMO:162 | Y | Correct (MEMO:163 is labelled; :162 is not) | Minor = | DOC = | Founder: OK | No test. As for R51 | EDIT | — | **amend** (test) |
| **R56** Log row 21 not annotated (REG:189) | LOG:85; LOG:3–5 (only row 13 annotated) | Y | Correct | Minor = | DOC = | Founder: OK | No test. As for R51 | EDIT | — | **amend** (test) |
| **R57** Auracast uncited (REG:190) | MEMO:178 vs :124 | P | **Partly.** MEMO:124 cites the appendix as VERIFIED; only the §4 table restatement (MEMO:178) lacks a pointer | Info = | DOC = | Founder: OK | **Yes** | EDIT | — | **accept** |
| **R60** L4 cites DUAA s. 67 only (REG:193) | LEGAL:16 | Y | Correct | Info = | DOC = | Founder: OK | **Yes** | EDIT | — | **accept** |
| **R61** Art. 30(5) has further triggers (REG:194) | LEGAL:17 | Y | **Not a free-standing informational item.** LEGAL L5 rests its "high confidence" conclusion on special categories alone, while LEGAL:13 says health-data status needs ADVICE. The other Art. 30(5) triggers are what keep the record requirement robust (P1 [C4]). It belongs with NI-2 | Info → merged | DOC → (NI-2) | — | — | LEG | — | **merge** into NI-2 |
| **R62** Mode analysed as a variable (REG:195) | PROT:229; RECR:88 | Y | Correct. With a small qualitative sample, mode can only be described, not analysed as a variable (AI) | Info = | DOC = | Methodologist: OK | **Yes** | METH | M | **accept** |
| **R63** Source limitations already disclosed (REG:196) | MEMO:21, :113–116 | **N** | **No defect.** REG's own correction is "None". RFDR withdrew R58 on exactly this ground but kept R63. Inconsistent | Info → withdrawn | DOC → — | — | — | — | — | **withdraw** |

### 3.4 Merged and withdrawn findings (not counted in the 64)

| ID | RFDR treatment | Pass 2 assessment | Disposition |
|---|---|---|---|
| **R11** Pre-test data handling (REG:134) | Merged into R01 / R04 / R05 | **The merge loses material.** R01–R05 cover only the data-protection parts. PROT:63 also leaves open the number of participants ("owner decision"), recruitment route, consent process, thank-you and what happens to pre-test data ("not used as study data", but not said whether it is deleted). Nothing in the 64 owns these | **split**: keep the data parts merged; the operational parts become new finding **M2** (§4) |
| **NI-3** Capacity procedure could discriminate | Merged into R06 | Correct: it is an element of R06's closure (MCA s. 1(3), s. 3(1)(d)) | **accept merge** |
| **NI-7** REG R12 wording asserted target users | Merged into R12 | Correct, and a live risk: REG's suggested disclosure text still contains the assertion (§3.1 R12) | **accept merge** |
| **NI-8** MCA Code version unverified | Merged into R06 | Correct (a verification sub-item) | **accept merge** |
| **NI-9** A1 "Nothing has been built" accurate for MONIQ | Merged into R12 | Correct; it depends on founder facts (FD-2) | **accept merge** |
| **NI-6** REG Tier A mixed categories | Register-quality note | Correct: it is about the register, not the package | **accept** (not counted) |
| **R58** Personal-product caveat already exists | Withdrawn (no defect) | Confirmed: MEMO:201 contains the caveat | **accept withdrawal** |
| **R59** D5 listing ambiguous | Withdrawn ("REG classed it Disputed; no defect") | **RFDR mischaracterised it.** "Disputed" is not "no defect". The real issue is wider: LOG:11 cites authorisations D1–D5 whose text is **not in the package**, so it cannot be checked from the source of truth | **accept withdrawal**, with the underlying concern carried by new finding **M8** |

---

## 4. Missing-findings analysis

Candidate findings that no current finding owns. Each is **AI analysis** and needs founder confirmation before it joins the register.

| ID | Candidate finding | Evidence (SOURCE / LAW) | Severity | Stage | Type | Owner | Advice | Closing evidence |
|---|---|---|---|---|---|---|---|---|
| **M1** | **No finding owns the privacy notice.** LEGAL R4 (transparency) is "Open"; accessible formats (BSL, easy-read) are needed. R01–R05 each feed the notice, but nothing checks it exists | LEGAL:28; Art. 13(1) "at the time when personal data are obtained" (LAW) | Major | PD (ready before INV) | LEG / ETH | Founder + DP | L, DA | A notice covering Art. 13(1)–(2) items, in English, BSL video and easy-read, before INV |
| **M2** | **Pre-test operational plan undefined** (non-data parts of R11): number of participants, recruitment route, eligibility, consent process, thank-you, recording, fate of the data | PROT:63 ("The number is an owner decision… Pre-test data is not used as study data") | Major | PT | OPS / METH | Founder + methodologist | M | A written pre-test plan approved by the founder |
| **M3** | **Thank-you policy undecided, though the invitation must state it** | RECR:60 vs RECR:94–98 | Minor | INV | OPS / ETH | Founder | — | Recorded decision |
| **M4** | **No procedure for data-subject requests or personal-data breaches** | Not mentioned in LEGAL §2. Arts 15–22 and 33–34 were **not re-read** in this session (requires verification) | Minor | PD | LEG | Founder + DP | L | A one-page procedure |
| **M5** | **Recruitment-channel data protection unresolved:** gatekeeper arrangements (LEGAL R14 "Open") and direct invitations to the founder's existing contacts (Art. 14; PECR not checked; P1 §3.1) | LEGAL:38; RECR:42–43, :48–49 | Minor | INV | LEG | Founder + DP | L | Written position per channel |
| **M6** | **Equality Act 2010 applicability unverified** | LEGAL:40 (R16, UNVERIFIED) | Info | MI | LEG | DP / legal | L | A position, or a recorded decision to provide adjustments regardless (PROT §6 already plans them) |
| **M7** | **Primary-source files kept only in temporary storage.** REV:14 says downloaded sources "are in the scratchpad `src/` folder for audit". That folder is in the session's temporary local storage, outside the repository. The "VERIFIED" labels (MEMO:13) cannot be re-audited, or spot-checked (R49), if it is lost. This conflicts with the scratchpad README rule that working material must not be left only in temporary storage | REV:14; MEMO:13; scratchpad README | Major | DOC (urgent; before R35 and R49) | GOV | Founder | — | For each source: URL, access date, SHA-256 and page references recorded in the repository. Whether the files themselves can be published depends on copyright (OPEN) |
| **M8** | **Authorisations cited as authority are not in the package.** LOG:11 lists "Phase 0.8 (D1 with a 20 founder-hour ceiling; D2; D3; D5)", but their text is not published. This carries the concern behind R59 | LOG:11 | Minor | DOC | GOV | Founder | — | Decision texts (or summaries) published in the repository |
| *(M9)* | FRAME:41 "Participant's own bins" vs fixed bins at PROT:113–114 and FRAME:72 | — | — | — | — | — | — | **Merged into R28** (not counted separately) |

Considered and **not** added (AI):

- **Security (Art. 32).** LEGAL §3 has a draft (encrypted device; no consumer cloud tools without review). No defect identified beyond R10.
- **Jurisdiction scope.** Already within R06 and RFDR FD-6.
- **AI tools on participant data.** FRAME:87 bars the AI assistant from coding or interpreting, while PROT:223 allows automatic captioning. This is handled within R10's role table (captioning vendor), not as a separate finding.

---

## 5. Duplicate and overlap analysis

| Group | Members | Relationship | Primary owner | Recommendation |
|---|---|---|---|---|
| Data lifecycle | R02, R04 | One correction, two statutory hooks | R02 (lifecycle), R04 (periods) | Keep both; close together |
| Lawful basis cascade | R01 → R02, R06, R09 | R02, R06 and R09 are conditional on R01 | R01 | Keep separate; sequence after R01 |
| Processing scope | R01, R04, R05 ← R11 | R11's data part merged | R01 / R04 / R05 | As RFDR, plus M2 for the operational part |
| Record of processing | NI-2 ← R61 | R61 is NI-2's evidence | NI-2 | Merge R61 |
| DPIA contents | R08 ← R16, R40 (corrections) | R16 and R40 are distinct defects whose fixes are documented in the DPIA or screening record | R08 | Keep distinct; amend R40's test |
| BSL readiness | R15, R19, R36 (+ R10 for interpreters) | Different actions, same stage | R15 | Keep; gate together |
| Category structure | R23, R27, NI-4 | Same root (dimension mixing) | R23 | Keep; resolve together |
| Frequency and recall | R28, R29 (+ M9) | R29 owns recall periods; R28 owns quantifiers and the bins contradiction | R28 / R29 | As stated |
| Disclosure | R12 ← NI-7, NI-9 | Merged | R12 | As RFDR |
| Capacity | R06 ← NI-3, NI-8; overlaps R34 | R34 is about adaptation, not capacity | R06 | Keep R34 separate |
| Independence | R35, NI-5, R49, M7 | All concern verifiability by a human | R35 | Keep; M7 and NI-5 are prerequisites of R35 |
| Founder network | R40, M5 | R40 = bias and DPIA; M5 = legal basis for direct invitations | — | Keep both |
| Pilot dependency | NI-1 ← R26, R28, R30 (tests) | Tests moved to the pilot | NI-1 | Keep |

**Already-tracked items** (RFDR §4.4: R03, R04, R07, R08, R10, R13, R14, R15, R26, R32, R35, R36): confirmed as restating open items in the formal documents. They are valid gates but not new discoveries. M1, M5 and M6 are also open items in LEGAL (R4, R14, R16) that **no** finding had captured.

---

## 6. Severity and ownership reassessment

### 6.1 Severity changes proposed

| ID | RFDR | Pass 2 | Reason (AI) |
|---|---|---|---|
| R20 | Major | Minor | One-line fix; PROT:50 already states the candidate status; the pilot would catch it |
| R43 | Major | Minor | Wording; the recommendation is already labelled INFERENCE (MEMO:194) and "Not a build recommendation" (MEMO:199) |
| R53 | Minor | Informational | Already labelled PARTIALLY VERIFIED (MEMO:75) |
| R61 | Info | merged | Evidence for NI-2 |
| R63 | Info | withdrawn | No defect |

### 6.2 Severity retained after challenge

- **R02 stays Critical even though it is conditional.** If consent is the basis, a data-withdrawal deadline may conflict with Art. 7(3) ("at any time"). That would affect every consent given.
- **R03 stays Critical despite being easy to fix.** Severity reflects the consequence (no lawful processing without a controller), not the effort to fix.
- **R13 stays Major although it is a founder safeguard.** The drafts already rely on it (PROT:216).
- **R35 stays Major, not Critical.** It blocks main interviews, not the pre-test.

### 6.3 Ownership changes proposed

| ID | Change |
|---|---|
| R01 | The founder decides as controller, on advice (not "adviser decides") |
| R05 | Founder + methodologist design; adviser checks |
| R06 | Legal adviser + Deaf/access specialist (not "ethics or legal") |
| R09 | Add founder approval |
| R16 | Add the DP adviser |

### 6.4 Findings that cannot close without a founder decision

R01 (the choice), R03, R07, R12, R13 (keep or remove), R14, R15, R22, R32, R33, R34, R36, R44 (authorise the desk work), R45, NI-5, M2, M3, M7, M8.

### 6.5 Findings that depend on assumptions about the eventual design

| Finding | Depends on |
|---|---|
| R05 | Screening design |
| R06 | Basis; jurisdictions |
| R10 | Tools and third parties used |
| R15, R19, R36 | Whether BSL is included |
| R16 | Whether sessions are recorded |
| R30 | Mode |
| R41 | Whether sessions are in person |
| R40 | Whether the founder's network is used |
| NI-1 | Whether pilot data are study data |
| M2 | Pre-test parameters |
| M5 | Which channels are used |

---

## 7. Cross-document consistency findings

### 7.1 Legal claims stated with more certainty than their basis

| # | Where | Statement | Problem (AI) |
|---|---|---|---|
| 1 | LEGAL:32 (R8) | "any transcription service is a processor" | Role inference stated as an established requirement (P1 R10) |
| 2 | LEGAL:37 (R13) | "Processors (coder 2, interpreters, transcribers) need a written contract" | Coder 2 may act under the controller's authority. The interpreter role is OPEN. A participant-chosen relay is not MONIQ's processor |
| 3 | LEGAL:17 (L5) and REV:24 | "A record of processing is needed (… high confidence)"; "Art. 30 records requirement confirmed" | Rests on special-category status, which LEGAL:13 itself says needs ADVICE (P1 [C4]) |
| 4 | REG:131 fix (R08) | "Complete a DPIA before any processing" | Art. 35(1) applies only to likely high-risk processing; the rest is guidance or a founder safeguard (P1 [C3]) |
| 5 | ADD §2 R08 | "A-L(G)" | Guidance placed in a legal category (already noted in RFDR §4.1) |
| 6 | RFDR:38 | "Only 5 rest on legislation unconditionally: R01, R03, R04, R05 and NI-2" | NI-2 is conditional (P1 [C4]). R05's scope is conditional on design. **Pass 2 position:** unconditional = R01, R03, R04; statutory with conditional scope = R05; conditional = R02, R06, R09, R10, NI-2 |

### 7.2 Methodological preferences presented as requirements

None of the following is wrong, but each should be labelled as a methodologist's judgement, not a mandatory rule:

- R23: "remove P5".
- R25: "base severity on actual consequences".
- R26: "or drop B3".
- R31 and R37: pre-registration; the pre-study memo.
- R35: reviewer "ideally with experience in Deaf research".

### 7.3 Contradictions between the nine formal documents

| # | Contradiction | Lines | Owning finding |
|---|---|---|---|
| 1 | Candidate status vs B1 pre-adoption | PROT:50 vs :95 | R20 |
| 2 | "Names no channel" vs "hear" | PROT:33 vs :54 | R21 |
| 3 | "Own bins" vs fixed bins | FRAME:41 vs PROT:113–114, FRAME:72 | R28 (M9) |
| 4 | "Roles only" vs D4 | LEGAL:50 vs PROT:161 | R16 |
| 5 | "Present" coverage vs default exclusion | RECR:12 vs :24 | R34 |
| 6 | Sweep settings vs framework settings | PROT:141–150 vs FRAME:30 | R27 |
| 7 | Settings never a category vs P5 | FRAME:28 vs :22 | R23 |
| 8 | Language justice vs BSL downgrade | LEGAL:78 vs FRAME:55, :75 | R19 |
| 9 | "Deleted at the stated date" with no date anywhere | LEGAL:47 | R02 / R04 |
| 10 | Health-data status needs advice vs record "confirmed" | LEGAL:13 vs :17, REV:24 | NI-2 |
| 11 | Sources "retained for audit" vs temporary storage | REV:14 | M7 |
| 12 | Pre-test with BSL users and an interpreter vs no authorised costs | PROT:63, :65 vs RECR:97, REV:57 | R15 |
| 13 | "Frozen before the first interview" vs undefined pilot | FRAME:5 | R35 / NI-1 (OPEN) |
| 14 | Mode "analysed as a variable" vs variation-only aim | PROT:229 vs RECR:11 | R62 |

### 7.4 Contradictions between REG, ADD, RFDR and Pass 1

| # | Item | REG | ADD | RFDR | Pass 1 | Pass 2 position |
|---|---|---|---|---|---|---|
| 1 | R13 stage | "before first contact" | A-F | ALL (if adopted) | PT | **PT** |
| 2 | NI-2 basis | — | A-L | L (unconditional) | Conditional ([C4]) | **Conditional statutory** |
| 3 | R10 in the pre-test set | Tier A | Conditional | Excluded (PROC) | Included; PD | **PD / PT**, included |
| 4 | R08 | Full DPIA always | A-F + A-L(G) | G / FS / L? | Same as RFDR ([C3]) | As P1 |
| 5 | R07 decision stage | Founder decides | B | PT | INV (project gate) | **INV, as a founder gate** |
| 6 | R12 example wording | Asserts blind / partially sighted users | Flags it (NI-7) | Merged NI-7 | — | **Strike the REG example** |
| 7 | R26 / R28 / R30 tests | Pre-test | Pilot | Pilot | — | **Pilot** |
| 8 | "15" pre-test set | — | — | 15 incl. NI-2, excl. R10 | ChatGPT's 15 excl. NI-2, incl. R10 | **21, conditional** (§9) |
| 9 | Items with no defect | R58, R61, R63 "None"/optional | — | Withdrew R58 only | — | **Withdraw R63; merge R61** |
| 10 | R59 | "Disputed" | — | "No defect" | — | Disputed and unverifiable; concern carried by **M8** |
| 11 | Total | 63 | 71 | 64 | — | **70** (proposed) |

---

## 8. Legal, methodological and ethical limitations

1. **No independence.** This audit, the register, the addendum, Pass 1 and all nine formal documents were produced by the same AI system. Agreement among them is not corroboration. ChatGPT's dispositions (P1) were labels only.
2. **Not legal advice.** Legal statements rest on primary text read on 2026-12-06 (see P1 §7 for what was and was not read). This pass relied on that reading and **did not re-read**:
   - Arts 15–22, 29, 32, 33–34;
   - PECR;
   - the Equality Act 2010;
   - MCA (NI) 2016 s. 134.

   The HRA site could not be accessed. ICO DPIA and consent guidance pages display "under review" notices because of the DUAA.
3. **Methodological judgements** (severity changes, closure tests, pilot requirements) are the AI's. A qualified methodologist may disagree.
4. **Ethical judgements** about disclosure, capacity, safeguarding and BSL inclusion require human ethics review (R07) and Deaf involvement (R36). This document cannot supply either.
5. **Facts outside the package.** Facts about MONIQ's prior concepts and Second Sight's purpose are outside the package (NI-5, R12). No finding here relies on them as true.
6. **Line citations** refer to commit `c501f76`. They will drift if documents are edited.

---

## 9. Revised counts, with transparent arithmetic

### 9.1 Active findings

| Step | Count | Items |
|---|---|---|
| RFDR active findings | 64 | — |
| Merge R61 into NI-2 | −1 | R61 |
| Withdraw (no defect) | −1 | R63 |
| New candidate findings | +8 | M1–M8 (M9 merged into R28; not counted) |
| **Proposed active total** | **70** | 64 − 1 − 1 + 8 |

### 9.2 Severity

| | Critical | Major | Minor | Info | Total |
|---|---|---|---|---|---|
| RFDR | 3 | 28 | 27 | 6 | 64 |
| R61 merged, R63 withdrawn | | | | −2 | 62 |
| R20, R43: Major → Minor | | −2 | +2 | | 62 |
| R53: Minor → Info | | | −1 | +1 | 62 |
| M1, M2, M7 (Major) | | +3 | | | 65 |
| M3, M4, M5, M8 (Minor) | | | +4 | | 69 |
| M6 (Info) | | | | +1 | 70 |
| **Pass 2 (proposed)** | **3** | **29** | **32** | **6** | **70** |

Check: Major 28 − 2 + 3 = 29; Minor 27 + 2 − 1 + 4 = 32; Info 6 − 2 + 1 + 1 = 6; 3 + 29 + 32 + 6 = 70.

### 9.3 First stage blocked (each finding counted once, at its earliest stage)

| Stage | Count | Findings |
|---|---|---|
| INV | 5 | R03, R07 (decision), R12, M3, M5 |
| PD | 11 | R01, R02, R04, R05, R06, R08, R09, R10, NI-2, M1, M4 |
| PT | 5 | R13, R14, R21, R22, M2 |
| BSL | 3 | R15, R19, R36 |
| PL | 8 | R20, R24, R26, R27, R28, R29, NI-1, NI-4 |
| MI | 16 | R16, R23, R25, R30, R31, R32, R33, R34, R35, R37, R39, R40, R41, R45, NI-5, M6 |
| AN | 3 | R38, R44, R46 |
| DOC | 19 | R17, R18, R42, R43, R47, R48, R49, R50, R51, R52, R53, R54, R55, R56, R57, R60, R62, M7, M8 |
| **Total** | **70** | 5 + 11 + 5 + 3 + 8 + 16 + 3 + 19 = 70 |

**Before an English-only cognitive pre-test:** INV + PD + PT = 5 + 11 + 5 = **21**. This is conditional on design:

- R06 sits at PD only if consent is used at screening.
- R10 sits at PD only if form, email or video tools are used.
- R16 and R41 would join PT if the pre-test is recorded or held in person.
- R15, R19 and R36 would join if it includes BSL.

### 9.4 Dispositions of the 64

| Disposition | Findings |
|---|---|
| **Accept (30)** | R04, R14, R15, R17, R18, R21, R22, R24, R27, R29, R32, R33, R34, R36, R37, R39, R41, R42, R44, R45, R46, R47, R48, R49, R50, R57, R60, R62, NI-1, NI-5 |
| **Amend (29)** | R01, R02, R03, R05, R06, R07, R08, R09, R10, R12, R13, R16, R19, R23, R25, R26, R28, R30, R31, R35, R38, R40, R51, R52, R54, R55, R56, NI-2, NI-4 |
| **Downgrade (3)** | R20, R43, R53 |
| **Merge (1)** | R61 |
| **Withdraw (1)** | R63 |
| **Total** | 30 + 29 + 3 + 1 + 1 = **64** |

These lists were counted mechanically from the disposition column of the §3.1–§3.3 tables (64 rows).

---

## 10. Recommended next actions, in dependency order

None of these is authorised by this document.

1. **Founder review.** The founder records accept / amend / reject for this Pass 2 and for the corrected Pass 1, including whether M1–M8 join the register.
2. **Preserve the evidence trail (M7)**, if the founder authorises it: record URL, access date, SHA-256 and pages for each source file in the repository. Without this, R49 and R35 cannot be done properly.
3. **Founder decisions (gate 1).** RFDR FD-1 to FD-9, plus:
   - pre-test parameters (M2);
   - thank-you policy (M3);
   - which recruitment channels are used (M5);
   - whether the safeguarding procedure stays (R13);
   - which stages any ethics opinion must precede (R07).
4. **Qualified data-protection and legal advice**, briefed with:
   - P1 §6;
   - Pass 2 §7.1;
   - R01, R02, R05, R06, R08, R09, R10, M1, M4 and M5;
   - the jurisdiction choice.
5. **Methodologist input** on R21, R22 and M2 (pre-test), then on the pilot-stage items (R20, R24, R26–R29, NI-1, NI-4).
6. **Source-document corrections**, only after explicit authorisation, in the order:
   1. legal and consent materials;
   2. invitation and pre-test materials;
   3. full guide;
   4. framework;
   5. memo and log editorial items.
7. **Independent human review (R35)**, after the corrections, with NI-5 materials and an independence declaration.

*Pass 2 ends here. No document correction, founder decision, legal implementation, recruitment or research has begun. This is AI analysis, not independent human validation or legal advice.*

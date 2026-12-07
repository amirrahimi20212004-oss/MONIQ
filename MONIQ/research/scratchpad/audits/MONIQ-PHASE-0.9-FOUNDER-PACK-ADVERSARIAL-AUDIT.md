# MONIQ Phase 0.9: adversarial audit of the founder decision pack

| Item | Value |
|---|---|
| Date | 2026-12-06 |
| Subject | `MONIQ/research/scratchpad/decisions/MONIQ-PHASE-0.9-FOUNDER-REVIEW-AND-DECISION-PACK.md` (the **pack**), 783 lines, SHA-256 `01acacd0751d1cca397753561ba0b9e5309d36be84beb48c4209118fcbdb973f` |
| Commit audited | `6ac72e2e9fd8b1338672562dc7d6ec4ec706e554`, branch `moniq/research-document-handover` |
| Status | **Local, untracked scratchpad file. Not committed, not published.** Prepared for founder review |
| Author | An AI system (Claude). **This is the same system that wrote the nine formal documents, RFDR, Pass 1, Pass 2 and the pack.** Its agreement with any of them is not corroboration. Where this audit agrees with the pack, the agreement adds no independent weight |
| Nature | **Not legal advice. Not independent human validation.** No founder decision is made here. No person was contacted, no research was conducted and no money was spent |

### Classification labels (used on every conclusion)

| Label | Meaning |
|---|---|
| **VERIFIED LAW** | Statutory text read on legislation.gov.uk in this session (2026-12-06). The audit quotes or closely paraphrases it. Interpretation is not included in this label |
| **OFFICIAL GUIDANCE** | ICO guidance text read on ico.org.uk in this session or earlier on 2026-12-06 |
| **SOURCE FACT** | What a repository file says, at `6ac72e2`, cited as file:line |
| **AI ANALYSIS** | Inference, interpretation or recommendation by this audit's author |
| **OPEN** | Cannot be settled from available material |
| **REQUIRES ADVICE** | Needs a qualified lawyer, data-protection specialist, methodologist or Deaf/BSL specialist |

Document abbreviations follow the pack: MEMO, LOG, PROT, LEGAL, RECR, FRAME, REV, REG, ADD, RFDR, P1 (Pass 1), P2 (Pass 2), plus **PK** for the pack.

---

## 1. Executive verdict

**Verdict: REVISE.** The pack is not to be relied upon for decisions in its current form. Its arithmetic is correct, but several of its legal framings, two corrections' stated count effects, its pre-test range and a number of its founder-decision framings are unsupported or incomplete.

| # | Headline finding | Classification |
|---|---|---|
| 1 | **The 69 total, the severity split (3 / 29 / 32 / 5) and the stage table (5 + 10 + 6 + 3 + 8 + 15 + 3 + 19) reproduce mechanically.** Every finding appears exactly once. The only differences from P2 §9.3 are R06 (PD → PT) and M6 (removed from MI), as the pack says | SOURCE FACT (mechanical check, §7) |
| 2 | **The pre-test range of 19–27 is internally inconsistent and too narrow.** The minimum ignores the pack's own PC5 (R07 is deferrable but still counted), giving 18 on the pack's logic. The minimum also relies on excluding R10, which is unrealistic if replies arrive by email. The maximum omits R34 (RFDR:158's own condition) and the FRAME:5 ambiguity about whether a pre-test is an "interview"; it could reach about 34 | AI ANALYSIS |
| 3 | **The R06 capacity procedure (PC3) reduces one legal risk and creates others.** MCA s. 30(1) turns on whether the person *lacks* capacity, a fact; the text of s. 30 contains no reasonable-belief defence. A deliberately narrow trigger therefore lowers discrimination risk but raises the risk of carrying out research on someone who in fact lacks capacity. "Not proceeding is not a capacity determination" (PK:199) is formal rather than substantive. Recording "a specific reason" (PK:190) may create health-inference data. Equality Act s. 15 is not addressed | VERIFIED LAW (s. 30 text) + AI ANALYSIS + REQUIRES ADVICE |
| 4 | **Whether the study is "intrusive" (s. 30(2)) depends on the lawful basis.** Research is intrusive if it would be unlawful without consent for a person with capacity. That links legal question C9 to C1 (lawful basis). The pack treats them separately | VERIFIED LAW (s. 30(2)) + AI ANALYSIS |
| 5 | **A full DPIA may be legally required, not a safeguard "above the legal minimum" (FD-8(a)).** The ICO's Art. 35(4) list requires a DPIA for "invisible processing" (reliance on the Art. 14 disproportionate-effort exception) combined with any other high-risk criterion. PK §2.4 route 6 contemplates relying on that exception for people named in narratives, in a study handling health data about a possibly vulnerable group | OFFICIAL GUIDANCE + AI ANALYSIS + REQUIRES ADVICE |
| 6 | **"MONIQ processes no data" on gatekeeper routes (PK:151) is oversimplified.** MONIQ writes the text, sets the distribution rule ("send to all members") and logs distribution (RECR:50). Joint controllership without access to the data is a recognised possibility in case law (not verified in this session) | SOURCE FACT + AI ANALYSIS + REQUIRES ADVICE |
| 7 | **R17 (ICO fee) sits in DOC ("documentation only") although RFDR:136 calls it a timed statutory duty** due within 21 days of becoming a controller. The stage scheme cannot express "within N days after PD" | SOURCE FACT + AI ANALYSIS |
| 8 | **Several "unverified" items in the pack can now be partly verified:** the OGL applies to legislation.gov.uk and to ICO text ("except where otherwise stated"); CDPA s. 29(1) is limited to non-commercial research; but s. 30(1ZA) (quotation) carries no non-commercial limit; Art. 33 (breach notification) and Art. 12(3) were read | VERIFIED LAW + SOURCE FACT |
| 9 | **PC12 cites the wrong location** ("RFDR §1.5"). R59 is at RFDR:188, in RFDR §3.3 | SOURCE FACT |
| 10 | **Several founder decisions are framed as founder choices but contain legal or specialist determinations** (FD-3, FD-5, FD-7, FD-8(a) and (c), FD-10, FD-15). FD-15 offers no alternatives at all ("As advised by a methodologist"), so it cannot be decided yet | AI ANALYSIS |

**PC verdicts:** ACCEPT 4 (PC2, PC4, PC7, PC9) · AMEND 8 (PC1, PC3, PC5, PC6, PC8, PC10, PC11, PC12) · REJECT 0 · UNVERIFIABLE 0. Details in §5.

---

## 2. Scope, method and limitations

### 2.1 Scope

- The pack, tested against the 13 other sources listed in §3.
- The legal and guidance claims the pack makes or relies on, in the areas the task specified (MCA 2005; UK GDPR; ICO research guidance; Equality Act 2010; PECR; Scotland and Northern Ireland capacity law; HRA/NHS; data-subject rights and breaches; copyright and source retention).
- PC1–PC12, FD-1 to FD-21, Part F counts and stages, and missing risks.

### 2.2 Method

1. Each source was fetched from Git at `6ac72e2` and compared byte-for-byte with the worktree at that commit (all 14 identical; §3).
2. Line numbers were taken from those copies (`file:line`).
3. Statutory text was fetched from legislation.gov.uk on 2026-12-06, stripped of HTML and read. ICO pages were read from copies fetched on 2026-12-06.
4. Counts and stage membership were recomputed by a script that parses PK:707–714, P2:401–408 and PK B2 (PK:563–571) (§7).
5. Each PC and FD was examined for its source proposition, whether the defect exists, whether the fix works, and whether it creates new problems.

### 2.3 Limitations

| Limitation | Effect | Classification |
|---|---|---|
| **Same author.** One AI system wrote everything audited here and this audit | No independent corroboration. Blind spots shared across documents are likely to persist | AI ANALYSIS |
| **No case law was read.** CJEU and UK court decisions on joint control, capacity and copyright are cited, if at all, from recollection only and marked as such | Any conclusion depending on case law is OPEN or REQUIRES ADVICE | OPEN |
| **Point-in-time law.** Legislation pages were read as currently displayed. Pending amendments, commencement status (especially MCA (NI) 2016 Part 10) and prospective DUAA 2025 changes were not systematically checked | Some provisions may be in force differently from how they read | OPEN |
| **HRA sites inaccessible.** hra.nhs.uk and hra-decisiontools.org.uk returned HTTP 403 from this environment (pack §1.3; confirmed earlier in this session) | Nothing is said here about HRA requirements beyond the repository's own text | OPEN |
| **ICO guidance currency.** The DPIA guidance pages carry the notice "Due to changes made by the Data (Use and Access) Act, this guidance is under review" | Guidance-based conclusions may change | OFFICIAL GUIDANCE |
| **Not read:** UK GDPR Arts 15–22, 12A, 34; DPA 2018 complaints provisions; Equality Act Sch. 2 and s. 31; CDPA s. 178; PECR regs 2 and 6; the MCA Code of Practice in full; Scottish and NI subordinate legislation; HMRC or DWP rules on participant payments | Items depending on them are OPEN | OPEN |

---

## 3. Source verification table

All 14 sources were read at `6ac72e2`. The "Match" column compares the `git show` copy with the checked-out worktree file.

| # | Path at `6ac72e2` | Abbrev. | Lines | SHA-256 | Match |
|---|---|---|---|---|---|
| 1 | `MONIQ/research/phase-0/MONIQ-DESK-SCAN-DECISION-MEMO.md` | MEMO | 201 | `0f915eb87f98b37c7e5e476a1408471c08d1cc4b1034cf375dd88e96f7615072` | identical |
| 2 | `MONIQ/research/phase-0/MONIQ-DESK-SCAN-SEARCH-LOG.md` | LOG | 151 | `9bbe010d4ecbe34c91bdc2d66af9925bdf46449dce078c982015720c8036d079` | identical |
| 3 | `MONIQ/research/phase-0/MONIQ-INTERVIEW-PROTOCOL-DRAFT.md` | PROT | 236 | `115eefd63e9480d2c9ec9de4cc15998e35d616c7f63082bc4cf4a5848a861638` | identical |
| 4 | `MONIQ/research/phase-0/MONIQ-LEGAL-AND-ETHICS-READINESS.md` | LEGAL | 95 | `e245ee2abe07469d37eb5d24f2a5d465eaf6b826a58a69e86197e4cbb7b233b6` | identical |
| 5 | `MONIQ/research/phase-0/MONIQ-PHASE-0.9-DEFINITIVE-ISSUE-REGISTER.md` | REG | 396 | `5f0dd75d2f898c0df2953d9495d228dd240c2439f0124913bcffcaec92ba4e97` | identical |
| 6 | `MONIQ/research/phase-0/MONIQ-PHASE-0.9-INDEPENDENT-CHALLENGE-ADDENDUM.md` | ADD | 447 | `adc4a741a1ccdf44affb8ff22457a34288d773df3095294b1ef51e16c7a02f47` | identical |
| 7 | `MONIQ/research/phase-0/MONIQ-RECRUITMENT-AND-REPRESENTATION-PLAN.md` | RECR | 100 | `a181af755e175b2bbdf9a2c68e2e56cb192ec66f4b8173b299ce245d7b1aea10` | identical |
| 8 | `MONIQ/research/phase-0/MONIQ-RESEARCH-CODING-AND-DECISION-FRAMEWORK.md` | FRAME | 124 | `4af56d93cccf909e7fbe4a7363df55a3667d6df4acb4ec631429fd369b392169` | identical |
| 9 | `MONIQ/research/phase-0/MONIQ-REVISION-AND-UNRESOLVED-ISSUES-LOG.md` | REV | 71 | `52da2d30abac4bb12daaecd0591a8f03f233561ba93ece90284110981d6b9aad` | identical |
| 10 | `MONIQ/research/scratchpad/README.md` | README | 76 | `a03d177726a966b73edef471669082dcee9aa2367b79ac168467f1f2d3e2c6a1` | identical |
| 11 | `MONIQ/research/scratchpad/MONIQ-PHASE-0.9-RECONCILED-FOUNDER-DECISION-REGISTER.md` | RFDR | 542 | `4f5cf31f318e9f3ab0dfb4f25b3d3c4b5adef36b03c2f72b8b37d0184686e425` | identical |
| 12 | `MONIQ/research/scratchpad/audits/MONIQ-PHASE-0.9-PASS-1-PRETEST-BLOCKER-AUDIT.md` | P1 | 516 | `9192d62aacdbf74b0fbe13ef5a0d79bd257a0909791c97cc57d45487311c6e3c` | identical |
| 13 | `MONIQ/research/scratchpad/audits/MONIQ-PHASE-0.9-PASS-2-FULL-64-FINDING-AUDIT.md` | P2 | 459 | `254ed0fdf97cf57c897e51ae25a540ed43221c0177c1c541ad6f1f7937914ba6` | identical |
| 14 | `MONIQ/research/scratchpad/decisions/MONIQ-PHASE-0.9-FOUNDER-REVIEW-AND-DECISION-PACK.md` | PK | 783 | `01acacd0751d1cca397753561ba0b9e5309d36be84beb48c4209118fcbdb973f` | identical |

**Cited but not in the repository (not inferred):**

| Cited item | Cited at | Status |
|---|---|---|
| Founder decisions D1–D5 | LOG:11 (via PK FD-18) | **Unavailable.** Text not in the package. Nothing is inferred about it |
| The earlier MONIQ concept documents | PK FD-19; NI-5 | **Unavailable** in this branch |
| Desk-scan source files (`src/`, 38 files) | PK annex | Present only in this session's temporary storage. Not in the repository. Not re-read for this audit beyond confirming the four non-source files |
| HRA guidance | RECR:44; PK C11 | **Inaccessible** (HTTP 403) |
| Malterud et al. 2016 | RECR:13 | Not read; the source itself marks it "not verified" |
| ICO RAS, consent, DPIA and Art. 35(4) pages | PK §2.3; this audit | Read from 2026-12-06 copies |

**Pack provenance note (SOURCE FACT).** The pack's own header (PK:9) gives its "relevant Git commit" as `cb954d7`, the parent state before the pack was added. The pack itself first exists at `6ac72e2`. The nine formal documents, RFDR, P1 and P2 have the same content at both commits for the lines cited here (verified by the byte comparison above at `6ac72e2`; `cb954d7` not separately re-hashed). This is a labelling imprecision, not a content defect.

---

## 4. Legal challenge findings

### 4A. Mental Capacity Act 2005 (England and Wales): ss. 1, 2, 3 and 30

**Text read (VERIFIED LAW):**

- s. 1(1): "The following principles apply for the purposes of this Act."
- s. 1(2): "A person must be assumed to have capacity unless it is established that he lacks capacity."
- s. 1(3): "…not to be treated as unable to make a decision unless all practicable steps to help him to do so have been taken without success."
- s. 1(4): not unable "merely because he makes an unwise decision".
- s. 2(1): inability "because of an impairment of, or a disturbance in the functioning of, the mind or brain".
- s. 2(3): lack of capacity "cannot be established merely by reference to (a) a person's age or appearance, or (b) a condition of his, or an aspect of his behaviour, which might lead others to make unjustified assumptions about his capacity".
- s. 2(4): balance of probabilities.
- s. 3(1)(a)–(d): understand, retain, use or weigh, communicate "(whether by talking, using sign language or any other means)".
- s. 3(2): not unable to understand "if he is able to understand an explanation of it given to him in a way that is appropriate to his circumstances (using simple language, visual aids or any other means)".
- s. 3(3): retaining for a short period only does not prevent capacity.
- s. 30(1): intrusive research on "a person who lacks capacity to consent to it is unlawful unless" (a) the project is approved by the appropriate body "in accordance with section 31", **and** (b) it is carried out "in accordance with sections 32 and 33".
- s. 30(2): research is intrusive "if it is of a kind that would be unlawful if it was carried out (a) on or in relation to a person who had capacity to consent to it, but (b) without his consent".
- s. 30(4): "Appropriate body" means the body "specified in regulations made by the appropriate authority". s. 30(6): the appropriate authority is the Secretary of State (England) or the National Assembly for Wales (Wales).

| # | Challenge | Finding | Classification |
|---|---|---|---|
| A1 | **Presumption (s. 1(2)).** PK principle 1 (PK:188) bans capacity questions at screening. | Consistent with s. 1(2). But s. 1(1) says the principles apply "for the purposes of this Act". Whether the presumption protects a researcher who proceeds, if the person in fact lacked capacity, is not answered by s. 30's text, which turns on whether the person **lacks** capacity, not on what the researcher believed. No reasonable-belief defence appears in s. 30 as read. (Section 5, which protects some acts done on reasonable belief, concerns care and treatment and was not read in this session.) | VERIFIED LAW (texts) + AI ANALYSIS + **REQUIRES ADVICE** |
| A2 | **Practicable steps (s. 1(3)).** PK principle 4 (PK:198). | The list of supports (different interpreter, Deaf relay interpreter, Deafblind methods, simpler materials, another session) matches s. 1(3) and s. 3(2) in spirit. It omits **time and environment** (fatigue, interpreted-session length, PK E5) and **who decides** that support has failed. | AI ANALYSIS |
| A3 | **Impairment requirement (s. 2(1)).** PK principle 3 (PK:190) makes "a specific, recorded reason to think the person may be unable… because of an impairment of the mind or brain" the trigger. | This asks a lay interviewer to form a **diagnostic** view (impairment of mind or brain). That is the wrong question for a non-clinician and risks the very stereotyping s. 2(3)(b) forbids. A functional trigger tied to s. 3(1) (after supports, the person cannot show understanding of what taking part involves) would be closer to the Act's structure. The pack's list of non-triggers (deafness, BSL use, interpreter use, speech, limited written English) is well-founded in s. 2(3)(b) and s. 3(1)(d). | VERIFIED LAW + AI ANALYSIS + REQUIRES ADVICE |
| A4 | **Unjustified assumptions (s. 2(3)(b)).** | Principle 2 (PK:189) proposes a comprehension check for **all** participants. A uniform check in English would disadvantage people whose first language is BSL; a uniform check in each person's language is better but needs translated and tested materials (R15, E2). Equality Act s. 19 (indirect discrimination) was not read. | AI ANALYSIS + OPEN |
| A5 | **"End-point is not a capacity determination" (PK:199).** | Functionally, stopping because the interviewer doubts the person can decide **is** treating them as unable to decide. Labelling it differently does not change its effect on the person or the s. 1(2)–(3) analysis, and may attract Equality Act s. 15 (unfavourable treatment because of something arising from disability, unless justified). A defensible version might be framed by an adviser; the current wording should not be relied on. | VERIFIED LAW (s. 15 text) + AI ANALYSIS + REQUIRES ADVICE |
| A6 | **Records (principle 5, PK:199; principle 6, PK:200).** | Recording "why" a session did not proceed, and monitoring by communication mode, may create inferred data about mental impairment or disability (special-category health data under Art. 4(15) and Art. 9) about a person who did not take part. That needs an Art. 9 condition, a retention rule and minimisation. The pack notes "data minimisation to be checked" but not the Art. 9 point. | AI ANALYSIS + REQUIRES ADVICE |
| A7 | **"Intrusive" (s. 30(2)).** | Whether an interview study is "intrusive" depends on whether it would be unlawful without consent for a person who has capacity. That in turn depends on the lawful basis and Art. 9 condition (C1). If the study relies on consent for lawfulness, it is more likely to be intrusive; if it relies on another basis, the analysis may differ. **C9 cannot be answered independently of C1.** The pack does not draw this dependency. | VERIFIED LAW + AI ANALYSIS + REQUIRES ADVICE |
| A8 | **"Not proceeding keeps statutory approval out of scope" (PK:224, PK:408).** | Only if the procedure reliably identifies everyone who lacks capacity. A deliberately narrow trigger (A3) is designed **not** to stop people. That reduces discrimination risk but, if any participant in fact lacks capacity and the research is intrusive, s. 30(1) is breached. **The pack presents the narrow trigger and the s. 30 shield as compatible; they are in tension.** The trade-off is legal, not only ethical (PK:203). | VERIFIED LAW + AI ANALYSIS + REQUIRES ADVICE |
| A9 | **s. 30 conditions incomplete.** PK §2.3 row (1) names s. 30(1)(a) only. | s. 30(1)(b) also requires compliance with ss. 32 (consulting carers) and 33 (additional safeguards). s. 30(4) is now verified: the appropriate body is fixed by regulations, which were not read. | VERIFIED LAW |
| A10 | **Is R06's procedure legally sound?** | Not established. It is a reasonable starting design for discussion with advisers, not a procedure ready for use. PK:186 already says "requires legal and Deaf/BSL review before any use". That caveat should be read as a hard condition. | AI ANALYSIS + REQUIRES ADVICE |

### 4B. UK GDPR: Arts 12, 13, 13(3), 14, 14(5), 14(7), 28, 30 and 35

**Text read (VERIFIED LAW):** Art. 2(2)(a) (household exemption); Art. 4(7); Art. 12(1), 12(3) (now refers to "the applicable time period (see Article 12A)"), 12(5); Art. 13(1)–(5); Art. 14(3), 14(5) (points (a), (c), (d), (e), (f); point (b) shown as omitted), 14(6), 14(7); Art. 26(1); Art. 28(1), (3), (10); Art. 30(1), (5); Art. 33(1)–(5); Art. 35(1); DPA 2018 s. 3(2)–(3) (identifiability).

| # | Topic | Finding | Classification |
|---|---|---|---|
| B1 | **Controller identity timing** (PK §2.1) | Correct that a controller exists as a matter of fact (Art. 4(7)) and that notice duties attach to collection (Art. 13(1)) and to first communication (Art. 14(3)(b)). Correct that the project rule (RECR:63, "a contact") makes a notice practically necessary with every invitation. | VERIFIED LAW + AI ANALYSIS |
| B2 | **Gatekeeper route** (PK:151, "No" processing) | Oversimplified. RECR:50 says gatekeepers "are asked to send to all members" and "Distribution is logged". MONIQ therefore sets a rule about how the gatekeeper uses its own members' data, and records something about that use. Whether this makes MONIQ a joint controller with the gatekeeper (Art. 26(1)) for the distribution is a real question. EU case law (recollection only: *Wirtschaftsakademie* C-210/16; *Jehovan todistajat* C-25/17; *Fashion ID* C-40/17) recognises joint control without access to the data. Their status in UK law post-2020 was not checked. What "logged" contains (names, counts) also matters. | SOURCE FACT + AI ANALYSIS + **REQUIRES ADVICE** |
| B3 | **Direct invitations to existing contacts** (PK:153) | The pack frames the choice as Art. 13(3) vs Art. 14. Two further issues are missing: (i) **purpose compatibility** (Art. 5(1)(b); Art. 6(4)), not only notice; and (ii) whether the founder's existing contact data was held under the **household exemption** (Art. 2(2)(a)). If so, the first MONIQ use may be the first time the data comes under UK GDPR at all, which changes the analysis. | VERIFIED LAW (Art. 2(2)(a)) + AI ANALYSIS + REQUIRES ADVICE |
| B4 | **Indirect collection; people in narratives** (PK:259) | Correctly identified as an Art. 14 question. But the pack does not apply the identifiability threshold. DPA 2018 s. 3(3): identifiable "directly or indirectly". LEGAL:50 says third parties are recorded "as roles only". A role in a small community ("my daughter", "the receptionist at my GP") may still be indirectly identifiable. Whether Art. 14 is engaged at all, and for which records (raw recording vs pseudonymised notes), is the first question; the pack assumes it is. | VERIFIED LAW + SOURCE FACT + AI ANALYSIS + REQUIRES ADVICE |
| B5 | **Art. 14 exceptions** | The pack cites 14(5)(e) (impossible or disproportionate effort) and (f). Point (b) is now omitted in the UK text, so the numbering differs from EU GDPR and from older guidance. **The ICO Art. 35(4) list still refers to "Article 14.5(b)"** (examples page, read 2026-12-06). Anyone reading guidance alongside the statute must map the old numbering. | VERIFIED LAW + OFFICIAL GUIDANCE |
| B6 | **Art. 14(7) public information** | Correct that reliance on (e) or (f) triggers "appropriate measures… including by making the information available publicly". MONIQ has no public web presence in the package. A public notice would itself disclose the study's existence and purpose (relevant to FD-2 disclosure). | VERIFIED LAW + AI ANALYSIS |
| B7 | **Public-facing information and formats** (PK:264–267) | Correct that Art. 12(1) sets a standard and names no formats. But the pack treats the formats as a pure "implementation choice". If the Equality Act 2010 applies (4D), s. 20(6) makes provision of information "in an accessible format" part of the reasonable-adjustment duty. The formats may then be legally required, not optional. | VERIFIED LAW + AI ANALYSIS + REQUIRES ADVICE |
| B8 | **Processors (Art. 28)** | Correct that contracts are made with the controller (Art. 28(3)). PC8's minimum excludes R10 "only if no form, email, video or other processor is used" (PK:721). Any reply by email involves an email provider. On a realistic design R10 cannot be excluded. Whether interpreters are processors or independent controllers is unresolved (C7). | VERIFIED LAW + AI ANALYSIS |
| B9 | **Records (Art. 30)** | Art. 30(5)'s exemption does not apply where processing includes special-category data. NI-2 at PD is consistent with this. | VERIFIED LAW |
| B10 | **DPIA (Art. 35)** | PK FD-8(a) frames "a full DPIA even if the screening finds no likely high risk" as a safeguard above the legal minimum. But the ICO's Art. 35(4) list says a DPIA "is required" for "invisible processing" (reliance on the disproportionate-effort exception) "when combined with any other criterion from WP248rev01". If route 6 relies on 14(5)(e), and the processing involves health data and possibly vulnerable people (both WP248 criteria as commonly understood; WP248 was not read), a DPIA may be **required**. The guidance is "under review" (DUAA). | OFFICIAL GUIDANCE + AI ANALYSIS + **REQUIRES ADVICE** |
| B11 | **Consent at screening** | P2 placed R06 at PD "if consent used at screening" (P2:111). That condition concerned the validity of **explicit consent** under Art. 9(2)(a) if relied on at screening, not an MCA capacity screen. PC3 drops it. If explicit consent is the Art. 9 condition at screening, the consent process at PD must be accessible and understood; that is a PD dependency the pack loses. | SOURCE FACT + AI ANALYSIS |

### 4C. Ethics review: three categories

| Category | Pack's position | Challenge | Classification |
|---|---|---|---|
| **(1) Legally required approval** | E&W: s. 30(1)(a). Scotland: AWI s. 51(3)(c). NI: MCA (NI) 2016. NHS/HRA (PK:216) | E&W: correct but incomplete (s. 30(1)(b); A9). **Scotland:** AWI s. 51(1) covers "surgical, medical, nursing, dental or psychological research" on an adult "who is incapable in relation to a decision about participation", and s. 51(3)(c) requires approval "by the Ethics Committee" (both VERIFIED LAW). Whether a needs-discovery interview is "psychological research" is OPEN. **NI:** s. 134 sets the conditions for approval by "the appropriate body" (VERIFIED LAW); commencement of Part 10 was not checked (OPEN). **NHS:** whether HRA review is statutory or policy remains unverifiable here | VERIFIED LAW + OPEN |
| **(2) Optional ethics review** | ICO lists ethics-committee approval as "indicative" evidence of scientific research | Confirmed: the ICO RAS page lists "has approval from an ethics committee" among indicative evidence, alongside following ethical guidelines and recognised codes (local copy `what-is-processing-for-ras-purposes.txt`:142–145). It is evidence, not a requirement. The ICO page on how the RAS provisions affect the principles says research-ethics consent is "distinct from consent as a UK GDPR lawful basis" (`how-do-the-ras-provisions-affect-the-principles-and-grounds-for-processing.txt`:132) | OFFICIAL GUIDANCE |
| **(3) Founder-imposed gate** | Binding only because the founder adopts it | Correct as a category. But the pack's statement that the founder's R06 choice "keeps (1) out of scope" (PK:224) means category (1) depends on a procedure whose adequacy is unresolved (A8). Category (1) is a legal question first; the founder cannot decide it away | AI ANALYSIS |

### 4D. Other law

| # | Area | Finding | Classification |
|---|---|---|---|
| D1 | **Equality Act 2010** | s. 29(1): a person "concerned with the provision of a service to the public or a section of the public (for payment or not)" must not discriminate. s. 29(7): the reasonable-adjustment duty applies to service-providers. s. 20(3)–(6): the three requirements, and (6) accessible-format information. s. 20(7): the disabled person cannot be required to pay. s. 15: discrimination arising from disability, subject to justification. **Whether inviting the public to take part in research is "provision of a service" is OPEN.** If it is, invitation formats (INV), interpreter provision and the R06 end-point (A5) are legal questions, not only good practice. PC11 removes M6 from the count and places C10 at **PT**; the earliest stage at which s. 29 could bite is **INV** (the invitation itself) | VERIFIED LAW (text) + AI ANALYSIS + REQUIRES ADVICE |
| D2 | **PECR** | Reg 22 applies to "unsolicited communications for the purposes of direct marketing by means of electronic mail", and covers anyone who "transmit[s]" or "instigate[s] the transmission". DPA 2018 s. 122(5): direct marketing is "the communication (by whatever means) of advertising or marketing material which is directed to particular individuals". Whether a research invitation from a project with a disclosed commercial interest (RECR:57) is marketing material is OPEN; ICO direct-marketing guidance was not read. **If it is,** asking a gatekeeper to email members could be "instigating", so C13 concerns gatekeeper routes too, not only direct routes | VERIFIED LAW + OPEN + REQUIRES ADVICE |
| D3 | **Scotland and Northern Ireland** | See 4C. The pack's FD-6 is consistent with this. AWI s. 51 and MCA (NI) s. 134 were read; Scottish regulations, the NI Act's commencement and both jurisdictions' data-protection overlay (same UK GDPR) were not | VERIFIED LAW + OPEN |
| D4 | **HRA/NHS** | Unverifiable here. RECR:44 avoids NHS routes. **Human Rights Act 1998** (a different "HRA") binds public authorities; MONIQ appears to be private, so direct application is unlikely (not read; AI ANALYSIS). If any partner is a public authority, the analysis changes | OPEN + AI ANALYSIS |
| D5 | **Data-subject rights and breaches** | Art. 33(1): notify the Commission "without undue delay and, where feasible, not later than 72 hours" unless the breach is unlikely to result in a risk; Art. 33(2): processors notify the controller; **Art. 33(5): the controller "shall document any personal data breaches"**. Art. 12(3): action on requests within the period in Art. 12A (Art. 12A not read). So M4's statutory basis is **partly verifiable now**: breach documentation is unconditional for any controller. PC10's "articles not read" is out of date for Art. 33 and Art. 12(3) | VERIFIED LAW |
| D6 | **Copyright and source retention** | CDPA s. 29(1): fair dealing "for the purposes of research for a **non-commercial** purpose", with sufficient acknowledgement. s. 29(1C): private study (whether "private study" excludes commercial purposes depends on s. 178, not read). **s. 30(1ZA): quotation** exception with no non-commercial limit, subject to the work having been made available to the public, fair dealing, extent "no more than is required", and acknowledgement. So the pack's row 4 (PK, §2.5, quotations "require verification") is now partly answerable: short attributed quotations are capable of falling within s. 30(1ZA); whole-file copies are not "quotations". The pack's statement that s. 29 covers only non-commercial research is confirmed | VERIFIED LAW + AI ANALYSIS |
| D7 | **Open Government Licence** | legislation.gov.uk pages carry "Open Government Licence v3.0" (SOURCE FACT, fetched pages). ICO pages state "All text content is available under the Open Government Licence v3.0, except where otherwise stated" (SOURCE FACT, `review09/ico-research.txt`). So PK row 3 (§2.5, "may be under the OGL; requires verification") is answerable for these two sites, subject to the "except where otherwise stated" carve-out and the licence's attribution terms (licence text not read). RNID, SignHealth and journal PDFs are not covered | SOURCE FACT + AI ANALYSIS |

---

## 5. PC1–PC12

Verdict codes: **ACCEPT**, **AMEND**, **REJECT**, **UNVERIFIABLE**.

| PC | Source proposition (where) | Defect exists? | Does the fix work? | New problems | Evidence | Verdict | Effect on stage, severity or count |
|---|---|---|---|---|---|---|---|
| **PC1** | P1 R03 el. 5; P2 R03 stage "INV" (PK:164) | **Yes**, partly: P1 §3 and P1 R03 were in tension (PK:1.6 row 1) | Mostly. "INV for direct contact and under RECR:63; PD the legal minimum for gatekeeper routes" is accurate on notice timing | (i) It rests on "MONIQ processes no data" for gatekeeper routes (PK:151), which is oversimplified (B2). (ii) If MONIQ is a joint controller of the distribution, the legal minimum for gatekeeper routes is INV, not PD. (iii) It does not mention PECR instigation (D2) | Art. 4(7), 13(1), 13(3), 14(3)(b), 26(1) (VERIFIED LAW); RECR:48, :50, :63 (SOURCE FACT) | **AMEND**: add "subject to C4/C5 on joint control of gatekeeper distribution and C13 on PECR; if either applies, INV is the legal minimum for that route" | None (earliest stage stays INV) |
| **PC2** | P1 R03 3a; RFDR FD-3 "Naming the controller is a founder decision" (PK:165) | **Yes**. Art. 4(7) makes the controller a matter of fact | Yes | Minor: there can be more than one controller (Art. 26), including the founder and a company jointly; the wording should not imply a single controller | Art. 4(7), 26(1) (VERIFIED LAW) | **ACCEPT** (optionally add "alone or jointly") | None |
| **PC3** | P2 R06 at PD; P1 R06 el. 6 (PK:205–210) | **Partly.** P2 counted R06 at PD, but its stated condition was explicit consent at screening (P2:111), a data-protection point, not a capacity screen | Moving the capacity **procedure** to PT is sound. Adding principles 1–7 as closure evidence is not: they are untested and contain legal risks | A3 (diagnostic trigger), A5 (formal end-point), A6 (health-inference records), A8 (s. 30 tension), D1 (Equality Act s. 15), B11 (lost PD consent dependency) | MCA ss. 1–3, 30 (VERIFIED LAW); P2:111 (SOURCE FACT) | **AMEND**: move R06 to PT; keep a PD note for explicit-consent accessibility; replace "add principles 1–7 to the closure evidence" with "principles 1–7 are a draft for legal (C9) and Deaf/BSL (E4) review; closure requires an adviser-approved procedure". **REQUIRES ADVICE** | PD −1, PT +1 (as pack); the pre-test total is unchanged |
| **PC4** | P1 [C2] row (c) "conditional statutory" for HRA (PK:228) | **Yes**: statutory status is unverified | Yes | Incomplete: add s. 30(1)(b) (ss. 32–33) and s. 30(4) (appropriate body defined by regulations; now verified); add AWI s. 51(1) scope wording ("psychological research") | MCA s. 30(1), (4), (6); AWI s. 51(1), (3)(c) (VERIFIED LAW) | **ACCEPT**, with the additions | None |
| **PC5** | P2 R07 at INV (PK:229) | **Yes**: no law sets the timing of an optional opinion | Yes for R07's own row | Its stated count effect ("none, earliest stage") ignores Part F: R07 stays in INV and in the pre-test minimum of 19 (PK:721). On the pack's own logic the minimum is **18**. Also, if C9 or C11 finds category (1) engaged, R07 changes basis from founder gate to law | §7 below; PK:707, :721 | **AMEND**: propagate to Part F (R07 conditional; minimum −1) and add "unless C9/C11 engage a statutory approval route" | Pre-test minimum 19 → 18 |
| **PC6** | P2 §4 M1 "English, BSL video and easy-read, before INV" (PK:269–272) | **Yes**: formats are not named in Art. 12(1) | Largely. Route-by-route content is an improvement | (i) Equality Act s. 20(6) may make accessible formats legally required (B7, D1). (ii) Route 6 assumes Art. 14 is engaged without an identifiability test (B4). (iii) Route 4 omits Art. 5(1)(b)/6(4) and the household-exemption point (B3). (iv) Reliance on 14(5)(e) may trigger a mandatory DPIA (B10) | Arts 2(2)(a), 5(1)(b), 12(1), 13, 14(5), 14(7); DPA s. 3(3); EqA s. 20(6); ICO Art. 35(4) list | **AMEND**: add (i)–(iv) as legal questions (extend C5, C6, C8, C10) | None directly; may raise R08's basis (see §7.5) |
| **PC7** | P2 §4 M7 scope limited to `src/` (PK:300–303) | **Yes** | Yes | Add the legal-text fetches made for this audit (`p4law/`, 16 files) to the scope; FD-17 urgency applies equally | PK §2.5; this audit's §11 | **ACCEPT** | None |
| **PC8** | P2 §1, §9.3 "21 findings before an English-only pre-test" (PK:717–725) | **Yes**: 21 treats conditional items as certain | A range is right in principle. The range given is wrong | Minimum: should be 18 on the pack's own logic (PC5), and excluding R10 is unrealistic (B8). Maximum omits R34 (RFDR:158: "PT if the same eligibility text is used"), and does not address FRAME:5 ("fixed before any interview is authorised… frozen… before the first interview"; FRAME:5), which, if a pre-test is an "interview", pulls R35 and the framework-freeze items (R23, R25, R31, R37, R39) forward. Also C6 and C10 (needed "before PT") are not counted anywhere | §7.4 | **AMEND**: realistic minimum 19 (R07 out, R10 in) and theoretical minimum 18; maximum 28 on stated conditions, up to 34 if FRAME:5 is read to include pre-tests | Range 19–27 → 18–28 (up to 34) |
| **PC9** | P2 §6.1 R20 and R43 rationales (PK:1.6 rows 8–9) | **Yes** | Yes | None identified | P2 §6.1; PK §1.6 | **ACCEPT** | None (severities unchanged) |
| **PC10** | P2 M4 "statutory duties" (PK:1.6 row 10) | It was true when written that the articles had not been read | Partly. "Severity provisional" is reasonable | Now out of date: Art. 33 (incl. 33(5) documentation duty) and Art. 12(3) have been read (D5). Arts 12A, 15–22 and 34 remain unread | Art. 12(3), 33 (VERIFIED LAW) | **AMEND**: "Art. 33 and 12(3) read 2026-12-06; Art. 33(5) documentation duty is unconditional; Arts 12A, 15–22, 34 to be verified" | None |
| **PC11** | P2 M6 Equality Act as an Info finding (PK:98) | **Partly**: no defect has been shown, only unverified applicability | Moving it to Part C is reasonable | (i) It removes a possibly INV-stage legal requirement from every count (D1). (ii) C10's "needed before PT" is too late if s. 29 applies to invitations. (iii) PROT §6 adjustments are planned, but RECR:24 excludes "additional needs" by default, which is itself an EqA question (R34) | EqA ss. 15, 20, 29 (VERIFIED LAW); RECR:24 (SOURCE FACT) | **AMEND**: move to Part C as proposed, change C10's "needed before" to **INV**, and add a conditional marker so the pre-test range shows it | Total 69 unchanged; adds a conditional INV item outside the count |
| **PC12** | "RFDR §1.5 description of R59" (PK:603) | Substance: **yes**, "no defect" is the wrong description for a disputed, unverifiable item | Yes in substance | **Citation error:** R59 is at RFDR:188 in RFDR §3.3 ("Original register: Tier C", RFDR:168). Also RFDR:188 already records "REG classed it 'Disputed'"; the inconsistency is the added "no defect" | RFDR:168, :188 (SOURCE FACT) | **AMEND**: cite RFDR §3.3, line 188 | None |

---

## 6. FD-1 to FD-21

Columns: **Founder's?** (Y = genuinely the founder's; P = partly; N = not really the founder's) · **Legal or specialist content** · **Premature?** · **Alternatives accurate?** · **Missing alternatives** · **Must be known first** · **Depends on it** · **Defer pending advice?** No option is chosen here.

| FD | Founder's? | Legal or specialist content | Premature? | Alternatives accurate? | Missing alternatives | Must be known first | Depends on it | Defer pending advice? |
|---|---|---|---|---|---|---|---|---|
| **FD-1** Scope (PK:326) | Y | Methodological (D1) | No | Yes | — | Methodologist view on opening-question effect (D1) | Pre-test target; invitation text; framework | Not on legal grounds; methodological input first |
| **FD-2** Disclosure (PK:336) | P | **Legal:** Art. 13(1)(c) purposes; "disclose after Part F" may be incompatible with transparency if a commercial purpose exists at collection | No | **Partly.** "Disclose after Part F" may not be lawful | Disclosure reviewed by an adviser before use | Whether the commercial purpose is a "purpose" for Art. 13(1)(c) (C5) | A1, G3, invitation, Art. 14(7) public notice (B6) | Facts: no. The "after Part F" option: yes |
| **FD-3** Structure (PK:346) | P | **Legal, tax and liability** consequences; joint control (C4) | No, but uninformed without advice | Partly | A university or research organisation acting as controller or sponsor; founder and company as joint controllers; a Deaf-led partner as joint controller (with its own risks) | C4; tax and liability advice (not in package) | Every notice; Art. 30 record; contracts; fee | **Yes**: the choice is the founder's, but it should follow advice |
| **FD-4** Channels (PK:356) | Y | PECR (D2), Art. 13(3)/14 (C5), joint control (B2) | No | Partly | Paid recruitment agency (controller or processor role); a Deaf-led organisation partnership | C5, C13, joint-control view | Notices; gatekeeper agreements; range (R40) | Per route: routes with open legal questions should wait |
| **FD-5** Thank-you (PK:366) | P | **OPEN:** effect of payments or vouchers on participants' benefits; tax treatment; accessibility of the voucher type | No | Partly | Cash vs voucher vs donation; payment for preparation time; covering carers' or support workers' costs | Benefit and tax implications (not researched; OPEN) | Invitation (RECR:60); budget; sample (RECR:100) | **Partly**: amount yes, form after checking benefit/tax effects |
| **FD-6** Jurisdictions (PK:376) | Y | Capacity law per nation (4C, D3) | No | Yes | Staged by nation, with advice per nation (listed); "England only" (Welsh-specific issues not checked) | Whether NI Part 10 is in force; AWI "psychological research" scope | Eligibility (RECR:75); legal brief | No; "E&W only for now" can be chosen without advice |
| **FD-7** Ethics opinion and gate (PK:386) | P | **Category (1) is legal**; only (2) and (3) are the founder's | No, for (2)/(3) | Partly | A Deaf-led community review panel; an independent (commercial) research ethics committee; a university REC through collaboration | C9, C11: whether category (1) is engaged | R07; range (§7.4); research-route evidence (ICO "indicative") | **Category (1): yes.** Categories (2) and (3): no |
| **FD-8** Safeguards (PK:396) | **Mixed** | (a) **May be legally required** (B10); (b) founder's; (c) **legal** (A1–A10) and Deaf/BSL (E4); (d) founder's, plus health-and-safety law if anyone is employed (not read) | (c) premature | **No for (a) and (c).** (a) may not be "above the legal minimum"; (c) is presented as a safeguard, but determines s. 30 exposure | (c): adviser-designed procedure; exclusion of no one plus a different escalation route | (a) C8 including the ICO Art. 35(4) list; (c) C9, C10, E4 | Pre-test readiness; s. 30 analysis; R13; R41 | **(a) and (c): yes.** (b) and (d): no |
| **FD-9** Retention (PK:413) | Y (proposal) | Legal check (Art. 5(1)(e); 13(2)(a)) | No | Yes | Retention for screening records of people not selected; retention of capacity-procedure records (A6) | C1, C3 | Notice; consent; key file | No for the proposal; adviser confirms |
| **FD-10** Pre-test language and BSL (PK:425) | P | Deaf/BSL (E1, E2, E5); EqA s. 20/29 if applicable (D1) | **Yes, partly:** no interpreter or translator quotes exist (RECR:97) | Partly | Deaf researcher conducts BSL pre-test directly; BSL-first pre-test | Quotes; E1/E2; C10 | R15, R19, R36, R10; range | **Yes** for the BSL part and for "English only, BSL excluded" (D1) |
| **FD-11** Pre-test plan (PK:435) | P | Methodological (D3) | No | Partly | — | **Whether a pre-test is an "interview" under FRAME:5**; D3 | R05, R10, R16, R41, R34; range | Methodological input first |
| **FD-12** Interviewer (PK:445) | Y | Processor role if external (Art. 28; C7) | No | Partly | Deaf co-interviewer alongside a hearing interviewer; external interviewer under contract | C7 if external | A1 wording; training; cost | No |
| **FD-13** Pilot (PK:457) | Y | Methodological (D5) | No (deferrable) | Yes | — | D5; pre-test outcome | R20 downgrade rationale (PC9); R26, R28, R30 | No |
| **FD-14** Deaf involvement (PK:467) | Y | Deaf/BSL (E6); joint-control risk if a partner organisation shapes the study (C4) | No | Partly | Partnership with a Deaf-led organisation; paid Deaf advisory panel | E6; C4 for any partner | R19, R36; framework freeze | No for an adviser role; yes for any partnership that might become joint control |
| **FD-15** Sample design (PK:477) | **N, for now** | Methodological (D11) | **Yes**: "Alternatives: As advised by a methodologist" means there is nothing to choose yet | **No alternatives given** | Any concrete set (e.g. two contrasts vs three; fixed vs staged) | D11 | Recruitment; budget; reporting | **Yes**, pending methodologist |
| **FD-16** Acceptable outcomes (PK:487) | Y | — | No | Yes | Public vs private pre-registration of the accepted outcomes | — | Analysis plan; R45 | No |
| **FD-17** Source preservation (PK:499) | Y | Copyright (D6), OGL (D7) | No | Partly | Register plus OGL copies (now partly verifiable); register plus a request that a public web archive capture the URLs (an external action, so not taken here) | Option (a) needs nothing. Options (b)/(c) need copyright advice for non-OGL works | R49; auditability | **(a): no.** (b): yes. (c): no for legislation.gov.uk and ICO text (OGL verified), yes for anything else |
| **FD-18** Authorisation records (PK:509) | Y | — | No | Yes | — | — | Independent review; R59 | No |
| **FD-19** Reviewer materials (PK:519) | Y | — | No | Yes | — | — | NI-5; R35 | No |
| **FD-20** Desk follow-up (PK:529) | Y | — | No | Yes | — | — | R44 | No |
| **FD-21** Register revision (PK:539) | Y | — | **Yes**: depends on Part B | Yes | — | Part B outcomes | Baseline counts | Not a matter for advice; take after Part B |

**Missing founder decisions (AI ANALYSIS):**

1. **Overall budget ceiling** for Phase 0.9–1 (interpreting, translation, advisers, thank-yous). Several FDs (FD-5, FD-10, FD-12, FD-14) depend on it.
2. **Whether and when to engage which advisers**, and in what order (data protection; capacity law; methodology; Deaf/BSL). Parts C–E list questions but no decision to obtain answers.
3. **Who makes the live-session "not proceeding" call** (FD-8(c)), and who reviews it afterwards.
4. **How the pre-test is classified under FRAME:5** (an "interview" or not), which changes the range by up to 6.
5. **Residual-risk acceptance**: who signs off that remaining risks are accepted before each stage.

---

## 7. Independent arithmetic and stage reconstruction

### 7.1 Total

| Step | Total | Source |
|---|---|---|
| RFDR active findings | 64 | RFDR:32 (SOURCE FACT) |
| P2 removes R61 (merge into NI-2) and R63 (withdraw) | 62 | PK B2 (PK:570–571); P2 |
| P2 adds M1–M8 | 70 | P2 §4 |
| Pack removes M6 (to Part C) | **69** | PK:98, :584 |

Script result: active P2 dispositions (Accept 30 + Amend 29 + Downgrade 3) = **62**; plus M1–M5, M7, M8 = **69**; this set **equals** the set of IDs in the pack's stage table (SOURCE FACT, mechanical).

### 7.2 Severity

| Step | Critical | Major | Minor | Info | Total |
|---|---|---|---|---|---|
| RFDR | 3 | 28 | 27 | 6 | 64 |
| −R61, −R63 (both Informational; RFDR:190, :192) | 3 | 28 | 27 | 4 | 62 |
| R20, R43 Major → Minor (RFDR:144, :172 show Major) | 3 | 26 | 29 | 4 | 62 |
| R53 Minor → Info (RFDR:182 shows Minor) | 3 | 26 | 28 | 5 | 62 |
| + M1, M2, M7 (Major); M3, M4, M5, M8 (Minor); M6 (Info) (P2 §4) | 3 | 29 | 32 | 6 | 70 |
| − M6 (Info) | **3** | **29** | **32** | **5** | **69** |

**Result: reproduced** (SOURCE FACT, arithmetic).

### 7.3 Stages

| Stage | Pack count | Recount | Members | Change from P2 §9.3 |
|---|---|---|---|---|
| INV | 5 | 5 | R03, R07, R12, M3, M5 | — |
| PD | 10 | 10 | R01, R02, R04, R05, R08, R09, R10, NI-2, M1, M4 | −R06 |
| PT | 6 | 6 | R06, R13, R14, R21, R22, M2 | +R06 |
| BSL | 3 | 3 | R15, R19, R36 | — |
| PL | 8 | 8 | R20, R24, R26, R27, R28, R29, NI-1, NI-4 | — |
| MI | 15 | 15 | R16, R23, R25, R30, R31, R32, R33, R34, R35, R37, R39, R40, R41, R45, NI-5 | −M6 |
| AN | 3 | 3 | R38, R44, R46 | — |
| DOC | 19 | 19 | R17, R18, R42, R43, R47–R57, R60, R62, M7, M8 | — |
| **Total** | **69** | **69** | 69 unique; no duplicates; no omissions | — |

**Result: reproduced** (SOURCE FACT, mechanical). No missing, duplicated or wrongly merged findings were found relative to P2 plus the pack's stated changes.

**Findings at unjustified or under-specified stages (AI ANALYSIS):**

| Finding | Stage | Problem | Suggested handling |
|---|---|---|---|
| **R17** ICO fee | DOC | RFDR:136: a "timed statutory duty" due "within 21 days of becoming controller" (SI 2018/480 reg. 2(2), cited by RFDR, not re-read here). It is not "documentation only" | Add a stage qualifier "PD + 21 days", or a separate "timed duty" flag |
| **R07** Ethics route | INV | After PC5, it is a founder gate with no fixed timing, unless category (1) is engaged | Mark as conditional |
| **R34** Additional needs excluded | MI | RFDR:158: "and PT if the same eligibility text is used" | Conditional PT |
| **R40** Founder network | MI | RFDR:164: "PT if the founder network is used"; also a direct-invitation route (INV) under PK §2.1 | Conditional PT/INV |
| **R16** Third-party information | MI | Linked to C6 (Art. 14 for people in narratives), which the pack places "before PT"; RFDR:135 says PT if recorded verbatim | Conditional PT |
| **R35** and framework-freeze items | MI | FRAME:5 ambiguity | Conditional PT pending FD (missing decision 4) |
| **R08** DPIA | PD | Basis "L?" may become "L" if the ICO Art. 35(4) list applies (B10) | Basis change pending C8 |

### 7.4 The pre-test range

**Pack (PK:721–723):** minimum 19; as counted 21; maximum 27.

| Bound | Pack | This audit | Derivation | Classification |
|---|---|---|---|---|
| Theoretical minimum | 19 | **18** | 21 − R10 − R13 − R07 (PC5 makes R07 deferrable) | AI ANALYSIS |
| Realistic minimum | — | **19** | 21 − R13 − R07; R10 kept because replies by email involve a processor (B8). Note that R13 is removed only if the founder **removes** the safeguarding procedure that PROT:216 relies on, which lowers participant protection | AI ANALYSIS |
| As counted | 21 | 21 | 5 + 10 + 6 | SOURCE FACT |
| Maximum on stated conditions | 27 | **28** | 27 + R34 (RFDR:158) | SOURCE FACT + AI ANALYSIS |
| Maximum if a pre-test is an "interview" (FRAME:5) | — | **34** | 28 + R35 + R23 + R25 + R31 + R37 + R39 | AI ANALYSIS (depends on an OPEN reading) |
| Uncounted PT-stage questions | — | C6, C10 (and C10 possibly INV) | Not findings; legal questions the pack itself places before PT | SOURCE FACT |

The pack's assumption that FD-4, FD-8, FD-10 and FD-11 settle the range (PK:725) is incomplete: FD-7 (R07), the FRAME:5 reading and C8/C10 also move it.

### 7.5 Basis split of the 69

The task asked for a distinction between legal prerequisites, conditional legal requirements, founder safeguards, founder decisions, methodological requirements and documentation/governance. The split below uses the basis codes in RFDR and P2. **It is this author's classification (AI ANALYSIS), produced in the same session as the pack; it is not independent.**

| Basis | Meaning | Count | Findings |
|---|---|---|---|
| L | Legal prerequisite (unconditional) | 6 | R01, R03, R04, R05, R17, M1 |
| L? | Conditional legal requirement | 9 | R02, R06, R08, R09, R10, R16, NI-2, M4, M5 |
| FS | Founder safeguard | 4 | R07, R13, R40, R41 |
| FD | Founder decision | 11 | R12, R14, R15, R22, R32, R36, R44, R45, NI-5, M2, M3 |
| M | Methodological requirement | 22 | R19, R20, R21, R23–R31 (9), R33, R34, R35, R37, R38, R39, R46, R62, NI-1, NI-4 |
| D/G | Documentation or governance | 17 | R18, R42, R43, R47–R57 (11), R60, M7, M8 |
| **Total** | | **69** | 6 + 9 + 4 + 11 + 22 + 17 = 69 |

Pre-test set of 21 by basis: L 5 (R01, R03, R04, R05, M1) · L? 8 (R02, R06, R08, R09, R10, NI-2, M4, M5) · FS 2 (R07, R13) · FD 5 (R12, R14, R22, M2, M3) · M 1 (R21).

**Points of challenge in this split (AI ANALYSIS):**

- **NI-2** is L? here (Art. 30(5) depends on special-category data being processed), but RFDR:38 counts it among "5 [that] rest on legislation unconditionally". P1 [C4] corrected this; RFDR is unchanged by instruction. The 5-vs-6 difference between RFDR and this table is R17 and M1 in, NI-2 out.
- **R07** may move from FS to L if category (1) is engaged (4C).
- **R08** may move from L? to L under the ICO Art. 35(4) list (B10).
- **M6** (now outside the count) may be L? at INV (D1).
- **R13** is FS only while the safeguarding procedure is the founder's choice. No legal duty has been identified (LEGAL:41, UNVERIFIED).

---

## 8. Missing risks and unresolved questions

| # | Risk or question | Evidence and location | Why existing findings do not cover it | New finding or question? | Provisional severity / stage |
|---|---|---|---|---|---|
| X1 | **Joint control of gatekeeper distribution** | RECR:50 ("asked to send to all members… Distribution is logged"); PK:151 | C4 covers partners that "shape the study"; C5 covers notice timing. Neither covers MONIQ directing a gatekeeper's use of its own member data | Question (extend C4/C5) | Major / INV |
| X2 | **Mandatory DPIA via "invisible processing"** | ICO Art. 35(4) list (examples page); PK:259 route 6 | R08 treats a full DPIA as conditional; FD-8(a) treats it as optional | Question (extend C8); possible R08 basis change | Major / PD (before PT at latest) |
| X3 | **s. 30 exposure created by the narrow trigger** | MCA s. 30(1); PK:190, :224 | C9 asks whether the procedure "satisfies ss. 1–3 without discrimination", not whether it adequately prevents unapproved intrusive research | Question (extend C9) | Critical if the research is intrusive; else Minor / PT |
| X4 | **C1 → C9 dependency** ("intrusive" depends on lawful basis) | MCA s. 30(2) | Not drawn in Parts C or F | Question (link C1 and C9) | Major / PT |
| X5 | **Capacity-procedure records as health-inference data** | PK:199–200 | PK notes minimisation "to be checked", not Art. 9 | Design risk within R06 | Minor / PT |
| X6 | **R17 misplaced at DOC** | RFDR:136 | Stage scheme lacks a "within N days of PD" category | Correction (stage scheme) | Minor / PD + 21 days |
| X7 | **Is a cognitive pre-test an "interview" under FRAME:5?** | FRAME:5; PROT:63 | Noted for the pilot (PK §1.3 last row), not for the pre-test | Question (methodologist/founder) | Major / PT (changes range by up to 6) |
| X8 | **R34 conditional PT omitted from range** | RFDR:158 | PK range omitted it | Correction (Part F) | Minor / PT if conditional |
| X9 | **Participant payments and benefits/tax** | RECR §7 (RECR:92–100); FD-5 | No finding or question addresses effects on participants receiving benefits, or tax | Question | Minor / INV (before stating the thank-you) |
| X10 | **Purpose compatibility and household exemption for existing contacts** | Art. 2(2)(a), 5(1)(b), 6(4); RECR:43 | C5 covers notice articles only | Question (extend C5) | Major / INV for that route |
| X11 | **PECR "instigation" through gatekeepers** | PECR reg 22(2); DPA s. 122(5) | C13 is framed around direct sends | Question (extend C13) | Minor / INV |
| X12 | **Equality Act at INV** | EqA s. 29(1), (7); s. 20(6); PK C10 "PT" | M6 removed from count; C10 timed at PT | Question (retime C10) | Major if applicable / INV |
| X13 | **Explicit-consent accessibility at screening** | P2:111; Art. 9(2)(a) | Lost when PC3 moves R06 to PT | Correction (PC3) | Minor / PD |
| X14 | **Art. 33(5) breach log is unconditional; Art. 12A request periods unread** | Art. 33(5), 12(3) | M4 says "not read" | Verification update (PC10) | Minor / PD |
| X15 | **Non-independence of the whole chain** | PK:10; this audit's header | Acknowledged in every document, but no step yet obtains an independent view | Governance risk | Major / before any reliance on the documents for fieldwork |
| X16 | **Guidance currency** | ICO DPIA pages "under review" (DUAA) | No finding tracks guidance changes | Question / monitoring | Minor / before each stage |
| X17 | **ICO-list numbering mismatch** | ICO list cites "Article 14.5(b)"; UK Art. 14(5)(b) is omitted | Not noted anywhere | Note to advisers | Info |
| X18 | **Identifiability of "roles only" third parties** | LEGAL:50; DPA s. 3(3) | C6 assumes Art. 14 is engaged | Question (extend C6) | Minor / PT |

---

## 9. Claims that should not be relied upon yet

| # | Claim | Where | Why not | Classification |
|---|---|---|---|---|
| 1 | "MONIQ processes no data" when a gatekeeper forwards the invitation | PK:151; PK §2.4 route 1 | Joint-control question (B2, X1) | AI ANALYSIS + REQUIRES ADVICE |
| 2 | The founder's not-proceeding choice "keeps statutory approval routes out of scope" | PK:224, :408 | Depends on a procedure whose adequacy is unresolved (A8) | REQUIRES ADVICE |
| 3 | Principles 1–7 as closure evidence for R06 | PK:205–210 (PC3) | Untested; legal risks (A3–A8) | REQUIRES ADVICE |
| 4 | A full DPIA is a safeguard "above the legal minimum" | PK FD-8(a) | ICO Art. 35(4) list (B10) | OFFICIAL GUIDANCE + REQUIRES ADVICE |
| 5 | Accessible formats are only an implementation choice | PK:264–267 | EqA s. 20(6) if the Act applies (B7, D1) | REQUIRES ADVICE |
| 6 | The pre-test range is 19–27 | PK:721–723 | §7.4 | AI ANALYSIS |
| 7 | "Count effect: none" for PC5 | PK:229 | It changes the minimum | SOURCE FACT |
| 8 | Equality Act applicability can wait until PT | PK C10 | Could apply at INV (D1) | REQUIRES ADVICE |
| 9 | Art. 13(3) or Art. 14 is the whole question for existing contacts | PK:153, :257 | Purpose compatibility and household exemption (B3) | REQUIRES ADVICE |
| 10 | M4 rests on articles "not read" | PK §1.6 row 10 | Partly superseded (D5) | VERIFIED LAW |
| 11 | "RFDR §1.5" | PK:603 | Wrong section (PC12) | SOURCE FACT |
| 12 | RFDR's "5 unconditional legal findings" | RFDR:38 | Superseded by P1 [C4] and this split (§7.5) | SOURCE FACT + AI ANALYSIS |
| 13 | Any statement that HRA requirements are or are not engaged | RECR:44; PK C11 | HRA site inaccessible | OPEN |
| 14 | Any claim in the formal documents marked VERIFIED that rests on a `src/` file | MEMO; LEGAL | The files exist only in temporary storage; 4 are not sources | SOURCE FACT |
| 15 | Any agreement between this audit and the pack as corroboration | — | Same author | AI ANALYSIS |

---

## 10. Next steps in dependency order

Nothing here is authorised by this audit. Each step is for the founder to authorise or not.

| # | Step | Depends on | Unblocks | Who |
|---|---|---|---|---|
| 1 | **Decide whether to preserve sources** (FD-17 option (a) needs no advice; OGL copies of legislation.gov.uk and ICO text are now verifiable) | — | Auditability of every "VERIFIED" label | Founder |
| 2 | **Decide which advisers to engage, in what order, and a budget ceiling** (missing decisions 1–2) | — | Steps 4–7 | Founder |
| 3 | **Record the founder's view on this audit's PC verdicts** (Part B rows) | This audit; the pack | A consistent baseline | Founder |
| 4 | **Data-protection brief:** C1 with C9 linked (X4); C4/C5 with X1, X10, X11; C6 with X18; C8 with X2; C13; C10 retimed to INV (X12); M4 update (X14) | Step 2 | FD-3, FD-4, FD-8(a), PD stage | Founder commissions; adviser answers |
| 5 | **Capacity-law brief:** A1–A10; X3, X5; Scotland/NI (4C) | Step 4 (lawful basis) | FD-6, FD-8(c), R06, R07 basis | Founder commissions; adviser answers |
| 6 | **Deaf/BSL review:** E1–E8 plus the R06 principles (E4) and A4 | Step 2; quotes for FD-10 | FD-10, FD-14, R06 | Founder commissions; specialist answers |
| 7 | **Methodologist:** D1–D13, X7 (FRAME:5), FD-15 options | Step 2 | FD-1, FD-11, FD-13, FD-15; range | Founder commissions; methodologist answers |
| 8 | **Benefit and tax check on thank-yous** (X9) | — | FD-5 | Founder |
| 9 | **Founder decisions FD-1 to FD-12** in the pack's order, using steps 4–8 | Steps 4–8 | Invitation and pre-test materials | Founder |
| 10 | **Revised register version** (FD-21) incorporating Part B outcomes, the corrected range (§7.4) and the stage qualifiers (§7.3) | Steps 3, 9 | A working baseline | Founder authorises; author drafts |
| 11 | **An independent human review** of the register and procedure (X15) | Step 10 | Reliance for fieldwork | Founder commissions |

---

## 11. Exact evidence references and source URLs

### 11.1 Repository evidence (all at `6ac72e2`)

| Ref | Content (short) |
|---|---|
| PK:9 | Header gives "relevant Git commit" `cb954d7` |
| PK:98, :584 | M6 → Part C (PC11) |
| PK:135–165 | §2.1 R03; route table :151 (a), :153 (c); conclusion :159; PC1 :164; PC2 :165 |
| PK:167–210 | §2.2 R06; principles :188 (1), :189 (2), :190 (3), :198 (4), :199 (5), :200 (6), :201 (7); trade-off :203; PC3 :205 |
| PK:212–229 | §2.3 R07; rows :216 (1), :217 (2); "currently keeps (1) out of scope" :224; PC4 :228; PC5 :229 |
| PK:231–272 | §2.4 M1; route 4 :257; route 6 :259; Art. 12(1) and formats :264–267; PC6 :269 |
| PK:274–303 | §2.5 M7; copyright :292; OGL :293; PC7 :300 |
| PK:308–549 | Part A; FD-1 :326 … FD-21 :539; FD-8 "(c) keeps statutory approval routes out of scope" :408 |
| PK:563–573 | B2 dispositions (Merge :570; Withdraw :571) |
| PK:588–603 | B4 PC table; PC12 :603 |
| PK:607–625 | Part C; C10 :620 |
| PK:707–714 | Stage table |
| PK:721–725 | Pre-test range and its dependency statement |
| P2:92 | Stage code definitions |
| P2:111 | R06 "PD (if consent used at screening), else PT" |
| P2:401–408 | P2 §9.3 stage table |
| P2:205, :207 | M4, M6 rows |
| RFDR:32 | 64 active: 3 / 28 / 27 / 6 |
| RFDR:38 | "Only 5 rest on legislation unconditionally" |
| RFDR:129, :132, :135, :136 | R10, R13, R16, R17 rows |
| RFDR:144, :172, :182, :190, :192 | R20, R43, R53, R61, R63 severities |
| RFDR:158, :164, :165 | R34, R40, R41 conditional stages |
| RFDR:168, :188 | §3.3 heading; R59 row |
| RECR:24, :43, :44, :48, :50, :57, :60, :63, :75, :78, :92–100 | Additional needs excluded; founder network; NHS avoid; gatekeepers forward; "send to all members… logged"; commercial interest; thank-you; contact; residence; consent capacity; thank-yous and costs |
| LEGAL:38–41, :50, :86 | R14–R17; third parties as roles only; escalation contact |
| PROT:63, :65, :216 | Pre-test participants; BSL back-translation; safeguarding procedure |
| FRAME:5 | Framework "fixed before any interview is authorised… frozen… before the first interview" |

### 11.2 Legislation (read 2026-12-06; legislation.gov.uk, Open Government Licence v3.0)

| Provision | URL |
|---|---|
| MCA 2005 s. 1 | https://www.legislation.gov.uk/ukpga/2005/9/section/1 |
| MCA 2005 s. 2 | https://www.legislation.gov.uk/ukpga/2005/9/section/2 |
| MCA 2005 s. 3 | https://www.legislation.gov.uk/ukpga/2005/9/section/3 |
| MCA 2005 s. 30 | https://www.legislation.gov.uk/ukpga/2005/9/section/30 |
| AWI (Scotland) 2000 s. 51 | https://www.legislation.gov.uk/asp/2000/4/section/51 |
| MCA (NI) 2016 s. 134 | https://www.legislation.gov.uk/nia/2016/18/section/134 |
| UK GDPR Art. 2 | https://www.legislation.gov.uk/eur/2016/679/article/2 |
| UK GDPR Art. 4 | https://www.legislation.gov.uk/eur/2016/679/article/4 |
| UK GDPR Art. 6 | https://www.legislation.gov.uk/eur/2016/679/article/6 |
| UK GDPR Art. 12 | https://www.legislation.gov.uk/eur/2016/679/article/12 |
| UK GDPR Art. 13 | https://www.legislation.gov.uk/eur/2016/679/article/13 |
| UK GDPR Art. 14 | https://www.legislation.gov.uk/eur/2016/679/article/14 |
| UK GDPR Art. 26 | https://www.legislation.gov.uk/eur/2016/679/article/26 |
| UK GDPR Art. 28 | https://www.legislation.gov.uk/eur/2016/679/article/28 |
| UK GDPR Art. 30 | https://www.legislation.gov.uk/eur/2016/679/article/30 |
| UK GDPR Art. 33 | https://www.legislation.gov.uk/eur/2016/679/article/33 |
| UK GDPR Art. 35 | https://www.legislation.gov.uk/eur/2016/679/article/35 |
| DPA 2018 s. 3 | https://www.legislation.gov.uk/ukpga/2018/12/section/3 |
| DPA 2018 s. 122 | https://www.legislation.gov.uk/ukpga/2018/12/section/122 |
| PECR 2003 reg. 22 | https://www.legislation.gov.uk/uksi/2003/2426/regulation/22 |
| Equality Act 2010 s. 15 | https://www.legislation.gov.uk/ukpga/2010/15/section/15 |
| Equality Act 2010 s. 20 | https://www.legislation.gov.uk/ukpga/2010/15/section/20 |
| Equality Act 2010 s. 29 | https://www.legislation.gov.uk/ukpga/2010/15/section/29 |
| CDPA 1988 s. 29 | https://www.legislation.gov.uk/ukpga/1988/48/section/29 |
| CDPA 1988 s. 30 | https://www.legislation.gov.uk/ukpga/1988/48/section/30 |

### 11.3 ICO guidance (read from copies fetched 2026-12-06)

| Page | URL | Point relied on |
|---|---|---|
| What is processing for RAS purposes? | https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/the-research-provisions/what-is-processing-for-ras-purposes/ | Ethics approval as "indicative" evidence (:142–145) |
| How do the RAS provisions affect the principles and grounds for processing? | https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/the-research-provisions/how-do-the-ras-provisions-affect-the-principles-and-grounds-for-processing/ | Research-ethics consent "distinct from consent as a UK GDPR lawful basis" (:132) |
| Examples of processing "likely to result in high risk" | https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/accountability-and-governance/data-protection-impact-assessments-dpias/examples-of-processing-likely-to-result-in-high-risk/ | "Invisible processing"; "under review" notice |

The ICO URLs above are taken from links inside the local copies. The copies themselves are in session storage (`review09/`) and are not preserved in the repository.

### 11.4 Not accessed

| Item | Reason |
|---|---|
| hra.nhs.uk; hra-decisiontools.org.uk | HTTP 403 from this environment |
| Case law (CJEU joint control; UK capacity and copyright cases) | Not fetched; cited from recollection only, marked OPEN |
| UK GDPR Arts 12A, 15–22, 34; CDPA s. 178; MCA ss. 5, 31–33 (31–33 fetched earlier in this session but not re-read for this audit); Equality Act s. 19, s. 31, Sch. 2; WP248rev01; ICO direct-marketing guidance; OGL v3.0 licence text | Not read for this audit |
| Founder decisions D1–D5; earlier MONIQ concept documents | Not in the package |

---

*End of audit. AI analysis by the same system that wrote every document audited. Not legal advice and not independent human validation. Not committed or published. No founder decision has been made.*

# MONIQ Phase 0.9, Pass 1: pre-test blocker audit

| Item | Value |
|---|---|
| Date | 2026-12-06 |
| Status | **Working document, for founder review. Not approved.** Pass 1 only; Pass 2 has not started |
| Purpose | Record ChatGPT's preliminary dispositions of the 15 pre-test findings, and test each one against the published source documents and primary legal text |
| Source documents | The nine documents in `MONIQ/research/phase-0/`, read from GitHub at `d2042f3cec061b705e8800c7a9a9bd5455d2ae94` (byte-identical to `6cb574a`). Also `MONIQ/research/scratchpad/MONIQ-PHASE-0.9-RECONCILED-FOUNDER-DECISION-REGISTER.md` at the same commit, as the object of comparison only |
| Relevant Git commit | `d2042f3cec061b705e8800c7a9a9bd5455d2ae94` (branch `moniq/research-document-handover`) |
| Author of the analysis | An AI system (Claude), the same system that wrote all the source documents and the reconciled register. **Not independent human validation. Not legal advice.** |
| MONIQ verdict | **REVISE.** This document authorises no invitation, data collection, pre-test or other research activity |
| Revision | **Corrected 2026-12-06** (Pass 1 quality correction). First published in commit `6b028fc`. See "Change note" below. No disposition or conclusion was reversed |

### Document abbreviations

| Short | Document |
|---|---|
| LEGAL | `MONIQ-LEGAL-AND-ETHICS-READINESS.md` |
| PROT | `MONIQ-INTERVIEW-PROTOCOL-DRAFT.md` |
| RECR | `MONIQ-RECRUITMENT-AND-REPRESENTATION-PLAN.md` |
| REG | `MONIQ-PHASE-0.9-DEFINITIVE-ISSUE-REGISTER.md` |
| ADD | `MONIQ-PHASE-0.9-INDEPENDENT-CHALLENGE-ADDENDUM.md` |
| RFDR | `MONIQ-PHASE-0.9-RECONCILED-FOUNDER-DECISION-REGISTER.md` (scratchpad) |

Citations of the form `LEGAL:39` are line numbers in the file at commit `d2042f3`.

### Evidence labels used in this document

| Label | Meaning |
|---|---|
| **SOURCE** | What a published MONIQ document says, with its location |
| **LAW** | Primary legislative text read on legislation.gov.uk on 2026-12-06 |
| **GUIDANCE** | ICO guidance read on ico.org.uk on 2026-12-06 |
| **INFERENCE** | Reasoning by the AI author, not established by any source |
| **CHATGPT** | ChatGPT's preliminary disposition, as supplied by the founder |
| **OPEN** | Cannot be settled from the available material |

### Change note (Pass 1 quality correction, 2026-12-06)

The founder asked for four points to be checked and corrected. What changed, and why:

| # | Where | Original wording (commit `6b028fc`) | Correction | Effect on conclusions |
|---|---|---|---|---|
| C1 | R03 3a; R10 interpreter row; §7 | "Whether a third party becomes a controller by determining purposes **or** means"; interpreters "may… determine some means"; "Art. 26 not read" | The test is purposes **and** means, alone or jointly (Art. 4(7)); joint control is two or more controllers that "jointly determine the purposes and means" (Art. 26(1), now read); Art. 28(10) applies the same test. Determining some means alone does not make a party a controller. The processor / independent controller / joint controller distinction is set out explicitly | **None reversed.** R03 stays "Partly agree"; R10 stays "Agree". The interpreter point is narrowed: a professional code alone is less likely to make an interpreter a controller than the original wording implied (INFERENCE) |
| C2 | R07 table, 4, 5; §5.2 | The decision row was labelled "Founder safeguard… Before INV" without saying expressly that the gate is not law | The decision gate is labelled as a **project-imposed gate set by founder decision, not a legal requirement**. Seeking an opinion is not described as a statutory duty. Statutory approval appears only where a specific route requires it | **None reversed.** Stage unchanged; its basis is now stated explicitly |
| C3 | R08 table and bullets; §5.2 | "The screening may well conclude that a DPIA is required"; screening record "Before PD" | States expressly that health data alone does **not** make a full DPIA mandatory; the legal test remains whether processing is "likely to result in a high risk" (Art. 35(1)). The screening timing is explained as following from Art. 35(1)'s "prior to the processing", not from the guidance itself | **None reversed.** Full DPIA remains conditional statutory; the "genuinely open" assessment is kept |
| C4 | NI-2; §5.2 | "Nature: **Statutory**, provided health data is processed"; Art. 30(5) quoted as if the exemption simply "does not apply" | The exemption is lost only if one of Art. 30(5)'s conditions is **established**: processing likely to result in a risk, processing that is not occasional, or processing that includes special-category data. Whether hearing-related data is health data is itself an advice question (§6 Q2). Classified as **conditional statutory**. The "before first processing" timing stays a prudent recommendation, not a statutory rule | **Classification changed** from "Statutory" to "Conditional statutory". The recommendation to list NI-2 in any pre-test checklist is unchanged |

Corrected passages are marked **[C1]**–**[C4]** in the text.

---

## 1. What ChatGPT's assessment is, and what it is not

1. **Only the dispositions were supplied.** The founder supplied one word per finding (Accept, Amend or Unresolved). ChatGPT's reasoning was not supplied. This document records each disposition exactly and **does not attribute any reasoning to ChatGPT**. Where this document says what an "Amend" might need to change, that is the AI author's analysis (INFERENCE), not ChatGPT's.
2. **What the dispositions are measured against is assumed.** This document assumes "Accept" means "accept the treatment in RFDR §3" and "Amend" means "that treatment needs changing". This interpretation was not confirmed by the founder (OPEN).
3. **Neither assessment is independent human validation.** ChatGPT and Claude are both AI systems. Agreement between them is not corroboration, and disagreement does not show which is right.

### 1.1 ChatGPT's preliminary dispositions (recorded exactly as supplied)

| Finding | CHATGPT disposition |
|---|---|
| R01 | Accept |
| R02 | Amend |
| R03 | Amend |
| R04 | Accept |
| R05 | Amend |
| R06 | Unresolved |
| R07 | Amend |
| R08 | Amend |
| R09 | Accept |
| R10 | Amend |
| R12 | Accept |
| R13 | Amend |
| R14 | Accept |
| R21 | Accept |
| R22 | Accept |

Totals: Accept 7, Amend 7, Unresolved 1.

---

## 2. Is "15" a stable count? No. It is a conditional planning checklist

### 2.1 The two "15s" are different sets

| | RFDR §4.3 (Claude) | Set classified by ChatGPT |
|---|---|---|
| R10 (processors) | **Excluded**; "plus R10 if the pre-test uses a processor" | **Included** |
| NI-2 (Art. 30 record) | **Included** | **Not included** |
| The other 14 | Same | Same |

Both lists contain 15 items, but they are not the same 15. **NI-2 received no ChatGPT disposition.** This audit does not invent one. §4 assesses NI-2 separately.

### 2.2 Why no single number is stable

INFERENCE, supported by the source locations given:

1. **It depends on facts the package does not state:**
   - whether the pre-test screens or selects people (PROT:63 asks for BSL users, acquired loss and an older participant, which implies selection; RECR §6 is written for the main study);
   - whether the pre-test is recorded (PROT §3.2 is silent; LEGAL:52 allows recording "only if consented and needed");
   - which third parties take part (PROT:63 "with an interpreter"; PROT:65 a translator; PROT:223 captioning "by a human or automatic");
   - whether any session is in person (PROT:227).
2. **It depends on founder choices:** whether R13 and an ethics opinion (R07) are adopted as conditions; whether the scope is changed (R22); whether the pre-test includes BSL (RFDR FD-4).
3. **It depends on how the stage is defined.** "Before the pre-test" merges three different moments (§3): issuing an invitation, first receiving personal data, and running a session. Split that way, the items fall into different groups.
4. **Other findings could join** under realistic designs: R16 (third-party data in verbatim records) if the pre-test is recorded; R41 (in-person safety) if it is held in person; R15 and R19 if it includes BSL users, as PROT:63 and PROT:65 plan.
5. **Transparency has no finding of its own.** LEGAL R4 (privacy information under Art. 13) is open (LEGAL:28), and no REG finding owns it; it is covered only implicitly through R01–R05. A planning checklist should list the privacy notice as its own item (INFERENCE).

### 2.3 Scenario range (INFERENCE; illustrative, not a count)

| Scenario | Findings that must be resolved |
|---|---|
| Narrowest: English only, in person, not recorded, no screening beyond self-description, no processors, founder adopts no optional safeguards | About 14: R01, R02, R03, R04, R05 (reduced), R06, R07 (decision only), R08 (screening), R09, R12, R14, R21, R22, NI-2 |
| As PROT §3.2 is written: mixed groups, BSL with an interpreter, remote | About 20 to 21: the 14 above plus R10, R13 (if adopted), R15, R19, R36 (if Deaf involvement is a precondition), R16 (if recorded), plus R41 if any session is in person |

**Conclusion:** report the pre-test blockers as **a checklist with conditions attached to each item**, not as a fixed total. The figure "15" in RFDR, and ChatGPT's 15, should both be read that way.

---

## 3. Stages used in this audit

The RFDR label "ALL" merged three different moments. This audit separates them.

| Code | Stage | What triggers legal duties (LAW / INFERENCE) |
|---|---|---|
| **INV** | Issuing an invitation | **Via a gatekeeper** (RECR:48, "MONIQ does not receive member lists"): MONIQ processes no personal data by sending text to an organisation. The gatekeeper processes its own members' data, probably as its own controller (INFERENCE; LEGAL R14 open). **Directly** (founder's network, RECR:43; online communities, RECR:42): MONIQ uses contact details, which is "processing" (UK GDPR Art. 4(2): "collection, recording… use…") |
| **PD** | First receipt of personal data | A reply, expression of interest or screening answer. Art. 13(1): information must be given "at the time when personal data are obtained" |
| **PT** | Running a cognitive pre-test session | Consent to take part, the session itself, any recording, interpreter or captioning |
| **LATER** | Pilot, main interviews or analysis | — |

### 3.1 Invitation versus personal-data collection

- **LAW.** Data-protection duties attach to processing (Art. 4(2)). Sending a text to a gatekeeper is not, by itself, processing of participants' data by MONIQ (INFERENCE).
- **INFERENCE.** But an invitation exists to produce replies, and replies are personal data. A reply from someone who describes themselves as "deaf" or "hard of hearing" (RECR:76 makes this the eligibility test) probably reveals health status (LEGAL:13, Art. 4(15); INFERENCE, ADVICE). The Art. 13 notice must be available "at the time when personal data are obtained", and RECR:61 already requires the invitation to describe data handling.
- **Practical consequence (INFERENCE).** Anything needed at **PD** has to be **ready before INV**, even though the legal trigger is PD. The distinction matters mainly for what must be **done** (for example, a record of processing that is **in place**) versus what must be **decided and written** (basis, controller, notice) before the invitation goes out.
- **Direct invitations are different.** Writing to contacts the founder already holds is itself processing. Art. 14 (data not obtained from the data subject) may then apply, with information due "at the latest at the time of the first communication" (Art. 14(3)(b), LAW). **Whether Art. 14 applies to the founder's existing contacts requires legal verification.** Whether electronic-communications rules (PECR) apply to research invitations was **not checked**.

---

## 4. Finding-by-finding assessment

Each finding has the same eight elements: (1) issue; (2) source; (3) ChatGPT's disposition; (4) nature; (5) stage blocked; (6) evidence that would close it; (7) what remains unresolved; (8) whether specialist legal advice is needed. Element 3a is this audit's own view of that disposition (INFERENCE).

### R01: Lawful basis and special-category condition

1. **Issue.** No Art. 6 lawful basis and no Art. 9 condition has been chosen. The research (RAS) route is doubtful and untested against the ICO's four criteria (REG:124).
2. **Source.** LEGAL:14–16 (L2–L4), LEGAL:26–27 (R2, R3, both "Open"). LAW: Art. 6(1); Art. 9(1)–(2); Art. 9(2)(a) "explicit consent… for one or more specified purposes"; Art. 9(2)(j) requires processing "in accordance with Article 84B"; DPA 2018 Sch. 1 para. 4 requires "public interest" (LEGAL:15).
3. **ChatGPT:** Accept.
   - 3a. **Agree.** One refinement (INFERENCE): the basis must cover screening and pre-test processing as well as the main study, because both are processing of probably-health data.
4. **Nature.** **Statutory** (a basis and a condition are legally required). The **choice** between them needs advice.
5. **Stage.** Legal trigger **PD**; must be decided and written before **INV** (§3.1).
6. **Closing evidence.** A written record naming one Art. 6 basis and one Art. 9 condition for each processing activity (screening, pre-test, pilot, main study). If RAS is relied on, a written analysis against Art. 84B and the ICO four criteria.
7. **Unresolved.** Whether RAS is available to founder-led product discovery (the ICO excludes cases where "the only uncertainty is commercial", REG/ADD evidence; OPEN). Whether "Deaf" as a cultural self-description is health data (OPEN).
8. **Advice.** **Yes**: qualified data-protection adviser.

### R02: Withdrawal, anonymisation, key file and deadline

1. **Issue.** Withdrawal, anonymisation, the key file and retention are not defined against each other. A "withdrawal deadline" sits alongside pseudonymised retention (REG:125).
2. **Source.** LEGAL:47 ("Encrypted key file; deleted at the stated date": no date is stated anywhere); LEGAL:67 ("Withdrawal deadline"); LEGAL:29 (R5 "UNVERIFIED this round"); PROT:86 and PROT:192. LAW: Art. 7(3) "right to withdraw… at any time… as easy to withdraw as to give consent"; Art. 13(2)(c) withdrawal information where the basis is Art. 6(1)(a) or 9(2)(a). GUIDANCE (cited in REG/ADD): pseudonymised information is still personal information.
3. **ChatGPT:** Amend.
   - 3a. **Agree that it needs amending** (INFERENCE). RFDR already marks it conditional (L? / FS). The amendment probably needed is to separate two things RFDR merged:
     - the **statutory** part, which exists only if consent is the basis (Art. 7(3), 13(2)(c));
     - the **ethical** participation-withdrawal rule, which is needed whatever the basis.
   - A deadline for withdrawing **data** is legally doubtful if consent is the basis, because Art. 7(3) says "at any time". A cut-off after genuine anonymisation is different, because anonymous data is no longer personal data (INFERENCE; ADVICE).
4. **Nature.** **Conditional statutory** (on R01), plus **founder safeguard / ethics**.
5. **Stage.** **PD** (the notice at first collection must describe withdrawal if consent is the basis). Wording is fixed before **INV**.
6. **Closing evidence.** One written data-lifecycle rule: collection → pseudonymisation → key file → anonymisation event (defined) → deletion → what withdrawal does at each point. Consistent wording in LEGAL §3–§4 and PROT A2/G2.
7. **Unresolved.** The basis (R01); what counts as anonymisation for interview narratives, which can identify people by their content (OPEN).
8. **Advice.** **Yes**.

### R03: Controller

1. **Issue.** No controller is identified (REG:126).
2. **Source.** LEGAL:25 (R1, "Open"; "joint-controller risk if a partner organisation shapes the study"). RECR:37 ("Partner on design"). LAW: Art. 4(7) controller "alone or jointly with others, determines the purposes and means"; Art. 13(1)(a) identity and contact details; Art. 30(1) "each controller".
3. **ChatGPT:** Amend.
   - 3a. **Partly agree** (INFERENCE). Naming the controller is a founder decision. The amendment probably needed is to treat as **separate questions requiring advice**:
     - **[C1] The legal test.** A controller is the person or body that, "alone or jointly with others, determines the purposes **and** means of the processing" (Art. 4(7), LAW). Three roles must be kept apart:
       - **processor:** processes personal data "on behalf of the controller" (Art. 4(8));
       - **independent controller:** determines the purposes and means of its own processing, separately from MONIQ;
       - **joint controller:** "two or more controllers jointly determine the purposes and means of processing" (Art. 26(1), LAW, read 2026-12-06).
     - **Joint control** is possible if a Deaf-led organisation "partners on design" (RECR:37), **only if** that partnership amounts to jointly determining the purposes and means of the processing. Advising on question wording alone may not (INFERENCE; ADVICE).
     - **Whether a processor becomes a controller.** Art. 28(10) uses the same test: a processor that infringes the Regulation "by determining the purposes and means of processing" is "considered to be a controller in respect of that processing". Deciding some technical or practical means while acting on MONIQ's instructions does not, on that wording, make a party a controller (INFERENCE; ADVICE).
     - RFDR treated R03 as resolved simply by naming someone.
4. **Nature.** **Statutory** (identity must be given). Identification itself is a **founder decision**.
5. **Stage.** **INV** (the invitation must give "a contact", RECR:63, and the identity is needed in the Art. 13 notice at PD).
6. **Closing evidence.** A written statement of the controller's legal identity and contact details. A short role analysis for each partner organisation and third party.
7. **Unresolved.** Individual or company (RFDR FD-3); whether any partner organisation is involved in design (OPEN).
8. **Advice.** **Limited**: only on joint control and role allocation.

### R04: Retention

1. **Issue.** No retention periods are set (REG:127).
2. **Source.** LEGAL:31 (R7, "Open (owner and advice)"); LEGAL:57; LEGAL:47 ("deleted at the stated date"). LAW: Art. 13(2)(a) "the period for which the personal data will be stored, or if that is not possible, the criteria used to determine that period"; Art. 5(1)(e) "no longer than is necessary".
3. **ChatGPT:** Accept.
   - 3a. **Agree.** The finding needs a period **or criteria** for each data type, including screening data from people not selected.
4. **Nature.** **Statutory.**
5. **Stage.** **PD**; written before **INV**.
6. **Closing evidence.** A retention table in LEGAL §3 covering: contact details, key file, screening answers (selected and not selected), recordings, transcripts, BSL video, consent records.
7. **Unresolved.** Periods (RFDR FD-9); interaction with R02.
8. **Advice.** **Helpful, not essential**: criteria-based retention is within the founder's competence; review by an adviser is prudent.

### R05: Screening data

1. **Issue.** Screening data is not covered. The selection rule needs priority-group information from respondents before they consent to take part, including from people who are not selected (REG:128).
2. **Source.**
   - RECR:86 is a selection rule that depends on knowing whether a respondent is in an uncovered priority group.
   - The groups at RECR:19–27 include BSL use, acquired loss, living alone, deafblindness, additional needs including mental health, and technology use.
   - RECR:84: the recruitment log records "eligibility; selection reason… No names".
   - LEGAL §3 (LEGAL:45–53) has no screening row.
   - For the pre-test, PROT:63 implies selection by group.
3. **ChatGPT:** Amend.
   - 3a. **Agree** (INFERENCE). The finding's **content depends on the actual screening and selection process**, which is not defined for the pre-test. RFDR treated it as a fixed statutory blocker. The amendment probably needed:
     - (a) **First-come self-selection** with only a self-description (RECR:76): screening data is minimal, but probably still health data.
     - (b) **Priority-group selection** (RECR:86): more data, some of it special category (health; possibly mental health and disability), from people who are not selected.
     - (c) **Pre-test purposive selection** (PROT:63): similar to (b), on a small scale.
     - Statutory duties apply in each case. What must be designed differs.
   - Also: "No names" (RECR:84) does not make the log anonymous if it can be linked to a respondent to offer them a slot (INFERENCE; Art. 4(5) pseudonymisation not re-read).
4. **Nature.** **Statutory** (Arts 5, 6, 9, 13 apply to any screening data). Its **scope is conditional** on the process.
5. **Stage.** **PD.**
6. **Closing evidence.** A written screening design: the questions asked, why each is needed, the basis, the notice, where it is stored, and when non-selected respondents' data is deleted. One version for the pre-test, one for the main study.
7. **Unresolved.** How pre-test participants will be selected (OPEN); whether self-description alone is health data (OPEN).
8. **Advice.** **Yes**, on the health-data question and minimisation.

### R06: Mental capacity

1. **Issue.** The approach to mental capacity is unclear. Adults who may lack capacity are not clearly excluded (REG:129).
2. **Source.** RECR:78 ("handled supportively, with an accessible process and adjustments first"); RECR:24 (additional-needs group). LAW: MCA 2005 s. 30(1) "Intrusive research carried out on, or in relation to, a person who lacks capacity to consent to it is unlawful unless…"; s. 30(2) "Research is intrusive if it is of a kind that would be unlawful if it was carried out (a) on or in relation to a person who had capacity to consent to it, but (b) without his consent"; s. 1(2)–(3); s. 3(1)(d) "by talking, using sign language or any other means". AWI (Scotland) 2000 s. 51; MCA (NI) 2016 s. 132 (both read previously; RFDR §5.2).
3. **ChatGPT:** Unresolved.
   - 3a. **Agree.** RFDR also marked it unresolved.
4. **Nature.** **Conditional statutory / requires legal advice.** Whether the study is "intrusive" under s. 30(2) is not settled. INFERENCE: it may depend on whether consent is the legal basis for processing health data (R01). The interim not-proceeding rule is a **founder safeguard**.
5. **Stage.** **PD** if explicit consent is used at screening; otherwise enrolment before **PT**. Eligibility wording is fixed before **INV**.
6. **Closing evidence.** (a) Written advice on intrusiveness for England and Wales, and on AWI s. 51 and MCA (NI) 2016 if those jurisdictions are in scope. (b) A presumption-based, communication-supported procedure that does **not** treat Deafness, hearing loss, BSL use or communication difficulty as a lack of capacity. (c) A not-proceeding end-point.
7. **Unresolved.** Intrusiveness; whether interviews are "psychological research" under AWI s. 51; NI commencement and s. 134; whether the 2007 Code is still current; jurisdictional scope (RFDR FD-6).
8. **Advice.** **Yes.** This is the item most dependent on qualified advice.

### R07: Ethics review route

1. **Issue.** The ethics review route is undecided. HRA requirements are unverified (REG:130).
2. **Source.** LEGAL:39 (R15): "**No legal requirement identified** for private, non-NHS research with consenting adults (INFERENCE; UNVERIFIED)… Whether to seek an external ethics opinion (good practice): owner decision". RECR:44 (NHS routes "Avoid").
3. **ChatGPT:** Amend.
   - 3a. **Agree** (INFERENCE). RFDR already separated the decision from the opinion, but stated it compactly. The amendment probably needed is to set out **four different things**:

| Element | What it is | Nature | Stage |
|---|---|---|---|
| (a) Deciding **whether** to seek an ethics opinion, and for which stages | A founder decision | **[C2] Project-imposed gate set by founder decision. Not a legal requirement** | Before **INV**, as a project gate: an opinion, if sought, would usually review invitation materials (INFERENCE). No law identified requires this decision to be made at any particular time |
| (b) **Obtaining** an opinion, if (a) says yes | External review | Founder safeguard (**not** a statutory duty for private, non-NHS research with capacitous adults on current evidence; LEGAL:39, UNVERIFIED) | The stage the founder designates |
| (c) **Statutory** approval, only where a specific route requires it | MCA 2005 s. 30(1) (intrusive research involving people who lack capacity is unlawful unless its conditions, including approval, are met); HRA/NHS routes (requirements UNVERIFIED) | Conditional statutory: applies only if that route is engaged | Only if capacity-affected adults or NHS routes are involved. Both are currently intended to be avoided (RECR:44; R06 interim rule) |
| (d) Using an opinion as **evidence** for the RAS "scientific method" criterion | Supporting evidence | Guidance-based (ICO criteria) | Only if RAS is relied on (R01) |

4. **Nature.** **[C2]** Seeking an opinion is a **founder safeguard**, not a universal statutory requirement. Statutory approval arises only if a specific route in (c) is engaged.
5. **Stage.** The decision (a) blocks **INV** as a **project gate chosen by the founder, not by law**. Any opinion obtained under (b) blocks only the stage the founder designates. Statutory approval under (c) blocks only the activity that engages that route.
6. **Closing evidence.** A dated founder decision stating whether an opinion will be sought, from whom, and which stages it must precede. Confirmation that no NHS route and no capacity-affected participants are involved.
7. **Unresolved.** HRA requirements (the HRA site could not be accessed from this environment); whether an opinion is needed to support RAS (OPEN).
8. **Advice.** **Limited**: only on whether any statutory or HRA trigger applies.

### R08: DPIA

1. **Issue.** No DPIA has been done. Whether one is mandatory is unresolved (REG:131).
2. **Source.** LEGAL:18 (L6); LEGAL:35 (R11, "Recommend doing one").
   - LAW: Art. 35(1): where processing "is likely to result in a high risk… the controller shall, **prior to the processing**, carry out an assessment".
   - GUIDANCE (ICO DPIA guidance, which displays a notice that it is "under review" because of the Data (Use and Access) Act):
     - "the question for these initial screening purposes is whether the processing is of a type likely to result in a high risk";
     - "In most cases, a combination of two of these factors indicates the need for a DPIA. However, this is not a strict rule";
     - "you should document your reasons";
     - "If in any doubt, we would always recommend that you do a DPIA".
3. **ChatGPT:** Amend.
   - 3a. **Agree** (INFERENCE). The amendment needed is to separate:

| | Screening record | Full DPIA |
|---|---|---|
| What it is | A short, dated document asking whether the processing is likely high risk, and giving reasons | The full assessment under Art. 35(7) |
| Basis | **Guidance** ("document your reasons") | **Statutory** if the screening concludes "likely high risk" (Art. 35(1)); otherwise a **founder safeguard** |
| When | Before **PD**. **[C3]** The guidance sets no timing of its own; the timing follows from Art. 35(1): if a DPIA is required it must come "prior to the processing", so whether one is required has to be decided first (INFERENCE) | "Prior to the processing", so before **PD**, **if** required |

   - **[C3]** Processing health data does **not**, by itself, make a full DPIA mandatory. The legal test is whether the processing is "likely to result in a high risk" (Art. 35(1)). ICO guidance treats a combination of factors as usually indicating that test is met, and says this "is not a strict rule". On that guidance, the screening could conclude either way (INFERENCE):
     - "Sensitive data or data of a highly personal nature" is present (health data).
     - A second ICO factor is arguable. The ICO describes vulnerability as arising where "circumstances may restrict their ability to freely consent or object… or to understand". Communication barriers *may* engage this. Being Deaf or having hearing loss does **not**, by itself, make someone vulnerable.
     - If automatic transcription or captioning is used (PROT:223), "innovative technology" may also be arguable.
   - So the statutory status of a full DPIA is **genuinely open**: neither automatically mandatory nor merely optional. It depends on the high-risk judgement, which needs specialist input.
4. **Nature.** **Guidance-based** (screening). **Conditional statutory** (full DPIA).
5. **Stage.** **PD.**
6. **Closing evidence.** A dated screening record with reasons. If the screening concludes high risk, or the founder adopts it anyway, a DPIA under Art. 35(7).
7. **Unresolved.** Whether the processing is likely high risk (OPEN); whether ICO guidance will change after the DUAA review.
8. **Advice.** **Yes**: a data-protection specialist for the high-risk judgement.

### R09: Research-participation consent versus UK GDPR consent

1. **Issue.** Research-participation consent and UK GDPR consent are not distinguished (REG:132).
2. **Source.** LEGAL:59–69 (§4 lists participation, mode, recording, quotations, findings summary, future contact and withdrawal deadline as one set of "separate ticks"); PROT:80–87 (A2).
   - LAW: Art. 4(11) (definition of consent); Art. 7(2) "the request for consent shall be presented in a manner which is clearly distinguishable from the other matters".
   - GUIDANCE (ICO, RAS provisions page): research consent and common-law consent "are both distinct from consent as a UK GDPR lawful basis… Don't confuse this with UK GDPR consent"; "in most cases, consent is not the most appropriate lawful basis".
3. **ChatGPT:** Accept.
   - 3a. **Agree.**
4. **Nature.**
   - **Guidance-based** (ICO's distinction).
   - **Conditional statutory**: Art. 7(2) applies only if consent is the basis.
   - The participation consent itself is an **ethics** requirement.
5. **Stage.** **PD** for any screening consent; enrolment before **PT** for participation consent.
6. **Closing evidence.** A consent form whose sections are labelled by function:
   - (a) agreement to take part (ethics);
   - (b) UK GDPR consent or explicit consent, **only if** that is the basis;
   - (c) optional choices (recording, quotations, future contact), each labelled with what it legally is.
7. **Unresolved.** It depends on R01. If consent is not the basis, the form must avoid implying that it is.
8. **Advice.** **Yes** if consent is chosen as the basis; otherwise helpful.

### R10: Processors, recording, transcription and transfers

1. **Issue.** Processor status, contracts, recording, transcription and transfers are all unresolved (REG:133).
2. **Source.**
   - LEGAL:32 (R8): "any transcription service is a processor".
   - LEGAL:37 (R13): "Processors (coder 2, interpreters, transcribers) need a written contract under Art. 28 (UNVERIFIED this round)".
   - LEGAL:53: BSL video translation "under a processor contract".
   - PROT:63 (pre-test with an interpreter); PROT:65 (qualified translator; back-translation); PROT:223 (captioning "by a human or automatic"); PROT:227 (relay).
   - LAW:
     - Art. 4(8): processor "processes personal data on behalf of the controller";
     - Art. 28(1) (sufficient guarantees);
     - Art. 28(3) (contract "or other legal act");
     - Art. 28(10) (a processor that determines purposes and means is a controller for that processing).
3. **ChatGPT:** Amend.
   - 3a. **Agree** (INFERENCE). LEGAL R13 treats every third party as a processor. That is not safe for all of them, and the roles differ:

| Party | Likely role (INFERENCE; requires legal verification) | Pre-test relevance |
|---|---|---|
| BSL interpreter engaged and paid by MONIQ for a session | Probably a processor: interprets on MONIQ's behalf. **[C1]** Registered interpreters follow their own professional code, which governs **how** they work. On the Art. 4(7) test (purposes **and** means), a professional code alone is unlikely to make the interpreter a controller of the session data; an independent-controller role would require the interpreter to determine its own purposes, for example keeping records for its own professional or regulatory reasons (INFERENCE). OPEN; ADVICE | **Yes** if any pre-test participant uses BSL (PROT:63) |
| Interpreting agency supplying the interpreter | Probably a processor; the interpreter is then its staff or a sub-processor (Art. 28(2), (4) not re-read) | As above |
| BSL translator (materials) | Translating MONIQ's own materials involves **no participant data**, so no processor role | Yes, but not a data-protection matter |
| BSL translator (participant video) | Processor (LEGAL:53) | Only if BSL responses are recorded |
| Human transcriber or captioner (CART) | Processor | If the pre-test is recorded or captioned |
| Automatic captioning or transcription software | The **vendor** is a processor if it receives data; possible international transfer (Art. 13(1)(f), Art. 45A regime; ADVICE) | If used (PROT:223) |
| Video-call platform | Processor (INFERENCE) | **Yes** if any pre-test session is remote |
| Online form or email tool for replies | Processor (INFERENCE) | **Yes** at **PD** if replies come through such a tool |
| Telephone relay service chosen by the participant (PROT:227) | **Not** MONIQ's processor: the participant chooses and uses it (INFERENCE) | If used |
| Coder 2 (LEGAL:37) | Depends on the engagement: acting under the controller's authority (Art. 29, not re-read) or as a processor | No (analysis stage) |

   - The amendment probably needed:
     - (a) Replace "processors (coder 2, interpreters, transcribers)" with a role table like this one.
     - (b) Recognise that **R10 can block PD**, not just the pre-test, because form, email and video tools are likely processors.
     - (c) Do not treat interpreters and relay services as interchangeable.
4. **Nature.** **Conditional statutory** (Art. 28 applies wherever a processor is used). The role analysis needs **advice**.
5. **Stage.** The first activity that uses each party. Probably **PD** (form or email tools), and **PT** (video platform; interpreter if BSL).
6. **Closing evidence.** A role table; a written contract or terms meeting Art. 28(3) with each processor; a data-location and transfer check for each tool.
7. **Unresolved.** Which tools and parties the pre-test will actually use (OPEN); interpreter role (OPEN); transfer mechanisms (OPEN).
8. **Advice.** **Yes.**

### R12: Accuracy of the participant disclosure

1. **Issue.** The accuracy of the participant disclosure ("Nothing has been built"; "We genuinely haven't decided") is unconfirmed (REG:135).
2. **Source.** PROT:76 (A1), PROT:196 (G3: "This may be said only while it is true"), RECR:56 (the invitation "must state… that nothing has been built"). ADD §4 and RFDR rely on concept documents **not in the published package** for the facts about earlier MONIQ concepts and Second Sight.
3. **ChatGPT:** Accept.
   - 3a. **Agree.**
4. **Nature.** **Founder factual confirmation**, plus **ethics** (honesty of disclosure). No specific statutory provision was identified. Whether general fairness or transparency duties (Art. 5(1)(a), not re-read) are engaged by statements about product status is OPEN and probably secondary (INFERENCE).
5. **Stage.** **INV** (RECR:56 puts the statement in the invitation).
6. **Closing evidence.** The founder's written answers to RFDR FD-2 (a)–(h). A line-by-line check of A1, G3 and the invitation text against those answers.
7. **Unresolved.** Every fact in FD-2.
8. **Advice.** **No.**

### R13: Safeguarding escalation contact

1. **Issue.** No safeguarding escalation contact is named (REG:136).
2. **Source.** LEGAL:86 ("A named escalation contact must be decided (owner)"); LEGAL:41 (R17: "No specific legal duty identified (UNVERIFIED)"); PROT:216 ("follow the safeguarding procedure (Legal and Ethics doc, §6)").
3. **ChatGPT:** Amend.
   - 3a. **Agree** (INFERENCE). RFDR put R13 in the "ALL" group ("if adopted; recommended"). That is internally inconsistent:
     - **(a) It is conditional.** No legal duty has been identified, so it blocks only if the founder adopts it.
     - **(b) The documents already rely on it.** PROT:216 and LEGAL:86 already say a procedure is followed and a contact "must be decided". As drafted, the documents depend on it. So while those texts stand, it is a requirement of the package itself.
     - **(c) It blocks only live sessions.** A safeguarding route is needed when a participant could disclose risk, which is in a live session (**PT**). It is not needed for issuing an invitation or receiving a reply.
   - The amendment probably needed: classify R13 as a **founder safeguard** that the current drafts already adopt; move its stage to **PT**; record that the founder may remove it only by changing PROT §5 and LEGAL §6 explicitly.
4. **Nature.** **Founder safeguard** (already adopted in the drafts).
5. **Stage.** **PT.**
6. **Closing evidence.** A named contact and a one-page procedure covering current risk, immediate danger and distress, including what happens when risk is disclosed in BSL or text.
7. **Unresolved.** Whether any legal duty arises (LEGAL R17, UNVERIFIED); whether the local fire-and-rescue checks cited at LEGAL:83 are available.
8. **Advice.** **No legal advice needed** on current evidence. A safeguarding practitioner's review would be prudent.

### R14: Interviewer

1. **Issue.** The interviewer has not been decided (REG:137).
2. **Source.** PROT:38 ("A non-founder interviewer is preferred (owner decision)"); PROT:76 ("I'm [name]… [I / the person leading it] has a commercial interest").
3. **ChatGPT:** Accept.
   - 3a. **Agree.** RFDR also accepted ADD's downgrade to Minor.
4. **Nature.** **Operational** founder decision, with a **methodological** effect (interviewer effects).
5. **Stage.** **PT.** Also **INV** if the invitation names the person running sessions.
6. **Closing evidence.** A named interviewer; A1 completed accordingly; a record of their training in the pre-test technique (PROT:64).
7. **Unresolved.** Nothing beyond the decision.
8. **Advice.** **No.**

### R21: O-A uses a banned word

1. **Issue.** The preferred opening question O-A uses a word the protocol itself bans (REG:149).
2. **Source.**
   - PROT:40: "Words deliberately avoided in the interviewer's own wording before Part E: **hear**, listen, sound, conversation, speech…".
   - PROT:54: O-A begins *"I'd like to **hear** about real times, not imagined ones."*
   - O-A is interviewer wording, and it is used in Part B (PROT:95, B1), which comes before Part E.
3. **ChatGPT:** Accept.
   - 3a. **Agree.**
4. **Nature.** **Methodological** (internal consistency).
5. **Stage.** **PT.** The pre-test tests the candidate wording, so fix it first.
6. **Closing evidence.** A corrected O-A with no banned word (for example, replacing "hear about" with "learn about"; INFERENCE, a suggestion only). A recorded check of every interviewer line before Part E against PROT:40.

**Does O-A actually violate the rule?** Yes, literally (SOURCE):

- The rule names "hear" without exception.
- PROT:40 allows banned words only "if the participant introduces them", which does not apply to an opening question.
- In "hear about", "hear" is idiomatic and does not refer to sound. So the **priming risk** may be small (INFERENCE).
- The protocol's own rule makes no idiomatic exception, so the violation stands. Using an auditory verb in the first sentence put to Deaf participants is also a respect issue, separate from priming (INFERENCE).

O-B (PROT:55) contains no banned word.

7. **Unresolved.** Whether to fix O-A before the pre-test or test the idiom's effect. Because the protocol's own rule forbids it, fixing it first is the consistent course (INFERENCE).
8. **Advice.** **No.** Methodologist.

### R22: Research scope

1. **Issue.** The study's scope is "missing information" (receiving information). Expressive communication (being understood), participation, effort, fatigue and attitudes are reachable only through probes and the sweep. The pre-test checks channel cueing, not problem-type coverage (REG:150).
2. **Source.**
   - PROT:33: the opening question "asks about *missing something that mattered*, which is the study's object".
   - PROT:18 (IQ1 "situations involving inaccessible information").
   - PROT:66: the decision rule adopts the candidate "whose paraphrases most often match **the intended meaning**".
3. **ChatGPT:** Accept.
   - 3a. **Agree.**
4. **Nature.** **Founder decision** (the research object) with **methodological** input.
5. **Stage.** **PT.** It also affects **INV**, because the invitation describes what the study is about (RECR:56–58, RECR:68).
6. **Closing evidence.** A recorded founder decision: retain, broaden, or adopt the bounded middle option (RFDR FD-1). If retained, a written acceptance of the stated limitation. A pre-test plan whose decision rule refers to the chosen scope.
7. **Unresolved.** The choice itself. Whether the pre-test should add a probe for problem types outside the scope (methodologist).
8. **Advice.** **No.**

**Does R22 require a founder decision before the opening-question pre-test? Yes** (INFERENCE from PROT:33 and PROT:66):

- The pre-test's decision rule judges each candidate by whether participants' paraphrases match "the intended meaning".
- The intended meaning **is** the study's object (PROT:33).
- If the scope changes, for example to include being understood, the intended meaning changes, and both candidates may then fail by design.
- Running the pre-test first would test the questions against a target that may move.
- The decision can be brief: an explicit "retain the current scope, accepting its limitation" is enough to settle it. What is not enough is leaving it undecided.

### NI-2: Art. 30 record of processing (not classified by ChatGPT)

- **No ChatGPT disposition was supplied.** This section gives only this audit's view.
- **Source.** LEGAL:17 (L5), LEGAL:34 (R10, "To prepare").
- **LAW.** Art. 30(1): "Each controller… shall maintain a record of processing activities". Art. 30(5): that obligation does "not apply to an enterprise or an organisation employing fewer than 250 persons **unless** the processing it carries out is likely to result in a risk to the rights and freedoms of data subjects, the processing is not occasional, or the processing includes special categories of data".
- **[C4] Conditional analysis.** If MONIQ's controller employs fewer than 250 people, the exemption is **lost only if at least one of those three conditions is established**:
  - **Special categories:** applies if the data includes data concerning health. That is likely for hearing status, devices and health-care experiences (LEGAL:13), but it is **not yet established**; it is §6 Q2 and needs advice.
  - **Not occasional:** arguable for a recruitment-and-interview programme over several months (INFERENCE).
  - **Likely to result in a risk:** arguable, and linked to the R08 screening (INFERENCE).
- **Nature.** **Conditional statutory.** The record is a legal requirement once any Art. 30(5) condition is established. Until then, keeping one is a prudent **founder safeguard**. The earlier wording ("Statutory, provided health data is processed") overstated certainty.
- **Stage.** INFERENCE: **PD**. Art. 30(1) requires a record to be "maintained"; it states no start date, so "before first processing" is a **prudent timing recommendation, not a statutory rule**.
- **Advice.** **No** for preparing it. A template from the regulator would suffice (not checked).
- **Recommendation (INFERENCE).** It should appear in any pre-test checklist. Its absence from the set ChatGPT classified should be confirmed with the founder as either deliberate or an omission.

---

## 5. Summary tables

### 5.1 Dispositions and this audit's view

| ID | CHATGPT | This audit (INFERENCE) | Main point of difference from RFDR |
|---|---|---|---|
| R01 | Accept | Agree | — |
| R02 | Amend | Agree | Separate statutory withdrawal (only if consent) from ethical withdrawal |
| R03 | Amend | Partly agree | Add a joint-control and role analysis; naming alone does not close it |
| R04 | Accept | Agree | — |
| R05 | Amend | Agree | Content depends on the actual screening process; three designs |
| R06 | Unresolved | Agree | — |
| R07 | Amend | Agree | Four distinct elements; only the decision blocks INV |
| R08 | Amend | Agree | Screening record (guidance) vs full DPIA (conditional statutory, genuinely open) |
| R09 | Accept | Agree | — |
| R10 | Amend | Agree | Role table; can block PD; interpreters ≠ relay; included by ChatGPT, excluded by RFDR |
| R12 | Accept | Agree | — |
| R13 | Amend | Agree | Founder safeguard already adopted in the drafts; blocks PT, not INV |
| R14 | Accept | Agree | — |
| R21 | Accept | Agree | Literal violation confirmed |
| R22 | Accept | Agree | A founder decision is required before the pre-test |
| NI-2 | *(none)* | Should be listed | Omitted from ChatGPT's set |

### 5.2 Nature and earliest stage

| ID | Nature | INV | PD | PT | Advice |
|---|---|---|---|---|---|
| R01 | Statutory | Decide and write | **Blocks** | — | Yes |
| R02 | Conditional statutory + ethics | Write | **Blocks** | — | Yes |
| R03 | Statutory + founder decision | **Blocks** | Blocks | — | Limited |
| R04 | Statutory | Write | **Blocks** | — | Helpful |
| R05 | Statutory, scope conditional | Design | **Blocks** | — | Yes |
| R06 | Conditional statutory / advice | Eligibility text | **Blocks** if consent is used at screening | Blocks | Yes |
| R07 | Founder safeguard (+ conditional statutory approval if a route is engaged) | **Decision blocks** (project gate, not law) [C2] | — | Opinion if designated | Limited |
| R08 | Guidance (screening) + conditional statutory (DPIA, only if likely high risk) [C3] | — | **Blocks** | — | Yes |
| R09 | Guidance + conditional statutory + ethics | — | **Blocks** if a screening consent is used | Blocks | Yes, if consent |
| R10 | Conditional statutory | — | **Blocks** if tools are used | Blocks | Yes |
| R12 | Founder fact + ethics | **Blocks** | — | — | No |
| R13 | Founder safeguard (adopted in drafts) | — | — | **Blocks** | No |
| R14 | Operational | If named | — | **Blocks** | No |
| R21 | Methodological | — | — | **Blocks** | No |
| R22 | Founder decision + methodological | Affects wording | — | **Blocks** | No |
| NI-2 | Conditional statutory (Art. 30(5)) [C4] | — | **Blocks** (prudent timing, not a statutory rule) | — | No |

---

## 6. Legal questions requiring qualified advice

None of these is settled by this document.

1. Which Art. 6 basis and Art. 9 condition apply to screening, pre-test and main-study processing, and whether the RAS route (Art. 9(2)(j), Art. 84B, DPA Sch. 1 para. 4) is available (R01).
2. Whether describing oneself as Deaf, deaf or hard of hearing, in reply to an invitation, is data concerning health under Art. 4(15) (R01, R05).
3. If consent is the basis: whether a withdrawal deadline is compatible with Art. 7(3), and when narrative data is anonymous (R02).
4. Joint control with any partner organisation; role allocation for interpreters, agencies, transcribers, captioners and platforms; Art. 28 terms; international transfers (R03, R10).
5. Whether the processing is likely high risk under Art. 35(1) (R08).
6. Mental capacity: whether the study is "intrusive" under MCA 2005 s. 30(2); AWI (Scotland) 2000 s. 51; MCA (NI) 2016 ss. 132–134 and commencement (R06).
7. Whether any HRA or other statutory ethics requirement applies (R07).
8. Whether Art. 14 applies to direct invitations to the founder's existing contacts, and whether electronic-communications rules (PECR) apply (§3.1; not checked).
9. Whether Equality Act 2010 duties apply to this activity (LEGAL R16; not checked).

## 7. Limits of this audit

- **Legal text.** Read on 2026-12-06: UK GDPR Arts 4, 5, 7, 9, 13, 14, 28, 30 and 35, and MCA 2005 s. 30; Art. 26(1) was read during the [C1] correction. Arts 29, 32 and Art. 28(2) and (4) were **not** read. The MCA (NI) 2016 s. 134, the HRA site and PECR were **not** read or could not be accessed.
- **ICO guidance currency.** ICO DPIA guidance shows an "under review" notice because of the DUAA. Its current form may change.
- **Out-of-package facts.** R12's underlying facts rely on documents outside the published package (NI-5).
- **No independence.** No human, legal or methodological expert has reviewed this document.

*Pass 1 ends here. Pass 2 has not been started, and no formal research document has been changed.*

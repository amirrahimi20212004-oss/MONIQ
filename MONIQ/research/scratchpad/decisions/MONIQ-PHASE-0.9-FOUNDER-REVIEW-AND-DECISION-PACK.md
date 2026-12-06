# MONIQ Phase 0.9: founder review and decision pack

| Item | Value |
|---|---|
| Date | 2026-12-06 |
| Status | **Decision-support document, for founder review. Not approved.** No founder decision has been made, and none is made here |
| Purpose | Reconcile the two audit passes with the reconciled register; independently challenge five areas; set out what the founder must decide, accept or reject, and what needs qualified advice |
| Source documents | The nine formal documents in `MONIQ/research/phase-0/`; `MONIQ/research/scratchpad/MONIQ-PHASE-0.9-RECONCILED-FOUNDER-DECISION-REGISTER.md` (RFDR); `audits/MONIQ-PHASE-0.9-PASS-1-PRETEST-BLOCKER-AUDIT.md` (P1, corrected at `c501f76`); `audits/MONIQ-PHASE-0.9-PASS-2-FULL-64-FINDING-AUDIT.md` (P2, at `cb954d7`) |
| Relevant Git commit | `cb954d7459f9912c4fcab209a3e34c7211f24205` on `moniq/research-document-handover` |
| Author | An AI system (Claude), the same system that wrote every document reviewed here |
| MONIQ verdict | **REVISE.** Nothing here authorises invitation, data collection, pre-testing, recruitment, contact with anyone, spending, or correction of the formal documents |

> **This is a decision-support document. It is not legal advice and not independent human validation.** One AI system wrote the formal documents, the register, both audits and this pack, so agreement between them is not corroboration. Where this pack recommends something, the recommendation is AI analysis and the founder may reject it. Where this pack proposes a correction to Pass 1 or Pass 2, those audits are **not** changed; the proposal is recorded here for the founder to accept or reject.

### Labels

| Label | Meaning |
|---|---|
| **SOURCE** | What a published document says (file:line at `cb954d7`) |
| **LAW** | Primary legislation read on legislation.gov.uk on 2026-12-06 |
| **GUIDANCE** | ICO guidance read on 2026-12-06 |
| **AI** | Analysis, inference or recommendation by this pack's author |
| **OPEN** | Cannot be settled from available material |

Document abbreviations follow P2 §2.2 (MEMO, LOG, PROT, LEGAL, RECR, FRAME, REV, REG, ADD, RFDR, P1, P2).

### How to use this pack

| If you want to… | Go to |
|---|---|
| See where the audits agree and disagree | §1 |
| See the five challenged areas and the proposed corrections | §2 |
| Make decisions | **Part A** |
| Accept or reject findings and corrections | **Part B** |
| Brief a legal adviser, methodologist or Deaf/BSL specialist | **Parts C, D, E** |
| See provisional counts | **Part F** |

---

## 1. Reconciliation of the audits

### 1.1 Where both audits agree (and agree with RFDR's substance)

| Finding | Shared position |
|---|---|
| R01 | Statutory requirement; the choice of basis and condition needs advice; must cover screening and pre-test processing |
| R02 | Separate the statutory withdrawal right (only if consent is the basis) from an ethical participation-withdrawal rule |
| R04 | Statutory; criteria are acceptable instead of fixed periods (Art. 13(2)(a)) |
| R05 | Statutory, but what must be designed depends on the actual screening process |
| R08 | A screening record is guidance; a full DPIA is required only if processing is likely high risk (P1 [C3]) |
| R09 | Research-participation consent and UK GDPR consent must be kept apart (ICO RAS guidance) |
| R10 | LEGAL's blanket processor labelling is unsafe; a role table is needed; can block first data collection, not only the pre-test |
| R12 | Founder facts needed; REG's example wording asserts facts not in the package |
| R13 | A founder safeguard already relied on by the drafts; blocks the first live session, not invitations |
| R14, R21, R22 | Accepted. R22 needs a founder scope decision before the pre-test |
| NI-2 | Conditional statutory under Art. 30(5) (P1 [C4]); prudent to have before first processing |
| R06 | Unresolved; needs legal advice |
| R07 | The decision whether to seek an ethics opinion is a founder-set gate, not law (P1 [C2]) |

### 1.2 Where Pass 2 changes or qualifies Pass 1

| Topic | Pass 1 | Pass 2 | Status |
|---|---|---|---|
| Size of the pre-test set | A range: about 14 (narrowest) to 20–21 (as PROT §3.2 is written) | 21, presented as the English-only figure | **Not reconciled by P2.** P2's 21 = P1's narrow 14 + R10 + R13 + M1–M5. It counts R10 and R13 as certain, though both are conditional. See PC8 |
| New items in that set | — | M1, M2, M3, M4, M5 added | New in P2; subject to Part B |
| R06 stage | PD only if explicit consent is used at screening; otherwise enrolment before PT | Counted at PD | **Challenged in §2.2 (PC3)** |
| R03 closure test | "Partly agree": naming is not enough | REG's test "does not close it" | Consistent |
| Owners (R01, R05, R09) | Not assessed | Changed | New in P2 |
| Severity (R20, R43, R53) | Out of scope | Downgraded | New in P2; rationales qualified in §1.6 |

### 1.3 Still legally or methodologically unresolved

| Area | Items | Why unresolved |
|---|---|---|
| Lawful basis and condition | R01 → R02, R06, R09 | Needs qualified advice |
| Health-data status of self-description | R01, R05, NI-2 | Needs advice (P1 §6 Q2) |
| Mental capacity | R06 | Intrusiveness under MCA s. 30(2); Scotland and NI law |
| Processor roles | R10 | Interpreter role; tool data locations |
| High-risk test | R08 | Needs a specialist judgement |
| Notice routes | M1, M5 | Art. 13 vs 13(3) vs 14 per route (§2.4) |
| Rights and breach procedures | M4 | Arts 15–22 and 33–34 **not read** in this session |
| Equality Act | M6 | Not checked |
| HRA / NHS requirements | R07 | HRA site inaccessible from this environment |
| Pilot data status | NI-1 | Founder and methodologist |
| Category structure, severity, frequency | R23, R25, R28 | Methodologist |
| BSL record standard | R19 | Methodologist and Deaf/BSL specialist |
| Whether R35 must precede the pilot | R35, NI-1 | FRAME:5 is ambiguous |

### 1.4 Candidate findings M1–M8: recommendation (AI)

| ID | Pass 2 proposal | Recommendation | Reason |
|---|---|---|---|
| M1 Privacy notice | Add, Major | **Add, amended** | Real gap (LEGAL:28 "Open"; no finding owned it). Amend per §2.4: route-by-route requirements; formats relabelled (PC6) |
| M2 Pre-test operational plan | Add, Major | **Add** (alternatively: reinstate R11 as a whole; founder choice in Part B) | PROT:63 leaves number, route, consent, data fate open; R11's merge lost these |
| M3 Thank-you policy | Add, Minor | **Add** | RECR:60 requires the invitation to state it; RECR:94–98 leaves it undecided |
| M4 Rights and breach procedures | Add, Minor | **Add, amended**: severity provisional; legal basis to be verified | Arts 15–22 and 33–34 were not read (PC10) |
| M5 Recruitment-channel data protection | Add, Minor | **Add, amended**: include Art. 13(3) as well as Art. 14 (§2.4) | LEGAL:38 "Open"; direct invitations engage notice duties at INV |
| M6 Equality Act | Add, Info | **Reject as a finding; move to Part C as a legal question** (PC11) | No defect identified, only unverified applicability; PROT §6 already plans adjustments |
| M7 Source preservation | Add, Major | **Add, amended**: widen scope; add retrieval outcomes (§2.5, PC7) | Confirmed: 38 source files and 63 legal-text files exist only in temporary storage |
| M8 Authorisation records | Add, Minor | **Add** | LOG:11 cites D1–D5; their text is not published |

### 1.5 The three withdrawn findings: why they are treated differently

| ID | What it said | REG | RFDR | Pass 2 | Explanation |
|---|---|---|---|---|---|
| **R58** | The memo's personal-product caveat already exists | "Informational"; correction "None" | Withdrawn: no defect | Withdrawal accepted | **No defect.** MEMO:201 contains the caveat. The finding records that something is already right |
| **R59** | The D5 listing is ambiguous | "**Disputed**"; correction optional | Withdrawn, described as "no defect" | Withdrawal accepted; concern moved to M8 | **Not "no defect": unverifiable.** The disagreement can't be settled because the text of D5 is not in the package. RFDR's description was wrong. Withdrawal is defensible only because M8 carries the underlying problem |
| **R63** | Source limitations already disclosed | "Confirmed"; correction "None" | **Retained** as active, "no action" | **Withdrawn** | **No defect,** like R58. RFDR treated two identical cases differently. Pass 2 corrects that |

**Proposed consistency rule (AI):**

- A finding with no defect is withdrawn.
- A finding that cannot be checked from the package is not withdrawn as "no defect". It is either kept as unresolved or carried by a finding that names the missing evidence.

### 1.6 Remaining contradictions and unsupported assertions

| # | Where | Assertion | Problem | Proposed handling |
|---|---|---|---|---|
| 1 | P1 §3 vs P1 R03 | §3: a gatekeeper invitation involves no MONIQ processing. R03: blocks INV | Internal tension within P1 | PC1 (§2.1) |
| 2 | P1 R03 3a; RFDR FD-3 | "Naming the controller is a founder decision" | The controller is a matter of fact under Art. 4(7). The founder chooses how to structure the activity, not who is controller | PC2 |
| 3 | P2 R06 stage | Counted at PD | Implies a capacity consideration at screening | PC3 |
| 4 | P1 [C2] row (c) | HRA/NHS routes labelled "conditional statutory" | Whether HRA requirements are statutory or policy is **UNVERIFIED** | PC4 |
| 5 | P2 M1 | Closure lists "English, BSL video and easy-read" as if legally fixed | Art. 12(1) sets a standard, not named formats | PC6 |
| 6 | P2 M7 | Scope limited to `src/` (REV:14) | Later legal fetches are also in temporary storage; 4 files are not real sources | PC7 |
| 7 | P2 §1, §9.3 | "21 findings before an English-only pre-test" | Treats conditional items as certain | PC8 |
| 8 | P2 §6.1 R20 | "The pilot would catch it" | Assumes a pilot is adopted (NI-1 undecided) | PC9 |
| 9 | P2 §6.1 R43 | Fieldwork "made neutral" by PROT §2 | Neutrality is designed, not validated | PC9 |
| 10 | P2 M4 | Statutory duties for rights and breaches | Articles not read in this session | PC10 |
| 11 | RFDR (unchanged by instruction) | NI-2 unconditional; "5 unconditional"; 64 findings; R13 "ALL"; R07 "PT" | Superseded by P1 corrections and P2 proposals | Track here. Any RFDR revision should be a new version, per the scratchpad README |

---

## 2. Independent challenge of five areas

### 2.1 R03: is identifying the controller a prerequisite to every invitation?

**Legal position (LAW and AI):**

- **A controller exists as a matter of fact.** Art. 4(7) defines the controller as whoever, "alone or jointly with others, determines the purposes and means of the processing". No act of "identification" is itself a legal precondition.
- **The duties attach to processing:**
  - Art. 13(1)(a): identity in the notice "at the time when personal data are obtained";
  - Art. 13(3): prior information before processing for a new purpose;
  - Art. 14(3)(b): if data was not obtained from the person, "at the latest at the time of the first communication";
  - Art. 30(1): "each controller" keeps a record (subject to Art. 30(5));
  - Art. 28(3): processor contracts are made with the controller.

**By route:**

| Route | Does MONIQ process personal data at invitation? | When the controller's identity is legally needed | Project rule |
|---|---|---|---|
| (a) Gatekeeper forwards MONIQ's text to its members (RECR:48) | **No** (AI). The gatekeeper processes its own members' data, probably as its own controller (AI; LEGAL:38 open) | At **first collection** (a reply) under Art. 13(1)(a). Because a notice is due "at the time when personal data are obtained", it must be reachable from the invitation (AI) | RECR:63 requires every invitation to give "a contact" |
| (b) Public post in an online community (RECR:42) | **No**, until someone replies. Asking a moderator for permission involves the moderator's own contact details (minor) | At first reply, as (a) | As (a) |
| (c) Direct message to the founder's existing contacts (RECR:43) | **Yes.** Using contact details for MONIQ is processing (Art. 4(2)) | **Before the invitation is sent.** Art. 13(3) (new purpose, if the founder originally collected the details from the person) or Art. 14(3)(b) (if obtained from someone else). Which applies requires legal verification. Leaving any personal/household context for a commercial purpose is AI inference; ADVICE | As (a) |
| (d) First collection of any kind (reply, form, screening) | **Yes** | At that moment (Art. 13(1)) | — |

**Conclusion (AI):**

- **Legally,** identifying the controller is a prerequisite to every **first collection** and every **direct invitation**. It is **not**, by itself, a legal prerequisite to a gatekeeper forwarding or a public post.
- **In practice,** replies can arrive immediately, and RECR:63 requires a contact in every invitation. So the project's own rules make it a prerequisite to every invitation.
- **The founder's real decision** is how to structure the activity: personally, or through a company. Whoever then in fact determines the purposes and means is the controller. Naming a company that does not actually make those decisions would not make it the controller (AI, from Art. 4(7)).

**Proposed corrections:**

- **PC1** (P1 R03 element 5; P2 §3.1 R03 stage). Replace "INV" with: "**INV** for direct contact (law) and for all routes under the project rule RECR:63; **PD** is the legal minimum for gatekeeper and public-post routes." Count effect: none (the earliest stage stays INV).
- **PC2** (P1 R03 3a; RFDR FD-3 wording). Replace "Naming the controller is a founder decision" with: "The founder decides how to structure the activity; the controller is whoever then determines purposes and means (Art. 4(7))."

### 2.2 R06: avoiding routine or discriminatory capacity assessment of Deaf participants

**Statute** (MCA 2005, England and Wales; LAW):

- s. 1(2): a person "must be assumed to have capacity unless it is established that he lacks capacity".
- s. 1(3): practicable steps to help must be taken first.
- s. 2(1): lack of capacity requires inability "because of an impairment of, or a disturbance in the functioning of, the mind or brain".
- s. 2(3): lack of capacity "cannot be established merely by reference to… (b) a condition of his, or an aspect of his behaviour, which might lead others to make unjustified assumptions about his capacity".
- s. 3(1)(d): communication "by talking, **using sign language** or any other means".

**Risks in the current material (AI):**

| Risk | Where |
|---|---|
| REG's test asks for "assessment steps", which could become a routine capacity screen | REG:129 test; P2 R06 |
| P2 places R06 at PD, implying a capacity consideration at screening | P2 §9.3 |
| RFDR's interim wording ("not proceed with any adult who, after communication support, cannot understand…") names no **trigger** and no **decision-maker**. It does not prevent the founder from treating communication difficulty, English literacy, speech intelligibility or interpreter use as warning signs | RFDR §5.2 |
| "Additional needs" participants are excluded by default (RECR:24). Combined with capacity caution, this could exclude disabled Deaf people disproportionately | R34 |

**Proposed procedural principles** (AI proposal; requires legal and Deaf/BSL review before any use):

1. **No capacity question** in screening, eligibility or invitations. The presumption of capacity (s. 1(2)) applies to everyone.
2. **Identical consent process for all participants,** delivered in their own language and format (BSL by a qualified interpreter or translated video; Deafblind methods; easy-read on request), with time and breaks. Any comprehension check is used **for every participant equally**, never only for Deaf or BSL participants.
3. **A narrow trigger.** Consider whether to proceed only where there is a **specific, recorded reason** to think the person may be unable to make the decision because of an impairment of the mind or brain (s. 2(1)). Each of the following is expressly **not** a trigger (s. 2(3)(b); s. 3(1)(d)):
   - deafness;
   - BSL use;
   - needing an interpreter;
   - speech that is hard to understand;
   - limited written English;
   - unfamiliarity with research;
   - slow or indirect communication.
4. **Support before any conclusion** (s. 1(3)): a different interpreter, a Deaf relay interpreter, Deafblind methods, simpler materials, another session.
5. **The end-point is "not proceeding", not a capacity determination.** The interviewer is not qualified to assess capacity and makes no finding about the person. They record the minimum necessary (that the session did not proceed and why, in neutral terms), and no diagnosis.
6. **Monitoring:** count how often the end-point is used, by communication mode, to detect disproportionate impact (AI; data minimisation to be checked).
7. **Jurisdiction:** principles 1–6 come from the England and Wales Act. Scotland (AWI 2000) and Northern Ireland (MCA (NI) 2016) need their own advice (FD-6).

**Ethical trade-off (AI):** not proceeding protects against unlawful intrusive research, but excludes some people whose needs may be greatest. The founder should decide with advice, not by default.

**Proposed correction PC3** (P2 §3.1 R06 and §9.3; P1 R06 element 6):

- Move R06's first stage from **PD** to **PT** (enrolment).
- Add principles 1–7 to the closure evidence.
- The PD dependency is only that consent and screening texts must not include capacity criteria.
- Count effect: PD −1, PT +1. The pre-test total is unchanged.

### 2.3 R07: legal approval, an optional opinion, and a founder-imposed gate

| Category | What it is | Basis | When it applies here | Current evidence |
|---|---|---|---|---|
| **(1) Legal ethics approval** | Approval the law requires before an activity | **LAW**, only where a specific route is engaged | **E&W:** MCA s. 30(1)(a): intrusive research involving a person who lacks capacity is unlawful unless "approved by the appropriate body… in accordance with section 31". **Scotland:** AWI s. 51(3)(c) Ethics Committee approval (if "psychological research" on incapable adults; ADVICE). **NI:** MCA (NI) 2016 ss. 132–134 (s. 134 not read). **NHS/HSC routes:** HRA requirements; whether statutory or policy is **UNVERIFIED** | Avoided on current plans: interim not-proceeding safeguard (R06); NHS routes avoided (RECR:44). **Conditional and unverified** |
| **(2) Optional ethics opinion** | An independent review the founder chooses to commission | **No legal force** on current evidence (LEGAL:39, UNVERIFIED). GUIDANCE: the ICO lists "has approval from an ethics committee" as **indicative** evidence that work is scientific research, alongside "follows ethical guidelines" and "adheres to recognised codes of conduct". It is one option, not a requirement | Relevant to credibility, participant protection and, if RAS is pursued, as supporting evidence | A founder choice |
| **(3) Founder-imposed project gate** | A rule the founder sets: "no X until Y" | **Founder decision only** | Binding because the founder adopts it; changeable by the founder with a written record | Not yet set |

**Interactions (AI):**

- (2) becomes a gate only if the founder adopts (3) for it.
- (1) is engaged only if the design involves people who lack capacity or NHS routes.
- The founder's decision on R06 (not proceeding) is what currently keeps (1) out of scope in England and Wales.

**Proposed corrections:**

- **PC4** (P1 [C2] table, row (c)). Relabel "HRA/NHS routes" from "conditional statutory" to "regulatory requirement; whether statutory is UNVERIFIED". Name s. 30(1)(a)'s "appropriate body" approval explicitly.
- **PC5** (P2 §9.3 R07 at INV). Add: "INV **only if** the founder wants an opinion to cover the invitation materials; otherwise deferrable to the first stage the founder wants reviewed. No law sets the timing." Count effect: none (earliest stage).

### 2.4 M1: what privacy information each route actually requires

**Statutory frame (LAW):**

- **Art. 12(1)**, form: "concise, transparent, intelligible and easily accessible form, using clear and plain language… in writing, or by other means, including, where appropriate, by electronic means".
- **Art. 13(1)–(2)**, content when data is collected from the person, "at the time when personal data are obtained". This includes:
  - controller identity (13(1)(a));
  - purposes and legal basis (13(1)(c));
  - recipients (13(1)(e));
  - transfers (13(1)(f));
  - retention or criteria (13(2)(a));
  - rights (13(2)(b));
  - withdrawal of consent if consent is the basis (13(2)(c)).
- **Art. 13(3)**: before further processing for a new purpose. **Art. 13(4)**: not needed "to the extent that the data subject already has the information". **Art. 13(5)** (inserted by the DUAA): an exception to 13(3) for further processing solely for research in accordance with Art. 84B, where providing information is impossible or disproportionate.
- **Art. 14**, when data is not obtained from the person:
  - **timing (14(3)):** within a reasonable period, at most one month; at first communication; or at first disclosure;
  - **exceptions (14(5)):** including (e) impossible or disproportionate effort, and (f) seriously impairing the processing's objectives;
  - **if relying on (e) or (f) (14(7)):** "appropriate measures… including by making the information available publicly".

**By route (AI application; requires legal verification):**

| # | Processing or route | Article | When | Notes |
|---|---|---|---|---|
| 1 | Gatekeeper forwards the invitation | None for MONIQ (no MONIQ processing) | — | The gatekeeper's own notice covers its members' data (AI; LEGAL:38 open) |
| 2 | Reply or expression of interest (email, form, platform message) | Art. 13 | At the time of the reply, so reachable from the invitation | Recipients include any form or email provider (13(1)(e)); transfers if outside the UK (13(1)(f)) |
| 3 | Screening questions | Art. 13 | At collection | Health data; selection purpose; retention for people not selected; withdrawal (if consent) |
| 4 | Direct invitation to the founder's existing contacts | Art. 13(3) **or** Art. 14 (which applies is OPEN) | **Before or with the first message** | Art. 13(5) and 14(5) exceptions are unlikely to fit a first invitation (AI) |
| 5 | Pre-test, pilot, interview sessions | Art. 13, to the extent not already given (13(4)) | Before the session's data is collected | Recording; interpreters and captioning as recipients; transcripts; quotations; findings and future contact |
| 6 | **People mentioned in narratives** (family, staff, colleagues) | **Art. 14** | 14(3)(a) | **Not covered by P2 M1.** Contact details are not held, so 14(5)(e) (disproportionate effort) is likely relevant, but 14(7) then requires appropriate measures, which may include a **public** notice. ADVICE. Links to R16 |
| 7 | Gatekeeper and organisational contacts (staff emails) | Art. 13 or 14 | At collection or first communication | Minor; a short notice suffices (AI) |

**Accessible formats:**

- **Statutory standard:** Art. 12(1) requires information to be intelligible and easily accessible to the people receiving it. It does **not** name formats.
- **Inference (AI):** for people whose first language is BSL, a written-English-only notice may not be "intelligible". Whether an Equality Act duty also applies is **unverified** (LEGAL:40).
- **The specific formats** (BSL video, easy-read, large print, Deafblind-accessible) are the project's commitment (LEGAL:28; RECR:70). They are an implementation choice to meet Art. 12(1), not formats named in law.
- **Quality:** a BSL notice needs qualified translation and independent back-translation (PROT:65 model) to be accurate. That needs Deaf/BSL expertise (Part E) and budget (R15).

**Proposed correction PC6** (P2 §4 M1):

- Replace "in English, BSL video and easy-read, before INV" with: "content per Art. 13 (and Art. 14 where applicable), route by route as in pack §2.4; form meeting Art. 12(1) for the actual recipients, with formats chosen by the founder on Deaf/BSL advice; ready before INV for every route where replies are invited."
- Add row 6 (third parties) as a legal question (Part C).

### 2.5 M7: an auditable, copyright-conscious source-preservation process

**Facts checked (SOURCE and AI, 2026-12-06):**

- The repository is **private** (GitHub API).
- `src/` holds 38 files (about 36 MB): RNID, SignHealth, academic PDFs and derived text, plus legislation pages.
- Two further folders hold 63 legal-text files fetched in later passes, which support the legal statements in REG, ADD, P1 and P2.
- **All of these are in temporary session storage only.**
- **4 of the 38 files are not sources:**
  - `pm23651462.txt`, `pm30835787.txt` and `pm32151193.txt` are PubMed automated-access challenge pages, not abstracts. This is consistent with MEMO:21 ("PubMed blocks automated access").
  - `hw.html` is an HTTP 410 "Gone" page. This is consistent with MEMO:35.
  - **A file being present does not prove a source was read.**

**Design (AI proposal; nothing here is implemented):**

| # | Component | Proposal |
|---|---|---|
| 1 | **Source register in the repository** | One row per source: ID; full citation; publisher; URL (for legislation, the point-in-time URL); access date and time (UTC); retrieval method; HTTP status; content type; size; **SHA-256**; **retrieval outcome** (full text / abstract only / blocked / gone / challenge page); pages relied on; which document lines depend on it; licence status; where any copy is held; verification status |
| 2 | **Copies of third-party works** | Not committed to the repository by default, even though it is private. Committing is copying. The research exception in the Copyright, Designs and Patents Act 1988 s. 29 is understood to cover **non-commercial** research only, and MONIQ has a commercial interest (AI; **requires legal verification**). Options for the founder (FD-17): (a) no copies; rely on URL, hash and pages; (b) a private, founder-controlled encrypted store with an access log; (c) seek publishers' permission later (that is contact, so not now) |
| 3 | **Open-licence material** | legislation.gov.uk and possibly ICO content may be under the Open Government Licence (**requires verification**). If so, copies may be kept with attribution |
| 4 | **Quotations** | Keep short, attributed, page-referenced extracts in the documents, as now. Whether this falls within a quotation or review exception **requires verification** |
| 5 | **Human verification** | A person (the founder, for R49) re-fetches each relied-on source, compares the hash, and if it differs checks the relied-on pages and records the result. An identical hash proves the same file. A different hash proves only that the file changed |
| 6 | **Failed retrievals** | Recorded as such, never as sources. The four files above are examples |
| 7 | **Derived text** | Record the tool used (e.g. `pdftotext`) and hash both the original and the derived file |
| 8 | **Urgency** | The temporary files will be lost when the session ends. The annex gives a **hash snapshot** of `src/`. That lets a later copy be proven identical, but it does **not** preserve the content. Preserving content is the founder's decision (FD-17) |

**Proposed correction PC7** (P2 §4 M7):

- Widen the scope from `src/` to every locally fetched file that supports a document claim, including the legal-text fetches.
- Add the retrieval-outcome field.
- Record that four `src/` files are error or challenge pages.

---

## Part A. Decisions only the founder can make

Each decision is set out with five elements: what it means, why it matters, alternatives, downstream effect, and whether it can be deferred. Decisions are grouped by when they are needed. **None is answered here.**

**Numbering.** This pack renumbers the decisions by timing, so its numbers differ from RFDR §6:

| Pack | RFDR | Pack | RFDR | Pack | RFDR |
|---|---|---|---|---|---|
| FD-1 Scope | FD-1 | FD-8 Safeguards | FD-5 (a, c, d, e) | FD-15 Sample | FD-10 |
| FD-2 Disclosure | FD-2 | FD-9 Retention | FD-9 | FD-16 Outcomes | FD-11 |
| FD-3 Structure / controller | FD-3 | FD-10 Pre-test language / BSL | FD-4 | FD-17 Source preservation | new (M7) |
| FD-4 Channels | new (M5) | FD-11 Pre-test plan | new (M2) | FD-18 Authorisation records | new (M8) |
| FD-5 Thank-you | new (M3) | FD-12 Interviewer | FD-7 | FD-19 Reviewer materials | FD-12 |
| FD-6 Jurisdictions | FD-6 | FD-13 Pilot | new (NI-1) | FD-20 Desk follow-up | FD-13 |
| FD-7 Ethics opinion / gate | FD-5 (b) | FD-14 Deaf involvement | FD-8 | FD-21 Register revision | new |

### A1. Needed before any invitation or data collection

**FD-1. Research scope** (R22, NI-4)

| Element | Detail |
|---|---|
| **What it means** | What the study is about: "missing something that mattered" (receiving information, PROT:33); a bounded middle option (also being understood and taking part, plus a short effort/fatigue module; ADD §5); or a broad scope |
| **Why it matters** | The pre-test judges each opening question by "the intended meaning" (PROT:66), which is the scope. The invitation also describes the study |
| **Alternatives** | Retain (and accept the stated limitation in every output) · middle option · broaden |
| **Downstream** | Retain: the opening question stays; P6 may be removed or kept. Middle or broad: new opening wording, new pre-test target, revised framework families, longer interviews |
| **Deferrable?** | **No.** Needed before pre-test materials and the invitation are finalised |

**FD-2. Disclosure facts** (R12, NI-5)

| Element | Detail |
|---|---|
| **What it means** | Written answers to RFDR FD-2 (a)–(h): what has been built; any favoured concept; what Second Sight is and who it is for; its relationship to MONIQ; reuse; IP; whether "we genuinely haven't decided" is true; how much to disclose |
| **Why it matters** | A1, G3 and the invitation make factual statements to participants (PROT:76, :196; RECR:56) |
| **Alternatives** | Disclose in general terms with details on request · disclose in full · disclose after Part F |
| **Downstream** | Fixes A1, G3 and invitation wording; affects what the independent reviewer must see (NI-5) |
| **Deferrable?** | **No** |

**FD-3. How to structure the activity (controller)** (R03; PC1, PC2)

| Element | Detail |
|---|---|
| **What it means** | Whether MONIQ's research is carried out by the founder personally or by a company. The controller is whoever then in fact determines the purposes and means (§2.1) |
| **Why it matters** | Every notice, record and contract names the controller. Liability sits with it |
| **Alternatives** | Individual · existing company · new company. Whether a partner organisation will help shape the study (joint-control risk) |
| **Downstream** | Notice text; Art. 30 record; processor contracts; fee registration; whether direct invitations to personal contacts are a change of purpose |
| **Deferrable?** | **No** for direct contact or first collection. Gatekeeper forwarding could legally precede it, but the project rule RECR:63 makes it needed for every invitation |

**FD-4. Which recruitment channels** (M5; R40)

| Element | Detail |
|---|---|
| **What it means** | Which RECR §3 routes are used for the pre-test and later: gatekeepers; online communities; the founder's own network; others |
| **Why it matters** | Each route has different notice timing (§2.4) and bias (RECR §3) |
| **Alternatives** | Any combination; for example, excluding the founder's network for the pre-test |
| **Downstream** | Direct routes need notices **before** the first message; gatekeeper routes need gatekeeper agreements (LEGAL:38); the founder's network needs R40 handling |
| **Deferrable?** | Only for routes not yet used |

**FD-5. Thank-you policy** (M3)

| Element | Detail |
|---|---|
| **What it means** | Whether participants receive a voucher or payment, how much, and whether expenses are reimbursed (RECR §7) |
| **Why it matters** | The invitation must state it (RECR:60). It affects who takes part (RECR:100) |
| **Alternatives** | None · expenses only · fixed voucher · tiered by session length |
| **Downstream** | Invitation text; budget; possibly a consent statement |
| **Deferrable?** | **No** for any invitation |

**FD-6. Jurisdictions** (R06)

| Element | Detail |
|---|---|
| **What it means** | Whether fieldwork covers the whole UK (RECR:75) or is limited to England and Wales until advice on Scotland and Northern Ireland |
| **Why it matters** | Capacity law and ethics routes differ (§2.2, §2.3) |
| **Alternatives** | UK-wide with advice for each nation · England and Wales only for now · staged |
| **Downstream** | Eligibility text; legal brief; representation (RECR §1) |
| **Deferrable?** | **No** for the eligibility text |

**FD-7. Ethics opinion and any ethics gate** (R07; §2.3)

| Element | Detail |
|---|---|
| **What it means** | Whether to commission an optional ethics opinion; if so, which stages it must precede; and whether to adopt that as a binding project gate |
| **Why it matters** | Participant protection and credibility; possibly supporting evidence for the research route (GUIDANCE: "indicative" only) |
| **Alternatives** | No opinion · an opinion before the pre-test · an opinion before main interviews only · an opinion covering everything |
| **Downstream** | If it is a gate, it blocks the chosen stage. Timing and cost |
| **Deferrable?** | **Yes**, until before the earliest stage the founder wants reviewed. No law sets the timing (PC5) |

**FD-8. Safeguards above the legal minimum** (R08, R13, R06, R41)

Four separate choices:

- (a) a full DPIA even if the screening finds no likely high risk;
- (b) **keep or remove** the safeguarding procedure the drafts already rely on (PROT:216; LEGAL:86);
- (c) the interim not-proceeding safeguard for capacity, with the principles in §2.2;
- (d) lone-working rules for in-person sessions.

| Element | Detail |
|---|---|
| **What it means** | Whether to adopt each as a condition of the relevant stage |
| **Why it matters** | (b) and (c) protect participants in live sessions. (c) keeps statutory approval routes out of scope (§2.3) |
| **Alternatives** | Adopt or decline each. Removing (b) requires editing PROT §5 and LEGAL §6 |
| **Downstream** | Pre-test readiness; legal brief; interviewer training |
| **Deferrable?** | (a): until the screening outcome is known. (b) and (c): until before the first live session. (d): until any in-person session is planned |

**FD-9. Retention proposal** (R04, R02)

| Element | Detail |
|---|---|
| **What it means** | A proposed period or criteria for each data type, for the adviser to check |
| **Why it matters** | Statutory notice content (Art. 13(2)(a)). It defines when anonymisation and withdrawal limits occur |
| **Alternatives** | Short fixed periods · criteria tied to study milestones · different rules for people not selected |
| **Downstream** | Notice; consent form; key-file handling; the R02 lifecycle |
| **Deferrable?** | **No** for first collection |

### A2. Needed before the cognitive pre-test

**FD-10. Pre-test language and BSL plan** (R15, R19, R36, R10)

| Element | Detail |
|---|---|
| **What it means** | Whether the first pre-test is English-only, and whether a BSL pre-test and BSL interviews will be funded |
| **Why it matters** | An English-only pre-test validates only the English wording. PROT:65 requires the BSL version to be tested separately |
| **Alternatives** | English first, then BSL · both together · English only, with BSL excluded and recorded as a limitation |
| **Downstream** | Budget; translator and interpreter roles; processor contracts; video handling |
| **Deferrable?** | The BSL part can be deferred until before any BSL activity. The English-only choice cannot be deferred |

**FD-11. Pre-test operational plan** (M2)

| Element | Detail |
|---|---|
| **What it means** | Number of participants (PROT:63: "owner decision"); recruitment route; eligibility; consent process; recording or not; what happens to pre-test data ("not used as study data", but is it deleted?); thank-you |
| **Why it matters** | It decides which conditional findings apply (R05, R10, R16, R41) |
| **Alternatives** | Small English-only, in person, not recorded · remote with notes · recorded |
| **Downstream** | Changes the pre-test checklist by up to about 8 items (Part F) |
| **Deferrable?** | **No** |

**FD-12. Interviewer** (R14)

| Element | Detail |
|---|---|
| **What it means** | Who runs the pre-test and the interviews |
| **Why it matters** | Interviewer effects; the A1 disclosure of interest |
| **Alternatives** | Founder · a non-founder (PROT:38 preference) · a Deaf researcher for BSL sessions |
| **Downstream** | A1 wording; training; cost |
| **Deferrable?** | **No** for the pre-test |

### A3. Needed before the pilot or main interviews

**FD-13. Whether to run a full pilot, and its data status** (NI-1)

| Element | Detail |
|---|---|
| **What it means** | Whether to test the whole guide before main interviews, and whether pilot data are study data |
| **Why it matters** | Several fixes can only be verified in a pilot (R26, R28, R30) |
| **Alternatives** | Pilot, with data discarded · pilot, with data used · no pilot (accepting untested Parts B2–G) |
| **Downstream** | Timeline; consent wording for pilot participants; whether R35 must precede the pilot |
| **Deferrable?** | Until after the pre-test |

**FD-14. Deaf involvement** (R36)

| Element | Detail |
|---|---|
| **What it means** | Whether a Deaf or hard-of-hearing adviser or co-researcher takes part in design and analysis, in what role, and from when |
| **Why it matters** | Language justice (LEGAL:78); BSL record standard (R19); credibility |
| **Alternatives** | Adviser · co-researcher · paid review only · none |
| **Downstream** | Part E questions; budget; framework freeze |
| **Deferrable?** | Before any BSL activity, and before the framework freeze |

**FD-15. Sample design** (R32, R33, R34)

| Element | Detail |
|---|---|
| **What it means** | Two or three designed group contrasts; staged sample size; how "additional needs" participants are included |
| **Why it matters** | It determines which subgroup claims the study can support |
| **Alternatives** | As advised by a methodologist |
| **Downstream** | Recruitment routes; budget; reporting rules |
| **Deferrable?** | Until before main-interview recruitment |

**FD-16. Acceptable outcomes** (R45)

| Element | Detail |
|---|---|
| **What it means** | Accepting **in advance** that "no personal product", "an institutional intervention" or "a need outside the current frame" are legitimate results |
| **Why it matters** | It guards against confirmation bias (FRAME §6) |
| **Alternatives** | Accept all three · accept with stated limits |
| **Downstream** | Analysis plan; pre-registration; independent review |
| **Deferrable?** | Until before main interviews |

### A4. Governance decisions (can be taken now; independent of fieldwork)

**FD-17. Source preservation** (M7; §2.5)

| Element | Detail |
|---|---|
| **What it means** | Whether to keep a source register in the repository, and where (if anywhere) to keep copies of source files |
| **Why it matters** | "VERIFIED" claims and the R49 spot-check depend on it. The current files are in temporary storage |
| **Alternatives** | Register only · register plus a private encrypted store · register plus repository copies of open-licence material only |
| **Downstream** | Auditability of MEMO, LEGAL, REG, ADD, P1 and P2; the R35 review |
| **Deferrable?** | **Not safely.** Each session that ends without a decision risks losing the files. Hashes are in the annex |

**FD-18. Publishing authorisation records** (M8)

| Element | Detail |
|---|---|
| **What it means** | Whether to publish the text, or a summary, of decisions D1–D5 cited at LOG:11 |
| **Why it matters** | Reviewers can't check what was authorised |
| **Alternatives** | Full text · summary · not published (recorded as a limitation) |
| **Downstream** | The independent review; R59's concern |
| **Deferrable?** | Until before the independent review |

**FD-19. Materials for the independent reviewer** (NI-5, R35)

| Element | Detail |
|---|---|
| **What it means** | Whether the reviewer receives the earlier MONIQ concept documents, or a summary, and must declare their independence and prior exposure |
| **Why it matters** | The reviewer can't assess prior-concept bias without them |
| **Alternatives** | Full documents · summary · none (recorded as a limitation) |
| **Downstream** | Scope and credibility of the review |
| **Deferrable?** | Until before the review |

**FD-20. Desk follow-up on existing solutions** (R44)

| Element | Detail |
|---|---|
| **What it means** | Whether to authorise a bounded desk search on whether existing solutions work and are used |
| **Why it matters** | Decision classes 4–5 (FRAME §6) need it |
| **Alternatives** | Authorise now · after the interviews · not at all (recorded as a limitation) |
| **Downstream** | Analysis-stage evidence |
| **Deferrable?** | **Yes**, until analysis |

**FD-21. How to revise the register** (Part F)

| Element | Detail |
|---|---|
| **What it means** | Whether to produce a new register version (for example `-v2`) that incorporates the founder's Part B decisions, rather than editing RFDR |
| **Why it matters** | The scratchpad README rule against silently overwriting decision registers |
| **Alternatives** | New version · keep RFDR and attach this pack · other |
| **Downstream** | Which count and structure become the working baseline |
| **Deferrable?** | Until Part B is decided |

---

## Part B. Findings and proposals the founder can accept or reject

Mark each row Accept / Reject / Amend. Rejecting an item keeps the previous position (RFDR, or the audit as published).

### B1. Pass 1 dispositions (P1 §5.1, corrected)

| Item | Proposal | Founder |
|---|---|---|
| P1 views on the 15 ChatGPT-classified findings | Agree with 14; partly agree on R03 | ____ |
| P1 [C1]–[C4] corrections | As published at `c501f76` | ____ |
| NI-2 to be added to any pre-test checklist | P1 §4 NI-2 | ____ |

### B2. Pass 2 dispositions of the 64 (P2 §9.4)

| Group | Items | Founder |
|---|---|---|
| Accept (30) | R04, R14, R15, R17, R18, R21, R22, R24, R27, R29, R32, R33, R34, R36, R37, R39, R41, R42, R44, R45, R46, R47, R48, R49, R50, R57, R60, R62, NI-1, NI-5 | ____ |
| Amend (29) | R01, R02, R03, R05, R06, R07, R08, R09, R10, R12, R13, R16, R19, R23, R25, R26, R28, R30, R31, R35, R38, R40, R51, R52, R54, R55, R56, NI-2, NI-4 | ____ |
| Downgrade (3) | R20, R43 (Major → Minor); R53 (Minor → Info) | ____ |
| Merge (1) | R61 → NI-2 | ____ |
| Withdraw (1) | R63 | ____ |
| Withdrawals kept | R58 (no defect); R59 (unverifiable; carried by M8) | ____ |
| Merges kept | R11 data parts → R01/R04/R05; NI-3, NI-8 → R06; NI-7, NI-9 → R12 | ____ |

### B3. Candidate findings

| ID | Pack recommendation (§1.4) | Founder |
|---|---|---|
| M1 | Add, amended (§2.4) | ____ |
| M2 | Add; **or** reinstate R11 as a whole | ____ |
| M3 | Add | ____ |
| M4 | Add; severity provisional | ____ |
| M5 | Add, amended (include Art. 13(3)) | ____ |
| M6 | Reject as a finding; carry as legal question C10 | ____ |
| M7 | Add, amended (§2.5) | ____ |
| M8 | Add | ____ |

### B4. Proposed corrections to Pass 1 and Pass 2 (not applied)

| ID | Corrects | Proposal | Evidence | Founder |
|---|---|---|---|---|
| PC1 | P1 R03 el. 5; P2 R03 stage | Stage: INV for direct contact and under RECR:63; PD the legal minimum for gatekeeper and public-post routes | §2.1; Art. 13(1), 13(3), 14(3)(b); RECR:48, :63 | ____ |
| PC2 | P1 R03 3a; RFDR FD-3 | The founder chooses structure; the controller is a matter of fact | Art. 4(7) | ____ |
| PC3 | P2 R06 stage; P1 R06 el. 6 | R06 at PT; add procedural principles 1–7 | §2.2; MCA ss. 1–3 | ____ |
| PC4 | P1 [C2] row (c) | HRA/NHS: "regulatory; statutory status UNVERIFIED"; name the s. 30(1)(a) appropriate-body approval | §2.3 | ____ |
| PC5 | P2 R07 stage | INV only if the founder wants invitations reviewed; otherwise deferrable | §2.3 | ____ |
| PC6 | P2 M1 | Route-by-route content; formats relabelled; add third parties (Art. 14) | §2.4; Arts 12–14 | ____ |
| PC7 | P2 M7 | Widen scope; add retrieval outcomes; record the 4 non-source files | §2.5 | ____ |
| PC8 | P2 §1, §9.3 | Express the pre-test set as a range, not 21 (Part F) | §1.2 | ____ |
| PC9 | P2 §6.1 (R20, R43) | Qualify the rationales: the R20 downgrade depends on a pilot (FD-13); the R43 rationale relies on designed, not validated, neutrality | §1.6 | ____ |
| PC10 | P2 M4 | Mark the legal basis "articles not read; to be verified"; severity provisional | §1.6 | ____ |
| PC11 | P2 M6 | Move to legal questions | §1.4 | ____ |
| PC12 | RFDR §1.5 description of R59 | "Disputed, unverifiable", not "no defect" | §1.5 | ____ |

---

## Part C. Questions requiring qualified legal or data-protection advice

| # | Question | Findings | Needed before |
|---|---|---|---|
| C1 | Which Art. 6 basis and Art. 9 condition cover screening, pre-test, pilot and main study? Is the research route (Art. 9(2)(j), Art. 84B, DPA Sch. 1 para. 4) available to founder-led product discovery? | R01 | PD |
| C2 | Is a self-description as Deaf, deaf or hard of hearing, in reply to an invitation, data concerning health (Art. 4(15))? | R01, R05, NI-2 | PD |
| C3 | If consent is the basis: is a withdrawal deadline compatible with Art. 7(3)? When are interview narratives anonymous? | R02 | PD |
| C4 | Controller structure (individual or company); joint-control risk with a partner organisation (Art. 26(1)) | R03 | INV |
| C5 | For each route in §2.4: does Art. 13, 13(3) or 14 apply? What timing? Does Art. 13(5) or 14(5) help? In particular, direct invitations to the founder's existing contacts | M1, M5 | INV |
| C6 | **People mentioned in narratives:** is Art. 14 engaged? Can 14(5)(e) be relied on, and what public information does 14(7) require? | M1, R16 | PT |
| C7 | Roles of interpreters, interpreting agencies, translators, captioners, transcription and video tools; Art. 28 terms; international transfers | R10 | PD / PT |
| C8 | Is the processing likely to be high risk under Art. 35(1)? | R08 | PD |
| C9 | Is the study "intrusive" under MCA 2005 s. 30(2)? AWI (Scotland) 2000 s. 51: are interviews "psychological research"? MCA (NI) 2016 ss. 132–134 and commencement. Does the procedure in §2.2 satisfy ss. 1–3 without discrimination? | R06 | PT |
| C10 | Does the Equality Act 2010 apply to this research activity, and what adjustments does it require? (from M6) | M6, M1 | PT |
| C11 | Are HRA requirements statutory or policy, and are they engaged by any planned route? | R07 | Before any NHS-linked step |
| C12 | Duties and procedures for data-subject requests and breaches (Arts 15–22, 33–34; not read) | M4 | PD |
| C13 | Does PECR apply to research invitations sent electronically? | M5 | INV |
| C14 | Copyright: may third-party source files be stored, and where? Does CDPA s. 29 or s. 30 apply to a commercially interested project? Is legislation.gov.uk and ICO content under the Open Government Licence? | M7 | Now (FD-17) |
| C15 | Fee: amount and exemptions after the 30.9.2026 changes; timing within 21 days of first processing | R17 | Within 21 days of first processing |

---

## Part D. Questions requiring a research methodologist

| # | Question | Findings | Needed before |
|---|---|---|---|
| D1 | Advise on the scope options (FD-1) and their effect on the opening question | R22 | PT |
| D2 | Corrected O-A wording; check all pre-Part-E interviewer wording against PROT:40 | R21 | PT |
| D3 | Pre-test design: number, selection, problem-type coverage check, decision rule | M2, R22 | PT |
| D4 | Is a comprehension check in consent appropriate for **all** participants (§2.2 principle 2), and how can it avoid becoming a capacity screen? | R06 | PT |
| D5 | Full pilot design: what it must test (B3, frequency, timing, flow, Part E); data status | NI-1, R26, R28, R30 | PL |
| D6 | B1 placeholder and fallback order; B3 card balance or removal | R20, R26 | PL |
| D7 | Frequency anchors, recall periods, bins ("own" vs fixed), rare-event probe | R28, R29 | PL |
| D8 | Category structure on one dimension; settings alignment; P6 questions | R23, R27, NI-4 | MI |
| D9 | Severity rule (actual vs potential harm) and the agreement criterion | R25 | MI |
| D10 | Disconfirming evidence for every class; pre-registration; definition of "systematic disagreement" | R31, R37, R39 | MI |
| D11 | Designed contrasts; staged sample; recruitment reach; reporting rules | R32, R33, R34 | MI |
| D12 | Mode: descriptive only, or analysable? | R62 | MI |
| D13 | Mock-transcript authorship and coder independence | R38 | AN |

---

## Part E. Questions requiring Deaf/BSL expertise

| # | Question | Findings | Needed before |
|---|---|---|---|
| E1 | Do the opening-question candidates, and the scope wording, read as intended in BSL? Is the "hear" idiom problematic for Deaf participants beyond priming? | R21, R22 | BSL pre-test |
| E2 | Translation and independent back-translation standard for the question, information sheet, privacy notice and consent | M1, R15 | Any BSL material |
| E3 | BSL record standard: video, a Deaf interviewer with a contemporaneous translated record, or other; confidence rules that do not penalise translation | R19 | BSL activity |
| E4 | Review the capacity principles in §2.2: are any steps likely to be experienced as discriminatory? Which communication supports should come first? | R06 | PT |
| E5 | Interpreter arrangements: registered interpreters, Deaf relay interpreters, Deafblind methods; session length in interpreted mode | R10, R30 | BSL activity |
| E6 | Appropriate roles for Deaf involvement in design and analysis (FD-14) | R36 | Framework freeze |
| E7 | Recruitment routes that reach Deaf people outside organisations; trust considerations | R33 | MI recruitment |
| E8 | Accessible formats for the privacy notice and invitation, for BSL users, deafblind people and people with lower literacy | M1 | INV (for those routes) |

---

## Part F. Proposed revised register structure and counts (PROVISIONAL)

**Provisional.** These figures depend on the founder's Part B choices. They do not replace RFDR, P1 or P2.

### F1. Proposed structure

A new register version (FD-21), one row per finding, with these columns:

| Column | Content |
|---|---|
| ID | Stable; merged IDs retained as pointers |
| Finding | — |
| Source | file:line at a stated commit |
| Defect exists? | Y / P / N / unverifiable |
| Basis | L (statute) · L? (conditional statute) · G (guidance) · LA (needs advice) · FS (founder safeguard) · FD (founder decision) · M (methodological) · D (documentation) |
| Type | LEG · METH · ETH · OPS · GOV · EDIT |
| Severity | — |
| First stage blocked, **with its condition** | INV · PD · PT · BSL · PL · MI · AN · DOC |
| Decides / advises | Separate columns |
| Closure evidence | — |
| Status | open / closed / deferred, with date |
| Disposition history | REG → ADD → RFDR → P1 → P2 → founder |

Plus three companion logs:

1. founder decisions (Part A);
2. legal questions (Part C);
3. methodological and Deaf/BSL questions (Parts D and E).

### F2. Counts

| Scenario | Total | Critical | Major | Minor | Info |
|---|---|---|---|---|---|
| RFDR (as published) | 64 | 3 | 28 | 27 | 6 |
| P2 proposal | 70 | 3 | 29 | 32 | 6 |
| P2 + this pack's recommendations (M6 moved to Part C; PC11) | **69** | 3 | 29 | 32 | 5 |

Arithmetic for the last row: 70 − 1 (M6, Info) = 69; Info 6 − 1 = 5; 3 + 29 + 32 + 5 = 69.

**First stage blocked:** P2 §9.3, adjusted for PC3 (R06 PD → PT) and PC11 (M6 removed from MI).

| Stage | Count | Findings |
|---|---|---|
| INV | 5 | R03, R07, R12, M3, M5 |
| PD | 10 | R01, R02, R04, R05, R08, R09, R10, NI-2, M1, M4 |
| PT | 6 | R06, R13, R14, R21, R22, M2 |
| BSL | 3 | R15, R19, R36 |
| PL | 8 | R20, R24, R26, R27, R28, R29, NI-1, NI-4 |
| MI | 15 | R16, R23, R25, R30, R31, R32, R33, R34, R35, R37, R39, R40, R41, R45, NI-5 |
| AN | 3 | R38, R44, R46 |
| DOC | 19 | R17, R18, R42, R43, R47–R57 (11), R60, R62, M7, M8 |
| **Total** | **69** | 5 + 10 + 6 + 3 + 8 + 15 + 3 + 19 = 69 |

**Before a cognitive pre-test: a range, not a number (PC8):**

| Bound | Count | Derivation |
|---|---|---|
| **Minimum** | **19** | INV + PD + PT = 21, less R10 (only if no form, email, video or other processor is used) and R13 (only if the founder removes the safeguarding procedure, FD-8(b)) |
| **As counted** | **21** | 5 + 10 + 6 |
| **Maximum** | **27** | 21 plus R15, R19, R36 (if any participant uses BSL), R16 (if recorded), R41 (if in person), and R40 (if the founder's network is used) |

The founder's answers to FD-4, FD-8, FD-10 and FD-11 settle where in this range the real checklist falls.

---

## Annex: hash snapshot of `src/` (temporary storage, 2026-12-06)

Recorded so that any later copy can be proven identical. **The content itself is not preserved by this annex.**

| File | Bytes | SHA-256 |
|---|---|---|
| `Clear-Signals-Final.pdf` | 15305956 | `ebafb5bce923fb2086ecabc086409a2db61fe28bed573fcd1e9ce61a53af1eaa` |
| `Healthcare-Survey-Research-Note-Scotland.pdf` | 246864 | `863d8b78a42c9da12c3f814f9679a4c02c361c84a301662d084f9dc4e1999d7d` |
| `Healthcare-Survey-Research-Note-Scotland.txt` | 36085 | `3e300dfd8da5890d3e7d75869fec2d0efbdcea1c6f949d56f5655277f4ca6134` |
| `Still-ignored-the-fight-for-accessible-healthcare-2025.pdf` | 3080297 | `11cd7bbb8349210eeea3b97f7bdfc8d13177f41db16c43295ef1e380f4c83977` |
| `Still-ignored-the-fight-for-accessible-healthcare-2025.txt` | 312895 | `f8f7c5a3da4bb1fdfbb66e9311a4d55fe6fadc1322a64486c8d5e01c1a1d0ae4` |
| `ais.html` | 134625 | `4280829a19454cc8f5dc488552a368d81fbe7db11183f19864436a606822f0dc` |
| `ais.txt` | 68801 | `461033c0e5b3832b5ee8dc47c14b6e3d693d289ad692c3890522c34519e3be68` |
| `aisrev.pdf` | 696915 | `da4e6008c41d81439ba2704e6db9649c3ab74d0249525bc5bc323da6340d07da` |
| `art30.html` | 46688 | `9dd6aaae2fdfe4bdb4609a01ab88402496730c7dbe2c2ccd77908fadeb1d5b26` |
| `art35.html` | 54102 | `d2acc688e3c041d462d82769a704ec6913eaa1b41442ee6d911eaedde1b1fe5d` |
| `art4.html` | 92090 | `f7f5535a83292e32e90d61ff9e046f47d3dacb96eb3db46529bde5aa3f6bb4c0` |
| `art84b.html` | 36276 | `dce1c6c2340537d4774cfb4dab671f22f06b80ca94698f6e57f84467777d893b` |
| `art9.html` | 74054 | `169d9746952ac927ec305da40330ed0e8db51c907fa9497eba1397d9d28111d7` |
| `charges.html` | 40255 | `aaf1c27d165328e18fba3599b1a6ba6d68fdc826a3e3f2db8c1e44297e857986` |
| `charges_full.html` | 48987 | `39798d1a6cb6dd30cadc4c91fe8b61421e0131c835dc1b0bfe0ec27d861a661f` |
| `clear-signals-technical-appendices-final.pdf` | 8605526 | `0e18c61bb300f8229ecd936f11dba6621cf48b00c97986f8523aab034e9804b6` |
| `clear.html` | 245708 | `85723f54d5fa68f7c4efe18f24b7dd5345c11c737fbdd9c053f729af4ffbfcaf` |
| `cs.txt` | 262437 | `8bbcfba99f2ac591ed1924579b0ab9f17886cf3d3bd9b5507466628c6f9e1742` |
| `csapp.txt` | 147253 | `27737fb3dd96be867743cf35fd282b72cff49cb4ea9fed1b8b6b25e76861e003` |
| `findlater.pdf` | 1984548 | `3a3e4483e7f97bc149b09d4392069adb5fa93a06db1d0f95ca7bbd0311377344` |
| `findlater.txt` | 79723 | `a639a4cd786f219e46b2db48a884ab0d213fa6af749462ae68a60076ec8e7b02` |
| `goodman.pdf` | 730463 | `5515df7e176fc6200467c37a2f26c2df9ef5cd22c885ad32553179f849962fea` |
| `goodman.txt` | 85796 | `0d571af05021d28951743463689644796cb802e038117565e476bb2a9ba1b48a` |
| `huang.pdf` | 841286 | `7e0408d70f852dc81a677ed23433a6363e53e5b02a93ba8460aab6b948a3822d` |
| `huang.txt` | 87854 | `fc6a9d598f1be302513b417b925a89eb0be427b5bacedc6924666274e8843b70` |
| `hw.html` | 136 | `3f2463c10cd391e448cc9e320a6671f050405f13207c746f9ad77385b6d32ee6` |
| `icoexempt.html` | 38659 | `0fc8497025af99825d65b3aef2d3c747482bc45bbc708c031dab86ef384294fb` |
| `icofee.html` | 46288 | `69b5bc3d418d262fe80f53c56efc6432057155634dcf42777c564e1c6dee26cb` |
| `icofee2.html` | 39190 | `68c0d62681a0452f0a70a115477f029f115c1c61b3bfe65d4ad6c5e62d723c87` |
| `mcdonnell.pdf` | 3253511 | `29a23cdbddffbf4d7d787ec2de0fd86f937346f3e44041aa9bb2b8dd400ea9a4` |
| `mcdonnell.txt` | 112968 | `27abe1e6f721985c0da0f133790a370a2e4521911a90d1217703adddc1723a51` |
| `pm23651462.txt` | 6393 | `169a237af157473ca0d1fe0845a27c1d687d16836292f47b12100734d1d11a05` |
| `pm30835787.txt` | 6393 | `f6fe601c06290de100049049220aab6866d424545bd714455cf3fbcdcfc492d4` |
| `pm32151193.txt` | 6393 | `a9e54700b5df85701ed3bd552784ede231f88e6e1d0f08ef9e97be896ed4d47b` |
| `pmc_shukla.html` | 332264 | `4c4abcfb0651e2e2577730f8c9f960ef658530f6e2037ca545429640c4bb46dc` |
| `reg3.html` | 41953 | `8f1af3c6788e1341d35c4e29586d4e0048ee59f1cda657af5c635448d5c1a995` |
| `s67.html` | 41237 | `272a34a5808d28ead4ecab8009cae616b5fff64ba7a2da053c3f9f8994b96187` |
| `sch1p4.html` | 40153 | `3761bfaa3f2b8628b929121e4c22988007c815b1da3651f77dbe37e57e287c13` |

Files known **not** to be sources (§2.5):

- `pm23651462.txt`, `pm30835787.txt`, `pm32151193.txt`: PubMed automated-access challenge pages.
- `hw.html`: HTTP 410 "Gone".

The legal-text fetches used in Passes 1 and 2 (63 files in two further temporary folders) are not listed here. FD-17 covers them.

---

*End of pack. This is AI decision support, not legal advice and not independent human validation. No founder decision has been made, and no formal document correction or research activity is authorised.*

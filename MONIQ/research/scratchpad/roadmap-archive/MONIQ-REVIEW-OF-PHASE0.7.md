# MONIQ: adversarial review of the Phase 0.7 audit

| Item | Value |
|---|---|
| Document reviewed | `MONIQ-PHASE0.7-ADVERSARIAL-AUDIT.md` (547 lines, sha256 prefix `85d6ee46`, unchanged) |
| Date | 2026-12-06 |
| Status | Review only. Nothing executed, contacted, registered, downloaded or bought. No earlier document modified. |

## Independence disclosure

**This is not an independent review.** It was written by the same AI system that wrote Phase 0.6 and Phase 0.7. I have tried to take the stance of an outside auditor, but I cannot supply what an outside auditor brings: different training, different blind spots, accountability. My earlier documents are **not** evidence for anything in this review. They are the object under review.

**Primary sources are still unreachable from this environment.** A connection test on 2026-12-06 failed for legislation.gov.uk, ico.org.uk, equator-network.org and pubmed.ncbi.nlm.nih.gov. Every external legal or methodological claim below is therefore **UNVERIFIED against its primary source**, even where I name that source. The owner can check them in a browser.

### Labels

| Label | Meaning |
|---|---|
| **FACT** | Checked directly in this session: the content of the MONIQ documents, file hashes, and the connection test |
| **EVIDENCE** | Reported by an external source via search excerpts in earlier turns; the primary text was not read |
| **INFERENCE** | My reasoning |
| **ASSUMPTION** | Taken as given for planning; could be wrong |
| **UNKNOWN** | Not knowable from here |
| **UNVERIFIED** | A claim whose source could not be checked |

---

## 1. Executive verdict: **REVISE** (substantially simplify)

**Phase 0.7 is right about several specific defects in Phase 0.6, but wrong about what to do next.**

- **What it got right (INFERENCE):**
  - The recall question is speech-primed.
  - Frequency-only thresholds ignore severity.
  - Notes-only spoken interviews weaken coder independence.
  - The data-protection set-up is unresolved.
  - CERQual and AMSTAR 2 do not fit a scoping review.
  - Avoided and normalised problems are not elicited.
- **What it got wrong:**
  1. **It made the process larger, not more decisive.** It proposes 24 amendments, 6 new owner decisions, 4 new search blocks, a two-level codebook, a new pathway, and a workload estimate that roughly doubled (190–440 h). Each item is individually defensible, but together they reproduce the pattern the owner is worried about. Much of the workload increase comes from Phase 0.7's **own** additions (FACT: the literature line rises from 30–60 h to 60–150 h, partly justified by "ten domain blocks").
  2. **Several fixes introduce new problems.** Three examples:
     - The replacement recall question broadens the topic from *missing information* to *"couldn't take part in the way you wanted"*. That is scope drift.
     - The "severe-minority" pathway uses an invented threshold (≥ 2 of 10) and conflates severity with priority.
     - The new search blocks D7–D9 are **settings** (healthcare, work, transport), not **problem domains**. That breaks the neutrality device of searching each problem domain equally.
  3. **It treats everything as blocking the whole programme.** Most of its conditions block only **interviews**. None of them block a desk review of published evidence, which needs no participants, no personal data, no legal set-up and no money (INFERENCE).
  4. **It sequenced the literature review first (correct), but then made that review a full scoping review** with dual screening and finding-level extraction across ten blocks. That is the most expensive possible first step.

**Why not the other verdicts:**

- **APPROVE or APPROVE WITH CONDITIONS:** rejected, because adopting all 24 amendments would lock in an over-built protocol.
- **REJECT:** rejected, because its core diagnoses are sound and should be kept.

**Answer to the final question (detail in §7):** the smallest defensible next action is a **time-boxed desk evidence scan**. It starts from existing reviews, large surveys and grey literature, and adds a light scan of existing solutions. It ends in **one** gate decision: which one to three problem domains, if any, deserve targeted interviews. It involves no participants and no personal data, so none of the legal conditions apply to it. Interviews, and all the legal and ethics work they need, are **deferred until that gate**.

---

## 2. Findings matrix

Columns:

- **Valid?** Is the criticism logically sound?
- **Evidence:** what supports it.
- **Severity:** as I now rate it.
- **Disposition:** ACCEPT / ACCEPT-MODIFIED / DEFER (valid, but only matters at the interview stage) / REJECT.

### 2.1 Critical findings C1–C4

| ID | Phase 0.7 claim | Valid? | Evidence | Proportionate fix? | New problems introduced by the 0.7 fix | Blocking? | Disposition |
|---|---|---|---|---|---|---|---|
| **C1** | The recall question is speech-primed (*"being said or communicated… hard to follow"*) | **Yes, logically.** Naming one channel in an open recall question plausibly raises its recall. | INFERENCE only: no data on the size of the effect. Phase 0.7 called it "critical" without evidence of magnitude. | Rewording is cheap and proportionate. Calling it **critical** is overstated: it is a **major** wording defect with a cheap fix. | The 0.7 replacement: (a) adds *"couldn't take part in the way you wanted"*, which shifts the topic from missed information to participation in general; (b) adds *"at home, out and about, anywhere"*, which are examples, the thing the rewrite was meant to remove; (c) is long and complex for text-mode readers. | Blocks interviews only | **ACCEPT-MODIFIED.** Simpler wording in §7.4. Pilot-test before use. |
| **C2a** | Frequency-led PROCEED excludes rare-but-severe problems | **Yes.** | INFERENCE, from the rule's structure (FACT: Phase 0.6 §11 requires ≥ 5/10). | The **diagnosis** is proportionate. The **fix** is not. | The "≥ 2 participants at severity 4" threshold has no basis. At n = 10, two people is not evidence of a pattern, and it treats severity as if it were priority. | Blocks interviews only | **ACCEPT the diagnosis; REJECT the fix.** Use the evidence profile in §4 instead. |
| **C2b** | Unequal category granularity partly decides the winner | **Yes.** It is the strongest point in Phase 0.7. | INFERENCE, from the codebook structure (FACT: CONV split, EVENT lumped). | A two-level hierarchy works but adds complexity. | Two levels double the reporting and create a new "level-dependent" ambiguity. | Blocks interviews only | **ACCEPT-MODIFIED.** One pre-declared level, matching the owner's neutral domain list (§3, W1), with no count thresholds. |
| **C3** | Notes-only coding makes coder independence "illusory" | **Partly.** True for spoken-mode notes; false for text-mode interviews, which produce verbatim transcripts. "Illusory" overstates it. | INFERENCE. | Participant-verified notes, or consented audio, would be proportionate. | None significant. | Blocks interviews only | **DEFER** to the interview protocol. Downgrade to major. |
| **C4** | Legal set-up unresolved | **Yes**, for interviews. | Legal claims rest on search excerpts and memory (UNVERIFIED). Phase 0.7 labelled them correctly. | Yes, for interviews. | Phase 0.7 made a **mandatory external ethics opinion** a pre-condition. I found no legal requirement for one in privately run, non-NHS research with adults (INFERENCE / UNVERIFIED). It is a good-practice choice for the owner, not a legal requirement. | **Does not block a desk scan,** which involves no personal data. Blocks interviews. | **DEFER** to the interview gate; separate legal requirements from good practice (§5). |

### 2.2 Major findings M1–M16, plus A24

| ID | Claim (short) | Valid? | Evidence | Severity | Disposition | Note |
|---|---|---|---|---|---|---|
| M1 | No cognitive pre-test | Yes | INFERENCE | Major (for interviews) | ACCEPT, at the interview stage | Cheapest high-value fix in the whole set |
| M2 | Avoided or normalised problems are missed | Yes | INFERENCE | Major | ACCEPT | Also applies to the literature scan: look for "avoidance" and "withdrawal" findings |
| M3 | CERQual mismatch | Yes | EVIDENCE: Lewin 2018 scope (UNVERIFIED primary) | Moderate | ACCEPT (drop it) | Simplifies the method |
| M4 | AMSTAR 2 mismatch | Yes | EVIDENCE: Shea 2017 scope (UNVERIFIED primary) | Moderate | ACCEPT (drop it) | Simplifies |
| M5 | CASP licence | Plausible | EVIDENCE: licence text via excerpt | Minor | ACCEPT (drop CASP; moot) | Not worth owner time |
| M6 | 20% second screening is weak | Yes, for a full scoping review | INFERENCE | Moderate | DEFER | Irrelevant to a review-of-reviews scan |
| M7 | Add domain blocks D7–D10 and refine block P | **Partly.** The block P refinements are valid. D7–D9 are **settings**, not problem domains | INFERENCE | — | **REJECT D7–D9; ACCEPT the block P terms; ACCEPT D10 (deafblind) as context only** | Phase 0.7 confused settings with domains |
| M8 | Finding-level extraction | Yes | INFERENCE | Moderate | ACCEPT-MODIFIED | Minimal finding table only (§7) |
| M9 | Pandemic-period confound | Yes | INFERENCE | Minor | ACCEPT (one field) | |
| M10 | Kappa is overclaimed | Yes | EVIDENCE: O'Connor & Joffe 2020 (via excerpt) | Moderate | DEFER (interview stage) | |
| M11 | Severity anchors are subjective | Yes | INFERENCE | Moderate | DEFER | The 0.7 anchors are still partly subjective ("significantly affected their wellbeing"), as any anchors will be. The mandatory quotation is the useful part |
| M12 | Recruitment channels skewed | Plausible | HYPOTHESIS in 0.7, correctly labelled | Moderate | DEFER | |
| M13 | Six sampling dimensions are too many for n = 10 | Yes | INFERENCE (arithmetic) | Moderate | DEFER | |
| M14 | Workload underestimated: 190–440 h | **Partly** | ASSUMPTION-heavy: "1 min per record × several thousand records" is assumed, and the volume follows from 0.7's own expansion | — | **REJECT the estimate; ACCEPT that omitted activities exist** | Re-scope instead (§6) |
| M15 | No safeguarding escalation | Yes | INFERENCE | Moderate (interviews) | DEFER | Keep it short: a signposting list plus one escalation rule |
| M16 | Disclosure primes "technology" | Yes, mildly | INFERENCE | Minor | ACCEPT | Honest disclosure must still say a commercial product may follow |
| A24 | Literature review before recruitment | **Yes** | INFERENCE | **High value** | **ACCEPT.** This is the most useful recommendation in Phase 0.7 | But make it a scan, not a full review |

### 2.3 Audit trail of the 24 amendments

| Amendment | Disposition |
|---|---|
| A1 (wording) | ACCEPT-MODIFIED (§7.4) |
| A2 (severe pathway) | REJECT (replaced by the §4 profile) |
| A3 (two-level codebook) | ACCEPT-MODIFIED (single pre-declared level) |
| A4 (recording and verification) | DEFER |
| A5–A9 (legal) | DEFER to the interview gate |
| A10 (pilot) | DEFER (but mandatory if interviews proceed) |
| A11 (eligibility wording) | ACCEPT, at the interview stage |
| A12 (drop CERQual) | ACCEPT |
| A13 (drop AMSTAR 2 and CASP) | ACCEPT |
| A14 (screening) | DEFER |
| A15 (search blocks) | Partly REJECTED (D7–D9); block P and D10 ACCEPTED |
| A16 (extraction) | ACCEPT-MODIFIED |
| A17 (agreement reporting) | DEFER |
| A18 (anchors) | DEFER |
| A19, A20 (recruitment) | DEFER |
| A21 (budget) | REJECTED as written; replaced by §6 |
| A22 (safeguarding) | DEFER |
| A23 (minor fixes) | ACCEPT where they touch the scan; otherwise DEFER |
| A24 (literature first) | ACCEPT |

The owner's own neutrality list is accepted as the domain frame (§3, W1).

**Net: of 24 amendments, 6 apply now (A1-modified, A3-modified, A12, A13, A16-modified, A24), plus part of A15. 15 are deferred to the interview gate. 2 are rejected (A2, A21) and 1 is partly rejected (A15, D7–D9).**

---

## 3. Weaknesses Phase 0.7 missed

| ID | Weakness | Why it matters | Label | Proportionate response |
|---|---|---|---|---|
| **W1** | **The "neutral" domain list is itself speech-heavy.** Of the owner's five named domains, three concern speech (group conversation, who is speaking, being addressed). Phase 0.6 and 0.7 inherited this through codebook categories. Structural neutrality across the list still over-weights speech. | Speech-related problems get three chances to win and others get one. That is the same granularity problem as C2b, one level up. | INFERENCE | Group the frame into broader top-level domains for analysis (e.g. *speech and conversation*, *non-speech sounds and events*, *information in environments and services*, *other*). Keep the owner's sub-items as sub-codes. Report at the top level. |
| **W2** | **"Underserved" cannot be judged without knowing existing solutions.** Neither phase includes a solution-landscape scan (captioning apps, alerting devices, smart-home alerts, relay services, interpreters, workplace adjustments). | MONIQ could pick a real problem that is already adequately served, or dismiss one that only seems served. | INFERENCE | Add a light landscape scan to the desk step: what exists per domain, cost, and known limitations from published evaluations. No purchases, no accounts. |
| **W3** | **Accessibility need vs. general convenience.** Many incidents (an inaudible train announcement in a noisy station) also affect hearing people. Neither phase asks whether a problem is **hearing-attributable**. | MONIQ could build a convenience feature and present it as an accessibility need, or vice versa, and size it wrongly. | INFERENCE | One field per finding or incident: "Would a typical hearing person also have missed this? yes / partly / no / unclear". |
| **W4** | **Severity is being mistaken for importance, and importance for demand.** No part of the research measures willingness to adopt, switching costs or market size. Phase 0.6 said so, but the decision labels ("PROCEED") imply more. | A severe, real need in a small or well-served group could be read as a product opportunity. | INFERENCE | Rename the outcome: the study selects **which problem to investigate further**, never **which product to build**. Every output carries "commercial viability: not assessed". |
| **W5** | **Non-response bias.** The most underserved (isolated, digitally excluded, recently deafened and struggling) are least likely to answer research invitations. Phase 0.7 discussed channel skew but not who fails to respond at all. | A systematic under-estimate of severe needs in exactly the group the severe pathway targets. | INFERENCE | At the scan stage, look specifically for evidence from studies that reached these groups; at the interview stage, record the limitation honestly. |
| **W6** | **Founder interpretation enters before coding.** The domain frame, search strings, extraction judgements and "technology-addressable" flag are all founder- or AI-authored. Double-coding interviews does not remove this upstream framing. | Founder interpretation can be mistaken for participant evidence. | INFERENCE | Before the scan, the founder writes down their prior hypothesis (one paragraph, dated). At the gate, check whether the findings merely restate it. One outside reader reviews the gate memo (see §8). |
| **W7** | **Recursion is itself a risk.** This is the fifth planning or audit document since the Phase 0 audits. Each audit has found real issues and none has produced evidence about users. | Planning cost keeps growing while uncertainty about users stays the same. | FACT (document count); INFERENCE (effect) | §7 ends audits of plans: the next document must contain **evidence**. |
| **W8** | **Vision lock-in.** "Environmental intelligence platform" presupposes a sensing-and-AI solution. A strong finding that the main unmet need is organisational (e.g. booking interpreters, workplace adjustments) has no route into MONIQ's vision. | Technically impressive solutions to secondary problems. | INFERENCE | The gate memo must state explicitly whether the leading need is technology-addressable, and that a "no" is a valid result, not a failure. |
| **W9** | **Reproducibility depends on judgement-heavy coding by one or two people.** Even with all Phase 0.7 controls, another researcher with different interviewees could reach a different leading domain at n = 10. | Over-confidence in a single round. | INFERENCE | Treat interview outcomes as hypotheses; require convergence with the literature before any domain is taken further. |

---

## 4. Decision-framework audit

### 4.1 Tests of the current framework (Phase 0.6 §11, plus the Phase 0.7 severe-minority pathway)

| Test | Result | Label |
|---|---|---|
| Can it identify a small, severely affected population without confusing severity with market size? | **No.** At n = 10 it can show that severe cases *exist*, not how many people have them. The 0.7 "≥ 2" rule implies a pattern it cannot establish. Population size must come from literature or surveys. | INFERENCE |
| Can a frequent but minor inconvenience dominate? | **Yes, under Phase 0.6:** criterion (2) needs only 3 of the 5 at severity ≥ 3, and the category ranking is frequency-led. Phase 0.7 reduces this but does not remove it. | INFERENCE |
| Can it separate a strong unmet need from a commercially weak observation? | **No, and it should not try.** Commercial strength is out of scope. The failure is the "PROCEED" label, which implies otherwise (W4). | INFERENCE |
| Are the thresholds measurable and justified? | Measurable: yes (counts). **Justified: no.** 5/10, 3, ≥ 2 and 80% have no empirical or methodological basis; both phases marked them as proposals. Pseudo-precise counts at n = 10 give false objectivity. | FACT (no basis given in either document); INFERENCE |
| Reproducible by another researcher? | Partly. The mechanical counting is reproducible given the codes, but the codes are judgement-heavy (W9). | INFERENCE |

**Conclusion:** the framework **demonstrably fails** on justification and on the severity/frequency/size confusion. A replacement is warranted, without inventing new numbers.

### 4.2 Replacement: a pre-declared evidence profile with reasoned judgement

At each gate, every top-level domain (W1) receives a profile built from **all** sources:

| Dimension | Source | Recorded as |
|---|---|---|
| Consequence (the worst credible consequence reported) | Literature; later, interviews | Category plus citations or quotations |
| Exposure (how often people are in the situation) | Literature (surveys); later, interviews | As reported; no conversion |
| Unresolved (despite existing solutions) | Landscape scan (W2) plus literature | yes / partly / no / unknown, with reasons |
| Hearing-attributable (W3) | Judgement with reasons | yes / partly / no / unclear |
| Who is affected | Literature (prevalence where reported) | Subgroups; size **only if** a source gives it |
| Evidence strength | Number and type of independent sources; consistency | Plain description, no score |
| Technology-addressable | Analyst judgement, labelled | yes / partly / no / unclear |

**Decision rule (qualitative, pre-declared, no invented numbers):**

- **Take a domain forward** for targeted investigation when the profile shows **all** of the following:
  - serious consequences are credibly reported;
  - the problem is unresolved by existing solutions;
  - it is hearing-attributable;
  - evidence comes from more than one independent source.

  Frequency and severity are reported **side by side**, never combined into one score. A low-exposure domain with severe consequences can therefore go forward, labelled as such.
- **Do not take forward** a domain whose consequences are mostly minor, **or** that is adequately served, **or** that is not hearing-attributable, however often it is mentioned.
- **Evidence insufficient:** state what single piece of evidence would change the decision, and whether interviews could supply it.
- **Reproducibility control:** the profile table and written reasoning are the decision record. One reader who did not write them (see §8, D4) checks whether the reasoning follows from the table. Disagreement is recorded, not overwritten.

This is less mechanical than counts. That is deliberate: at this evidence scale, honest reasoned judgement against declared criteria is more defensible than precise-looking thresholds (INFERENCE).

---

## 5. Legal and ethics readiness

> **General information, not legal advice. All primary sources were unreachable (FACT: connection test). Statutory references are from memory or search excerpts and are UNVERIFIED.**

### 5.1 Status by activity

| Activity | Personal data? | Legal set-up needed? |
|---|---|---|
| **Desk evidence scan** (published studies, public reports, public product information) | **No**: aggregated, published material (INFERENCE) | **None** beyond normal copyright respect (INFERENCE) |
| Interviews | Yes, including probable health data | Yes; see below |

### 5.2 Interview stage: requirements and open questions

Every legal requirement in this table is **UNVERIFIED**: none of the primary texts could be opened this session.

| Topic | Generally established requirement (UNVERIFIED citation) | Unresolved; **needs qualified advice** |
|---|---|---|
| **Controller** | Someone must determine purposes and means and carry the controller duties (UK GDPR Art. 4(7), Art. 24) | Whether that is the founder as an individual or a company; liability implications |
| **Lawful basis** | A documented Art. 6 basis is required | Consent vs legitimate interests (which needs a balancing assessment) |
| **Special-category data** | If health data is processed, an Art. 9(2) condition is also required. Art. 4(15) defines health data (EVIDENCE via the ICO excerpt) | Whether self-described hearing status or "Deaf" identity is health data in context. Probably yes for hearing status (INFERENCE) |
| **Art. 9 condition** | Explicit consent (9(2)(a)) is one available condition | Whether the research condition (9(2)(j) with DPA 2018 Sch. 1 para 4) applies. From memory it includes a public-interest requirement (UNVERIFIED). Whether this study is "scientific research" after DUAA 2025 s.67 (EVIDENCE that experts disagree) |
| **Transparency** | Privacy information at collection (Art. 13) | Accessible formats (BSL, easy-read) are ethics and good-practice questions |
| **Consent and withdrawal** | If consent is the basis, it must be withdrawable as easily as given (Art. 7(3)) | The practical withdrawal cut-off after anonymisation |
| **Minimisation and retention** | Data adequate, relevant, limited; kept no longer than necessary (Art. 5(1)(c), (e)) | Specific periods (owner and advice) |
| **DPIA** | Required where processing is *likely to result in high risk* (Art. 35) | Whether 10 interviews with health data meet that test. Doing a short one anyway is cheap (INFERENCE) |
| **Records of processing** | Art. 30. From memory, the small-organisation exemption does not apply where special-category data is processed (UNVERIFIED) | Confirm |
| **Processors and sharing** | Written contract with processors (Art. 28) | Whether coder 2 and interpreters are processors, joint controllers, or covered by confidentiality only |
| **ICO fee** | The Data Protection (Charges and Information) Regulations 2018 require controllers to pay unless exempt. The exemption list reportedly covers only purposes such as staff administration, own marketing, accounts, not-for-profit and personal use (EVIDENCE via excerpt) | Whether any exemption fits. Probably not (INFERENCE). The current tier 1 amount is reported as £52 (EVIDENCE, effective date UNVERIFIED). The ICO self-assessment answers this for free |
| **Ethics approval** | No legal requirement identified for private, non-NHS research with consenting adults (INFERENCE / UNVERIFIED). NHS recruitment would bring Health Research Authority requirements (UNVERIFIED), so **avoid NHS channels** | Whether to seek a voluntary external opinion (owner choice; good practice, not law) |

**Resolved:** none of the interview-stage items. That is acceptable, **because none is needed for the next step.** Resolving them now would be premature effort if the gate finds that interviews are unnecessary or should target different people.

---

## 6. Workload optimisation

Phase 0.7's 190–440 h estimate is **rejected as a planning figure**. It rests on assumed record volumes and on scope that Phase 0.7 itself added (INFERENCE).

| Activity | Disposition | Reason |
|---|---|---|
| Rapid evidence scan: reviews, large surveys, grey literature | **RETAIN** (next step) | Highest information per hour; no personal data |
| Solution-landscape scan (W2) | **RETAIN, combined** with the evidence scan | Needed to judge "underserved" |
| Full scoping review with 10 blocks, dual screening, PRISMA flow | **DEFER** | Only if the scan finds major gaps that reviews do not cover |
| Second screener, κ, two coders, codebook calibration | **DEFER** to interviews | Not needed for the scan |
| Legal pack (privacy notice, consent, DPIA, fee, agreements) | **DEFER**; **COMBINE** into one pack at the interview gate | Premature now |
| External ethics opinion | **DEFER**; owner choice at the gate | Not legally required for the scan |
| Pilot interviews | **DEFER**; mandatory if interviews proceed | |
| BSL Option A/B | **DEFER** to the gate | Depends on which domains go forward |
| CERQual, AMSTAR 2, CASP | **REMOVE** | Mismatched tools |
| Search blocks D7–D9 (settings) | **REMOVE** | Settings, not problem domains |
| S2-T benchmarks, EasyCom permission | **REMOVE from this track** | Unrelated |

**Time box for the scan.** I cannot derive the right size from evidence. **ASSUMPTION:** something of the order of **20–40 founder hours**, i.e. 2–4 weeks at 10 h/week. The owner sets the actual number. The scan **stops at the time box** and reports what was not covered, rather than expanding.

**Cash:** **£0.** Nothing in the next step needs spending. Paywalled papers are recorded as "full text unavailable"; no purchases.

---

## 7. Minimum viable research protocol: the next step

### 7.1 Question

For each top-level domain (W1), what does existing published evidence say about:

1. consequences;
2. exposure;
3. who is affected;
4. whether existing solutions resolve it;
5. whether it is hearing-attributable?

**Where is the evidence missing?**

### 7.2 Method (desk only)

1. **Before starting, the founder writes a dated, one-paragraph statement of their current hypothesis** (W6). It is kept unchanged.
2. **Search order** (stop at the time box):
   - existing systematic and scoping reviews and meta-syntheses on deaf and hard-of-hearing adults' everyday experiences (Phase 0.6 string S7, with the refined block P);
   - national charity, public-body and survey reports with stated methods;
   - the domain-free search (D5) restricted to reviews;
   - primary studies **only** for top-level domains that the reviews do not cover.
3. **Solution-landscape scan.** Per domain, list existing solution types, with limitations from published evaluations or public documentation. No purchases, accounts or downloads of software.
4. **Extraction: one minimal finding table.** Fields:
   - source;
   - type;
   - country and year (pre-, during or post-2020);
   - population;
   - domain;
   - finding (with a quote or page);
   - consequence;
   - exposure as reported;
   - unresolved?;
   - hearing-attributable?;
   - avoidance or normalisation mentioned?
   No quality scores; record source type and design.
5. **Bias records.** Count sources per domain, labelled as **research attention, not importance**. Note which populations are absent (BSL users, deafblind people, older and isolated people).
6. **Assistant role (owner decision D2).** The assistant may help locate and summarise **public** literature. The founder spot-checks a declared share of extractions against the source. The assistant does not make the gate decision.

### 7.3 Output and gate (one document, no further audit layer)

A **gate memo** of a few pages:

- the §4.2 profile table for each top-level domain;
- the prior-hypothesis comparison;
- gaps;
- a recommendation, which is exactly one of:
  - **(a)** targeted interviews on 1–3 named domains or subgroups, stating what they must find out;
  - **(b)** evidence already sufficient to choose a domain for focused (non-product) investigation;
  - **(c)** no domain meets the bar, so revisit the vision.

The memo goes to the owner for decision. **No new audit of the memo by this assistant.** One outside reader is optional (D4).

### 7.4 If (a) is chosen: what changes from Phase 0.6, and only this

- Recall question: *"Think about the last few weeks. Was there a time when you missed something that mattered to you, or found out about it later than you wanted to? It can be anything, big or small."*
  - This keeps the study's object, *missed information*, without naming a channel.
  - Add the two avoidance and normalisation probes (Phase 0.7 item 6b).
  - Pilot with 1–2 people first.
- Interviews **targeted** at the gaps the scan found, not a general sweep.
- The §4.2 profile replaces the numeric thresholds.
- Text-mode transcripts, or participant-verified notes.
- The combined legal pack (§5.2) before any contact.

Everything else deferred in §2.3 is decided at that point, scaled to the targeted design.

---

## 8. Owner decisions (only those needing your authority now)

| ID | Decision | Options | My recommendation |
|---|---|---|---|
| **D1** | Approve the desk evidence and landscape scan as the next step, with a time box | Approve, with a time box you set / reject | Approve; you set the hours |
| **D2** | May the assistant help search and summarise **public** literature, with your spot-checks? | Yes / no / yes with a stated spot-check share | Yes, with spot-checks |
| **D3** | Accept the top-level domain grouping (W1) as the analysis frame, keeping your six items as sub-codes | Accept / amend | Accept, or amend the grouping yourself |
| **D4** | Will one person who is not the founder or the assistant read the gate memo? Unpaid; no personal data involved | Yes (name later) / no (record as a limitation) | Yes if feasible; not blocking |
| **D5** | Confirm that interviews and the legal and ethics set-up are **deferred** until the gate | Confirm / override | Confirm |

**All 28 earlier decisions** (Phase 0.6 1–22, Phase 0.7 23–28) are **preserved, not decided.** Their status:

| Earlier decisions | Status |
|---|---|
| 1, 2, 3 | Superseded by D1/D5 for now |
| 8, 9 | Off this track |
| 18, 19, 25, 27 | Answered by §6/§7 if D1 is approved |
| 4–7, 10–17, 20–24, 26, 28 | Revisit at the gate only if interviews are chosen |

---

## 9. Final authorisation boundary

**May proceed only after you approve D1 (and D2 for assistant help):**
- Searching and reading **publicly available** literature and reports, and public product documentation.
- Writing the prior-hypothesis statement, the finding table and the gate memo.

**Remains prohibited until a later, explicit owner decision:**
- Contacting, recruiting or interviewing any participant, organisation, university, charity or adviser.
- Collecting **any** personal data.
- Creating accounts, registering for services, or registering protocols.
- Spending money: fees, papers, vouchers, interpreters, advice, hardware, software.
- Downloading datasets, models or software.
- Building, prototyping or modifying MONIQ code; modifying Second Sight or making MONIQ depend on it.
- Treating any gate outcome as approval to build a product. **Approval to investigate a problem is not approval to build MONIQ.**
- Producing further audits of plans before the gate memo exists.

---

**Answer to the final question.** The smallest, most defensible next action is a **time-boxed, £0 desk scan of existing reviews, surveys and solutions, organised by broad problem domain**, ending in **one** gate memo. It reduces the main uncertainty (where the evidence of serious, unresolved, hearing-attributable need already lies) without participants, personal data, legal exposure or product commitment. It also tells MONIQ whether the expensive part, interviews, is needed and where to aim it.

*Not independent: written by the same AI system as Phases 0.6 and 0.7. No earlier document was modified. Awaiting owner decisions D1–D5.*

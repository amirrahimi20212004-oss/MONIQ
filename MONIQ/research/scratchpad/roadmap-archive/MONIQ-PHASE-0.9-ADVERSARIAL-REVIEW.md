# MONIQ Phase 0.9: adversarial review of the Phase 0 research package

| Item | Value |
|---|---|
| Date | 2026-12-06 |
| Material reviewed | The seven documents in `MONIQ/research/phase-0/` on branch `moniq/research-document-handover`, commit `f47c97d8939046bb7e20685a5e4485c8a3630889`, all read in full |
| Reviewer | The same AI system that wrote all seven documents. **This is not an independent review and not human validation.** It probably shares the blind spots of the work it is reviewing. U15 (independence) is still open |
| Legal sources read this round | legislation.gov.uk: UK GDPR Arts 6, 7, 9, 13, 28, 30, 35, 84A, 84B, 84C, 84D and 89; DPA 2018 Sch. 1 para. 4. ICO guidance: research, archiving and statistics provisions (updated 18 Nov 2026), including the page defining scientific research and the page on lawful basis and consent; DPIA screening and the high-risk list; legitimate interests; special-category conditions; valid consent |
| Not reachable | **HRA** (hra.nhs.uk and hra-decisiontools.org.uk were refused by this environment's network policy). Everything about the HRA is UNVERIFIED |
| Changes made | None. No document edited, nothing committed, no branch created, no one contacted |

**Labels.**

| Label | Meaning |
|---|---|
| VERIFIED | Primary text read this round |
| PARTIALLY VERIFIED | Some elements confirmed |
| UNVERIFIED | Not checked |
| ADVICE | Needs a qualified professional |
| INFERENCE | This reviewer's judgement |

---

## 1. Executive verdict: **REVISE**

The package is honest about many of its limits, and much better than earlier phases. It is **not ready for interviews**. Four problems would make interview data unreliable or unlawful to hold as designed:

1. **The consent design contradicts itself.** The documents set a "withdrawal deadline" but keep pseudonymised verbatim records. That conflicts with Art. 7(3) if consent is the basis, and explicit consent is very probably the only usable Art. 9 condition (C1, C2).
2. **The research route is probably unavailable.** The ICO's scientific-research criteria exclude work whose "only uncertainty is commercial, such as market demand". The Legal document still treats the research route as open (C2).
3. **The opening question breaks the protocol's own neutrality rules.** It uses the banned word "hear". More seriously, its "missed something" frame favours the very problem type the memo already prefers: notifications in shared spaces (C3).
4. **The problem families mix different classification dimensions.** They mix channel, setting and cause, which contradicts the framework's own rule. Yet all decisions are taken at family level (C4).

None of these needs a new phase. They are corrections to existing documents plus professional advice.

---

## 2. Critical findings

### C1. The withdrawal deadline is incompatible with consent and with the planned data retention

- **Severity:** Critical.
- **Documents:**
  - Legal §4 ("Consent items… Withdrawal deadline"), §2 R5 ("Practical withdrawal cut-off after anonymisation"), §3 ("Incident narratives: Pseudonymised"; "Name and contact details: Encrypted key file");
  - Protocol A2 and G2 ("the withdrawal deadline");
  - Framework §2 L0 (verbatim transcripts; BSL video "retained until checked").
- **Evidence:**
  - UK GDPR Art. 7(3): the right to withdraw "at any time… It shall be as easy to withdraw as to give consent" (VERIFIED).
  - ICO research guidance: "If you're relying on consent… and someone withdraws their consent, you must immediately: stop processing their personal information; or anonymise it." Also: "If [you cannot respond properly to withdrawal]… you must not rely on consent as your lawful basis (or condition for processing special category information)" (VERIFIED).
  - ICO special-category guidance: explicit consent must be "able to be withdrawn at any time" (VERIFIED).
- **Why it matters:**
  - Pseudonymised data with a retained key is still personal data. Rich verbatim incident narratives (places, events, third parties) are hard to anonymise in any case.
  - So a deadline after which withdrawal is refused cannot sit alongside consent as the lawful basis or explicit consent as the Art. 9 condition, unless the data really is anonymised by then.
  - Because explicit consent is probably the only Art. 9 route (see C2), this is not a drafting detail. It decides whether the design is lawful.
- **Correction:**
  1. Remove "withdrawal deadline" from all consent materials.
  2. Either (a) allow withdrawal at any time, with deletion of the person's data up to the point of genuine anonymisation, and state when anonymisation happens and what it consists of; or (b) obtain ADVICE on a different Art. 6 and Art. 9 combination.
  3. Make the protocol wording match whichever is chosen.

### C2. The research (RAS) route is probably unavailable; the Legal document under-states this

- **Severity:** Critical.
- **Documents:**
  - Legal L3 (research condition "doubtful"), L4 (commercial research "can qualify"), R3 ("Explicit consent appears most practical. The research condition needs public interest…"), R2 ("Consent vs legitimate interests");
  - Revision log U5 and U6.
- **Evidence:**
  - ICO, "What is scientific research?", sets four criteria: scientific objective, scientific method, uncertainty and transferability. Its exclusionary evidence includes "The only uncertainty is commercial, such as market demand for a product or service" (VERIFIED). Under scientific objective: the improvement "should benefit the entire field, not just the organisation doing the research" (VERIFIED).
  - DPA 2018 Sch. 1 para. 4(c): the processing must be "in the public interest" (VERIFIED again).
  - Art. 84B text, previously UNVERIFIED (U5), now VERIFIED. Processing for RAS purposes is allowed only if it is (a) collection, (b) anonymisation, or (c) necessary for the RAS purposes, and it must have appropriate safeguards.
  - Art. 84C(2)–(4): no substantial damage or distress; no measures or decisions about the individual; data-minimisation measures such as pseudonymisation are mandatory (VERIFIED).
- **Why it matters (INFERENCE):**
  - Founder-led problem discovery for a possible commercial product is, on its face, the kind of work the ICO excludes.
  - It *might* qualify if designed as applied research meant to generate transferable knowledge, with a recognised method, an ethics opinion and an intention to share findings. That is an ADVICE question, not something the founder can assume.
  - If the RAS route fails, the Art. 9 condition is in practice **explicit consent**. The ICO says it "may be your only option".
  - The Art. 6 basis then needs a separate choice, and the withdrawal problem in C1 becomes decisive.
  - The ICO also says ethical (participation) consent is **distinct** from UK GDPR consent (see M14).
- **Correction:**
  1. Rewrite Legal L3, L4 and R3 to say plainly that the RAS route is unlikely for commercial product discovery unless redesigned (ADVICE).
  2. Plan on explicit consent as the Art. 9 condition.
  3. Choose and document the Art. 6 basis with advice.
  4. Close U5 (Art. 84B now read) and narrow U6.

### C3. The opening question breaks the protocol's own neutrality rules and leans towards the memo's preferred hypothesis

- **Severity:** Critical (it shapes the core data: spontaneous incidents).
- **Documents:**
  - Protocol §2: the "words deliberately avoided… before Part E" list includes "hear".
  - Protocol §3.1 O-A: "*I'd like to **hear** about real times…*".
  - Protocol A1: "…people who are deaf or have hearing loss **miss out on things** that matter to them".
  - Memo §6, the hypothesis that "spoken-only notification in shared spaces" is the key problem.
- **Why it matters:**
  1. **Literal breach.** "Hear" is on the banned list. It is fixable, but it shows the rule was not checked against the script.
  2. **Frame bias (INFERENCE).** "Missed something… or found out about it later" invites stories about *receiving* information: calls, announcements, alarms, notices. Those are exactly the memo's leading hypothesis (P2). It invites fewer stories about:
     - *being understood* or expressing oneself (e.g. explaining symptoms; on the phone);
     - *taking part* (following a group conversation; being included);
     - *attitudes* (P6).
     A conversation can be followed badly without anything being "missed".
  3. **Same frame twice.** A1 uses the same "miss out" frame just before B1, which doubles the cue.
  4. **The pre-test cannot catch this.** It checks whether people *understand* the question (§3.2 decision rule), not whether it *under-samples* some kinds of problem.
- **Correction:**
  1. Remove "hear" and replace it with "know about" or "talk about".
  2. Broaden the frame, or pre-test a third candidate that names more than one kind of difficulty without naming a channel. Example: *"…a time when something was harder than it should have been: knowing what was going on, making yourself understood, or taking part the way you wanted."* Note that the Phase 0.7 "take part" wording was rejected for scope drift, so this needs reviewer judgement, not adoption by default.
  3. Add a pre-test check: across pre-test participants, record which **kind of problem** each candidate produces, not only how well it is understood.
  4. Log the A1/B1 overlap as a known cue.

### C4. The problem families mix classification dimensions and contradict the framework's own rule

- **Severity:** Critical (decisions are taken at family level).
- **Documents:**
  - Framework §1.1 families P1–P7; §1.2 "Settings (recorded separately, **never used as a problem category**)"; §3 "Primary family = the information gap the participant identifies as central"; §6 classes 6–8;
  - Memo §1 "organised by the neutral framework".
- **Evidence (framework text):**
  - P1–P4 are defined by **channel**: spoken or signed exchange; broadcast or called out; non-speech sound; remote or mediated.
  - P5 "Institutional communication", with sub-codes "healthcare communication; work and education; public services", is defined by **setting and cause**. Those sub-codes duplicate the §1.2 settings.
  - P6 "Social and attitudinal" is defined by **cause**.
- **Why it matters:**
  - A waiting-room call fits P2a (being called), P1d (whether someone is addressing me), P5a (healthcare communication), setting "healthcare", and decision class 6 (institutional failure), all at once.
  - The primary-family rule depends on what the participant "identifies as central". Participants do not think in these categories.
  - So family assignment will be unstable between coders, and the family-level decisions in §6 inherit that instability.
  - P5 also double-counts what class 6 is meant to judge.
- **Correction:**
  1. Restructure into separate, crossed dimensions, each coded independently:
     - **information gap** (what could not be obtained or conveyed);
     - **channel** (spoken, signed, sound signal, written or visual, remote);
     - **setting** (§1.2);
     - **attributed cause** (individual, environment, institution, attitude, unclear: participant's view and coder's view kept separate).
  2. Take decisions on the information-gap dimension, with the others as cross-tabulations.
  3. Remove P5 as a family, since it is a setting plus a cause.
  4. Pilot the codebook on mock transcripts and report where coders split before any real data is coded.

---

## 3. Major findings

| ID | Severity | Document and section | Evidence (exact wording) | Explanation | Correction |
|---|---|---|---|---|---|
| M1 | Major | Memo §3 Q2; Recruitment §1 | "consistently **more severe** for BSL users: 94% vs 77% in transport"; "marked subgroup differences… 94%… vs 77% overall" | See §5, E1. The measure is *any* barrier "at least some of the time", which is prevalence at a very low bar, not severity. The 77% figure **includes** the BSL users. A rough calculation assuming the same base (1,762 overall, 283 BSL) puts non-BSL users near **74%**. That is a gap of about 20 points between BSL users and others, not 17 against the overall figure (INFERENCE; rounding). "BSL" means "BSL in any capacity". No weighting or significance testing was found. The two subgroups differ in composition and possibly in recruitment channel (UNVERIFIED) | Say "a higher share of BSL users reported at least one barrier at least some of the time (94% vs 77% of all respondents, BSL users included)". Drop "more severe". Add the definition and the caveats |
| M2 | Major | Memo §3 Q2 | "the healthcare subgroup tables also show this (VERIFIED)" | The memo reports only one sign-language figure (50% not fully understanding, n = 121), with **no comparison group**. The claim of a subgroup difference is not supported by anything in the document | Cite the comparison figure with page and base, or downgrade to UNVERIFIED |
| M3 | Major | Memo §6; Search log §2 | "The **best-verified, highest-consequence** evidence concerns information delivered only by sound in services and transport"; log: "T3 received more queries" | "Best-verified" reflects what advocacy organisations have surveyed and what the search spent its queries on, not where the problems are greatest. "Highest-consequence" is never compared across areas. All consequences are self-reported "ever" items from different samples | Re-word as "the most-surveyed area in UK grey literature". State that no comparison across areas is possible from this evidence |
| M4 | Major | Memo §6; Framework §6 class 7 | Hypothesis "spoken-only notification in shared spaces"; class 7 "Technology could plausibly help" | Survey evidence that information is inaccessible shows **an accessibility problem exists**. It does **not** show a need for a personal product. For calls and announcements the obvious fixes are institutional (visual call systems, displays, staff practice). A person-side device puts the burden on the deaf person, which disability-rights perspectives may contest (INFERENCE) | Add an explicit statement: "No evidence in this package bears on whether a personal product is the right intervention for any problem" |
| M5 | Major | Protocol B1 and F1; IQ1 | "Thinking about the last few weeks…"; fall back to "last few months" only if nothing; F1 "Of everything you've told me about, which one matters most" | A recent-weeks window over-samples frequent, minor events and under-samples rare, serious ones (emergencies, diagnosis, alarms at night). F1 then ranks only what was recalled. So IQ1 ("which situations… cost them most") cannot be answered. Part C reaches rare events only as **prompted** incidents | Add a separate, explicitly long-window probe for serious events: *"Thinking about the last year or two, has anything like this ever had serious consequences for you?"*, tagged as long-recall. Ask F1 across **all** incidents including Part C and D. State that the recall bias limits conclusions |
| M6 | Major | Protocol §4 timing; §7 Q3 | Parts A–G total about 49–56 min, with up to three B2 incidents of 11 probes each, plus a short B2 for every "yes" across 10 settings | This is not realistic, especially with interpreting or text. Overruns will truncate Parts E and F, which carry IQ3 (existing solutions) and the prioritisation | Make split sessions the default for interpreted and text modes. Cap Part C follow-ups. Protect E and F time. Measure actual timing in the pre-test |
| M7 | Major | Protocol B3 | "*Some people tell us the hard part can be different things*"; options: what was said / who / where / whether meant for me / something else / none | (a) "Some people tell us" is social proof the study does not have; it is based on MONIQ's own hypotheses. (b) Three of the four specific options are MONIQ's hypotheses. Literature-grounded alternatives are missing (couldn't see face or lips; too fast; overlapping talk; noise; couldn't make myself understood; wrong language or format). (c) It produces count-like data that will tempt comparisons | Remove "some people tell us". Balance the card with equally specific alternatives, or drop B3 from Phase 1 and rely on IQ5 probes. Never report B3 counts as prevalence |
| M8 | Major | Protocol §2 and C1; Framework §1.2 | Protocol §2: sweep "organised by **setting**… not by problem type"; C1 includes "warnings, alarms or emergencies" and "dealing with things by phone or online" | "Alarms" is a problem type. "By phone or online" is a channel. The C1 list does not match the framework's settings list: education is merged with work; "independent living" is missing; "shops, banks, councils" ≠ "public services" | Align C1 with §1.2 exactly, or justify each difference. Move "alarms" and "phone" into the channel dimension (C4) |
| M9 | Major | Framework §1.3 field 4; Protocol B2 | Framework: "Participant's **own** bins"; Protocol: fixed bins "daily / weekly / monthly…" and "always / often / sometimes / rarely" | Contradiction. Also, vague quantifiers ("often") are not comparable between people, so the problem rate is not analysable across participants | Pick one approach. Keep the exposure bins (concrete). Ask the problem rate as "last time you were in that situation, did it happen?" plus counts where possible. Report descriptively only |
| M10 | Major | Framework §3 severity | "Critical: actual **or plausible** physical harm" | "Plausible" lets coders rate hypothetical harm as critical. That systematically inflates alarm and emergency incidents compared with others, and severity is already coder-judged | Code actual and potential harm separately. Rate severity on actual consequences only. Pilot inter-coder agreement on severity specifically |
| M11 | Major | Framework §6 | Class 1 requires corroboration "across more than one priority group and/or… independent published evidence" | Published evidence exists mainly for healthcare and transport (charity surveys), so those families are structurally advantaged. This is circular with the memo's hypothesis. There are also no **disconfirmation** criteria: nothing says what evidence would rule a family *out*, so any family can be argued into class 1 | Pre-specify, in words, what pattern would count *against* each class, for each family, before data. Do not let literature corroboration break a tie in favour of a family that interviews do not support |
| M12 | Major | Protocol IQ6; Framework classes 6–8 | IQ6 "where by how an organisation provides information"; class 7 needs "barrier not mainly organisational" | Participants often do not know how information was delivered or why (B2 itself says "if you know"). Cause and fit for technology will rest on analyst inference from participants' attributions. The interviews cannot establish them | Code the cause as "participant-attributed" vs "analyst-inferred". State that classes 6–8 are provisional until observation or work with organisations |
| M13 | Major | Recruitment §1, §2, §3, §5 | "Minimum is coverage: each priority group… **present**"; 9 overlapping groups; total n is an owner decision | "Present" can mean one person. With a small total, "BSL users said X" may rest on one or two people, which is anecdote reported as a group finding. See §8 for exclusion risks | Forbid subgroup claims below a stated minimum, or choose two or three contrasts the study is designed to compare (e.g. BSL vs acquired loss) and recruit for those. Report all others as single cases |
| M14 | Major | Legal §4; Protocol A2 | Consent items listed together: participation, mode, recording, quotations, future contact, withdrawal deadline | ICO: research-participation (ethical) consent is "distinct from consent as a UK GDPR lawful basis… Don't confuse" (VERIFIED). The document does not separate them, so the role each tick plays in law is unclear | Separate ethical participation consent from the UK GDPR basis and from Art. 9 explicit consent (separate from other consents, per the ICO). Use ADVICE on the wording |
| M15 | Major | Legal §3; Framework §2 L0; Protocol D4 | Legal: "third parties as roles only"; Framework L0: "verbatim transcript"; D4 asks about family, friends and colleagues | Verbatim records will contain names and details of third parties. "Roles only" is impossible at L0. D4 actively draws out third-party information (possibly including others' health) | Redact third-party identifiers when making the transcript, before coder 2 sees it. Instruct participants to use roles. Cover third parties in the DPIA |
| M16 | Major | Legal R7, R11 | R7 retention "Open (owner and advice)"; R11 "Recommend doing one" | Art. 13(2)(a) requires the retention period (or criteria) **at the time of collection** (VERIFIED), so R7 cannot be left open. On DPIAs, the ICO says two of the nine WP29 indicators usually mean a DPIA is needed (VERIFIED guidance). "Sensitive data" applies. "Vulnerable data subjects" plausibly applies too, given communication barriers that may limit understanding of the implications (INFERENCE) | Treat a DPIA as **required in practice**. Set retention periods before recruitment |
| M17 | Major | Memo labels; Search log §7 | "**VERIFIED**: Checked against the underlying source document in this session"; founder hours used: 0 | "VERIFIED" here means *the AI matched the figure to the PDF*. It does not mean the evidence is good, or that a human checked it. Headings such as "Verified evidence by area" invite the stronger reading | Rename the label to SOURCE-CHECKED (AI). Have the founder or a reviewer spot-check at least the figures the hypothesis rests on (67%, 71%, 77% and 94%, 79%, 72%) |
| M18 | Major | Revision log §4 | U1–U15 | Several material issues are **not captured**: C1, C3 (the literal "hear" breach), C4, M5, M6, M9, M10, M11, M15, and the HRA status | Add them, or record that the corrections are done |
| M19 | Major | Memo §1 | "organised by the neutral framework (… §1)" | The memo uses areas A–K, which do not map onto P1–P7. K (cognitive load) is a consequence; H (emergencies) is a setting; I (work) is a setting. The framework is cited but not used | Either map A–K to the (revised) framework or remove the claim |

---

## 4. Minor findings

| ID | Document and section | Evidence | Correction |
|---|---|---|---|
| m1 | Search log header | "Authorisation: Phase 0.8 (D1…; D2; D3; **D5**)". The founder **deferred** D5 (interviews) | Mark D5 as "deferred", not authorised |
| m2 | Search log §4 row 21 | Still "about 2022; > 900 respondents" and "Healthwatch FOI (35%…)" without annotation, while row 13 was annotated | Annotate row 21 with pointers to V6 and V7 |
| m3 | Memo §2.1 | Lawrence "OR 1.47 (95% CI 1.31–1.65)", PARTIALLY VERIFIED | A precise figure taken only from an excerpt should be UNVERIFIED |
| m4 | Memo §2 heading | "Verified evidence by area" covers PARTIALLY VERIFIED and UNVERIFIED rows | Rename it "Evidence by area" |
| m5 | Memo §3 Q4 | "**Yes** where information is delivered only by sound… the disadvantage is distinct" | This is true almost by definition and carries no label. Label it INFERENCE |
| m6 | Legal L4 | Cites DUAA s. 67 | The ICO now locates the definition in **UK GDPR Art. 4(2)–(3)** as amended. Cite both |
| m7 | Legal L5 | Art. 30(5) cited for special-category data only | The same exception also falls away where processing is "not occasional" or "likely to result in a risk" (VERIFIED). This adds support; no change of conclusion |
| m8 | Legal, generally | "ICO" throughout | Art. 35(4) text now reads "Commission", substituted 30.9.2026 (SI 2026/386, commenced by SI 2026/1015) (VERIFIED annotation). Whether this changes the regulator's name, the fee regime or the self-assessment should be checked (UNVERIFIED) |
| m9 | Protocol §5 | Expectation memo written post-interview only | Also write a **pre-study** expectation memo, dated and hashed with the framework |
| m10 | Protocol §6 | "Mode is recorded and analysed as a variable" | With a small n, this can only be descriptive. Say so |
| m11 | Framework §4 | "Coder 2 trains on mock transcripts written for training" | Specify who writes them. If written by the founder or the AI, they carry MONIQ's framing. Prefer transcripts written by a neutral party |
| m12 | Framework §5 | "A systematic disagreement on a leading family blocks conclusions" | Define "systematic" (e.g. same direction across several incidents) |
| m13 | Recruitment §3 | Founder's personal network allowed | Add it to the DPIA and the consent materials as a power and confidentiality issue, not only a bias issue |

---

## 5. Evidence claims that are overstated or unsupported

Evidence types used below:

| Code | Type |
|---|---|
| SR | Self-reported experience |
| SP | Stated preference or interest |
| AS | Association |
| AI | Author interpretation |
| HY | MONIQ hypothesis |
| DM | Directly measured |

**Main sources:**

| Source | Type | Sample selection | Size | Coverage | Wording | Validity, recall, non-response | Subgroups | Supports the memo's claim? |
|---|---|---|---|---|---|---|---|---|
| *Clear Signals* (RNID 2026) | SR | RNID panel, newsletter and social media, plus Survation and Norstat; transport users only (past 2 years); non-users excluded | 1,762; BSL 283 | 85% England; about 40% aged 65+; 60% female | "at least some of the time" | Low threshold; recall over 2 years; self-selected panel; no weighting found | "BSL in any capacity" | **Partly.** It shows reported barriers are widespread among users who still travel. It does not show severity, frequency or comparison with other settings. Avoidance (35%) is **underestimated**, because people who avoid transport entirely were excluded |
| *Still Ignored* (England 2025) | SR | Advocacy channels; **restricted to people with communication needs** | 1,114; 341 with unmet needs; 121 sign-language users | England | "At what points, if any, have you experienced…" (ever) | Ever-prevalence; self-selected; consequences are conditional on n = 341 | Sign-language subgroup, with no comparison shown in the memo | **Partly.** It shows barriers exist among people who need accessible communication. The 67% is **not** a rate for deaf people generally |
| RNID Scotland note | SR | RNID channels | 118 | Scotland | Ever | Small; self-selected | — | Weakly. Should not be pooled with the England survey (the memo correctly does not) |
| AIS coalition review | SR | Online; all communication needs | 714 + 196; **Deaf n unknown** | England | — | The authors state significant self-selection | Deaf base not located | A figure with no base cannot be weighed. Keep it as context only |
| Findlater CHI 2019 | SP | US online sample; $50 prize draw | 201 | US | Interest | — | — | Interest ≠ need (the memo correctly reclassifies it) |
| McDonnell 2021; Goodman 2020 | SP | Lab or technology-engaged samples | 15; 16 | US | — | — | — | Preferences only. They do **not** support who/where/addressed as a need (the memo agrees) |
| Huang ASSETS 2023 | DM (accuracy) + SR (utility) | Volunteers | 10 | US | — | 3 weeks | — | Shows technical limits. Says nothing on need |
| Shukla; Lawrence; Pryce; McCormack | AS / AI | Reviews | — | Mostly older adults with acquired loss | — | PARTIALLY VERIFIED | — | Association only; not causal; no claim about which intervention helps |

**Specific overstatements:**

| # | Claim | Problem |
|---|---|---|
| E1 | "BSL users… more **severe**: 94% vs 77%" (Memo §3; Recruitment §1) | Prevalence of *any* barrier at a low bar. The comparison group includes the subgroup. See M1 |
| E2 | "healthcare subgroup tables also show this (VERIFIED)" | No comparison is shown. See M2 |
| E3 | "best-verified, **highest-consequence**" (Memo §6) | No comparison of consequences across areas exists. See M3 |
| E4 | §0 row 10: the hypothesis is "now supported by two separate healthcare surveys plus transport findings" | The waiting-room items measure barriers when *being called* (ever), and the transport items measure *any* barrier. Neither isolates "spoken-only notification" as the cause. That attribution is HY plus INFERENCE |
| E5 | Area K, "Cognitive load… **probably general**" (Memo §1) | The only source is the transport survey. "Probably general" is unsupported |
| E6 | "Consequences are **well documented** for healthcare and transport" (Memo §3 Q3) | They are documented as **self-reported, ever, conditional** percentages from self-selected samples. "Reported" is accurate; "well documented" is not |

**Does inaccessible-information evidence establish a need for a personal product?** **No.** It establishes that an accessibility problem exists for a substantial share of engaged, self-selected respondents. Whether the right response is:

- institutional (provision, staff, displays);
- environmental (loops, Auracast, visual call systems); or
- personal (a device);

is not addressed by any source in the package (INFERENCE).

---

## 6. Internal contradictions

| # | Document A (wording) | Document B (wording) | Issue |
|---|---|---|---|
| X1 | Protocol §2: avoid "hear" | Protocol O-A: "I'd like to **hear** about…" | Direct breach |
| X2 | Framework §1.2: settings "never used as a problem category" | Framework §1.1 P5: sub-codes "healthcare… work and education… public services" | Settings used as problem families |
| X3 | Protocol §2: sweep by "setting… not by problem type" | Protocol C1: "warnings, alarms or emergencies"; "by phone or online" | Problem types and channels in the sweep |
| X4 | Framework §1.3: frequency in the "participant's own bins" | Protocol B2: fixed bins | Incompatible |
| X5 | Framework §1.2 settings (11, including education and independent living) | Protocol C1 settings (10; work and study merged; no independent living) | Category mismatch |
| X6 | Legal §3: "third parties as roles only" | Framework L0: verbatim transcripts; Protocol D4 | Not achievable at L0 |
| X7 | Legal §4 and Protocol A2: "withdrawal deadline" | Art. 7(3) (cited in Legal R5); Legal §3: pseudonymised retention | Unlawful as designed if consent is the basis (C1) |
| X8 | Memo §1: "organised by the neutral framework" | Memo areas A–K | Framework not used (M19) |
| X9 | Search log: "Authorisation… D5" | Founder: D5 deferred | Status misstated (m1) |
| X10 | Framework §6: "no numerical thresholds" | Class 1: "**more than one** priority group" | A threshold in all but name. Acceptable, but say so |
| X11 | Revision log §2: protocol uses a "setting-based sweep instead of a problem-based sweep" | Protocol C1 (X3) | Log overstates the change |

---

## 7. Methodological weaknesses

**Can the interviews answer IQ1–IQ6?**

| IQ | Can it be answered? | Why |
|---|---|---|
| IQ1 (which costs most) | **Partly** | Recall window and F1 scope (M5); frame bias (C3) |
| IQ2 (frequency) | **Weakly** | Vague quantifiers; contradiction X4; small n |
| IQ3 (current solutions) | **Partly** | Only 1–2 incidents; Part E time squeeze (M6) |
| IQ4 (avoidance) | **Yes**, descriptively | D1–D4 are reasonable |
| IQ5 (what exactly was inaccessible) | **Partly** | B3 is leading (M7). Open probes are fine |
| IQ6 (cause) | **Weakly** | Participants' attributions only (M12) |

**Can the interview distinguish the following?**

| Distinction | Assessment |
|---|---|
| Frequent problems | Yes, roughly (exposure bins) |
| Rare but serious problems | **Not reliably** (M5) |
| Already adequately addressed | Partly (D3, E2). Solved problems are under-recalled by design |
| Institutionally caused | Only as the participant's attribution (M12) |
| Addressable by a personal product | **No.** No question bears on it, deliberately, so it falls to analyst inference |
| Technology inappropriate | Partly (class 8). Weak evidence without institutional data |

**Coding risks:**

- Overlapping families (C4).
- Coder anchoring is mitigated well: coder 2 is blinded and codes from source records.
- Subjective severity (M10).
- No disconfirmation criteria (M11).
- No pilot of the codebook itself before freezing (add one).

---

## 8. Recruitment and representation weaknesses

| Group at risk | Risk | Why |
|---|---|---|
| BSL users | **High** | Depends on interpreter budget (unset, U14) and Deaf-led partners (none contacted). The written-English invitation is the default route |
| Deafblind people | **Very high** | "Only where an appropriate method can be provided" with no budget means exclusion in practice |
| Acquired hearing loss | Low risk of exclusion; **high risk of dominating** | Charity panels and lipreading classes |
| Older people living alone | High | The only route is "older-people and community services", which needs gatekeepers who have not been identified. There is no offline route such as libraries, pharmacies, community notices or local press. The NHS route is avoided (HRA requirement UNVERIFIED this round: site unreachable) |
| Non-users of assistive technology | High | Charity channels skew towards engaged users. No dedicated route |
| Rejecters of assistive technology | High | No route at all; identifiable only after recruitment |
| Not in online communities | High | Most channels are online or organisational |
| Not identifying with deaf organisations | **Very high** | Eligibility requires self-description as deaf or having hearing loss. Older people who under-report their hearing loss are excluded by the rule itself |

**Missing groups:**

- Working-age and younger adults (needed for the work and education settings).
- Ethnic-minority and other-spoken-language users.
- Cochlear-implant users.
- Single-sided loss.

**Overall risk of misleading conclusions:**

- The sample will be small and highly selected, and recruited first through the channels that also produced the charity surveys.
- So the interviews are likely to **reproduce the charity-survey picture**: healthcare and transport barriers among engaged users. That would look like independent corroboration of the memo's hypothesis, but would not be independent (INFERENCE).
- The coverage rule ("present") then permits single-person subgroup claims (M13).

**Corrections:**

1. Name two or three contrasts the study is designed for.
2. Add at least one offline, non-organisation route.
3. Budget interpreting before authorising anything.
4. Treat channel overlap with the survey sources as a stated limitation of any "corroboration".

---

## 9. Legal and ethics corrections

| # | Topic | Legal document says | Reviewer's finding | Status |
|---|---|---|---|---|
| LE1 | Art. 6 basis | R2: consent or legitimate interests, open | The ICO's RAS guidance says that **for RAS processing**, consent is "unlikely" to be correct and that commercial organisations "more likely" use legitimate interests. That guidance assumes RAS applies, which is doubtful (C2). Outside RAS, legitimate interests needs the three-part test, and an Art. 9 condition is still required separately | PARTIALLY VERIFIED; **ADVICE** |
| LE2 | Art. 9 condition | R3: explicit consent "most practical"; research route possible | Explicit consent is very probably the **only** practical route (C2). It must be separate from other consents and withdrawable at any time | VERIFIED (law and ICO); application: ADVICE |
| LE3 | Sch. 1 para. 4 | L3: necessary + Art. 84B + public interest | Confirmed. Para. 4(b) substitution confirmed | VERIFIED |
| LE4 | Arts 84B and 84C | Art. 84B content UNVERIFIED | Now read. 84B(1)(a)–(c) and (2). 84C(2): no substantial damage or distress. 84C(3): no measures or decisions about individuals. 84C(4): data-minimisation measures mandatory. Art. 89 omitted from 5.2.2026 | VERIFIED |
| LE5 | Scientific research definition | L4: commercial research can qualify | True. But the ICO's four criteria exclude "only commercial uncertainty", and the objective should "benefit the entire field" | VERIFIED (guidance); application: **ADVICE** |
| LE6 | Research consent vs GDPR consent | Not distinguished | The ICO says they are distinct (M14) | VERIFIED |
| LE7 | Withdrawal | R5: cut-off after anonymisation; "withdrawal deadline" | Art. 7(3) verified. Withdrawal must be possible at any time while data is still personal data (C1) | VERIFIED; design fix needed |
| LE8 | Legitimate interests for special-category data | Not addressed | Legitimate interests is an Art. 6 basis only. It never satisfies Art. 9 | VERIFIED (Art. 9(2) text: "processing is based on Article 6(1) **and**…") |
| LE9 | Minimisation | R6 draft | Mandatory as an 84C(4) safeguard *if* RAS is used, and under Art. 5(1)(c) regardless. Art. 5 text not re-read this round | PARTIALLY VERIFIED |
| LE10 | DPIA | R11: recommend | Likely required in practice (two WP29 indicators). Good practice even with one | PARTIALLY VERIFIED (ICO screening guidance); ADVICE |
| LE11 | Records of processing | L5: required | Confirmed. Art. 30(5) also falls away for "not occasional" processing | VERIFIED |
| LE12 | Fee | L7: £52, probably payable | Not re-checked this round (V17 and V18 earlier). The change to "Commission" in Art. 35(4) from 30.9.2026 suggests a regulator change, so re-check the fee and the registration route | Earlier VERIFIED; current position UNVERIFIED |
| LE13 | Controller and processors | R1, R13 open | Art. 28 text fetched, not analysed in detail. Whether coder 2 and interpreters are processors or separate controllers needs ADVICE. Interpreters also work under professional codes (UNVERIFIED) | UNVERIFIED; ADVICE |
| LE14 | Recording, transcription, international transfers | R8 open | Art. 13(1)(f) refers to the new "Article 45A" transfer regime (VERIFIED reference). The transfer rules for any cloud transcription or translation service are not checked | UNVERIFIED; ADVICE |
| LE15 | Transparency | R4 | Art. 13 verified. It requires the retention period or criteria **at collection** (13(2)(a)) and the right to withdraw consent (13(2)(c)) | VERIFIED |
| LE16 | Ethics review | R15: no legal requirement identified | **HRA unreachable this round.** The ICO lists "approval from an ethics committee" as indicative evidence of scientific method, which bears on the RAS route. An external ethics opinion is therefore both good practice and relevant to the legal route | UNVERIFIED (HRA); ADVICE |

**Overall:** none of the above is legal advice. The decisive questions are R1 (controller), the Art. 6 basis, the Art. 9 explicit-consent design (C1), the DPIA, retention, and processors and transfers. They need a qualified UK data-protection professional before any recruitment, **including the cognitive pre-test**, which also collects personal data.

---

## 10. Strategic implications for MONIQ

No numerical ranking. For each possibility, what the package does and does not show:

| Possibility | What the package shows | What it does not show | Assessment (INFERENCE) |
|---|---|---|---|
| Conversation assistance is strongest | Persistent difficulty in groups and noise, despite hearing care (PARTIALLY VERIFIED reviews) | Unmet need **after** existing aids, remote microphones and phone captioning; why those fail for whom | Plausible but crowded. Existing products are numerous; adoption failure, not absence of products, is the evidenced issue. The specific speaker/direction/addressing features are **not** established |
| Announcements and being called are strongest | The most-surveyed UK area; distinct disadvantage by definition | Frequency, severity compared with other areas, and whether a person-side device is a better fix than institutional provision | Opportunity is plausible, but the **intervention is probably institutional**. A personal device here shifts the burden to the deaf person and competes with visual systems and Auracast |
| Environmental sound awareness is strongest | Interest (SP); technical limits (Huang); no adoption or outcome data | Need, adequacy of existing provision (fire-service alarms; built-in phone features: reviewer knowledge, UNVERIFIED) | Unknown. Possibly already partly served |
| Institutional accessibility is the real problem | Healthcare and transport surveys point here; the staff vs patient gap | Whether institutions would buy or adopt a solution | **The strongest-supported reading of the current evidence.** It would point MONIQ towards organisations as customers, not individual consumers. That is a different business, and nothing in the package tests it |
| Existing products already solve some problems | Not assessed: availability only, no evaluations | — | Must be tested before any build (IQ3) |
| Smart glasses are not the right first product | No document provides **any** evidence for a glasses form factor. The features linked to the glasses concept (who, where, addressed) are not established | — | **The current evidence gives no support for glasses as a first product.** That is not evidence *against* glasses: the question has not been studied |
| The best opportunity has not appeared yet | Education, phone and remote communication, work, justice, banking, and parents with hearing loss were unsearched or thin. The recruitment skews towards the same populations as existing surveys | — | **Live risk.** Interview design (C3, M5) and recruitment (§8) currently make it harder, not easier, for an unexpected opportunity to surface |

**Evidence needed before choosing a first problem and intervention.** These are conditions, not numerical thresholds.

1. **Within-person priority.** Across a sample that includes the contrasts the study is designed for, the problem is reported as among the most consequential, spontaneously and not only when prompted, using a long-recall serious-event probe as well as the recent window.
2. **Failure of existing solutions.** Participants with access to existing solutions still have the problem, for reasons a new intervention could change: performance, availability, compatibility. Reasons such as stigma or institutional refusal would not be changed by a product.
3. **Cause located.** The cause is shown to be person-side or environment-side, using evidence beyond participant attribution: observation, or engagement with the organisations involved.
4. **Behavioural evidence of adoption.** Interest is not enough. This needs a later-phase concept or Wizard-of-Oz test.
5. **Technical feasibility in real conditions** for the specific information gap.
6. **Who pays.** The person, an institution, or a funding scheme. This is UNVERIFIED and not yet researched.
7. **Disconfirming evidence considered.** For each candidate, state what would have ruled it out, and show that this did not occur.

Phase 1 interviews can at best contribute to points 1–2 and partly 3. **No outcome of Phase 1 alone can justify a build decision.**

---

## 11. Required corrections before interviews (including the pre-test)

In priority order:

1. **Legal design (C1, C2, LE1–LE16).**
   - Obtain qualified data-protection advice on: controller, Art. 6 basis, Art. 9 explicit consent, the withdrawal mechanism, the DPIA, retention periods, processors (coder 2, interpreters, transcribers) and transfers.
   - Remove "withdrawal deadline".
   - Decide whether to seek an external ethics opinion.
   - Re-check the regulator and fee position after 30.9.2026.
2. **Opening question (C3).** Remove "hear"; add a broader candidate; extend the pre-test to check which kinds of problem each candidate produces.
3. **Codebook structure (C4, M9, M10).**
   - Use crossed dimensions: gap, channel, setting, attributed cause.
   - Make the frequency approach consistent.
   - Code actual and potential harm separately.
   - Pilot the codebook on neutral mock transcripts before freezing it.
4. **Recall and prioritisation (M5).** Add a long-window serious-event probe; ask F1 across all incidents.
5. **B3 (M7).** Remove "some people tell us"; balance the options or drop the card.
6. **Setting sweep (M8, X5).** Align it with the framework's settings.
7. **Timing (M6).** Split sessions by default for interpreted and text modes; measure timing in the pre-test.
8. **Decision framework (M11, M12).** Add disconfirmation criteria; separate participant-attributed from analyst-inferred cause.
9. **Recruitment (M13, §8).**
   - Name the designed contrasts.
   - Set a minimum for any subgroup claim.
   - Add an offline route.
   - Budget for BSL and deafblind access, or state plainly that those groups are excluded from this round.
10. **Memo corrections (M1–M4, M17, M19, E1–E6, m3–m5).** Correct the wording of the 94% vs 77% comparison; support or downgrade the healthcare subgroup claim; re-word "best-verified, highest-consequence"; add the personal-product caveat; rename the VERIFIED label; resolve the framework mapping.
11. **Log updates (M18, m1, m2).** Add the missing unresolved issues; fix the D5 status; annotate row 21.
12. **Independent human review** of the corrected package by a qualitative methodologist with Deaf-community research experience. Deaf involvement (U13) should be decided **before** the protocol is frozen.

---

## 12. Questions that remain unanswered

1. Does MONIQ's study meet the ICO's scientific-research criteria in any redesign, or is it commercial product discovery (ADVICE)?
2. Who is the controller, and what is the Art. 6 basis?
3. How will withdrawal work alongside verbatim records?
4. Is NHS-route recruitment subject to HRA requirements? (UNVERIFIED: site unreachable this round.)
5. What is the interpreting and access budget, and so which groups can actually be included?
6. What total sample, and which designed contrasts?
7. Who interviews: the founder or someone else? Will Deaf people be co-researchers?
8. Does the opening question under-sample expressive, participation and attitude problems? This needs a pre-test that checks it.
9. Are the healthcare subgroup differences real? Is there a comparison table in *Still Ignored*?
10. Was *Clear Signals* weighted, and how were BSL respondents recruited compared with others?
11. Do existing products (alerting, captioning, sound recognition) already adequately serve some groups? There are no evaluations in the package.
12. Would institutions (NHS bodies, transport operators) adopt or pay for solutions? This is not researched.
13. What about the unsearched areas (education, phone, work, justice, banking, parenting)?
14. Has the regulator's name or the fee regime changed after 30.9.2026?

---

## 13. Final recommendation: should Phase 1 research be authorised?

**No, not yet.**

**Authorise now:**

- Revising the existing documents per §11 (no new phase).
- Obtaining qualified data-protection advice.
- Seeking an independent human methodological review.

**Then, separately, and only once §11 items 1–3 are done and advice is in hand:**

- Authorise the **cognitive pre-test** as a small, bounded step. It also processes personal data, so it needs the same legal basis.
- Decide on the full interviews only after the pre-test results and the reviewer's comments.

**What is sound in the package:**

- the separation of interest from need;
- the restraint about product claims;
- blinded second coding from source records;
- the avoidance and normalisation module;
- the explicit "no product" disclosure.

**Decisive weaknesses:**

- the legal design (C1, C2);
- the opening frame (C3);
- the codebook structure (C4).

Each can be fixed, but they must be fixed before any participant is approached.

*This review was carried out by the same AI system that wrote the documents under review. It is not independent, and it does not replace the human methodological and legal review recommended above.*

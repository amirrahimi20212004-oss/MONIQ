# MONIQ desk scan: decision memo, version 2 (corrected)

| Item | Value |
|---|---|
| Version | 2, 2026-12-06. Supersedes version 1 of the same date. Changes are recorded in §0 and in `MONIQ-REVISION-AND-UNRESOLVED-ISSUES-LOG.md` |
| Search record | `MONIQ-DESK-SCAN-SEARCH-LOG.md` (version 2) |
| Status | Evidence summary for an owner decision. Approves nothing. Not a comprehensive review. |

## Labels

| Label | Meaning |
|---|---|
| **VERIFIED** | Checked against the underlying source document in this session (page given) |
| **PARTIALLY VERIFIED** | Some elements confirmed; others unresolved |
| **UNVERIFIED** | Source not accessed, or evidence insufficient |
| **INFERENCE** | My interpretation |
| **HYPOTHESIS** | A proposition for further investigation |

**How sources were checked.** With the founder's approval, a research environment allowing selected public hosts was created. The sources below were then downloaded and read directly, using `pdftotext` for PDFs and HTML for web pages.

**What could not be checked.** PubMed blocks automated access, so peer-reviewed abstracts reached only through PubMed remain **PARTIALLY VERIFIED** at best: their bibliographic details are confirmed by several listings, but their findings are known only from excerpts.

**Independence.** This verification was carried out by the same AI system that wrote version 1. It is not independent verification.

---

## 0. What changed from version 1

| # | Version 1 said | Correction | Status now |
|---|---|---|---|
| 1 | RNID's transport report was "not yet published" | **Wrong.** *Clear Signals* was published **22 Sept 2026** (page metadata `datePublished`). Its methods and figures are now in §2.3 | VERIFIED |
| 2 | "71% have barriers being called from the waiting room", presented as **the** healthcare figure | That figure comes from the **Scotland** note (n = 118). The **England** survey (n = 1,114) gives **67%**. These are two separate surveys and must not be merged. Neither measures frequency: the question is "At what points, **if any**, **have you** experienced barriers…" (ever) | VERIFIED |
| 3 | "About half of sign-language users don't understand their diagnosis"; "88% say inaccessible communication affects their mental health" | Re-stated with their actual bases and wording (§2.2). The 88% figure is **agreement that a lack of accessible communication makes it harder to maintain good mental health**, among sign-language users (n = 121) | VERIFIED |
| 4 | Misdiagnosis and missed appointments presented as general rates | These are percentages of the **341 respondents whose needs were not met**, not of all respondents: 23% delayed or incorrect diagnosis, 21% missed appointment | VERIFIED |
| 5 | "Only 35% of NHS trusts fully compliant" (Healthwatch FOI) | The source page now returns **HTTP 410 (gone)** | UNVERIFIED |
| 6 | AIS coalition review "about 2022, > 900 respondents" | Survey ran in **late 2021**: 714 patients with communication needs (all kinds, not only Deaf) plus 196 professionals. The authors themselves state significant self-selection bias | VERIFIED |
| 7 | Sound-awareness interest of 73% treated as evidence of need | It measures **interest in an idea**, in a US online sample recruited partly via social media, with a $50 prize draw. That is not evidence of unmet need | VERIFIED (and reclassified) |
| 8 | "Speaker identification useful" | One qualitative study (n = 15) in which participants **wanted** speaker identification in captions. A stated preference, not a measured outcome | VERIFIED (reclassified) |
| 9 | Field study of sound recognition: problems were "probably false alarms" | The authors report utility, **but** say errors from background noise, sound variability and confusion between similar sounds meant tools are "not there yet" for daily use. n = 10, 3 weeks | VERIFIED |
| 10 | The cross-cutting "being called or announced" idea | Kept as a **HYPOTHESIS**. Now supported by two separate healthcare surveys plus transport findings, but still with no frequency or outcome data | HYPOTHESIS |
| 11 | Founder hours | Still 0 used. Spot-checking now requires fewer hours because many figures carry page references | — |

---

## 1. What problems appear in the evidence

The evidence is organised by the neutral framework (see `MONIQ-RESEARCH-CODING-AND-DECISION-FRAMEWORK.md` §1). The order below is not a ranking.

| Problem area | Settings where evidenced | Strongest source type |
|---|---|---|
| A. Following spoken conversation, especially in groups and noise | Social, work, home | Qualitative systematic reviews (PARTIALLY VERIFIED) |
| B. Knowing who is speaking, where speech comes from, whether one is being addressed | Social, meetings, captioned media | Small HCI studies of stated preferences (VERIFIED, weak) |
| C. Being called or receiving spoken information in service settings | Healthcare, transport | Large charity surveys (VERIFIED; self-selected samples) |
| D. Access to real-time and disruption information on public transport | Transport | Large charity survey with qualitative phase (VERIFIED) |
| E. Communicating with professionals and understanding health information | Healthcare | Charity surveys plus staff polling (VERIFIED) |
| F. Contacting services that rely on the telephone | Healthcare, public services | Charity surveys (VERIFIED for GP contact); older survey (UNVERIFIED) |
| G. Non-speech sounds and alarms | Home, independent living | Small HCI studies; service guidance (PARTIALLY VERIFIED) |
| H. Emergency warnings and access to 999 | Emergencies | Scoping review (PARTIALLY VERIFIED); service pages |
| I. Workplace communication and support | Employment | Reviews (PARTIALLY VERIFIED); charity employer survey (UNVERIFIED) |
| J. Attitudes and deaf awareness of others | All settings | Charity surveys (PARTIALLY VERIFIED) |
| K. Cognitive load: being constantly "on alert" | Transport, and probably general | Transport survey (VERIFIED) |

**Education** (post-16) was not searched. It is recorded as a gap, not as an absence of problems.

---

## 2. Verified evidence by area

### 2.1 Conversation (areas A and B)

| Claim | Source | Status | Notes and limitations |
|---|---|---|---|
| Hearing loss affects communication, relationships and psychosocial health; difficulties persist even with hearing care | Pryce et al. 2025, *IJA*, systematic review | PARTIALLY VERIFIED (excerpt only) | The authors' interpretation |
| Hearing loss is associated with loneliness and social isolation in most adjusted studies | Shukla et al. 2020, *Otolaryngol Head Neck Surg* 162(5):622–633 | PARTIALLY VERIFIED | **Association, not causation** |
| Odds ratio for depression 1.47 (95% CI 1.31–1.65) in older adults | Lawrence et al. 2020, *Gerontologist* | PARTIALLY VERIFIED | Meta-analysis; association |
| Insufficient benefit is the main reason for hearing-aid non-use | McCormack & Fortnum 2013, *IJA* 52:360–368 (scoping, 10 articles) | PARTIALLY VERIFIED | Older evidence |
| Remote microphones improve speech intelligibility; real-world use is low (< 10% in one severe-loss sample) | Frontiers 2024 systematic review; clinical-trial protocol | Intelligibility: PARTIALLY VERIFIED. **Use rate: UNVERIFIED** (the source is a trial protocol) | Some evidence is linked to manufacturers |
| Captions in spontaneous small groups are limited by lag and conversation dynamics. Participants **wanted** speaker identification, speech rate and volume cues | [McDonnell et al. 2021](https://arxiv.org/pdf/2109.10412), n = 15 interviews | VERIFIED | A **preference** in a small, technology-engaged sample. It does not show that the absence of speaker identity is a primary barrier |
| "Voices directed at you" and urgent alerts were of highest **interest**. 73% (N = 147 of 201) "very" or "extremely" interested in sound awareness | [Findlater et al. CHI 2019](https://makeabilitylab.cs.washington.edu/media/publications/Findlater_DeafAndHardOfHearingIndividualsPreferencesForWearableAndMobileSoundAwarenessTechnologies_CHI2019.pdf) | VERIFIED | US online survey; recruited via DHH organisations, social media and word of mouth; $50 prize draw. **Interest is not need** |
| Name calls were among the sounds participants wanted support for | [Goodman et al. CHI 2020](https://soundability.eecs.umich.edu/img/portfolio/Goodman_SoundWatch_CHI2020.pdf), n = 16, laboratory study | VERIFIED | Stated desire; laboratory setting |

**Distinguishing the kinds of evidence (INFERENCE):**

| Kind | Evidence |
|---|---|
| **Technical limitation** | Caption lag, ASR errors in noise, sound-recognition errors: evidenced |
| **Adoption barrier** | Hearing-aid non-use (benefit, comfort); low remote-microphone use: partly evidenced |
| **Usability problem** | Attention split between captions and faces: reported in HCI work |
| **Genuine unmet need** | Persistent difficulty in groups and noise despite hearing care: reasonably evidenced. Specifically for *who is speaking*, *direction* or *being addressed*: **not established**, only preferences in small samples |

### 2.2 Healthcare (areas C, E, F)

Three **separate** studies. Do not combine them.

| Study | Method (VERIFIED) | Key findings (VERIFIED, with page) | Limitations |
|---|---|---|---|
| **RNID & SignHealth, *Still Ignored* (England), 2025** [PDF](https://developer.rnid.org.uk/wp-content/uploads/2025/06/Still-ignored-the-fight-for-accessible-healthcare-2025.pdf) | Online patient survey, **n = 1,114** deaf people or people with hearing loss **who have accessible information or communication needs**, 13 Nov to 26 Dec 2024. Recruited via RNID panel, campaigns network, newsletter and social media, and SignHealth networks. English plus BSL video. **Separately:** polling of **404 patient-facing NHS staff**, 9–20 Dec 2024 | Barriers "when being called for an appointment from the waiting room": **67%** (p. 12, Fig. 10, n = 1,114). Among the **341 whose needs were not met**: gave up trying to make an appointment 47%; did not get follow-up care 44%; did not understand diagnosis 33%; delayed or incorrect diagnosis 23%; missed appointment 21% (p. 21, Fig. 19). Sign-language users (n = 121): 50% do not leave appointments feeling they fully understood (p. 21). 88% agree that lack of accessible communication makes it harder to maintain good mental health (p. 27). Staff: 32% unaware of the AIS (n = 404) | Self-selected; advocacy organisations; restricted to people **with** communication needs; "ever" questions, **no frequency**; outcomes self-reported |
| **RNID Scotland research note, 2025** [PDF](https://developer.rnid.org.uk/wp-content/uploads/2025/04/Healthcare-Survey-Research-Note-Scotland.pdf) | Online survey, **n = 118**, 13 Nov 2024 to 20 Jan 2025, RNID channels | Waiting room **71%**; booking 46%; reception check-in 35%; discussing symptoms 32%; only 9% no barriers (p. 7, Table 5). 5% need a communication-support professional (Table 1) | Small sample; self-selected |
| **Coalition review of the NHS Accessible Information Standard (AIS)** (SignHealth et al.), Feb 2022 [PDF](https://signhealth.org.uk/wp-content/uploads/2022/02/Review-of-the-NHS-Accessible-Information-Standard-FINAL.pdf) | Anonymous online survey, late 2021: **714 people with communication needs** (Deaf, blind, learning disability and others) and **196 professionals**. English plus BSL | 67% of Deaf people reported no accessible method of contacting their GP (p. 11). The Deaf sub-sample size was **not located** | The authors acknowledge **significant sampling bias (self-selection)** and the exclusion of people who do not use the internet (pp. 4, 26) |

**Patient versus staff evidence (VERIFIED, *Still Ignored*).** Most staff who say they know the AIS can describe it, and 85% of staff say they know how to meet patients' needs. Patients report frequent barriers. The report itself highlights this discrepancy. **Staff self-report is not evidence of practice** (INFERENCE).

**Unresolved (UNVERIFIED):** the Healthwatch FOI figure on trust compliance (page gone, HTTP 410); BSL Advisory Board *Locked Out* figures (gov.uk was not fetched in this round).

### 2.3 Transport (area D): RNID *Clear Signals*, 22 Sept 2026

[Report PDF](https://rnid.org.uk/wp-content/uploads/2020/05/Clear-Signals-Final.pdf) and [technical appendix](https://rnid.org.uk/wp-content/uploads/2026/09/clear-signals-technical-appendices-final.pdf). The main PDF is hosted under a `2020/05` upload path, but its PDF metadata dates creation to 16 Sept 2026, and the landing page is dated 22 Sept 2026.

| Element | Detail | Status |
|---|---|---|
| Design | Mixed methods in three stages. **Rapid evidence review**: more than 2,000 records screened → 21 academic papers and 19 grey-literature items; no UK study focused solely on deaf people and transport. **Qualitative phase**, Oct 2025 to Jan 2026: **86 people** (25 BSL users), 33 interviews and 16 small focus groups, mostly online. **Survey**, 16 Mar to 13 Apr 2026: final **n = 1,762**, including **283 BSL users** | VERIFIED (appendix pp. 3–5) |
| Recruitment | RNID research panel, newsletter, social media, contacts and organisations, **plus polling agencies Survation and Norstat**. The qualitative phase also used a recruitment agency to improve representation of the devolved nations and ethnic groups | VERIFIED |
| Inclusion | Only people who used public transport in the **past two years**. 117 non-users and 34 carer responses were excluded | VERIFIED (appendix p. 7) |
| BSL definition | "BSL in any capacity", not only main language | VERIFIED |
| Sample characteristics | Age 65+ about 40%; 60% female; 38% retired; 85% England; 25% have mobility difficulty, 22% a mental-health condition | VERIFIED (appendix pp. 6–7) |
| Representativeness | The report states the findings are "not representative of those who do not use public transport" (p. 6). **No statement about weighting was found** | VERIFIED (statement); weighting UNVERIFIED |
| 77% "experience barriers when using public transport (**at least some of the time**)". BSL users: 94% | p. 7. The **"significant and systemic"** wording is RNID's framing; the measure is "at least some of the time" | VERIFIED |
| 72% say the way travel information is provided creates barriers; of these, 89% say it affects confidence | p. 3 | VERIFIED |
| 62% rely on asking staff when information is inaccessible; **6%** say staff are always available | p. 11 | VERIFIED |
| 66% say the physical environment (noise, lighting, overcrowding) creates barriers | p. 12 | VERIFIED |
| 79% often or always feel the need to stay "on alert" to avoid missing their stop or an announcement | p. 25 (base n = 1,762; BSL n = 283) | VERIFIED |
| 41% often or always feel their independence is limited | p. 26 | VERIFIED |
| 35% (48% of BSL users) "report avoiding travelling by public transport whenever possible" | p. 28 text. The nearby chart label reads "I avoid certain routes or services" | **PARTIALLY VERIFIED** (text and label differ) |
| An Auracast trial (separate component) | 10 one-to-one interviews plus focus groups | VERIFIED (appendix); small |

**What it measures:** prevalence of reported barriers, consequences and attitudes among recent users. **What it does not measure:** frequency per journey, outcomes (missed trains as counts), non-users' reasons in detail, or the effectiveness of solutions (INFERENCE).

### 2.4 Environmental sounds and alarms (area G)

| Claim | Source | Status |
|---|---|---|
| Field study of smartwatch sound recognition: utility for awareness, but errors (background noise, sound variability, similar-sounding sounds) meant it was "not there yet". Model accuracy in testing about 80–84% for the three classifiers compared | [Huang et al. ASSETS 2023](https://soundability.eecs.umich.edu/img/portfolio/Huang_MobileSoundRecog_ASSETS2023.pdf), n = 10, 3 weeks, US | VERIFIED |
| About half miss a sound of interest daily | Bragg et al. 2016 (via secondary summary) | UNVERIFIED (original not opened) |
| BS 5446-3:2015 sets requirements for alarms for deaf people; fire and rescue services provide vibrating-pad and strobe alarms, varying by area | RNID and NDCS pages | PARTIALLY VERIFIED (excerpts; pages not fetched) |
| "One in five of the Scottish population… may not be woken" by a conventional alarm | gov.scot guidance | UNVERIFIED (fetch failed) |
| Evidence that alerting systems reduce harm, or data on their adoption | — | **Not found.** A product existing is **not** evidence that it solves the problem |

### 2.5 Other areas (PARTIALLY VERIFIED or UNVERIFIED)

| Area | Evidence | Status |
|---|---|---|
| Emergencies | Maguire et al. 2025 scoping study (48 articles): warnings, response and preparedness are barriers | PARTIALLY VERIFIED |
| Emergency contact services | emergencySMS requires pre-registration; Relay UK; 999 BSL | Service pages only; **no usage or outcome data found** |
| Telephone | "Only 1 in 20 can complete tasks over the phone" (BT/UKCoD 2019) | UNVERIFIED |
| Work | Shan et al. 2020 systematic review: association with employment | PARTIALLY VERIFIED |
| Work | RNID employer survey | UNVERIFIED |
| Attitudes | RNID 2024 survey: 48% negative attitudes from colleagues | PARTIALLY VERIFIED |
| Population | RNID "18 million" (incl. tinnitus, mild and one-sided loss; estimate); Sense 450,000 deafblind (modelled) | PARTIALLY VERIFIED |
| Population | BSL user numbers | Inconsistent; UNVERIFIED |

---

## 3. Answers to the ten required questions

1. **Problems in the evidence.** §1 (areas A–K).
2. **Who experiences them.**
   - Conversation problems are evidenced mainly in older adults with acquired loss.
   - Service and transport barriers are evidenced across groups and are consistently **more severe for BSL users**: 94% vs 77% in transport (VERIFIED); the healthcare subgroup tables also show this (VERIFIED).
   - Evidence is thin for deafblind people, people who use no technology and people who are not online.
3. **Consequences and frequency.** Consequences are well documented for healthcare and transport (§2.2–2.3). **Frequency is almost never measured**: most items are "ever" or "at least some of the time" (INFERENCE from question wording; VERIFIED wording).
4. **Distinct or disproportionate disadvantage.**
   - **Yes** where information is delivered only by sound (waiting-room calls, announcements, phone-only contact): the disadvantage is distinct.
   - **Partly** for noise and crowded environments: these affect everyone, but the consequences are amplified (INFERENCE).
   - **Disproportionate** for BSL users (VERIFIED subgroup differences).
5. **Existing solutions and limitations.** §4.
6. **Evidence strength.** The main UK quantitative sources are **large but self-selected**, run by advocacy organisations, without stated weighting. They are good for showing that problems exist and are widespread among engaged users. They are weak for population prevalence, frequency or severity distribution. The HCI evidence is small and technology-engaged.
7. **Missing evidence.** §5.
8. **Are targeted interviews justified?** **Yes.** Mainly to obtain within-person comparison across settings, frequency and the reasons existing solutions are not used. The protocol is drafted; nothing is authorised.
9. **What interviews must answer.** See `MONIQ-INTERVIEW-PROTOCOL-DRAFT.md` §1.
10. **The MONIQ vision.** §6.

## 4. Existing solutions (product existing ≠ problem solved)

| Problem | Solutions | Target users | What is demonstrated | Evidenced limitations | Unresolved? |
|---|---|---|---|---|---|
| Groups and noise | Hearing aids and cochlear implants; remote microphones; captions | Device users; caption readers | Intelligibility gains (remote microphones, laboratory) | Non-use for lack of benefit; caption lag; dynamics of small groups | Partly (PARTIALLY VERIFIED) |
| Waiting-room calls | Visual call screens; staff practice; AIS flags | Patients | **No evaluation found** | 67% / 71% report barriers (VERIFIED) | Yes, by report |
| Transport information | Visual displays; staff; apps; Auracast | Travellers | Auracast trial positive in a small sample | Staff "always available" 6%; screens limited (VERIFIED) | Yes, by report |
| Health communication | Interpreters; AIS; text contact | Patients with needs | — | Poor implementation (VERIFIED in surveys) | Yes |
| Alarms | BS 5446-3 systems; apps | Deaf households | Field utility of apps (n = 10) | App errors; no adoption or outcome data | **UNKNOWN** |
| Emergency contact | emergencySMS; Relay UK; 999 BSL | DHH; BSL users | — | Registration needed; slower (service guidance) | **UNKNOWN** |

## 5. Missing evidence

1. **Within-person comparison** across settings: which problems cost the same people most.
2. **Frequency** (per week or per journey) of specific situations.
3. **Why solutions go unused**: price, awareness, stigma, compatibility, reliability.
4. Whether **who is speaking, where from, and whether it is addressed to me** are real bottlenecks outside technology-engaged samples.
5. **Outcomes and adoption** for alerting systems and emergency contact routes.
6. **Education** (not searched); deafblind people; people who are not online; non-users of transport.

## 6. Recommendation on the MONIQ vision

**Reconsider the framing; do not narrow to a product** (INFERENCE).

- The best-verified, highest-consequence evidence concerns **information delivered only by sound in services and transport**. The disadvantage there is **distinct** and **worse for BSL users**. Much of it is **institutional failure**, where non-technical fixes (staff practice, visual systems, interpreters, Auracast) compete with any personal device.
- **Conversation** remains a real, partly unresolved problem. The specific features MONIQ began with (speaker identity, direction, addressing) are **not established as needs**.
- **Alarms and sounds:** need is plausible, adequacy of existing provision unknown.
- **HYPOTHESIS for interviews:** *spoken-only notification in shared spaces* (being called, announcements, platform changes) is a recurring, distinct and consequential problem. Not a build recommendation.

**This memo does not establish demand, willingness to pay, product-market fit or commercial viability.**

# MONIQ desk scan: search plan, pilot and search log (version 2)

> **Version 2, 2026-12-06.** Sections 1–6 are kept from version 1 unchanged, as the record of the original excerpt-based scan, with two exceptions:
> - Row 13 is annotated, because the transport report was in fact published.
> - §1's statement that "full-text hosts were unreachable" applies to version 1 only.
>
> **§7 is new:** a primary-source verification log carried out after a research network environment was approved.

| Item | Value |
|---|---|
| Authorisation | Phase 0.8 (D1 with a 20 founder-hour ceiling; D2; D3; D5); verification round authorised 2026-12-06 |
| Date of searches | 2026-12-06 |
| Searcher | AI assistant (D2) |
| Founder hours used so far | 0. Founder review and spot-check still to do (estimate in the memo) |
| Companion document | `MONIQ-DESK-SCAN-DECISION-MEMO.md` |

## 1. Method constraints (read first)

**Tool.** One web-search tool. It returns about 10 links per query, plus a short summary written by the search tool from page excerpts.

**No full texts were read.** Full-text hosts were unreachable from this environment (FACT, connection test 2026-12-06: legislation.gov.uk, ico.org.uk, pubmed.ncbi.nlm.nih.gov, equator-network.org). So every finding is **excerpt-level**. Figures and quotations are **UNVERIFIED against the full source** until someone opens it.

**Search-summary errors.** The tool's summaries can mis-attribute or garble. Where a summary itself flagged a problem (garbled sentence, date discrepancy), this log records it.

**What this is not.** A bounded scan, not a systematic or scoping review. It used no database-level searching, no result-volume counts, no dual screening and no quality appraisal. It **cannot claim comprehensive coverage**.

**Bias.** Publication counts per area reflect research attention, not importance.

## 2. Search plan

**Frame (D3).** Top-level neutral areas, with the six owner areas kept as sub-codes. New areas may emerge.

| Top-level area | Sub-codes (owner's six, plus emergent) |
|---|---|
| T1 Speech and conversation | Group conversation and comprehension; who is speaking and where; being addressed |
| T2 Non-speech sounds and events | Environmental sounds and alerts |
| T3 Information in environments and services | Missing important information in everyday environments, plus emergent: healthcare, phone-only services, transport, emergencies, work |
| T4 Wellbeing, effort and social consequences | Emergent: fatigue, isolation, mental health, cognition |
| T5 Other | Emergent: attitudes and stigma; childhood family communication; population gaps |

**Source priority.** Systematic and scoping reviews first, then large surveys, government and established charity research, then primary studies only where reviews were not found.

**Equal attention.** At least one review-level query per top-level area, plus domain-free queries. T3 received more queries **because sub-areas kept emerging from domain-free results**, not because they were assumed important. That imbalance is recorded here.

## 3. Pilot (queries 1–5)

**Purpose.** To estimate volume, duplication, relevance and effort.

| Measure | Observation |
|---|---|
| Result volume | **Cannot be measured** with this tool: it shows about 10 links per query, not database totals. A database-level estimate needs PubMed or Scholar access, which was unavailable. |
| Duplication | Present but low. Example: PMC5638151 appeared in queries 1 and 4; the same HCI lab papers recurred across sound-awareness queries. |
| Relevance | High in the top 10 for review-level queries (most results on-topic). Lower for "existing solutions" queries, which return service pages rather than evaluations. |
| Effort | About 10 links plus a summary per query. Synthesis takes most of the effort. |
| Important gaps exposed by the pilot | No query returned **cross-domain comparisons** (which problems matter most to the same people). Solution queries returned availability information, not effectiveness. |

**Decision after the pilot.** Continue with targeted queries per area and stop at about 25 queries (bounded). Database-level screening is not feasible in this environment.

## 4. Search log

Date for all rows: 2026-12-06.

| # | Query (as run) | Area | Key items retained | Excluded or noted |
|---|---|---|---|---|
| 1 | systematic review everyday challenges adults with hearing loss deaf lived experience barriers daily life | Domain-free | Pryce et al. 2025 (IJA) review of lived experience; Hughes et al. 2022 (PLOS One) meta-synthesis on listening; Henderson et al. 2024 (QoL Res) qualitative SR; BMJ Open 2016 protocol (everyday impact domains) | Southampton thesis (not peer-reviewed; noted only); South African hearing-aid study (non-UK; context) |
| 2 | scoping review deaf and hard of hearing adults access to information emergencies public announcements | T3 | Maguire, Boisvert & Villeneuve 2025, IJDRS scoping study (48 articles, 2005–2024, OECD) | 2013 preparedness-materials study (older; context) |
| 3 | deaf hard of hearing environmental sound awareness needs survey Findlater Bragg Jain… | T2 | Findlater et al. CHI 2019 (n = 201); Bragg et al. (n = 87); Jain et al. CHI 2019 (home) | Yeung et al. (n = 38; noted) |
| 4 | hearing loss group conversation difficulty prevalence social isolation listening effort fatigue review | T1 / T4 | Motala et al. 2024 (isolation framework); 2025 JSLHR qualitative study; fatigue review (PMC8315207) | Consumer pages (HearingTracker, Mayo forum) excluded |
| 5 | RNID research report people with hearing loss experiences survey barriers healthcare work 2023 2024 | T3 / T5 | RNID/SignHealth *Still Ignored* 2025 (n = 1,114, England); RNID Scotland note (n = 118); RNID audiology 2024 (n = 1,204); RNID *It Does Matter* 2024 (n = 5,383 + 2,768 public); RNID Employer Insights 2023; Subtitle It! 2023 | Employer Insights PDF URL carries a 2026 path; publication date unverified |
| 6 | systematic review health care access communication barriers deaf sign language users Kuenburg… | T3 | Kuenburg et al. 2016 (non-systematic review, JDSDE 21(1)); Morisod et al. 2022 SR of interventions; Pratte et al. 2026 scoping review of reviews (PMC12833614) | — |
| 7 | systematic review employment workplace experiences adults with hearing loss barriers accommodations | T3 | Shan et al. 2020 SR (25 studies; hearing loss and employment); 2026 scoping review (J Occup Rehabil); Punch 2016 integrative review | 2025 MA thesis (not peer-reviewed) |
| 8 | deaf people fire risk smoke alarms UK fire and rescue service vibrating alarm provision evidence | T2 | gov.scot alarm-standard guidance; RNID smoke-alarm page (BS 5446-3:2015); NDCS page on Fire and Rescue Service (FRS) provision | **No outcome data found** |
| 9 | "dinner table syndrome" deaf family conversation exclusion incidental learning study | T5 | Hall et al. 2018 PLOS One (n = 211, Rochester); Meek 2020 (qualitative) | PBS and blog background |
| 10 | WHO World Report on Hearing 2021 key findings prevalence… | Context | WHO WRH 2021 executive summary and news release | NIH summary figures noted |
| 11 | automatic speech recognition captions deaf hard of hearing users group conversation speaker identification limitations study | T1 | McDonnell et al. 2021 (small-group captioning); McDonnell et al. CHI 2023; Glasser et al. (arXiv 1909.01176); Rochester caption readability | EvolveCaptions 2025 preprint (noted) |
| 12 | hearing aid non-use reasons systematic review background noise benefit adults McCormack Fortnum | T1 / solutions | McCormack & Fortnum 2013 (IJA, scoping, 10 articles); 2023 SR/MA (J Clin Med, pooled use 0.623) | — |
| 13 | deaf hard of hearing public transport announcements accessibility survey UK trains disruption information | T3 | RNID public transport project (2025–26; ~~report not yet published~~ **ERROR: *Clear Signals* published 22 Sept 2026, see §7 V1–V2**); RNID Auracast station trial 2026; DfT disabled rail passengers research | RNIB item (vision; excluded) |
| 14 | hearing loss loneliness depression meta-analysis adults Shukla 2020 social isolation | T4 | Shukla et al. 2020 SR (OHNS 162(5)); Lawrence et al. 2020 MA (*Gerontologist*; OR 1.47) | — |
| 15 | RNID prevalence UK "18 million" OR "12 million"… BSL users number | Context | RNID prevalence pages (18 million incl. tinnitus; method note); BSL estimate (garbled in the excerpt) | — |
| 16 | SignHealth "Sick Of It" report deaf BSL users health outcomes UK findings | T3 | SignHealth *Sick Of It* 2014 (themes only); *Locked Out* 2025 (BSL Advisory Board, gov.uk) | Figures not attributable to a specific report: marked UNVERIFIED |
| 17 | deaf people telephone access video relay service text relay barriers survey phone-only services UK | T3 | BT/UKCoD 2019 survey via Hearing Link news ("1 in 20"); Ofcom 2006 relay report; BSL Advisory Board VRS recommendation | Sheffield Hallam police study (noted, not summarised) |
| 18 | Lancet Commission 2024 dementia hearing loss… | T4 | Livingston et al. 2024 (*Lancet* 404:572–628) via secondary summaries; ACHIEVE caveat | PAF data source ambiguous in the summaries |
| 19 | mobile sound recognition field study deaf users Huang ASSETS 2023… | T2 / solutions | Huang et al. ASSETS 2023 (n = 10, 3 weeks); Do et al. ASSETS 2023 (AdaptiveSound) | Results details **not** in the excerpts |
| 20 | hearing loop availability shops venues UK audit induction loop not working survey | Solutions | Healthwatch Southampton 2017 (295 shops; 13% looped); RNID Romford survey | National 2011 figure via blog: low weight |
| 21 | NHS Accessible Information Standard compliance deaf patients review 2024 implementation gaps | T3 | SignHealth coalition AIS review (about 2022; > 900 respondents); Healthwatch FOI (35% of trusts fully compliant) | No 2024 review found |
| 22 | deaf hard of hearing being called by name getting attention awareness of being addressed study need wearable | T1 | Goodman et al. CHI 2020 (SoundWatch); Jain et al. CHI 2015 (GlassEar); Findlater 2019 | **No study focused on being addressed** |
| 23 | remote microphone systems adults hearing aids benefit noise evidence review real-world use | Solutions | Frontiers 2024 SR (alternative listening devices); remote-microphone candidacy protocol (low use, < 10% in severe loss); Hawkins-type 2004 field study | Manufacturer-linked overviews flagged |
| 24 | deaf people contacting 999 emergency services UK emergencySMS 999 BSL usage evidence barriers | T3 / solutions | Service pages (emergencySMS registration; Relay UK 18000; 999 BSL via Ofcom) | **No independent usage or barrier data found** |
| 25 | Henderson 2024 qualitative systematic review impact of hearing conditions on quality of life… | T4 | Henderson et al. 2024 details (DOI 10.1007/s11136-024-03851-5) | Issue and page numbers disagree between listings |
| 26 | deafblind dual sensory loss adults UK prevalence Sense research access to information everyday barriers | T5 | Sense statistics (450,000 modelled, 2022); 2022 prevalence review; Oxford/Sense technology report | No UK survey of information-access barriers found |

## 5. Inclusion rules applied

- **Included:** reviews; surveys with a stated n; government or established charity reports; peer-reviewed primary studies where no review was found.
- **Excluded:** consumer health pages, manufacturer marketing, forums, product pages (except to establish that a service exists).
- **Noted, low weight:** theses, preprints and secondary blogs.

## 6. Limitations of this log

- Queries were in English, with a UK focus for grey literature.
- The searcher's choice of query terms shapes what was found.
- Areas searched later (T3) benefited from leads found earlier.
- No search was run for some plausible areas: education (post-16), the justice and police system beyond one lead, banking and retail service counters, driving, or the experience of parents with hearing loss caring for children. These are recorded as **unsearched, not absent**.

---

## 7. Primary-source verification log (version 2, 2026-12-06)

### Method

- **Network:** a personal environment, "MONIQ research (public sources)", was created with the founder's approval. It allows 20 named public hosts.
- **Retrieval:** files were downloaded with `curl` into the scratchpad (`src/`, not shared) and read with `pdftotext` or by stripping HTML.
- **Checks:** page numbers come from per-page text extraction.
- **Not done:** no account was created and no paid access was used.

**Independence.** The verification was carried out by the same AI system that wrote the earlier documents. It is not independent.

### Verification log

| ID | Source (URL) | Accessed | Result | What was checked | Status |
|---|---|---|---|---|---|
| V1 | RNID *Clear Signals* landing page, https://rnid.org.uk/what-we-do/policy-and-influencing/clear-signals-improving-transport-accessibility/ | 2026-12-06 | HTTP 200 | `datePublished` 2026-09-22; headline figures; links to the PDFs | VERIFIED |
| V2 | *Clear Signals* report, https://rnid.org.uk/wp-content/uploads/2020/05/Clear-Signals-Final.pdf (37 pp; PDF created 16 Sept 2026) | 2026-12-06 | 200 | Figures on pp. 3, 6, 7, 11, 12, 25, 26, 28 | VERIFIED; the p. 28 text and chart label differ (avoidance) |
| V3 | *Clear Signals* technical appendix, https://rnid.org.uk/wp-content/uploads/2026/09/clear-signals-technical-appendices-final.pdf | 2026-12-06 | 200 | Design; dates; n = 86 and n = 1,762; recruitment (including Survation and Norstat); exclusions (117 non-users, 34 carers); demographics. Searched for "weight": nothing found | VERIFIED |
| V4 | RNID & SignHealth *Still Ignored* 2025, https://developer.rnid.org.uk/wp-content/uploads/2025/06/Still-ignored-the-fight-for-accessible-healthcare-2025.pdf (37 pp) | 2026-12-06 | 200 | Method (n = 1,114 patients; 404 staff; dates); 67% waiting room (p. 12); consequences with n = 341 base (p. 21); sign-language subgroup (p. 21); 88% mental-health agreement (p. 27) | VERIFIED |
| V5 | RNID Scotland research note, https://developer.rnid.org.uk/wp-content/uploads/2025/04/Healthcare-Survey-Research-Note-Scotland.pdf (20 pp) | 2026-12-06 | 200 | n = 118; dates; question wording; 71% (p. 7, Table 5) | VERIFIED |
| V6 | SignHealth coalition AIS review, https://signhealth.org.uk/wp-content/uploads/2022/02/Review-of-the-NHS-Accessible-Information-Standard-FINAL.pdf (27 pp) | 2026-12-06 | 200 | 714 patients and 196 professionals; late 2021; self-selection statement; 67% of Deaf people with no accessible GP contact (p. 11). The Deaf sub-sample n was **not located** | VERIFIED / partial |
| V7 | Healthwatch news, 23 Feb 2022 (FOI compliance) | 2026-12-06 | **410 Gone** | — | UNVERIFIED |
| V8 | Findlater et al. CHI 2019 PDF (makeabilitylab) | 2026-12-06 | 200 | n = 201; recruitment; $50 draw; 73% (N = 147) interested | VERIFIED |
| V9 | Huang et al. ASSETS 2023 PDF (soundability) | 2026-12-06 | 200 | n = 10, 3 weeks; "not there yet"; accuracy 80–84% | VERIFIED |
| V10 | McDonnell et al. 2021, arXiv 2109.10412 | 2026-12-06 | 200 | n = 15; desire for speaker identification | VERIFIED |
| V11 | Goodman et al. CHI 2020 PDF | 2026-12-06 | 200 | n = 16 laboratory study; name calls among desired sounds | VERIFIED |
| V12 | PubMed records 32151193 (Shukla), 30835787 (Lawrence), 23651462 (McCormack) | 2026-12-06 | 203 bot-check page | — | PARTIALLY VERIFIED (bibliographic details only, via excerpts) |
| V13 | DPA 2018 Sch. 1 para. 4, legislation.gov.uk | 2026-12-06 | 200 | Research condition: necessary + Art. 84B + **public interest** | VERIFIED |
| V14 | DUAA 2025 s. 67, legislation.gov.uk | 2026-12-06 | 200 | Definition text; in force 5.2.2026 by SI 2026/82 reg. 2(a) | VERIFIED |
| V15 | UK GDPR Arts 4(15), 9, 30, 35, legislation.gov.uk | 2026-12-06 | 200 | Health-data definition; 9(2)(a) and (j); Art. 30(5) exception does not apply where special-category data is processed; Art. 35(1) | VERIFIED |
| V16 | UK GDPR Art. 84B, legislation.gov.uk | 2026-12-06 | 200 | Article text did not extract | UNVERIFIED (content) |
| V17 | ICO fee pages (fee; exemptions) | 2026-12-06 | 200 | Tiers £52, £78, £3,763; tier 1 criteria; exemption purposes including non-automated processing | VERIFIED |
| V18 | SI 2018/480 regs. 2–3 and Schedule, legislation.gov.uk | 2026-12-06 | 200 | Exempt processing; £52 substituted 17.2.2025 by SI 2025/63 | VERIFIED |
| V19 | gov.scot fire-alarm standard page | 2026-12-06 | fetch failed (000) | — | UNVERIFIED |
| V20 | ICO research provisions guidance and DPIA guidance | — | **not fetched** this round | — | UNVERIFIED |

### Search-summary errors found during verification

These show why excerpt-level evidence was unsafe.

- The transport report was described as unpublished.
- "71%" was presented without saying it came from the Scotland sample.
- The diagnosis and missed-appointment percentages were presented without their n = 341 base.
- The 88% figure was paraphrased as "affects their mental health".
- The search summary's "35% avoid using public transport whenever possible" **does** match the p. 28 text. The chart label differs.

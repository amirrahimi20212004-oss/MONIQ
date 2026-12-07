# MONIQ: independent strategic reassessment

| | |
|---|---|
| Date | 2026-12-03 |
| Role taken | Adversarial reviewer acting as founding CTO, product architect, AI researcher and sceptical investor |
| Scope | Re-examines the three MONIQ Phase 0 documents, the product thesis, competitors, architecture, MONIQ Hearing, hardware, safety and regulation, commercial reality and the roadmap |
| Method | Read-only. The previous documents were read in full. Repository facts come from the Phase 0 runs of 2026-12-03, and a fresh web search was done for this review. Nothing was installed, built, committed, purchased or run against users. Second Sight was not modified |
| Previous documents | All three are accessible and **not modified**, in the same folder: `MONIQ-PHASE0-SECOND-SIGHT-AUDIT.md`, `MONIQ-INTEGRATION-ARCHITECTURE.md`, `MONIQ-HEARING-INTEGRATION-RESEARCH.md` |
| Important caveat | The previous documents were written by the same assistant that wrote this one. This is a **self-review**, not an independent one. It is adversarial in intent, but it is not a substitute for review by a deaf or hard-of-hearing user panel, an audiologist, a regulatory specialist or an outside investor |

**Evidence classes used in this report**

| Class | Meaning |
|---|---|
| **A** | Verified fact: checked directly in this work |
| **B** | Supported by cited evidence |
| **C** | Engineering hypothesis: plausible, not tested |
| **D** | Untested product assumption |
| **E** | Unresolved technical risk |
| **F** | Incorrect or incomplete |

External claims carry a link. Anything without a link is my own reasoning and is labelled as such.

---

## 0. Executive summary

1. **The previous work answered the wrong question first.** It asked what MONIQ could reuse from Second Sight and how to structure the code. It should have asked which problem deaf and hard-of-hearing people would pay to have solved, and why MONIQ would win. The answer to the reuse question is "almost nothing that matters". Second Sight's COCO object detector does not address MONIQ's core need, which is to know **who is speaking, where they are and what they said**.
2. **Plain live captions on glasses are already a commodity.** XRAI, Hearview, Even Realities, Captify, TranscribeGlass, RayNeo and Meta Ray-Ban Display all sell them, at prices from about $377 to about $2,000 ([HearingTracker](https://www.hearingtracker.com/resources/hear-with-your-eyes-five-ar-live-captioning-glasses); [Meta](https://about.fb.com/news/2025/09/meta-ray-ban-display-ai-glasses-emg-wristband/)). Phones already recognise smoke alarms, doorbells and knocking offline, for free ([Google](https://blog.google/products/android/new-sound-notifications-on-android); [Which?](https://www.which.co.uk/news/article/smartphone-features-to-help-with-hearing-loss-akyZh0j6FpaS)). A MONIQ built on "captions + sound alerts" would enter a crowded market with no advantage.
3. **The only differentiator that looks defensible is still a hypothesis (class D).** It is group conversation in noise: speaker-attributed and direction-aware captions, plus "someone is addressing you" attention cues. This is a recognised unsolved pain. Google's SpeechCompass (CHI 2025 Best Paper) found that captions which cannot show who is speaking or from where are hard to use in group conversations ([Google Research](https://www.research.google/blog/making-group-conversations-more-accessible-with-sound-localization/); [arXiv 2502.08848](https://arxiv.org/abs/2502.08848v1)). It is also what large players are close to: Meta already captions only speech "directed at" the wearer ([Meta](https://about.fb.com/news/2025/09/meta-ray-ban-display-ai-glasses-emg-wristband/)).
4. **MONIQ Hearing is much harder than the plan implied.** Third-party apps cannot use the standard hearing-aid control profile on Android, because `BluetoothHapClient` is a system API ([AOSP](https://android.googlesource.com/platform/packages/modules/Bluetooth/+/a89f2e1a02%5E%21/)). iOS exposes no public equivalent. No public route to hearing-aid microphones was found. Streaming live speech into open-fit aids risks echo and comb filtering, because delay tolerance there is roughly 14–30 ms ([PMC 8248715](https://pmc.ncbi.nlm.nih.gov/articles/PMC8248715)), well below typical Bluetooth paths. The only near-term, low-risk value is **alert tones and notifications through the phone's normal audio route**, which hearing aids already accept.
5. **Do not build a Phase 1 platform yet.** The proposed foundation (separate repository, event bus, shared clock, four evidence statuses, a Second Sight adapter, five hearing-device sinks) is premature. It is architecture for a product whose core value has not been shown. The first work should be three cheap experiments (§10.2):
   - user discovery;
   - a Wizard-of-Oz value test;
   - a direction-and-attribution feasibility test on off-the-shelf microphones.

**Verdict: REVISE BEFORE APPROVAL** (§11). Keep the separation from Second Sight and the safety stance. Change the product focus, the order of work and the reuse plan. Remove most of the planned platform. Re-decide after the three experiments.

---

## Part 1. The product, as understood

| Item | Understanding |
|---|---|
| Users | Deaf and hard-of-hearing people. §3 argues these are **at least three different markets** |
| MONIQ Vision | Glasses-based visual (and haptic) presentation of speech and environmental sound, with visual context |
| MONIQ Hearing | MONIQ working **alongside** the user's existing hearing aids. A separate track that **must not delay Vision** |
| Second Sight | A separate product for blind and low-vision users. It stays unmodified and is **not** a default dependency of MONIQ |
| Founder ambition | A "billion-pound" product. Treated in §9 as a claim to test, not a premise |

---

## Part 2. Adversarial review of the previous three documents

### 2.1 Claim-by-claim classification

| # | Earlier conclusion | Class | Finding |
|---|---|---|---|
| 1 | About 1,400 reusable lines in `second_sight_core` | **F** | **Overstated.** The package is 1,363 lines (A). That includes `speech.py` (~100 lines), which the same document says must not be reused, leaving about 1,263. Those lines model **image-plane boxes of COCO objects** (tentative → active → lost tracks, left/centre/right thirds). MONIQ's central entities are **talkers and sound sources**, which need audio direction, voice activity and face association. Rewriting the useful idea (a time-aware track lifecycle with a time-to-live) takes days, not months. Line count is the wrong measure of value |
| 2 | `second_sight_lab` evaluation is high-value and reusable | **B** with caveat | It has tests and was used in completed experiments X1, X3, X4 and P2-A (A). But its metrics cover **detection and tracking**: AP, CLEAR-MOT, IDF1. MONIQ's first metrics are word error rate, diarisation error rate, direction error, sound-event recall per false alert per hour, and caption latency. **None of these exist there.** What transfers is the **method**: manifests, sealed holdouts, paired bootstrap, Holm correction. That method is valuable, but it is a process, not a codebase |
| 3 | 34 test errors are only missing dependencies | **B** for the cause, **E** for the consequence | All 34 are `ModuleNotFoundError` (20 ultralytics, 10 cv2, 4 scipy) (A). So the **camera and YOLO path has never been executed in any session I ran**. Any claim that this path is reusable rests on Second Sight's own history, not on verification here. The camera check on the owner's Mac was **not done** (A) |
| 4 | YOLO/AGPL is a licensing decision for later | **F** in emphasis | Ultralytics says **any** commercial use in a closed product, including models fine-tuned on your own data, requires an Enterprise Licence or releasing the whole project under AGPL ([Ultralytics licensing](https://www.ultralytics.com/license); [blog](https://www.ultralytics.com/blog/is-yolo-free-for-commercial-use)). That is the vendor's reading, not legal advice. It means YOLO must **not** become a load-bearing part of MONIQ. Apache-2.0 alternatives exist, for example RF-DETR ([Roboflow](https://roboflow.com/blog/rf-detr-nano-small-medium)). Better still, MONIQ may need **no general object detector at all** in its first product (§5C) |
| 5 | Consume Second Sight through a pinned dependency and an adapter | **F** | This couples a commercial accessibility product to a research repository. That repository has open defects (H1/H2 in `second_sight_world`; nine IVP-001 governance defects in `second_sight_learning`), macOS-bound I/O and an AGPL dependency. The adapter protects nothing that matters, because the reused parts are small. **Replace with:** study Second Sight; re-implement the few ideas MONIQ needs, with attribution in design notes; take no runtime dependency. Revisit only if a genuinely shared library emerges, which is an owner decision |
| 6 | One shared session clock with a measured error bound | **C**, partly over-engineered | The principle is right, but the risk is in the wrong place. On one phone, OS timestamps for microphone and camera are adequate for prototypes. The **real** clock problem appears only when audio comes from glasses or a microphone array over Bluetooth while video and compute are on the phone. Bluetooth audio latency is tens of milliseconds and variable ([Ezurio](https://www.ezurio.com/support/faqs/what-latency-le-audio)). That cross-device problem (**E**) should be measured in experiment E3, not abstracted in Phase 1 |
| 7 | Four evidence statuses: OBSERVED / INFERRED / CORRELATED / UNRESOLVED | **C** internally, **D** for users | They are a sound internal discipline. As **user-facing language**, they are untested. A deaf user glancing at a 640×480 monochrome display while following a conversation probably cannot use "possibly the same event" (D). Keep them in logs and evaluation. Design the user interface from user testing |
| 8 | Direction of arrival needs ≥ 2 microphones | **F** (incomplete) | Two omnidirectional microphones always have **front-back ambiguity**, which limits localisation to 180° ([Google Research](https://www.research.google/blog/making-group-conversations-more-accessible-with-sound-localization/)). SpeechCompass used **four microphones** for 360° ([arXiv](https://arxiv.org/abs/2502.08848v1)). A glasses frame gives a small aperture. Head movement can resolve ambiguity, but only with an IMU and time. The correct requirement is **≥ 3 non-collinear microphones (4 preferred), or 2 plus head-motion disambiguation (to be tested)** |
| 9 | Audio order: smoke alarm → doorbell → siren → horn → name → shouting | **F** | (a) Smoke alarms, doorbells and knocking are **already detected offline, free, on phones** ([Google Sound Notifications](https://blog.google/products/android/new-sound-notifications-on-android); [Which? on Apple Sound Recognition](https://www.which.co.uk/news/article/smartphone-features-to-help-with-hearing-loss-akyZh0j6FpaS)). Deaf people also have certified visual or vibrating alarms. (b) Starting with the **highest-liability** class (fire) gives the most regulatory and safety exposure for the **least** differentiation. (c) Field research on mobile sound recognition for deaf and hard-of-hearing users reports background noise, real-world variability and confusion between similar sounds as persistent problems ([Huang et al., ASSETS 2023](https://soundability.eecs.umich.edu/img/portfolio/Huang_MobileSoundRecog_ASSETS2023.pdf)). **Reorder (§5B):** speech attribution and attention ("someone is talking to you, on your left") first. Environmental sounds come later, framed as supplementary, and integrated with existing phone features where possible |
| 10 | Hearing-aid Bluetooth strategy: an output planner with LeAudioHap, Auracast, PhoneBridge, Vendor and Null sinks | **B** for access facts; **F** as architecture | The access facts hold. HAP control is a system API on Android ([AOSP](https://android.googlesource.com/platform/packages/modules/Bluetooth/+/a89f2e1a02%5E%21/)). ASHA is an open streaming spec for the OS, not for apps ([Android Developers Blog](https://android-developers.googleblog.com/2018/08/streaming-support-spec-for-hearing-aids_16.html)). iOS uses MFi with no public HAP API ([TidBITS](https://tidbits.com/2020/05/30/exploring-hearing-aid-integration-in-ios/)). But **five sink classes for one path that works** (the phone's standard audio output) is over-abstraction. Build one sink. Add others only when one is actually reachable |
| 11 | HAP, HAS, VCP and Auracast as MONIQ capabilities | **B** that the specs exist ([HAP](https://files.bluetooth.com/download/hap_v1-0-1); [HAS](https://files.bluetooth.com/download/has_v1-0-1)); **E** for availability to MONIQ | The specs exist. Whether a **third-party app** can use them on stock phones is the question, and on Android and iOS today the answer appears to be no for HAP/HAS control (B). Auracast receive support in aids is uneven and firmware-gated ([HearingTracker](https://www.hearingtracker.com/bluetooth-hearing-aids)). Whether a phone app can **originate** an Auracast broadcast is unverified (E) |
| 12 | No public access to hearing-aid microphones | **B** (absence of evidence) | No public API or SDK was found. This is not proof that none exists under NDA. Treat it as **unavailable** for planning. Changing that requires a manufacturer partnership |
| 13 | Latency and echo manageable for alerts; hard for live speech | **B** | Open-fit delay-tolerance studies put acceptable processing delay at about 20 ms for mild-to-moderate loss, up to about 40 ms for more severe loss, and about 14–30 ms in later work ([PMC 8248715](https://pmc.ncbi.nlm.nih.gov/articles/PMC8248715); [Goehring et al.](https://eprints.soton.ac.uk/414900/1/Goehring_DelayTolerance_Manuscript.docx)). LE Audio's best case is about 20–30 ms end to end, and typical paths are longer ([Ezurio](https://www.ezurio.com/support/faqs/what-latency-le-audio)). Any system that **re-streams live room speech** into an open-fit aid would add a delayed copy of the direct sound, causing comb filtering and echo. **Alerts and notifications** are not time-aligned to the room, so they are safe |
| 14 | MONIQ Hearing as a modular parallel track (implicitly: tractable) | **F** as an implication | The earlier document did not say "easy". But presenting five integration paths and a sink contract signals a tractability that the evidence does not support. Beyond notification audio, every valuable capability (presets, processing, microphones, beamforming) is **manufacturer-gated** |
| 15 | MONIQ is "audio first", and vision is supporting evidence | **B/C**, keep | This is correct, and it was the earlier documents' best insight. Its implication was not followed through: vision's job is mainly **finding and attributing talkers** (faces, lip motion, gaze), not COCO objects |
| 16 | Own recorded data and independent annotation are mandatory | **B**, keep | Second Sight's own history supports this: 20 of 23 S1 announcements were wrong (assistant-judged), and own-camera ground truth was never built |
| 17 | MONIQ is supplementary and never replaces certified alarms | **B**, keep | Required by safety logic and by regulation (§8) |
| 18 | Phase 1 is "fully testable without hardware" and should come first | **F** | Testable, yes. But it would test **plumbing for an unvalidated product**. The riskiest assumptions are user value and real-world acoustic feasibility, and neither is touched by Phase 1 |

### 2.2 What the previous documents got right

- The separation from Second Sight.
- Audio first.
- Recorded and independently annotated data.
- Never presenting assumptions as fact.
- Fail-visible behaviour.
- Supplementary safety positioning.
- Refusing hearing-aid claims without testing.
- Keeping MONIQ Hearing off Vision's critical path.

### 2.3 What they missed

1. Competitors and phone built-ins were not analysed at all.
2. User segmentation was missing.
3. Willingness to pay was not considered.
4. Glasses microphone access was not considered: most consumer display glasses do **not** obviously give third-party apps raw multi-microphone audio (**E**, unverified).
5. Bystander privacy was mentioned but not designed in.
6. They skipped the most important question: **what does MONIQ do that Meta, Apple, Google, EssilorLuxottica and the caption-glasses start-ups do not?**

---

## Part 3. Questioning the product

### 3.1 Who are the users? Three markets, not one

| Segment | Size (sourced only) | Primary language | Likely core need | Implication |
|---|---|---|---|---|
| **Hard of hearing, mostly older, often hearing-aid users** | Over 18 million UK adults who are deaf, have hearing loss or have tinnitus ([RNID, Dec 2025](https://rnid.org.uk/what-we-do/data-and-evidence/deafness-and-hearing-loss-prevalence/)). About 6.7 million could benefit from hearing aids, but only about 2 million use them ([Hearing Link](https://www.hearinglink.org/your-hearing/about-hearing/facts-about-deafness-hearing-loss), undated) | Spoken English | Following speech in noise and groups; fatigue; the "who said that?" problem | Largest segment; least tech-forward; reached through opticians and audiologists (Nuance Audio's channel) |
| **Late-deafened, severely or profoundly deaf, and cochlear implant users** | About 900,000 severely or profoundly deaf people; about 12,000 cochlear implant users ([Hearing Link](https://www.hearinglink.org/your-hearing/about-hearing/facts-about-deafness-hearing-loss)) | Spoken English; lip-reading; captions | Captions as primary access; awareness of being addressed | **Strongest fit for captioning glasses.** High willingness to pay is plausible but **unmeasured (D)** |
| **Culturally Deaf, BSL users** | No reliable headline count was found in this search. RNID treats BSL users as a distinct group ([RNID report](https://rnid.org.uk/wp-content/uploads/2024/04/RNID-It-Does-Matter-Report.pdf)) | **BSL**; English is a second language | Access via interpreters; English captions may be a poor fit for some users | Captioning English is **not** the core need for many. Sign-language recognition is a separate, very hard research problem. **Do not target this segment first, and do not claim to serve it** without co-design |
| Working-age people with hearing loss (overlaps the above) | About 5 million (one in eight working-age adults) ([RNID](https://rnid.org.uk/?p=21269)) | Mostly spoken | Meetings, workplace group conversation | Employer and **Access to Work** funding route (§9) |

**Conclusion:** "Deaf and hard-of-hearing" is not one market (B). The first product must choose. **Recommendation: late-deafened adults and hard-of-hearing adults with severe-to-profound loss who rely on captions, in working-age or socially active group settings.** This is a hypothesis to test in E1.

### 3.2 How hearing-aid users differ

- They already have amplification, phone streaming and often manufacturer apps. Their unmet need is **speech in multi-talker noise**, where aids still struggle. That is the same pain point Nuance Audio targets with look-direction focus ([Hearing Review](https://hearingreview.com/hearing-products/hearing-aids/otc/nuance-audio-glasses-get-fda-clearance-eu-certifications)).
- **Another audio device in the ear path is unwelcome** (latency, echo, battery).
- **Visual** support (captions with attribution) **complements** the aid rather than competing with it. This is the safest framing for MONIQ Hearing (§6).

### 3.3 Problem importance (my assessment; every row is D until E1)

| Problem | Frequency | Frustration | Consequence | Already solved? | MONIQ opportunity |
|---|---|---|---|---|---|
| Following group conversation (dinner, meetings, family) | Daily for many | Very high; exclusion and fatigue | Social isolation, career cost | **Partly**: captions exist, but without reliable who and where ([SpeechCompass](https://arxiv.org/abs/2502.08848v1)) | **High: lead candidate** |
| Not noticing being addressed (name called, from behind) | Frequent | High; embarrassment | Social and occasional safety | Mostly unsolved on wearables | **High: second candidate** |
| One-to-one conversation in quiet | Frequent | Moderate | Low | **Largely solved** by phone apps and caption glasses | Low (table stakes) |
| Household alerts (doorbell, alarm, baby) | Frequent | Moderate | Can be serious | **Solved** by certified alerting systems and phone sound recognition ([Google](https://blog.google/products/android/new-sound-notifications-on-android)) | Low: integrate, don't compete |
| Street hazards (horn, siren, vehicle behind) | Occasional | High when it happens | Potentially severe | Unsolved, and **highest liability** | Research only. **No hazard claims** |
| Phone and media captions | Frequent | Low now | Low | **Solved** by OS Live Caption ([Google](https://support.google.com/accessibility/android/answer/9350862); [Apple](https://support.apple.com/guide/iphone/live-captions-beta-iphe0990f7bb/)) | None |

### 3.4 Willingness to pay (evidence only)

**Observed price points:**
- TranscribeGlass: about $377 plus a subscription ([Notebookcheck](https://www.notebookcheck.net/TranscribeGlass-AI-smart-glasses-generate-live-transcriptions-of-conversations-for-the-hearing-impaired.969548.0.html));
- Captify: $499/$799 ([AARP](https://www.aarp.org/personal-technology/captify-wins-agetech-after-dark-2026/));
- XRAI AR2: $699, with paid tiers for speaker features ([HearingTracker](https://www.hearingtracker.com/resources/hear-with-your-eyes-five-ar-live-captioning-glasses));
- Meta Ray-Ban Display: $799 ([Meta](https://about.fb.com/news/2025/09/meta-ray-ban-display-ai-glasses-emg-wristband/));
- Nuance Audio: about $1,100, with a cheaper second generation announced ([Glance](https://glance.eyesoneyecare.com/stories/2026-09-23/essilor-unveils-next-gen-version-of-nuance-audio-smart-glasses/));
- Hearview: about $2,000 ([AOL](https://www.aol.com/glasses-let-see-conversations-real-160104212.html)).

These are **asking prices, not sales volumes**. No public unit-sales data was found for any captioning-glasses company. Market pull is therefore **unproven (D)**.

**Funding:** UK Access to Work funds communication support. Whether it funds captioning glasses is claimed by one vendor ([XRAI](https://knowledge.xrai.glass/uk-employees-access-to-work)) but is **not confirmed** by GOV.UK ([GOV.UK](https://www.gov.uk/access-to-work)). RNID reports the scheme is under funding pressure ([RNID 2026](https://rnid.org.uk/2026/04/new-research-highlights-widespread-failings-of-access-to-work/)).

### 3.5 Real advantage and the smallest compelling version

- **Advantage candidates:** (a) speaker **attribution plus direction** in captions; (b) **attention cues**; (c) audio-visual fusion to pick the active talker in noise; (d) privacy-first, on-device operation; (e) a hearing-aid-friendly design.
  - Large players can copy (a) and (d), and Meta is close to (b).
  - The most durable asset would be **a DHH-specific, consented, multi-speaker, real-world evaluation dataset**, plus deep co-design with users. Data and trust, not algorithms.
- **Smallest compelling version:** **phone app + off-the-shelf microphone array + existing display glasses (display only)**. It shows **who is speaking (colour or label), from which direction (edge glyph), and a cue when someone addresses the user from outside the field of view**.
  - It works in one setting: a table conversation with 3–5 people in a café-level noise environment.
  - No environmental alerts, no hearing-aid control, no object detection, no translation.
  - Why this version: it tests the one hypothesis that could make MONIQ different, and it reuses commodity hardware.

---

## Part 4. Competitive intelligence

### 4.1 Comparison table

Legend: ✓ documented · ~ partial or limited · ✗ not offered or not found · ? unknown. **"✗" here means not found in public sources, not proven absent.**

| | Live captions | Environmental sound | Spatial / direction | Speaker ID | Audio-visual correlation | Hearing-aid integration | Haptics | Personalisation | Offline | Privacy posture |
|---|---|---|---|---|---|---|---|---|---|---|
| **XRAI Glass** (app + AR glasses) [1] | ✓ | ? | ✗ | ~ (paid tiers) | ✗ | ✗ | ✗ | ~ | ~ (offline captions claimed) | ? |
| **Hearview** [2] | ✓ | ? | ✗ | ? | ✗ | ✗ | ✗ | ? | ? | ? |
| **Even Realities G2** [3] | ✓ (Conversate) | ✗ | ~ (4 mics, range claim) | ? | ✗ | ✗ | ✗ | ? | ? | ? |
| **Captify** [4] | ✓ | ? | ~ (directional mics) | ? | ✗ | ✗ | ✗ | ? | ? | ? |
| **TranscribeGlass** (clip-on, Vuzix Z100 display) [5] | ✓ | ✗ | ✗ | ? | ✗ | ✗ | ✗ | ? | ✗ (cloud) likely | ? |
| **RayNeo** (captions and translation) [6] | ✓ | ? | ✗ | ? | ✗ | ✗ | ✗ | ? | ? | ? |
| **Meta Ray-Ban Display** [7] | ✓ (speech directed at the wearer; call captions) | ? | ~ (directed-speech focus) | ? | ~ (camera + mics on one device) | ✗ | ✓ (Neural Band) | ~ | ? | Contested; LED indicator criticised [11] |
| **Nuance Audio** (hearing glasses, FDA-cleared OTC) [8] | ✗ | ✗ | ✓ (look-direction focus) | ✗ | ✗ | **Is** the hearing aid | ✗ | ✓ (fitting presets) | ✓ (local DSP) | ✓ local |
| **Phone built-ins** (Live Transcribe, Live Caption, Sound Notifications, Apple Sound Recognition) [9] | ✓ | ✓ (offline, ~10 sounds) | ✗ | ✗ / ~ (FaceTime only) | ✗ | ~ (OS streaming) | ✓ (vibration) | ~ | ✓ / ~ | ✓ on-device |
| **SpeechCompass** (Google research, not a product) [10] | ✓ | ✗ | **✓ 360°, 4 mics** | ✓ (via localisation) | ✗ | ✗ | ✗ | ~ | ✓ (MCU) | ✓ |
| **MONIQ (proposed)** | table stakes | later, supplementary | **core** | **core** | **core (research)** | alerts only | ✓ | ✓ | goal | goal |

**Sources:**
- [1] [HearingTracker review](https://www.hearingtracker.com/resources/hear-with-your-eyes-five-ar-live-captioning-glasses); [Scientific American](https://www.scientificamerican.com/article/new-glasses-can-transcribe-speech-in-real-time/)
- [2] [AOL](https://www.aol.com/glasses-let-see-conversations-real-160104212.html)
- [3] [Even Realities](https://www.evenrealities.com/en-GB/subtitle-glasses)
- [4] [AARP](https://www.aarp.org/personal-technology/captify-wins-agetech-after-dark-2026/)
- [5] [Notebookcheck](https://www.notebookcheck.net/TranscribeGlass-AI-smart-glasses-generate-live-transcriptions-of-conversations-for-the-hearing-impaired.969548.0.html); [My Modern Met](https://mymodernmet.com/transcribeglass)
- [6] [Hearing Review](https://hearingreview.com/hearing-products/amplification/assistive-devices/rayneo-launches-ai-smart-glasses-with-real-time-captioning-and-live-translation-across-55-languages)
- [7] [Meta, Sept 2025](https://about.fb.com/news/2025/09/meta-ray-ban-display-ai-glasses-emg-wristband/); [Meta, May 2026](https://about.fb.com/news/2026/05/meta-ai-wearables-changing-the-game-for-disabled-people/); [Meta accessibility](https://www.meta.com/ai-glasses/accessibility/)
- [8] [Engadget](https://www.engadget.com/wearables/the-fda-and-eu-clear-nuance-audio-smart-glasses-with-built-in-hearing-aids-for-sale-211053856.html); [Hearing Review](https://hearingreview.com/hearing-products/hearing-aids/otc/nuance-audio-glasses-get-fda-clearance-eu-certifications); [Glance 2026](https://glance.eyesoneyecare.com/stories/2026-09-23/essilor-unveils-next-gen-version-of-nuance-audio-smart-glasses/)
- [9] [Google Sound Notifications](https://blog.google/products/android/new-sound-notifications-on-android); [Google Live Transcribe sound labels](https://blog.google/products-and-platforms/platforms/android/new-features-make-audio-more-accessible-your-phone/); [Apple Live Captions](https://support.apple.com/guide/iphone/live-captions-beta-iphe0990f7bb/); [HearingTracker on Apple Live Captions](https://www.hearingtracker.com/apps/apple-live-captions)
- [10] [arXiv 2502.08848](https://arxiv.org/abs/2502.08848v1); [Google Research blog](https://www.research.google/blog/making-group-conversations-more-accessible-with-sound-localization/)
- [11] [CPD UK analysis](https://www.cpduk.co.uk/news/ray-ban-meta-ai-glasses-analysis-under-eu-gdpr-and-uk-gdpr-part-1)

The many "?" cells are themselves a finding. Competitor capability claims are mostly marketing. A hands-on benchmark (part of E1/E2) is needed before any "we are better" statement.

### 4.2 Strongest threats

1. **Meta.** It has display glasses, live captions for directed speech, an EMG wristband for haptics and input, an explicit accessibility push and a UK expansion planned ([Meta](https://about.fb.com/news/2026/05/meta-ai-wearables-changing-the-game-for-disabled-people/)). It is the most likely to ship "who is talking to me" captions at scale and at a subsidised price.
2. **Apple and Google platforms.** Free OS-level captions and sound recognition set the price floor for software at zero. Apple has a regulator-authorised OTC hearing-aid software feature ([FDA](https://www.fda.gov/news-events/press-announcements/fda-authorizes-first-over-counter-hearing-aid-software)).
3. **EssilorLuxottica (Nuance Audio).** It has regulatory clearance, optician distribution, prescription frames and directional hearing in glasses. Adding a display would make it a direct MONIQ competitor with a channel MONIQ cannot match.
4. **Captioning-glasses start-ups.** They are fast, cheap and already shipping. Each feature MONIQ adds can be copied within months, **unless** it depends on data or hardware others lack.

### 4.3 What is hard to replicate

The hard-to-replicate assets, from most to least durable:
1. Consented, real-world, multi-speaker, DHH-annotated evaluation data, and the measured performance it allows MONIQ to **publish** (trust).
2. Co-design relationships with DHH communities and audiology clinics.
3. Robust audio-visual talker attribution in real noise on commodity hardware. This is only defensible if it is substantially better and **measured**.
4. Privacy-first on-device operation, which the advertising-funded platforms are structurally reluctant to guarantee.

Algorithms alone are **not** defensible: SpeechCompass-style localisation is published.

---

## Part 5. First-principles architecture (for the smallest compelling version)

Principle: **one process on the phone, plain modules, no microservices, no plugin frameworks, no event bus until there are at least two real producers and consumers that need one.**

### A. Sensors

| Decision | Approach | Alternatives | Pros | Cons | Cost | Risks | Evidence |
|---|---|---|---|---|---|---|---|
| A1 Microphones | **External 4-mic array** for development (USB or a phone-case style array, like SpeechCompass), placed on the table or worn | Glasses' built-in mics; phone's 2–3 mics; neck-worn array | 360° direction ([Google](https://www.research.google/blog/making-group-conversations-more-accessible-with-sound-localization/)); raw multichannel access; cheap | Not head-referenced (directions shown relative to the device, not the head) | Low | Head-relative display needs head orientation | B |
| A2 Head orientation | Glasses or phone IMU, **only if** E2 shows head-relative direction matters | None | Converts array direction into "on your left" | Sync across devices (E) | Low | Clock offset | C |
| A3 Camera | **Defer.** If used: the phone camera, or the glasses camera only where it is accessible | Always-on glasses camera | Helps talker attribution (faces, lip motion) | Privacy, battery, bystander concerns; AGPL if YOLO is used | Medium | Large privacy cost | C |
| A4 Glasses microphone access | **Verify per device before relying on it** | — | Head-referenced audio | Many consumer glasses do not obviously expose raw multi-mic audio to third parties | — | **High** | E |

### B. Audio

| Decision | Approach | Alternatives | Pros | Cons | Risks | Evidence |
|---|---|---|---|---|---|---|
| B1 Speech recognition | On-device streaming ASR on the phone (OS speech APIs or an open model; licence checked); cloud only with explicit opt-in | Cloud ASR by default | Privacy, offline, cost | Accuracy in noise below the best cloud models (to be measured) | Word error rate in noise | C |
| B2 Direction of arrival | Classical (GCC-PHAT / SRP-PHAT) on 4 mics first; learned models only if needed | Neural direction estimation | Explainable, cheap, fast (SpeechCompass reports < 20 ms on a microcontroller) | Reverberation and multiple simultaneous talkers | Accuracy in reverberant rooms | B ([arXiv](https://arxiv.org/abs/2502.08848v1)) |
| B3 Attribution | Direction clustering + voice-activity detection + (later) speaker embeddings for diarisation | Pure neural diarisation | Direction gives stable attribution when people sit still | People move; overlapping speech | Diarisation error in overlap | C |
| B4 Attention cue | Detect speech onset from a new direction + optional enrolled name keyword | Gaze detection | High value if it works | False alerts become annoying (alert fatigue) | Recall and false-alert balance | D |
| B5 Environmental sounds | **Later.** Use phone OS sound recognition where possible; add only classes the OS lacks | Build a full sound-event stack | Avoids duplicating free features | Less control | — | B ([Google](https://blog.google/products/android/new-sound-notifications-on-android)) |

### C. Visual

| Decision | Approach | Pros | Cons | Evidence |
|---|---|---|---|---|
| C1 Role of vision | **Talker attribution only:** face detection + lip-motion activity, fused with audio direction. **No COCO object detection** in the first product | Directly serves the core need | Faces are sensitive personal data | C |
| C2 Model licensing | Use permissively licensed face and lip models; **no AGPL in the product path** | Commercial freedom | Fewer off-the-shelf options | B ([Ultralytics](https://www.ultralytics.com/license)) |
| C3 Second Sight | **No runtime dependency.** Re-implement the time-to-live track-lifecycle idea in about 200 lines if needed | No coupling to AGPL or research defects | Small rewrite | A (code size) |

### D. Multimodal

| Decision | Approach | Pros | Cons | Evidence |
|---|---|---|---|---|
| D1 Fusion | Late fusion: audio direction ↔ face bearing association, with a score and an explicit "unattributed" state | Simple, testable, degrades gracefully to audio-only | Needs a calibrated camera field of view and a known array geometry | C |
| D2 Time | Single-device OS timestamps in prototypes; **measure** cross-device offset in E3 before designing a clock service | Avoids premature machinery | — | C/E |
| D3 Evidence status | Kept **internal** (logs and evaluation). The user sees only "Speaker 2 (left)" or "unknown speaker" | Honest without cognitive load | — | D |

### E. User

| Decision | Approach | Evidence |
|---|---|---|
| E1 Personalisation | Text size and position, colour per speaker, direction glyph style, alert budget, name enrolment, left/right preference. **Co-designed** | D |
| E2 Control | Phone UI first; glasses touch or wristband later | C |
| E3 Consent and bystanders | A visible indicator, an announced "captioning on" norm, no audio or video retention by default | B ([ICO via commentary](https://www.pinsentmasons.com/out-law/news/ico-smart-glasses-privacy-risks-uk-employers)) |

### F. Output

| Decision | Approach | Pros | Cons | Evidence |
|---|---|---|---|---|
| F1 Display | Existing display glasses as a **dumb display** (text + edge glyph); the phone screen as fallback | No custom optics | Each glasses SDK differs; some may not allow third-party apps | E |
| F2 Haptics | Phone or watch vibration for attention cues; patterns kept few and learnable | Works without looking | Pattern confusion | C |
| F3 Hearing aids | Notification and alert tones through the **phone's normal audio route** only | Works with any connected aid; no echo issue | No control of aid settings | B |
| F4 Single output path | One `present()` function with priorities, **not** a sink framework | Simple | Refactor later if a second real path appears | — |

### G. Engineering

| Decision | Approach | Rationale |
|---|---|---|
| G1 Code shape | One repository, one app plus one Python evaluation package; plain modules | Avoid over-abstraction |
| G2 Platform | Android first if glasses and microphone access prove easier there (to be verified); iOS second | Android exposes more audio routing to apps (verify) |
| G3 Evaluation | Port the **method** of `second_sight_lab`: manifests, sealed holdouts, paired bootstrap. Write new metrics: WER, DER, direction error, attribution accuracy, attention recall per false alert per hour, latency | The method transfers; the code mostly does not |
| G4 Data | Consented recordings; local storage; independent annotation | The Second Sight lesson |
| G5 Failure behaviour | Show "direction unavailable" or "captions offline" explicitly; never fall silent | Fail-visible (kept) |

---

## Part 6. MONIQ Hearing: the real opportunity

### 6.1 What is possible, by capability

| Capability | Mechanism | Third-party app access today | Class |
|---|---|---|---|
| Receive audio **from** the aid (its microphones) | No public profile or API found | **No** | B (absence) |
| Stream audio **to** the aid | ASHA (Android OS) / MFi (iOS) / LE Audio (OS), via the phone's normal media or notification audio | **Yes, indirectly**: the app plays audio, and the OS routes it ([ASHA](https://android-developers.googleblog.com/2018/08/streaming-support-spec-for-hearing-aids_16.html); [TidBITS](https://tidbits.com/2020/05/30/exploring-hearing-aid-integration-in-ios/)) | B |
| Volume | VCP (LE Audio). OS-level media volume is available; direct aid volume control by an app is not on stock phones | ~ (media volume only) | B/E |
| Programmes and presets | HAS/HAP preset control: `BluetoothHapClient` is a system API on Android ([AOSP](https://android.googlesource.com/platform/packages/modules/Bluetooth/+/a89f2e1a02%5E%21/)); not public on iOS | **No** (needs OEM or manufacturer partnership) | B |
| Raw versus processed microphone signal | Not exposed | **No** | B |
| User hearing profiles | Fitting data is in the manufacturer or audiologist software | **No**; would need a partnership | B |
| Adjust processing | Manufacturer apps only | **No** | B |
| Auracast | Receive: some aids, firmware-gated ([HearingTracker](https://www.hearingtracker.com/bluetooth-hearing-aids)). Phone-app origination: unverified | ? | E |
| Simultaneous phone + glasses connections | Manufacturer-dependent; the SIG leaves it to manufacturers ([Bluetooth SIG FAQ](https://www.bluetooth.com/media/le-audio-faqs/)); user reports vary ([forum](https://forum.hearingtracker.com/t/-/43344/20), anecdotal) | **Do not assume** | E |

### 6.2 Constraints

- **Latency and echo.** Re-streamed live speech into open fits is likely to cause comb filtering and echo; tolerances are about 14–40 ms ([PMC 8248715](https://pmc.ncbi.nlm.nih.gov/articles/PMC8248715)). So MONIQ should **not** stream enhanced room speech to aids.
- **Battery.** Continuous streaming drains aid batteries. Short alert bursts are acceptable.
- **Compatibility.** Behaviour differs across brands, generations, firmware and phone OS versions. **No cross-manufacturer claims without device testing.**
- **Regulation.** Changing aid processing, or providing amplification, moves MONIQ toward medical-device and hearing-aid regulation ([FDA OTC rule](https://www.federalregister.gov/documents/2022/08/17/2022-17230/medical-devices-ear-nose-and-throat-devices-establishing-over-the-counter-hearing-aids); [UK hearing aids policy](https://www.gov.uk/government/publications/hearing-aids-in-the-uk/hearing-aids-in-the-uk-policy-statement); [MHRA software guidance](https://www.gov.uk/government/publications/medical-devices-software-applications-apps)). Visual captions and notifications are much less likely to (requires qualified review).

### 6.3 The three most valuable combined use cases (that are actually reachable)

1. **Attention ping through the aid + glyph on the glasses.** Someone addresses the user from behind. The aid plays a short directional-coded earcon (left or right channel, if the OS route preserves stereo — to be tested), and the glasses show "← someone speaking to you".
2. **Captions that complement aided hearing.** The aid does what it does. MONIQ shows speaker-attributed captions for the parts the user misses, with zero audio added to the ear path.
3. **Alerts without a second device.** Supplementary household or phone alerts (via OS sound recognition) delivered as an earcon through the aid plus visual and haptic cues. This is useful for users who sleep or work with aids in. It is **never** a replacement for certified alarms (and aids are usually removed at night, which the safety case must state).

**Rejected as near-term:** remote control of aid programmes; use of aid microphones; live streaming of enhanced speech. All are gated by manufacturers, cause echo, or both.

### 6.4 Minimum viable physical-device experiment (design only; **not to be run** without approval)

- **Question:** On stock phones, can a third-party app deliver a short alert earcon to (a) ASHA or LE Audio aids on Android and (b) MFi aids on iOS? What are the latency, channel separation (left/right) and coexistence with a connected pair of display glasses?
- **Set-up:**
  - two or three aid models from different manufacturers (borrowed or clinic-loaned; **no purchase without approval**);
  - one Android phone and one iPhone;
  - one pair of display glasses;
  - a test app that plays tagged tones;
  - a measurement microphone in an ear simulator, or the user's report.
- **Measures:**
  - delivery success rate (target ≥ 99% of 200 trials per device pair);
  - onset latency (median, p95);
  - stereo preserved (yes or no);
  - glasses still connected and displaying (yes or no);
  - aid battery delta per hour at 1 alert per minute.
- **Acceptance:** use case 1 proceeds only if delivery is ≥ 99% and p95 latency is ≤ 500 ms on at least two brands, with no glasses disconnects.

---

## Part 7. Hardware strategy

**No custom hardware.** Nothing in the evidence justifies it before product-market fit, and incumbents (Meta, EssilorLuxottica) have optics, supply chain and channel advantages.

| Element | Recommendation | Trade-off |
|---|---|---|
| Glasses | Existing display glasses with a **documented third-party SDK**, used as a display. Candidates to verify: Vuzix Z100 (used by TranscribeGlass), Even Realities, others. Choose by SDK openness, prescription support, weight and price | Dependence on a third party's roadmap; display limits (monochrome, small) |
| Compute | **Phone.** ASR, direction of arrival and fusion on the phone | Phone battery and thermal; phone variability |
| Wearable module | Avoid unless E3 shows glasses microphones are inaccessible. Then consider a clip-on or necklace **4-mic array** | One more device to carry and charge |
| Microphone arrays | 4 mics for 360°; known geometry; raw multichannel access is mandatory | Frame aperture limits low-frequency resolution |
| Camera | Not in the first product | Lose audio-visual fusion until later; gain privacy and battery |
| Battery and thermal | All heavy compute on the phone; glasses only display | BT link power |
| Weight | Must be under about 50 g for all-day wear (a hypothesis; validate with users) | Fewer display options |
| Haptics | Phone or watch first | Not head-located |
| Bluetooth | Glasses (display) + aids (audio) + optional array, all to one phone: **coexistence must be tested (E)** | Bandwidth and stability |

**On-device versus phone versus cloud:** phone by default, cloud only by explicit opt-in per session. The reasons are privacy, latency and the bystander question.

---

## Part 8. Safety, privacy and regulation

### 8.1 Safety philosophy

1. **MONIQ never replaces certified alarms, interpreters, or professional audiology.** It says so in onboarding, packaging and settings.
2. **No hazard claims.** No "vehicle approaching", "safe to cross" or "danger" wording until a formal hazard analysis exists and regulatory status is established.
3. **Fail visible:** a persistent status indicator for captions, direction and alerts. When degraded, MONIQ shows what is unavailable. **Silence never means "nothing is happening".**
4. **Asymmetric error handling.** Captions: show uncertain words with lower emphasis rather than hiding them. Attention cues: favour precision, because false pings cause fatigue and users switch them off.

### 8.2 Failure modes

| Failure | Behaviour |
|---|---|
| False negative (missed attention cue, missed alert) | Cannot be prevented. Disclose rates, and never let the product be the only route for safety-critical alerts |
| False positive | User-set budgets; summarised suppression; never auto-escalate |
| Microphone or array fault | "Direction unavailable" shown; continue as plain captions |
| ASR offline or failed | "Captions unavailable" shown; never stale text presented as current |
| Phone battery low, thermal throttle | Warnings at fixed thresholds; degrade in a defined order (vision off → direction off → captions last) |
| Bluetooth disconnect (glasses or aids) | Fall back to the phone screen and vibration, with an explicit banner |

### 8.3 Privacy and data protection (UK)

- **UK GDPR / DPA 2018.** Continuous microphone processing in public captures bystanders' voices; transcripts and speaker data are personal data.
  - The ICO has no smart-glasses-specific guidance and says it is not currently planning one ([Hunton/MLex](https://www.hunton.com/news/expanding-ai-smart-glasses-market-set-to-test-uk-privacy-law)).
  - Its general guidance on connected devices, signalling processing with lights or sound, applies ([ICO via Pinsent Masons](https://www.pinsentmasons.com/out-law/news/ico-smart-glasses-privacy-risks-uk-employers)).
  - The EDPB adopted a statement on smart glasses in October 2026, flagging covert bystander recording, especially in hospitals, schools and workplaces ([LexisNexis](https://www.lexisnexis.co.uk/legal/news/edpb-adopts-statement-on-data-protection-implications-of-smart-glasses)). It is not binding on the UK but likely influential.
  - HMCTS has reportedly banned Meta glasses in courts in England and Wales (per the same commentary; unverified at source).
- **Design consequences:**
  - on-device by default;
  - **no audio or video retention by default**; transcripts kept only if the user saves them;
  - encryption at rest for anything saved;
  - a visible indicator;
  - speaker labels are session-only (no cross-session voiceprints without explicit consent, because voiceprints may be **biometric special-category data**);
  - a DPIA before any trial;
  - research recordings under explicit written consent from all participants.
- **Household exemption.** A user's personal use may fall under it, but MONIQ as a **company** processing data (cloud, analytics) does not.

### 8.4 Regulation (requires qualified review)

- **MHRA / UK MDR.** Software is a medical device if its **intended purpose** is medical ([MHRA guidance](https://www.gov.uk/government/publications/medical-devices-software-applications-apps)).
  - Captions and awareness positioned as communication accessibility are **probably** not a medical device (C, needs regulatory advice).
  - Amplification, hearing-loss compensation, or claims to treat or compensate hearing loss **would** likely be.
  - Keep marketing claims in the communication-accessibility zone.
- **Product safety.** Electrical and battery safety (UKCA/CE) applies to any hardware sold. Using third-party certified glasses and phones avoids most of this.
- **Hearing-aid regulation.** Only relevant if MONIQ ever changes aid processing or sells amplification. **Do not** go there without a partner and a regulatory plan ([UK policy](https://www.gov.uk/government/publications/hearing-aids-in-the-uk/hearing-aids-in-the-uk-policy-statement); [FDA OTC rule](https://www.federalregister.gov/documents/2022/08/17/2022-17230/medical-devices-ear-nose-and-throat-devices-establishing-over-the-counter-hearing-aids)).

---

## Part 9. Commercial reality

**No conclusion is forced here. Every number not linked is an assumption, marked D.**

### 9.1 Segments and size

- Sourced: over 18 million UK adults with hearing loss or tinnitus ([RNID](https://rnid.org.uk/what-we-do/data-and-evidence/deafness-and-hearing-loss-prevalence/)); about 900,000 severely or profoundly deaf ([Hearing Link](https://www.hearinglink.org/your-hearing/about-hearing/facts-about-deafness-hearing-loss)).
- **Not sourced:** the share who would wear captioning glasses. No public sales data exists for any caption-glasses vendor (searched; none found).
- **Billion-pound arithmetic (illustrative only, D):** £1bn revenue needs, for example, 1 million users paying £1,000 lifetime, or about 280,000 subscribers paying £300 a year for 12 years. Against about 900,000 severely or profoundly deaf UK adults, this requires **international** scale and/or the much larger hard-of-hearing segment. That is the segment where Nuance Audio, hearing-aid makers and Apple are strongest. **The billion-pound outcome is possible only as a global platform. It is not supported by any evidence available today.**

### 9.2 Pricing and cost hypotheses (D)

| Item | Hypothesis | Basis |
|---|---|---|
| Hardware | **Do not manufacture.** Resell or bundle partner glasses, or let users bring their own supported glasses | Competitors' $377–$2,000 range (sourced above) |
| Software | Subscription about £10–25 a month for the advanced (attribution and direction) tier; free basic captions | XRAI tiers of $15/$30 a month ([HearingTracker](https://www.hearingtracker.com/resources/hear-with-your-eyes-five-ar-live-captioning-glasses)); OS captions are free |
| Hardware margin | Thin, if reselling | Assumption |
| Support | High-touch onboarding (older users, fitting, pairing): a significant cost line | Assumption |
| Maintenance | OS updates, glasses SDK changes and phone fragmentation: continuous cost | Assumption |

### 9.3 Distribution routes (to test)

1. **Employers and Access to Work** (UK). Eligibility for glasses is unconfirmed officially ([GOV.UK](https://www.gov.uk/access-to-work)); the vendor says yes ([XRAI](https://knowledge.xrai.glass/uk-employees-access-to-work)); funding is under pressure ([RNID](https://rnid.org.uk/2026/04/new-research-highlights-widespread-failings-of-access-to-work/)).
2. **Universities.** Disability support funding (not researched here; D).
3. **Audiology clinics and opticians.** A strong channel; incumbents own it (Nuance via LensCrafters and others).
4. **Charities** (RNID, Hearing Link, Hearing Dogs, the BDA) as co-design partners, not channels.
5. **Direct to consumer.** Expensive acquisition for an older demographic (D).

### 9.4 Defensibility

Weak on algorithms, moderate on data and trust, strong only if MONIQ wins a channel or partner: a hearing-aid maker, a glasses maker or an audiology chain.

**Plausible end states:**
- (a) acquisition by a glasses or hearing company;
- (b) a B2B accessibility service for workplaces and education;
- (c) a niche premium consumer app.

The previous documents implicitly assumed a stand-alone hardware-plus-software platform. That is the **least** supported option.

---

## Part 10. Roadmap

### 10.1 Phases

| Phase | Objective | Deliverables | Dependencies | Resources | Risks | Acceptance criteria | Evidence to proceed | Complexity | Must NOT be built yet |
|---|---|---|---|---|---|---|---|---|---|
| **R0 Research and user discovery** | Find the core problem and the first segment | 20–30 interviews across 3 segments; 2-week diary study (10+); competitor hands-on notes; synthesis | Ethics and consent protocol; DHH partners; BSL interpreters where needed | Researcher; interpreter budget | Recruitment bias; leading questions | Pre-registered questions; ≥ 5 per segment; independent synthesis review | A ranked problem list where "group conversation / who is speaking" is (or is not) in the top 2 for the chosen segment | Low | Any code beyond the test app |
| **R1 Value test (Wizard-of-Oz)** | Does attribution + direction help comprehension versus plain captions? | Study protocol; human-operated speaker labels and direction glyphs on a phone or glasses display; results | R0 | 1–2 people; borrowed display | Novelty effect; small n | ≥ 12 participants; within-subject; pre-registered comprehension and effort measures | A significant and meaningful improvement in comprehension or effort versus plain captions | Low | Automatic attribution |
| **F1 Acoustic feasibility** | Can commodity 4-mic arrays attribute talkers in real noise? | Recorded, consented table-conversation dataset; DOA and diarisation baselines; latency | Hardware approval; consent | Engineer; annotator independent of the engineer | Reverberation; overlap | Pre-registered targets, e.g. direction error ≤ 20° p80; attribution accuracy ≥ 85% for non-overlapping turns; latency p95 ≤ 1 s | Targets met on held-out sessions | Medium | Vision fusion; product app |
| **F2 Device feasibility** | Glasses display SDK, glasses mic access, aid alert delivery (§6.4), Bluetooth coexistence | Per-device capability matrix | Approval to borrow or buy devices | Engineer | Closed SDKs | Every row tested on hardware, none assumed | At least one glasses + phone + aid combination works end to end | Medium | Custom hardware |
| **P1 Prototype** | Smallest compelling version (§3.5) | Phone app + array + glasses display | R1, F1, F2 pass | 2 engineers | Integration friction | Works for 30-minute sessions without crashes; fail-visible states shown | Usable in supervised sessions | Medium | Environmental hazard alerts; translation; object detection |
| **A1 Architecture** (only now) | Harden what the prototype proved | Module boundaries, logging and evidence statuses, data handling, DPIA | P1 | — | Over-engineering | Each abstraction justified by ≥ 2 real uses | — | Medium | Event bus or sink frameworks without 2 consumers |
| **E1 Evaluation** | Independent measurement | Sealed holdout of real conversations; independent annotation | P1 | Independent annotators | Leakage | Pre-registered, scored once | Meets targets | Medium | — |
| **U1 User validation** | Supervised field use | 4–6 week trial with 15–30 users | E1; ethics | Researcher, support | Drop-out | Retention ≥ X% at week 4 (owner sets X); qualitative value | Users keep using it unprompted | Medium | Scale-up |
| **C1 Commercial validation** | Willingness to pay and channel | Pricing tests; 3–5 employer or university pilots; clinic conversations | U1 | Founder | Weak demand | Paid pilots or letters of intent | Real money committed | Medium | Manufacturing |

**Hearing track (in parallel, never blocking):** §6.4 runs inside F2. Everything beyond alert earcons waits for a manufacturer partnership.

### 10.2 The first three experiments

1. **E1: user discovery and problem ranking (R0).** No technology. It tells us whether the differentiator matters to a payable segment. It is cheapest and kills the most risk.
2. **E2: Wizard-of-Oz attribution test (R1).** A human supplies perfect speaker labels and directions; we measure comprehension and effort against plain captions. **If perfect attribution does not help, imperfect automatic attribution never will.** This step is missing from every previous document.
3. **E3: acoustic feasibility on a 4-mic array (F1).** Real consented recordings of 3–5 person conversations in quiet and café noise. Measure direction error, attribution accuracy, overlap handling and latency. Measure cross-device clock offset if a Bluetooth path is used.

None of these is to be run until the owner approves protocols, consent, ethics and any hardware borrowing or purchase.

---

## Part 11. Final decision

1. **What MONIQ should become:** a conversation-access product for deaf and hard-of-hearing people who rely on captions. It shows **who is speaking, from where, and when someone is addressing you**, on existing glasses and phones, privately and on-device. It is **not** a general "environmental awareness platform".
2. **Differentiator (hypothesis):** reliable speaker attribution, direction and attention cues in real multi-person noise, backed by **published, independently measured** performance on real DHH-relevant data.
3. **First product:** the smallest compelling version in §3.5 (phone + 4-mic array + existing display glasses), for **late-deafened and severe-to-profound hard-of-hearing adults in group settings**.
4. **Ideas to remove:**
   - the Second Sight runtime dependency and adapter;
   - COCO object detection and YOLO in the product path;
   - the five-sink hearing-device framework;
   - smoke alarm as the first audio target;
   - "vehicle approaching" or hazard language;
   - streaming enhanced speech into hearing aids;
   - BSL users as an initial target (without co-design).
5. **Postpone:**
   - environmental sound detection (integrate OS features first);
   - camera and audio-visual fusion;
   - translation and summaries;
   - spatial world model;
   - hearing-aid control beyond earcons;
   - Auracast;
   - custom hardware;
   - a continuous-learning engine.
6. **Retain:**
   - separation from Second Sight;
   - audio-first;
   - evidence over assertion (internally);
   - fail-visible behaviour;
   - supplementary-only safety position;
   - own consented data with independent annotation and sealed holdouts;
   - no hearing-aid claims without device testing;
   - the Hearing track never blocking Vision.
7. **Change:**
   - order of work (users → value → feasibility → build);
   - audio priorities (speech attribution first);
   - DOA requirement (≥ 3–4 mics);
   - reuse plan (method, not code);
   - clock design (measure before abstracting);
   - evidence statuses (internal, not user-facing);
   - architecture (one phone process, no event bus or sink framework yet).
8. **Top three technical risks:**
   1. Attribution accuracy collapses with overlapping speech and reverberation in real rooms.
   2. Glasses platforms do not expose raw multi-microphone audio or an open display SDK, which forces extra hardware.
   3. End-to-end caption latency and Bluetooth coexistence (glasses + aids + array) are not good enough for real conversation.
9. **Top three commercial risks:**
   1. Meta, Apple or EssilorLuxottica ship "who is talking to me" captions at scale and at a subsidised price.
   2. Willingness to pay is weak, and funding routes (Access to Work) are unconfirmed or constrained.
   3. High support costs for an older, hardware-dependent user base on thin hardware margins.
10. **Next steps:**
    - The owner reviews this report.
    - The owner approves the E1 protocol (consent, ethics, recruitment with a DHH charity partner).
    - Then E2, and in parallel the E3 hardware plan and device borrowing list.
    - Engage a regulatory adviser and a privacy (DPIA) adviser early, before any public trial.
11. **Ready for Phase 1?** **No.** Phase 1 as defined (foundation platform) should be **cancelled in its current form** and replaced by R0/R1/F1.
12. **What must be proven before implementation:**
    1. A defined segment ranks group conversation and attribution as a top problem and signals willingness to pay (E1).
    2. Perfect attribution measurably improves comprehension or effort over plain captions (E2).
    3. Commodity microphones achieve pre-registered direction and attribution targets on held-out real recordings (E3).
    4. At least one glasses + phone (+ aid) combination is technically usable by a third-party app (F2).

### Verdict

## **REVISE BEFORE APPROVAL**

**Why not APPROVE WITH CHANGES:** the changes are not small. The core product focus, the work order and most of the Phase 1 scope change.

**Why not REJECT:** the separation from Second Sight, the audio-first insight and the evidence discipline are sound, and there is a credible, evidence-supported unsolved problem (group-conversation attribution) to aim at.

Re-assess after E1–E3, with the results reviewed by someone other than the author of this report.

---

## Appendix: limitations of this review

- **Self-review.** The previous documents and this one share an author.
- **Desk research only.** No users were consulted and no devices were tested. Competitor capabilities come mostly from marketing and press, and many cells are "?".
- **Search limits.**
  - No reliable BSL population figure was found.
  - No caption-glasses sales data was found.
  - The phone-app Auracast origination question is unresolved.
  - Simultaneous phone + glasses + aid connections are unresolved.
  - Glasses raw-microphone access per vendor is unverified.
- **Not legal advice.** Regulatory and licensing statements are not legal advice.
- **Repository facts.** Second Sight facts come from the 2026-12-03 read-only Phase 0 runs. The 34 dependency-blocked tests were not run.

# MONIQ Strategic Reassessment 2.0: product definition and commercial validation

| | |
|---|---|
| Date | 2026-12-03 |
| Status | **STRATEGIC REASSESSMENT ONLY. AWAITING OWNER REVIEW. NO PHASE 1 AUTHORIZATION** |
| Supersedes | Nothing. It **revises** `MONIQ-INDEPENDENT-STRATEGIC-REASSESSMENT.md` (kept unchanged in the same folder) |
| Method | Desk research and reasoning only. No repository was modified, no prototype built, no experiment run, no equipment bought |
| Reviewer caveat | Written by the same assistant that wrote all earlier MONIQ documents. This is a **self-review**. Owner review and external specialist review are still needed |

### Evidence tags

Every substantive statement carries one of these tags.

| Tag | Meaning |
|---|---|
| **[EST]** | Established evidence: verified directly in this project, for example repository facts measured on 2026-12-03 |
| **[EXT]** | External research or product source, with a link. Vendor claims are marked *(vendor)* |
| **[INF]** | Technical inference: my engineering reasoning, not tested |
| **[HYP]** | Commercial or product hypothesis: untested, and must be validated |
| **[OWN]** | Owner decision: not mine to make. Listed again in §12 |

Thresholds written as **⟨proposed: …⟩** are suggestions. They are **not validated** and need owner approval before use.

---

## 0. What changed from the first reassessment

1. **The vision is restored.** MONIQ is environmental intelligence for deaf and hard-of-hearing people. MONIQ Conversation is the **first product slice** of that platform, not a replacement for it (§1–2).
2. **Two important competitors were missing**, and both work on group conversation:
   - **Ava**, which already offers speaker-attributed group captions, either with each person on their own phone or with up to 5 speakers on one iPhone in beta ([Ava help](https://help.ava.me/en/articles/6407811-how-to-caption-different-people-using-one-ava-account-in-group-conversations); [Ava SpeakerID beta](https://intercom.help/ava/en/articles/9715516-speakerid-for-live-captioning-on-mobile-beta)) [EXT].
   - **Phonak Roger On**, a table and pointing remote microphone that helps hearing-aid users in group conversation ([Phonak](https://phonak.com/en-us/hearing-devices/microphones/roger-on)) [EXT].
   
   They weaken the "unsolved problem" claim and sharpen what MONIQ must do differently (§5).
3. **"Four microphones" is no longer treated as a solution.** It is replaced by measurable engineering requirements (§6.5).
4. **No published study was found that measures whether speaker labels improve comprehension of live group conversation for deaf and hard-of-hearing people.** The closest work covers speaker-identifier preferences for multi-speaker video, qualitative small-group captioning needs, and mixed-hearing videoconferencing ([McDonnell et al. 2021](https://arxiv.org/abs/2109.10412); [McDonnell et al. CHI 2023](https://makeabilitylab.cs.washington.edu/media/publications/McDonnell_EasierOrHarderDependingOnWhoTheHearingPersonIsCodesigningVideoconferencingToolsForSmallGroupsWithMixedHearingStatus_CHI2023.pdf)) [EXT]. In that work, participants ask for speaker-identity feedback, but its effect on comprehension is not measured. This gap is the main reason Experiment B exists.
5. **Speaker intelligence is split into four problems** with different difficulty. Published state of the art is weak on two of them:
   - diarisation error is about 24% on the CHiME-6 dinner-party development set, even for strong systems ([NTT CHiME-8](https://arxiv.org/html/2502.09859v1)) [EXT];
   - "talking to me" detection reaches roughly 62–69% on Ego4D ([EgoAdapt](https://arxiv.org/html/2603.18082v1); [Kong et al.](https://par.nsf.gov//servlets/purl/10561844)) [EXT].

---

## 1. Revised MONIQ product definition

> **MONIQ** is an environmental-intelligence system for deaf and hard-of-hearing people. It perceives speech, speakers, sounds and visual surroundings. It works out what matters to the user at that moment. It communicates only that, through accessible visual, haptic and (where appropriate) hearing-device channels, honestly signalling its uncertainty and its limits.

**Properties that hold for every MONIQ product:**

| # | Property | Tag |
|---|---|---|
| P1 | **Assistive, not certified safety.** It never replaces smoke alarms, emergency alerts, interpreters, certified hearing devices or professional care | [OWN] confirmed by the brief |
| P2 | **Attention-budgeted.** More information is not assumed to be better. Every output must earn its place against the cognitive cost of reading it | [INF] supported by small-group captioning research showing that tension ([McDonnell et al. 2021](https://arxiv.org/abs/2109.10412)) [EXT] |
| P3 | **Honest uncertainty.** Unknown is a valid answer; silence never means "nothing is happening" | [INF] carried forward |
| P4 | **Private by default.** On-device processing, no retention by default, minimal identification | [INF], driven by UK GDPR biometric rules (§8) |
| P5 | **Measured before claimed.** No capability is marketed without independent evaluation on realistic recordings | [EST] the Second Sight lesson: 20 of 23 S1 announcements were wrong (assistant-judged) |

---

## 2. Long-term vision versus first product

### 2.1 Two horizons

| | Long-term vision (MONIQ platform) | First product (MONIQ Conversation v1) |
|---|---|---|
| Scope | Speech, speakers, environmental sounds, spatial relationships, visual surroundings, context, attention, change detection | In-person **small-group conversation**: captions plus the **one or two** extra cues that Experiment B shows actually help |
| Sensors | Multi-mic, camera(s), IMU, possibly hearing-device data | Microphone array (+ IMU if head-relative direction is needed) |
| Users | The whole range of deaf and hard-of-hearing people, including BSL users through co-designed features | One validated segment (§4) |
| Outputs | Visual, haptic, hearing-device audio, summaries | Glasses or phone display, plus haptic cue |
| Tag | [OWN] vision | [HYP] to be validated by Experiments A and B |

### 2.2 Guard rails so the first product does not replace the vision

1. **Shared foundations are built for the platform from day one, but only where Conversation itself needs them.** [INF]
   - A common time base and observation record.
   - An attention policy (what to show, when, how prominently).
   - The data-governance model (consent, retention, sealed evaluation).
   - The accessibility output layer.
   - **Not built early:** a speculative general "decision intelligence" engine, a world model, or vision.
2. **A written capability map** (§3.3) shows how each later capability attaches to the same Core contracts. [INF]
3. **Each expansion has its own gate** (§10, later phases):
   - environmental sounds;
   - vision;
   - hearing devices;
   - broader context.
   
   None is cancelled. None is started automatically. [OWN]
4. **Product naming and positioning** should say "MONIQ Conversation, part of MONIQ", not a captioning brand. [HYP]

### 2.3 Why Conversation first (and the honest counter-argument)

**For** [INF/HYP]:
- Conversation is the most frequent, high-frustration situation (to be confirmed by Experiment A).
- It exercises the hardest shared foundations: multi-source audio, time alignment and attention policy.
- It does not require safety claims.
- It has an existing paying market (captioning glasses and apps).

**Against** [INF/HYP]:
- It is the **most contested** space: Ava, the caption glasses, Meta, Apple, Google and Roger (§5).
- A product that is only marginally better than Ava plus cheap glasses may not survive.
- The alternative first product would be **"what am I missing around me"**: name or attention calls plus selected environmental sounds, with direction. That space is less crowded on wearables, but has more safety exposure.
- **Experiment A must rank both. The choice of first product stays open until then.** [OWN]

---

## 3. Architecture and module boundaries

### 3.1 Repository and process shape

| Decision | Recommendation | Tag |
|---|---|---|
| Repository | One independent MONIQ repository (monorepo), packages `moniq_core`, `moniq_conversation`, `moniq_vision`, `moniq_hearing`, `moniq_eval`. Creating it requires the owner | [OWN] / [INF] |
| Process | **One process on the phone** (or the development machine) with in-process calls. No microservices, no message broker | [INF]: real-time latency and battery; one developer team |
| Second Sight | **No dependency, no parent architecture, no shared runtime code.** Second Sight research may be **read** and its ideas re-implemented with a design note crediting the source | [OWN] confirmed by the brief; [EST] 1,363-line core, image-plane only; AGPL YOLO dependency ([Ultralytics](https://www.ultralytics.com/license)) [EXT] |
| Build order | Conversation first. Core grows **only** to serve Conversation's real needs until a second module exists | [INF] avoids speculative abstraction |

### 3.2 Module responsibilities and contracts

| Module | Owns | Does **not** own | Inputs → outputs (contract) | Built when |
|---|---|---|---|---|
| **MONIQ Core** | Session clock and timestamps; sensor orchestration (start, stop, health); observation record (`source, t, t_err, confidence, status, valid_until, provenance`); contextual memory (recent conversation and sound history, time-bounded); **attention policy** (priority, budget, suppression, never-suppress list); presentation planner; degradation monitor | Any model; any perception | Observations in → `PresentationItem` out (text, glyph, haptic, earcon, priority, expiry) | **Minimal** slice in Phase 3, only what Conversation uses |
| **MONIQ Conversation** | Voice activity; ASR; diarisation; (optional, consented) speaker identification; sound-source localisation for speech; addressee estimation; turn-taking and interruption detection; conversation context (topic and summary later) | Environmental sounds; visual scene; device routing | Audio frames (+ IMU, later face tracks) in → `Utterance{text, speaker_cluster, direction?, addressed_to_user?, confidence}`, `TurnEvent` out | First (Phase 3) |
| **MONIQ Vision** | People detection (faces, bodies), active-speaker cues (lip motion), objects, scene context, spatial relations | Anything audio | Video frames in → `VisualObservation{entity, bearing, attributes, confidence}` out | Later, gated (Phase V) |
| **MONIQ Hearing** | Capability discovery for connected hearing devices; accessible audio routing (earcons through OS routes); assistive-listening integrations (e.g. Auracast receive, telecoil-adjacent, remote microphones) where lawful and available | Changing hearing-aid processing; amplification | Core `PresentationItem` (earcon) in → OS audio route out; device capability report | Separate track (Phase H) |
| **MONIQ Eval** | Datasets, manifests, sealed holdouts, metrics, statistics | Production code | Recordings and annotations in → reports out | From Phase 2 (Experiment B analysis) |

**Rules:**
- **Dependency direction:** Conversation, Vision and Hearing depend on Core contracts only, never on each other. [INF]
- **Fusion** (for example, the face that matches an audio direction) lives in a small `moniq_core.fusion` component that consumes both modules' observations. [INF]
- **Over-abstraction check:** no interface is created until two concrete implementations exist or are scheduled within one phase. [INF]
- Earlier documents proposed five hearing-device sink classes and a generic event bus. Both are **withdrawn**. [INF]

### 3.3 Capability map: from vision to modules

| Vision capability | Module | Earliest phase | Gate |
|---|---|---|---|
| Speech and conversations | Conversation | 3 | Experiments A, B |
| Speaker separation (diarisation) | Conversation | 3 | Experiment C |
| Speaker identity (enrolled people) | Conversation (+ consent in Core) | Later (4+) | DPIA and biometric lawful basis (§8) |
| Environmental sounds | Core + new `moniq_sound` (Conversation's audio front end reused) | Phase S (later) | Experiment A ranking; safety review |
| Spatial relationships | Conversation (audio bearings) → Vision (visual bearings) → Core fusion | 3 (audio), V (visual) | Experiment C; Phase V gate |
| Visual surroundings | Vision | Phase V | Owner gate; privacy review |
| Context and memory | Core | 3 (minimal) → later | — |
| Attention and prioritisation | Core | 3 | Experiment B tests attention budgets |
| Relevant changes in surroundings | Core + Sound + Vision | Later | Safety and regulatory review |

---

## 4. Target-user definition

### 4.1 Segments (sizes from sources only; **people with hearing loss ≠ addressable market**)

| Segment | What is known | Fit with MONIQ Conversation | Tag |
|---|---|---|---|
| S1: late-deafened and severe-to-profound adults who rely on captions, socially or professionally active | About 900,000 severely or profoundly deaf people in the UK ([Hearing Link](https://www.hearinglink.org/your-hearing/about-hearing/facts-about-deafness-hearing-loss), undated) | **Best hypothesised fit**: captions are already their main access route | [EXT] size; [HYP] fit |
| S2: working-age adults with hearing loss in meeting-heavy jobs | About 5 million working-age adults with hearing loss ([RNID](https://rnid.org.uk/?p=21269)) | Strong if employers pay (Access to Work, §9) | [EXT] size; [HYP] fit |
| S3: hearing-aid users who struggle in groups | About 2 million aid users of about 6.7 million who could benefit ([Hearing Link](https://www.hearinglink.org/your-hearing/about-hearing/facts-about-deafness-hearing-loss)). Remote microphones such as Roger already target them ([Phonak](https://phonak.com/en-us/hearing-devices/microphones/roger-on)) | Possible as a **visual complement**, not as an audio replacement | [EXT]; [HYP] |
| S4: culturally Deaf BSL users | Distinct group ([RNID](https://rnid.org.uk/wp-content/uploads/2024/04/RNID-It-Does-Matter-Report.pdf)); no reliable count found | English captions may not be the core need. **Not a first-product target**; include in Experiment A as a distinct voice for the long-term vision | [EXT]; [INF] |
| S5: people with tinnitus or mild loss (inside RNID's 18 million) | Mostly well served by aids, OS features and Apple's hearing-aid feature for mild-to-moderate loss, available in the UK since Feb 2025 ([Apple UK](https://apple.com/uk/newsroom/2025/02/hearing-aid-feature-available-today-with-airpods-pro-2)) | Weak fit | [EXT]; [INF] |

### 4.2 Working target definition (to be confirmed or replaced by Experiment A) [HYP]

| Item | Definition |
|---|---|
| **User** | Adults (18+) who rely on captions or lip-reading to follow speech, and who regularly take part in in-person group conversations of 3–6 people |
| **Environment** | Meetings, family meals, restaurants and cafés; moderate noise and reverberation; seated, mostly static groups |
| **Problem** | They lose track of **who** is speaking and **when someone addresses them**, so they miss content and the chance to join in, and they tire quickly |
| **Value proposition** | "Follow and take part in group conversations without asking everyone to install an app or wear a microphone" |
| **Customer (payer)** | The user; an employer via Access to Work (unconfirmed for glasses, §9); universities; later clinics |

---

## 5. Competitive differentiation

### 5.1 Landscape, separating evidence levels

| Category | Product | **Established capability** (documented by the vendor's own help or regulator, or independently reviewed) | **Marketing claim** (vendor, unverified) | **Research only** |
|---|---|---|---|---|
| Phone captioning | **Ava** | Group captions with each participant's phone joining a session (colour per person); single-iPhone SpeakerID up to 5 speakers (beta) ([Ava help](https://help.ava.me/en/articles/6407811-how-to-caption-different-people-using-one-ava-account-in-group-conversations); [beta](https://intercom.help/ava/en/articles/9715516-speakerid-for-live-captioning-on-mobile-beta)) [EXT] | Accuracy levels | — |
| Phone captioning | Google Live Transcribe and Live Caption; Apple Live Captions | Free captions; sound labels in Live Transcribe ([Google](https://blog.google/products-and-platforms/platforms/android/new-features-make-audio-more-accessible-your-phone/)); Apple speaker labels documented only for FaceTime ([HearingTracker](https://www.hearingtracker.com/apps/apple-live-captions)) [EXT] | — | — |
| Captioning glasses | XRAI, Hearview, Even G2, Captify, TranscribeGlass, RayNeo | Captions on glasses; XRAI speaker features in paid tiers ([HearingTracker](https://www.hearingtracker.com/resources/hear-with-your-eyes-five-ar-live-captioning-glasses)) [EXT] | Directional microphones, range and accuracy figures (e.g. Captify, Even) [EXT] *(vendor)* | — |
| AI glasses | Meta Ray-Ban Display | Live captions of speech directed at the wearer; call captions ([Meta](https://about.fb.com/news/2025/09/meta-ray-ban-display-ai-glasses-emg-wristband/); [Meta 2026](https://about.fb.com/news/2026/05/meta-ai-wearables-changing-the-game-for-disabled-people/)) [EXT] | Quality in noise | Meta-affiliated egocentric speaker localisation on glasses ([EasyCom](https://arxiv.org/abs/2107.04174v1); [Jiang et al.](https://arxiv.org/pdf/2201.01928)) [EXT] |
| Hearing assistance | Nuance Audio (FDA-cleared OTC hearing glasses) | Look-direction voice focus; regulatory clearance ([Hearing Review](https://hearingreview.com/hearing-products/hearing-aids/otc/nuance-audio-glasses-get-fda-clearance-eu-certifications)) [EXT] | Comparative benefit | — |
| Hearing assistance | AirPods Pro 2 hearing-aid feature (UK) | OTC, mild to moderate loss, MHRA-registered ([Apple UK](https://apple.com/uk/newsroom/2025/02/hearing-aid-feature-available-today-with-airpods-pro-2)) [EXT] | — | — |
| Assistive listening | Phonak Roger On / Table Mic | Table mode, pointing mode, beam steering via app ([Phonak](https://phonak.com/en-us/hearing-devices/microphones/roger-on); [MultiBeam white paper](https://www.phonak.com/content/dam/phonak/en/documents/evidence/insight_b2b_multibeam_technology.pdf.coredownload.pdf)) [EXT] | "Helps identify where sound is coming from" *(vendor)* | — |
| Conversational AI | Meeting transcribers (e.g. Teams, Otter: not researched here) | Speaker-attributed transcripts for meetings, mostly online or recorded | — | — |
| Research | SpeechCompass (Google) | — | — | 4-mic phone case, 360° localisation and diarisation for captions ([arXiv](https://arxiv.org/abs/2502.08848v1)) [EXT]; BEARING (who is talking to whom, audio direction grounded in vision) ([arXiv 2611.31735](https://arxiv.org/pdf/2611.31735)) [EXT] |

### 5.2 What existing products do **not adequately** provide [INF; each needs confirmation in Experiment A]

1. **Attribution without asking others to do anything.** Ava's multi-phone mode requires other people to join, and its single-phone mode is a 5-speaker beta. Glasses captions mostly lack reliable attribution.
2. **"You are being addressed" cues for in-person groups,** especially from outside the field of view. Meta's "directed at the wearer" filter is the closest, but it filters captions rather than alerting.
3. **Direction-aware presentation on the head**: where to look to lip-read the active speaker.
4. **A combined visual layer for hearing-aid and Roger users** that complements audio rather than competing with it.
5. **Published, independently measured performance in realistic group noise.** No competitor publishes this, as far as the search found.

### 5.3 Defensibility, honestly

| Factor | Assessment | Tag |
|---|---|---|
| Technical | **Weak to moderate.** Localisation and diarisation methods are published (SpeechCompass, CHiME systems). Speaker direction alone is **not** a durable moat | [INF] |
| User experience | **Moderate**, if co-design produces measurably better comprehension at lower cognitive load. That can be copied but takes time | [HYP] |
| Data | **Moderate to strong.** A consented, annotated, deaf- and hard-of-hearing-centred group-conversation dataset with real noise does not exist publicly in that form. Nearest: EasyCom, about 5 hours, restaurant noise, glasses array ([arXiv](https://arxiv.org/abs/2107.04174v1)) | [EXT] + [INF] |
| Distribution | **Weak today.** Incumbents own opticians (EssilorLuxottica), audiology (Sonova/Phonak) and app stores (Apple, Google, Meta). Partnerships are the realistic route | [INF] |
| Cost | Competitors' glasses run from about $377 to $2,000 and phone captions are free. MONIQ cannot win on price without manufacturing scale | [EXT] + [INF] |
| Switching barriers | Low for apps. Moderate once hardware is bought, or with employer contracts and personal speaker enrolment | [HYP] |

**Conclusion** [INF/HYP]: MONIQ's defensible position would be **trust plus measured outcomes plus integration**. That means being the system an employer, university or clinic can buy with published evidence, and that works with the user's existing aids, Roger microphones and glasses. Speaker direction is a feature, not a moat.

---

## 6. Speaker-intelligence technical assessment

### 6.1 The four problems

| | **1. Diarisation** | **2. Speaker identification** | **3. Sound-source localisation** | **4. Addressee detection** |
|---|---|---|---|---|
| Meaning | "Who spoke when", with anonymous labels (Speaker A/B/C) consistent within a session | "This is Sarah": matching a voice to an enrolled identity, across sessions | "Speech is coming from 40° left" (bearing, possibly distance) | "This utterance is directed at the user" |
| Inputs | Audio (single or multi-channel); optionally direction and face tracks | Audio + **enrolled voiceprints** (biometric) | Synchronised multi-mic audio with known geometry; IMU for head-relative bearings | Audio (prosody, name, words) + direction + head pose and gaze; ideally vision (faces looking at the user) |
| Difficulty | **High in real groups.** About 24% DER on the CHiME-6 dinner-party dev set for strong systems ([NTT](https://arxiv.org/html/2502.09859v1)) [EXT]; speaker-attributed WER still over about 20% on AMI without oracle diarisation ([review](https://arxiv.org/pdf/2507.18161v2)) [EXT] | Moderate technically for a few enrolled speakers in clean audio; **high** in overlap and noise. **Legally heavy** (§8) | Moderate for one static talker; **high** with reverberation, overlap, movement and small apertures ([Grinstein et al. on dynamic, reverberant localisation](https://arxiv.org/pdf/2311.16927)) [EXT] | **Very high.** Ego4D "talking to me": about 62% accuracy / 67% mAP ([EgoAdapt](https://arxiv.org/html/2603.18082v1)), about 69% ([Kong et al.](https://par.nsf.gov//servlets/purl/10561844)) [EXT] |
| Metrics | DER (miss, false alarm, confusion), JER; speaker-count error; cpWER for attributed captions | Identification accuracy; false-accept and false-reject rates (EER); open-set rejection | Bearing error (median, p90); front-back confusion rate; multi-source resolution; localisation latency | Precision and recall of "addressed to user"; false alerts per hour; detection latency from utterance onset |
| Failure modes | Over- or under-counting speakers; swaps after overlap; labels drifting over time | **Mislabelling a person** (socially harmful); misuse to identify bystanders | Reflections producing phantom bearings; front-back flips; bearing jumps during overlap; head movement mistaken for speaker movement | False "addressed" alerts (fatigue, then switched off); misses (the user ignores a person, socially costly) |
| Dependencies | VAD; optionally localisation (direction strongly helps in static groups [INF]) | Diarisation; consent framework; secure storage | Array hardware; synchronisation; calibration; IMU | Diarisation + localisation + head pose; probably vision for gaze |
| **Needed for first product?** | **Yes**, at least within-session anonymous labels, **if Experiment B shows labels help** | **No.** Postpone: biometric and legal cost is high and benefit unproven | **Conditional.** Only if Experiment B shows direction adds benefit over diarisation alone | **Conditional, as a research track.** Experiment B measures its *value* with a perfect wizard; feasibility is very uncertain [INF] |

### 6.2 Microphone geometry and aperture [INF]

- The maximum time difference between two microphones is d/c.
  - On a glasses frame with about 14 cm temple-to-temple spacing, that is about 0.41 ms: about 6.5 samples at 16 kHz, or about 20 samples at 48 kHz.
  - Coarse sampling limits angular resolution, so localisation should run at **≥ 48 kHz** or use sub-sample interpolation.
- **Spatial aliasing** starts at about c/(2d).
  - At 14 cm that is about 1.2 kHz.
  - At a 2 cm intra-cluster spacing it is about 8.6 kHz.
  - A mix of short and long baselines is advisable.
- **Front-back ambiguity** is inherent to linear (2-mic) arrays ([Google Research](https://www.research.google/blog/making-group-conversations-more-accessible-with-sound-localization/)) [EXT]. It can be resolved by a non-collinear geometry, by head rotation plus IMU, or by vision.
- **Placement options:**
  - **head-worn** (on the frame): head-relative bearings, but small aperture and head-shadow effects;
  - **table-centred** (like Roger Table Mic or SpeechCompass): large aperture and stable geometry, but bearings must be converted to the user's frame;
  - **phone in hand or pocket**: poor and variable.
  
  Experiment C compares them.

### 6.3 Synchronisation and calibration [INF]

- All channels used for time-difference methods must share **one sample clock**. Two Bluetooth devices do not.
- So localisation channels must come from **one ADC/codec device** (one USB array or one glasses audio subsystem).
- **Cross-device alignment** (array to phone camera or IMU) only needs about 10–50 ms accuracy for display. It must still be measured.
- **Calibration:** known geometry (manufacturing tolerance), per-channel gain and phase matching, and the array-to-head transform for a table array. Each needs a test procedure.

### 6.4 Room acoustics, overlap and movement [INF] (+ [EXT] where cited)

- **Reverberation** (RT60 0.3–0.8 s in typical rooms) produces reflections that bias GCC-PHAT peaks. Accuracy must be reported per RT60 band.
- **Overlapping speech** is common in natural conversation and is where diarisation errors cluster (CHiME results above) [EXT]. Bearings during overlap need multi-source methods or must be reported as "overlap".
- **Movement:** head rotation changes every bearing. The IMU must compensate, otherwise the display shows speakers jumping around. Speaker movement requires tracking with a time-to-live (the one Second Sight idea worth re-implementing [EST]).

### 6.5 Proposed engineering requirements (all **⟨proposed⟩**, need owner approval; **not validated**)

| ID | Requirement | Condition |
|---|---|---|
| R-LOC-1 | Bearing error median ≤ ⟨15°⟩, p90 ≤ ⟨30°⟩ for a single active talker | 1–3 m, RT60 ⟨0.3–0.7 s⟩, babble SNR ⟨0–10 dB⟩ |
| R-LOC-2 | Front-back confusion ≤ ⟨5%⟩ of utterances | Same |
| R-LOC-3 | Two simultaneous talkers ≥ ⟨45°⟩ apart are both reported in ≥ ⟨70%⟩ of overlap frames, or overlap is flagged | Same |
| R-LOC-4 | Bearing available ≤ ⟨300 ms⟩ after speech onset (p95) | — |
| R-SYNC-1 | Inter-channel skew ≤ ⟨1 sample at 48 kHz⟩, stable over ⟨60 min⟩ | Lab measurement |
| R-SYNC-2 | Audio-to-IMU or camera alignment error ≤ ⟨20 ms⟩ (p95) | Lab measurement |
| R-DIA-1 | DER ≤ ⟨X%⟩ for 3–5 seated talkers. Set X only after Experiment B shows how much attribution error users tolerate | Realistic recordings |
| R-DIA-2 | Speaker-count error ≤ ⟨1⟩ in ≥ ⟨90%⟩ of sessions | — |
| R-ADR-1 | If addressee cues ship: precision ≥ ⟨P⟩ at ≤ ⟨F⟩ false alerts per hour. P and F come from Experiment B tolerance data | — |
| R-CAP-1 | Caption display latency p95 ≤ ⟨1.5 s⟩ from end of word | — |
| R-HEAD-1 | Head-relative bearing error is not worse than R-LOC-1 + ⟨10°⟩ during head rotation ≤ ⟨60°/s⟩ | IMU compensation |

**Key principle:** requirements specify **performance under stated conditions**. A microphone count is a design choice, made only after Experiment C. [INF]

---

## 7. Experimental protocols (design only; **not to be run without owner approval**)

General conditions for all three:
- ethics review, through a university partner's research ethics committee or an independent one ⟨owner decides⟩;
- accessible information sheets (plain English, BSL video versions, captioned);
- choice of communication support for every participant;
- the right to withdraw;
- payment benchmarked to NIHR public-involvement rates, about £27.50/hour since Dec 2025 ([UCL/NIHR](https://www.ucl.ac.uk/joint-research-office/news/2025/dec/nihr-increases-payment-rates-public-involvement-research); [ARC EoE](https://arc-eoe.nihr.ac.uk/sites/default/files/documents/ARC%20EoE%20Public%20Contributor%20Reimbursement%20Guide%20June%202026.%20Version%206.pdf)) [EXT];
- a deaf or hard-of-hearing co-researcher or advisory panel involved in design ⟨recommended⟩ [INF].

### 7.A User interviews and diary study (Phase 1: problem validation)

| Element | Specification |
|---|---|
| **Research questions** | RQ-A1: Which everyday situations cause the most missed information, effort and exclusion for each segment? RQ-A2: In group conversations, what exactly fails: content, **who**, **where**, **being addressed**, pace, or the cost of joining in? RQ-A3: How do current tools (Ava, OS captions, caption glasses, aids, Roger, interpreters) perform, and why are they abandoned? RQ-A4: Willingness to pay, payer, and acceptable form factor? RQ-A5: How does "Conversation" compare with "what am I missing around me" (attention calls, environmental sounds)? |
| **Participants** | 4 groups: G1 late-deafened or severe-to-profound caption users; G2 working-age meeting-heavy adults with hearing loss; G3 hearing-aid (± Roger) users who struggle in groups; G4 BSL users (vision input only). Recruit through charities ⟨RNID, Hearing Link, BDA, local deaf clubs: owner approval⟩, audiology contacts and social media. Mix ages, genders, regions; include current caption-glasses users |
| **Sample size rationale** | Qualitative. About 12 interviews per homogeneous group commonly reach thematic saturation ([Guest, Bunce & Johnson 2006](https://doi.org/10.1177/1525822X05279903)) [EXT]. **Proposal:** ⟨10–12⟩ per group for G1–G3, ⟨6–8⟩ for G4, total ⟨36–44⟩ interviews. Diary: ⟨8–10⟩ per group for G1–G3 (⟨24–30⟩), allowing about 20% attrition [INF] |
| **Method** | (1) 60–75 min semi-structured interview (critical-incident technique: the last 3 group conversations); (2) 14-day diary via an accessible app or messaging, with a prompt after each group conversation or missed-sound event (situation, people, noise, what was missed, consequence, effort 1–7, tools used); (3) a 30-min debrief; (4) optional ranking card-sort of 10 candidate capabilities **including** environmental-awareness ones. Interviewers are trained in deaf awareness; communication support is provided |
| **Control** | Not a controlled experiment. Bias controls: **pre-registered interview guide** with no leading mention of MONIQ features until the final card-sort; two independent coders; a disconfirming-evidence search |
| **Outcome measures** | Frequency (events/week) × impact (effort, missed content, exclusion) per situation; failure-type distribution (who / where / addressed / content / pace); tool usage and abandonment reasons; ranking of capabilities; willingness-to-pay indicators (current spend, Van Westendorp-style price questions [INF], payer) |
| **Success criteria ⟨proposed⟩** | In ≥ ⟨2 of 3⟩ target groups (G1–G3), group conversation ranks in the top ⟨2⟩ situations by frequency × impact; **and** "who is speaking" or "being addressed" is among the top ⟨3⟩ failure types in ≥ ⟨50%⟩ of diary group-conversation entries; **and** ≥ ⟨30%⟩ of participants report current or intended spending on captioning or assistive tools ≥ ⟨£X⟩ |
| **Failure criteria** | Group conversation is not top-2 in any group; **or** content accuracy (word errors) dominates over attribution and addressing (then the problem is ASR quality, and MONIQ has no edge); **or** environmental awareness clearly outranks conversation (switch first product, §2.3) |
| **Ethics and consent** | Written or BSL-video consent; separate consent for diary, audio recording and quotations; safeguarding procedure; no clinical claims |
| **Privacy and retention** | Interviews recorded only with consent, transcribed, then **audio deleted after ⟨30 days⟩**; transcripts pseudonymised; diary data on a UK/EU-hosted service with a DPA; no third-party voices recorded in the diary (text only); retention of pseudonymised data ⟨24 months⟩ |
| **Budget estimate** [HYP] | Payments: about 44 × 1.25 h × £27.50 ≈ £1.5k; diary 30 × ⟨£80⟩ ≈ £2.4k; debriefs ≈ £0.8k. Communication support: BSL interpreters about £144–£202 minimum per 3-hour booking (Bristol rates; two interpreters for ≥ 1 h continuous) ([Bristol](https://www.bristol.gov.uk/people-communities/guide-to-our-bsl-interpreting-service)) [EXT] → ⟨£3–6k⟩; CART or lipspeakers ⟨£2–4k⟩. Transcription ⟨£1–2k⟩; ethics and admin ⟨£0.5–2k⟩. **Total direct cost ≈ £11–19k**, plus researcher time (about 8–12 person-weeks) |
| **Decision** | Pass → design Experiment B around the top-ranked failure types. Fail → re-scope the first product (environmental awareness, or a different segment), or stop |

### 7.B Wizard-of-Oz comparison (Phase 2: value validation)

| Element | Specification |
|---|---|
| **Research questions** | RQ-B1: With **perfect** information, does speaker identity, direction or addressee cueing improve comprehension, participation or effort over plain captions? RQ-B2: Which single addition gives the largest gain, and do additions combine or interfere? RQ-B3: How much **error and latency** can users tolerate before a cue becomes worse than none? (This sets R-DIA-1, R-ADR-1 and R-CAP-1.) |
| **Participants** | Segment(s) that passed Experiment A; adults who rely on captions. Exclude people who cannot read captions comfortably at the presentation size |
| **Sample-size rationale** [INF] | Within-subject comparisons. A paired comparison at α = 0.05, power 0.80 needs about 15 participants to detect a large effect (dz ≈ 0.8) and about 34 for a medium effect (dz ≈ 0.5) (standard power calculation). **Proposal:** ⟨24–36⟩ completers, with Holm correction for the planned contrasts. A pilot of ⟨4–6⟩ first, to estimate variance and fix materials |
| **Method** | **Part B1 (controlled):** pre-recorded, scripted-but-natural 4–5 person conversations (video withheld or shown as a wide shot, to mimic seated position), played over a calibrated multi-speaker loudspeaker layout around the participant with café babble at ⟨2⟩ SNR levels. Captions are **human-corrected** text in all conditions, so only the added cues differ. Presented on ⟨phone screen and one borrowed display-glasses model⟩. **Part B2 (live):** semi-structured group task (e.g. a planning game) with 3–4 trained confederates and the participant. A **wizard operator** labels speaker, direction and "addressed to you" in real time with a keyboard tool; a stenographer or CART provides captions |
| **Conditions (Latin-square ordered)** | **C0 control:** plain captions. **C1:** + speaker identity (colour/label). **C2:** + speaker direction (edge glyph). **C3:** + addressee cue (glyph + haptic). **C4:** C1+C2+C3. Degraded variants of the best cue: **D1** ⟨10%⟩ / **D2** ⟨25%⟩ label errors; **L1** + ⟨1 s⟩ added cue latency |
| **Outcome measures** | **Comprehension:** content questions per segment (% correct) and **attribution questions** ("who proposed X?"). **Missed information:** free recall of key points against a script checklist. **Participation (B2):** number of turns taken, response latency when addressed, missed direct questions (video-coded by blinded coders). **Cognitive load:** NASA-TLX (raw) after each condition [EXT: NASA-TLX is a standard instrument]. **Preference:** ranking + 7-point usefulness; semi-structured feedback. **Gaze or attention (optional):** where the participant looks (eye tracking, if available) |
| **Success criteria ⟨proposed⟩** | At least one of C1–C3 improves attribution or comprehension accuracy over C0 by ≥ ⟨10 percentage points⟩ **or** reduces NASA-TLX by ≥ ⟨10 points⟩, with a Holm-corrected p < 0.05, **and** is preferred over C0 by ≥ ⟨65%⟩; **and** its benefit survives degradation level ⟨D1⟩ |
| **Failure criteria** | No condition beats C0 meaningfully; **or** benefits vanish at realistic error rates (D1); **or** combined cues (C4) increase load and reduce comprehension without any single cue helping → **do not build speaker intelligence**; reconsider MONIQ's first product |
| **Ethics and consent** | Consent for video recording of sessions (for coding); confederates are paid and consented; participants may skip any condition; fatigue breaks every ⟨20 min⟩ |
| **Privacy and retention** | Recordings stored encrypted, pseudonymised; **raw video deleted after coding and verification ⟨90 days⟩**; coded data kept ⟨24 months⟩; no external upload |
| **Budget estimate** [HYP] | Participants 36 × ⟨2.5 h⟩ × £27.50 ≈ £2.5k + travel ⟨£1.5k⟩; confederates ⟨£2–3k⟩; CART or stenography ⟨£3–5k⟩; stimulus production (scripting, recording 4–5 actors) ⟨£3–6k⟩; room and loudspeaker hire or university lab ⟨£1–4k⟩; display glasses borrowed or ⟨one unit ≈ £400–800 if purchase approved⟩; wizard tool (small internal build: **needs owner approval**, since the brief forbids building prototypes now) ⟨1–2 person-weeks⟩; blinded video coding ⟨£2–3k⟩. **Total direct ≈ £15–25k** + about 10–14 person-weeks |
| **Decision** | The ranked cue(s) with demonstrated value define the **MONIQ Conversation v1 feature set** and the error and latency budgets for Experiment C. No value → stop speaker-intelligence investment |

### 7.C Four-microphone feasibility research (Phase 4 entry research; **only if A and B pass**)

The name follows the brief. The experiment **tests whether** four microphones, in specific geometries, meet the requirements in §6.5. It does not assume they do.

| Element | Specification |
|---|---|
| **Research questions** | RQ-C1: Can commodity arrays meet R-LOC/R-SYNC in realistic rooms? RQ-C2: Which placement (table-centred, head-worn, hybrid with IMU) works best for the cues Experiment B validated? RQ-C3: What DER and addressee accuracy do current open methods reach on this data, compared with Experiment B's tolerance limits? RQ-C4: What latency and phone compute does it cost? |
| **Participants** | Talkers: ⟨20–30⟩ adult volunteers (hearing and deaf/hard-of-hearing, varied voices, accents, ages) in groups of 3–5; a wearer (the person wearing the head array), preferably a deaf or hard-of-hearing participant |
| **Sample-size rationale** [INF] | Engineering measurement. Precision of bearing-error percentiles needs ≥ ⟨300–500⟩ utterances per condition cell (rooms × placement × noise). ⟨6–8⟩ sessions × ⟨30 min⟩ × ⟨3⟩ rooms gives about ⟨10–12 h⟩ of multi-channel data. **Hold-out:** whole sessions in a separate room, sealed and scored once |
| **Method** | Rooms: ⟨quiet office, meeting room, café or restaurant (permission)⟩ with RT60 measured. Arrays: (i) table 4-mic circular (commodity USB array); (ii) 4 mics on a glasses-frame mock-up wired to one multichannel ADC; (iii) 2-mic frame + IMU. **Ground truth:** close-talk lapel mics per talker (for VAD, diarisation and transcripts); fixed seat positions surveyed with a tape and protractor or optical tracking; head pose via IMU + video; addressee labels annotated from video by ⟨2⟩ independent annotators (kappa reported). Algorithms: classical GCC-PHAT/SRP-PHAT baselines plus open diarisation; **no training on the hold-out** |
| **Control** | Oracle baselines (lapel-derived VAD, surveyed positions) as upper bounds; a 2-mic array as a lower-bound comparison |
| **Outcome measures** | §6.5 metrics per condition; DER, cpWER; addressee precision and recall; latency; phone CPU, battery and thermal (if run on a phone) |
| **Success criteria ⟨proposed⟩** | At least one placement meets **all** R-LOC and R-SYNC requirements, and DER or addressee performance is within Experiment B's tolerated error, on the **sealed hold-out room** |
| **Failure criteria** | No placement meets R-LOC-1/2 in the café condition; **or** DER is above the tolerated error by more than ⟨1.5×⟩; **or** compute exceeds the phone budget ⟨X% CPU⟩ |
| **Ethics and consent** | Recording third parties' voices and faces: written consent from **every** person recorded; **no recording of the public** (café sessions booked privately or after closing); a DPIA before recording |
| **Privacy and retention** | Recordings are personal data (voice, and face if video); not used for speaker identification; stored encrypted, locally; a consent tier for whether data may be kept as a long-term evaluation set ⟨owner decision⟩; deletion on request |
| **Budget estimate** [HYP] | Arrays and ADC ⟨£300–1,500⟩; lapel mics and recorder ⟨£500–1,500⟩; frame mock-up ⟨£200–800⟩; room hire ⟨£1–3k⟩; talker payments 30 × ⟨2 h⟩ × £27.50 ≈ £1.7k; annotation ⟨£4–8k⟩. **Total direct ≈ £8–17k** + about 12–20 engineer-weeks. **All equipment purchases need owner approval** |
| **Decision** | Pass → authorise **considering** a Phase 3 prototype with the chosen placement. Fail → change sensing (e.g. add vision for attribution, or a table device), narrow the use environment, or stop |

**Ordering note:** the brief numbers this "Phase 4". However, a minimal technical feasibility check is needed **before** a prototype is worth building. §10 therefore places a light version (C-lite: lab rooms only, table array only) at Phase 3 entry and the full version as Phase 4. [INF] [OWN]

---

## 8. Privacy, safety and regulatory assessment

### 8.1 Accessibility assistance versus certified safety

| Rule | Tag |
|---|---|
| MONIQ never claims to replace smoke alarms, emergency alerts, certified hearing devices, interpreters or any safety equipment. This appears in onboarding, packaging, the app store listing and settings | [OWN] (brief) |
| No hazard wording ("danger", "vehicle approaching", "safe") in any product before a hazard analysis and specialist review | [INF] |
| Degraded states are always shown: "direction unavailable", "captions paused", "battery low: alerts off" | [INF] |
| Environmental-sound features (later) are labelled **supplementary** and are subject to a failure-mode analysis (missed versus false alert) | [INF] |

### 8.2 Data protection (UK GDPR, DPA 2018)

| Topic | Assessment | Tag |
|---|---|---|
| Bystander audio | Live transcription processes third parties' speech. Personal use may fall under the household exemption, but MONIQ the **company** is a controller or processor for anything it processes off-device. The ICO has no smart-glasses-specific guidance and is not planning one ([Hunton/MLex](https://www.hunton.com/news/expanding-ai-smart-glasses-market-set-to-test-uk-privacy-law)); the EDPB adopted a smart-glasses statement in Oct 2026 ([LexisNexis](https://www.lexisnexis.co.uk/legal/news/edpb-adopts-statement-on-data-protection-implications-of-smart-glasses)) | [EXT] |
| Voice biometrics | Voice data used to **uniquely identify** someone is special-category biometric data, and explicit consent is likely the only valid condition. The ICO's own example is meeting transcription that attributes speech to named attendees ([ICO biometric guidance](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/guidance-on-biometric-data/biometric-recognition); [Taylor Wessing summary](https://www.taylorwessing.com/de/global-data-hub/2023/november---facial-recognition-technology-biometrics-and-monitoring/uk-icos-draft-guidance-on-biometric-data)) | [EXT] |
| Consequence: diarisation versus identification | **Anonymous, within-session diarisation** that is not used to identify people is likely **not** special-category data. **Speaker identification with enrolled voiceprints is**, and needs explicit consent **from each enrolled person** (not just the user). That is a strong reason to postpone identification | [INF]; **needs legal advice** |
| Data minimisation | Process on-device; keep no audio by default; transcripts kept only if the user saves them; no cross-session voiceprints; session speaker labels discarded at session end | [INF] |
| Encryption | At rest (device keystore) for any saved transcript; in transit (TLS) for any opted-in cloud ASR; key deletion on account deletion | [INF] |
| Transparency | A visible indicator on the glasses or phone; an optional "captioning in use" card or screen the user can show; guidance for the user on telling others | [INF]; ICO connected-device signalling ([Pinsent Masons](https://www.pinsentmasons.com/out-law/news/ico-smart-glasses-privacy-risks-uk-employers)) [EXT] |
| Restricted venues | Courts, some workplaces, hospitals and schools may prohibit recording devices (reported HMCTS ban on Meta glasses: commentary, not verified at source) | [EXT, unverified] |
| DPIA | Required before any field trial or launch (high-risk processing of third-party data with new technology) | [INF]; **needs specialist review** |

### 8.3 Product regulation

| Claim or feature | Likely regulatory implication | Tag |
|---|---|---|
| "Captions conversations" / "shows who is speaking" (communication access) | Probably **not** a medical device if no medical purpose is claimed. Intended purpose decides ([MHRA software guidance](https://www.gov.uk/government/publications/medical-devices-software-applications-apps)) | [EXT] + [INF]; **needs regulatory advice** |
| "Helps people with hearing loss hear / compensates for hearing loss", amplification, or changing hearing-aid settings | Likely a medical device / hearing aid. Compare the Apple feature's MHRA registration and OTC framing ([Apple UK](https://apple.com/uk/newsroom/2025/02/hearing-aid-feature-available-today-with-airpods-pro-2); [UK policy](https://www.gov.uk/government/publications/hearing-aids-in-the-uk/hearing-aids-in-the-uk-policy-statement)) | [EXT]; **regulatory advice required** |
| Safety alerts (alarms, vehicles) | Possible safety-critical classification; liability exposure | [INF]; **legal and regulatory advice required** |
| Hardware sold under the MONIQ brand | Product safety, radio equipment, battery and UKCA/CE marking, WEEE | [INF]; avoided if MONIQ ships software on third-party certified hardware |
| "Compatible with [brand] hearing aids" | Must be device-tested; manufacturer trademark and partnership terms | [INF]; legal review |
| Accessibility marketing ("improves comprehension by X%") | Requires substantiation (advertising standards) from independent evaluation | [INF]; legal review |

### 8.4 Claims requiring specialist advice (summary)

1. Medical-device status of each feature claim.
2. Biometric processing for speaker identification.
3. The DPIA and the bystander lawful basis for company-side processing.
4. Hearing-aid compatibility claims.
5. Safety and alert features and liability.
6. Advertising substantiation.
7. Research ethics approval route.
8. The AGPL position if any Ultralytics code is ever used ([Ultralytics](https://www.ultralytics.com/license)).

---

## 9. Commercial feasibility assessment

### 9.1 Market model (parameters, not conclusions)

**The size of the population with hearing loss or tinnitus (over 18 million UK, [RNID](https://rnid.org.uk/what-we-do/data-and-evidence/deafness-and-hearing-loss-prevalence/)) is not the addressable market.** [EXT] + [INF]

The model below is a template. Each parameter is unknown until measured.

```
Serviceable market (users)  = N_segment × f_relies_on_captions × f_frequent_group_conversation × f_smartphone_and_glasses_ok
Obtainable (users, year k)  = Serviceable × reach_k × trial_rate × conversion × retention
Revenue_k                   = Obtainable × (subscription_price × 12 + hardware_margin_per_new_user)
```

| Parameter | Current knowledge | How to measure | Tag |
|---|---|---|---|
| N_segment (UK S1) | About 900k severe or profound ([Hearing Link](https://www.hearinglink.org/your-hearing/about-hearing/facts-about-deafness-hearing-loss)); S2 about 5 million working-age ([RNID](https://rnid.org.uk/?p=21269)) | Sources | [EXT] |
| f_relies_on_captions, f_frequent_groups | Unknown | Experiment A plus a follow-up survey (n ≈ ⟨300–500⟩) | [HYP] |
| Willingness to pay | Price points exist (Ava ~$10–15/month for premium hours ([App Store](https://apps.apple.com/us/app/ava-transcribe-voice-to-text/id1030067058)); XRAI $15/$30 a month; glasses $377–$2,000); **no sales volumes found** | Experiment A price questions; later pre-orders and paid pilots | [EXT] + [HYP] |
| Retention | Unknown; abandonment risk for head-worn assistive tech is documented qualitatively ([Goodman et al. 2019](https://soundability.eecs.umich.edu/img/portfolio/Goodman_SocialTensionsWithHMDS_2019.pdf)) | Phase 5 field trial | [EXT] + [HYP] |

**Illustrative scenario** [HYP, purely arithmetic, not a forecast]:
- UK S1+S2 serviceable 100k users, 5% obtainable = 5,000 subscribers × £20/month ≈ £1.2m ARR.
- Reaching **£100m ARR** at the same price requires about 420,000 subscribers. That is international scale in several markets.
- **A billion-pound outcome is not supported by any current evidence.** It would require platform success across conversation, environment and hearing, internationally, or a strategic acquisition. That is a vision, not a model. [INF]

### 9.2 Hardware versus software economics [HYP]

| Model | Pros | Cons |
|---|---|---|
| **Software on third-party glasses + phone** (recommended to test first) | No manufacturing, certification or inventory; high gross margin on subscription | Dependence on glasses SDKs and roadmaps; platform risk (e.g. Meta closes access) |
| Bundled resale of partner glasses | Simpler purchase for users and employers | Thin margin; stock; returns; support |
| Own hardware | Control of mics and sensing | Capital, certification, supply chain, support; incumbents' scale. **Not justified now** |
| Accessory microphone array (if Experiment C shows a table or wearable array is needed) | Solves the sensing gap; possible margin | Hardware business after all: a manufacturing partner is required |

**Support costs** [HYP]: onboarding older users, pairing glasses and aids, and phone fragmentation. These are likely a major cost and must be measured in Phase 5. **Maintenance:** OS and SDK churn on 2+ phone platforms and N glasses models.

### 9.3 Distribution and partnerships [HYP]

1. **Employers / Access to Work (UK).** GOV.UK lists communication support ([GOV.UK](https://www.gov.uk/access-to-work)). Funding of glasses is claimed only by a vendor ([XRAI](https://knowledge.xrai.glass/uk-employees-access-to-work)), and the scheme is under pressure ([RNID 2026](https://rnid.org.uk/2026/04/new-research-highlights-widespread-failings-of-access-to-work/)) [EXT]. **Verify with DWP before relying on it.**
2. **Universities** (disability services). Not researched; to investigate.
3. **Audiology** (NHS and private) and **hearing-device makers.** Partnerships could open routes into MONIQ Hearing and distribution, but incumbents may see MONIQ as competition.
4. **Glasses makers with open SDKs:** co-marketing.
5. **Charities:** co-design and trust (**not** primarily a sales channel).

### 9.4 Barriers to adoption [HYP]

- Stigma and social acceptability of head-worn devices ([Goodman et al. 2019](https://soundability.eecs.umich.edu/img/portfolio/Goodman_SocialTensionsWithHMDS_2019.pdf)) [EXT].
- Prescription lens needs.
- Battery life.
- Cost.
- Free alternatives that are "good enough".
- Bystander objections.
- Venue bans.

---

## 10. Phased development roadmap

**Rules:**
- No phase automatically authorises the next. Each transition requires a written owner decision. [OWN]
- Costs are rough direct-cost **hypotheses** in GBP, excluding salaries unless stated. [HYP]

| Phase | Objective | Entry criteria | Exit criteria | Dependencies | Cost (direct, rough) | Failure conditions |
|---|---|---|---|---|---|---|
| **0. Strategic and technical audit** (current) | Understand Second Sight, the market and risks | — | Owner accepts or amends this document; decisions in §12 taken | — | £0 (desk) | Owner rejects the direction |
| **1. Problem validation** (Experiment A) | Confirm the problem, segment and payer | Ethics approval; recruitment partners; budget | §7.A success criteria met; ranked problem list; segment chosen | Charity partners; communication support | ≈ £11–19k + 8–12 person-weeks | §7.A failure criteria |
| **2. Value validation** (Experiment B) | Show which cue(s) improve outcomes and their error tolerances | Phase 1 passed; wizard tool approved; stimuli ready | §7.B success criteria met; v1 feature set and error budgets frozen | Phase 1 segment; lab space; CART | ≈ £15–25k + 10–14 person-weeks | §7.B failure criteria |
| **3. Conversational-intelligence prototype** | Build the minimal Conversation + Core slice delivering the validated cue(s) | Phase 2 passed; **C-lite** (table array, lab rooms) shows R-LOC feasible; MONIQ repository created; licences cleared | Prototype runs 30-minute sessions; fail-visible states; latency within R-CAP-1 in the lab; code reviewed | Display SDK access; hardware purchases approved | ≈ £5–15k hardware + 2 engineers × ⟨3–4 months⟩ | Cannot meet latency or stability; SDK access blocked |
| **4. Technical validation in realistic environments** (full Experiment C) | Measure against §6.5 on a sealed hold-out in real rooms | Phase 3 exit; DPIA; consent | All R-* requirements met on the hold-out, or documented deviations accepted by the owner | Annotators independent of the developers | ≈ £8–17k + 12–20 engineer-weeks | §7.C failure criteria |
| **5. Independent user evaluation** | Field trial with independent evaluators | Phase 4 passed; ethics; support plan; insurance | Pre-registered outcomes: comprehension and participation gains persist in real life over ⟨4–6 weeks⟩; retention ≥ ⟨X%⟩; no serious harms; willingness-to-pay validated (paid pilots or letters of intent) | Independent evaluator (university) | ≈ £30–80k | Users abandon; no measurable benefit; harms |
| **Later S: environmental sounds** | Supplementary sound awareness | Experiment A ranks it; safety review | Own evaluation per class; false alerts per hour within budget | Core attention policy | TBD | Safety review fails |
| **Later V: Vision** | Active-speaker and scene context | Phase 5 shows audio-only limits that vision would fix; privacy review | Measured gain in attribution or addressee accuracy | Camera access; DPIA update | TBD | No gain worth the privacy cost |
| **Later H: Hearing** | Earcon routing → assistive-listening integrations → partnerships | Device-test plan (prior report §6.4) approved; devices borrowed | Device-level compatibility matrix; no claims beyond tested devices | Manufacturer cooperation for anything beyond OS routing | TBD | Platform restrictions block everything beyond OS audio |
| **Later C+: broader context** | Summaries, memory, change detection | Platform stable | — | — | TBD | — |

---

## 11. Risks, assumptions and unresolved decisions

### 11.1 Top risks

| # | Risk | Type | Likelihood / impact [INF] | Mitigation |
|---|---|---|---|---|
| T1 | Diarisation or addressee accuracy in real groups is below users' tolerance | Technical | High / High | Experiment B sets tolerance first; Experiment C measures; narrow the environment |
| T2 | Glasses platforms do not expose a display SDK and/or raw multi-mic audio | Technical | Medium / High | Experiment C compares table arrays; choose glasses with open SDKs |
| T3 | Latency and Bluetooth coexistence (glasses + aids + array) | Technical | Medium / Medium | Single-ADC array; measure in Phase 3 |
| C1 | Meta, Apple, Google or Ava ship "who said what" cheaply or for free | Commercial | High / High | Compete on measured outcomes, integration and B2B trust, not features |
| C2 | Weak willingness to pay; employer funding unavailable | Commercial | Medium / High | Experiment A pricing; early DWP and employer conversations |
| C3 | Support and maintenance costs exceed subscription margins | Commercial | Medium / Medium | Measure in Phase 5; limit supported devices |
| R1 | Bystander or privacy backlash; venue bans | Regulatory / social | Medium / Medium | On-device, no retention, visible indicator, no identification |
| R2 | A feature drifts into medical-device territory | Regulatory | Low–Medium / High | Claims discipline; early regulatory advice |

### 11.2 Key assumptions (all to be tested)

| ID | Assumption | Test |
|---|---|---|
| A1 | Group conversation is a top problem for a payable segment [HYP] | Experiment A |
| A2 | Attribution, direction or addressee cues help beyond plain captions [HYP] | Experiment B |
| A3 | Users tolerate realistic error levels [HYP] | Experiment B (D1, D2) |
| A4 | Commodity arrays meet requirements in real rooms [INF] | Experiment C |
| A5 | Third-party glasses provide usable display (and maybe audio) access [INF] | Phase 3 entry check |
| A6 | Anonymous diarisation avoids special-category biometric processing [INF] | Legal advice |
| A7 | Communication-access claims avoid medical-device classification [INF] | Regulatory advice |

### 11.3 Unresolved decisions (owner)

The main open decisions are:
- conversation versus attention or environment as the first product (after Experiment A);
- the first segment;
- glasses platform(s);
- table versus head-worn sensing (after Experiment C);
- the ethics route;
- whether to build the wizard tool;
- the data-retention policy for evaluation recordings;
- the business model (software-only, bundle or accessory).

---

## 12. Activities requiring explicit owner approval

Nothing below has been done. Each item needs a written owner decision.

1. Accept, amend or reject this reassessment and the revised product definition (§1–2).
2. Create the independent MONIQ repository and its package layout (§3). I cannot create repositories.
3. Confirm Second Sight's status: no dependency, read-only reference (§3.1).
4. Approve the ethics-review route and partner institution (§7).
5. Approve recruitment partners and outreach (charities, audiology contacts) (§7.A).
6. Approve budgets for Experiments A, B and C, including participant payments and communication support.
7. Approve all **proposed thresholds** marked ⟨…⟩ in §6.5 and §7, or replace them.
8. Approve building the **Wizard-of-Oz operator tool** (a small internal build) (§7.B).
9. Approve stimulus production with actors and recording (§7.B).
10. Approve any **equipment borrowing or purchase**: display glasses, microphone arrays, ADCs, lapel mics (§7.B–C).
11. Approve DPIAs and data-retention periods for every study (§7, §8).
12. Commission specialist advice: regulatory (MHRA), data protection and biometrics, product liability, advertising claims (§8.4).
13. Decide the first product after Experiment A (§2.3).
14. Decide the v1 feature set after Experiment B (§7.B).
15. Decide the sensing placement after Experiment C (§7.C).
16. Authorise each phase transition in §10 separately.
17. Approve any contact with manufacturers (glasses, hearing aids) or DWP about Access to Work (§9).
18. Approve any later expansion phase (Sound, Vision, Hearing, Context).

---

## Appendix: limitations

- **Self-review.** The same author wrote all earlier documents. External review is still needed.
- **Desk research only.** No users were consulted, no devices tested.
- **Search gaps.**
  - No sales volumes for captioning products.
  - No count of BSL users.
  - No study of comprehension with versus without speaker labels in live groups.
  - Ava's and competitors' current accuracy is not independently measured.
  - Ego4D "talking to me" metrics differ between papers (accuracy versus mAP).
  - The CHiME figures are development-set results from one paper.
- **Rough costs.** Budget figures are order-of-magnitude hypotheses using published UK payment and interpreter rates where available.
- **Not legal or regulatory advice.**

**Final status: STRATEGIC REASSESSMENT ONLY. AWAITING OWNER REVIEW.**

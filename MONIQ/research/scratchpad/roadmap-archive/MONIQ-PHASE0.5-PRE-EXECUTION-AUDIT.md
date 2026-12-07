# MONIQ Phase 0.5: pre-execution red-team audit

| | |
|---|---|
| Date | 2026-12-06 |
| Status | **AUDIT ONLY. NO EXECUTION AUTHORISED. AWAITING OWNER APPROVAL** |
| Audited | `MONIQ-LEAN-VALIDATION-ROADMAP.md` (primary), plus `MONIQ-PHASE0-SECOND-SIGHT-AUDIT.md`, `MONIQ-INTEGRATION-ARCHITECTURE.md`, `MONIQ-HEARING-INTEGRATION-RESEARCH.md`, `MONIQ-STRATEGIC-REASSESSMENT-2.0.md` (and, for context, `MONIQ-INDEPENDENT-STRATEGIC-REASSESSMENT.md`). **None were modified** |
| Method | Read the documents; desk research only. Nothing built, downloaded, purchased, registered or contacted |
| Independence caveat | **This auditor wrote every document being audited.** I have tried to attack them, but this is not an independent audit. It should be read as a structured self-critique until a person with no stake reviews it |
| Network limitation | Many **primary** licence pages could not be fetched from this session: the hosts did not resolve. These were groups.inf.ed.ac.uk (AMI), huggingface.co (pyannote), openslr.org and chimechallenge.org (CHiME), zenodo.org and the LOCATA site, the Ego4D sites, wiki.seeedstudio.com, ava.me, and the retailer pages. Claims about those sources rest on **search-engine excerpts and secondary sources** and are classed EXTERNAL EVIDENCE, not VERIFIED FACT. **The owner must confirm each one in a browser before relying on it** (§12) |

**Classification of claims**

| Tag | Meaning |
|---|---|
| **[VF] VERIFIED FACT** | Checked directly in this session against a primary source (fetched page or project file) |
| **[EE] EXTERNAL EVIDENCE** | From external sources, but secondary, or primary seen only via search excerpts |
| **[INF] INFERENCE** | My technical or product reasoning |
| **[HYP] HYPOTHESIS** | Untested product or commercial proposition |
| **[UNV] UNVERIFIED** | Needs a physical test, or a source not yet checked |
| **[OD] OWNER DECISION** | Not mine to make |

---

## 1. Executive verdict

**The Lean Validation Roadmap does not survive as written. Verdict: REVISE, and PAUSE all execution until the decisions in §11 are taken.**

| Finding | Severity | Class |
|---|---|---|
| F1. **The flagship £0 online AMI experiment (H2) cannot test what it claims.** Watching a recorded meeting gives the viewer no real position in the room, so "direction" cues have no real referent. Nobody in the recording is addressing the viewer, so addressee cues cannot be tested at all. Only **speaker-identity labels** can be meaningfully compared, and even then on role-played, 2005-era design meetings | **Critical** | [INF] |
| F2. **The roadmap quietly pre-commits to conversation-first.** Its only value screen (H2) tests conversation cues. Reassessment 2.0 said the first product must stay open until users rank conversation against environmental awareness. Meanwhile one candidate "attention" feature already ships: Apple added **Name Recognition** (alert when your name is said) to Sound Recognition in iOS 26 ([iDownloadBlog](https://www.idownloadblog.com/?p=1052590); [MakeTechEasier](https://maketecheasier.com/iphone-name-recognition-feature/)) [EE]. That makes the attention space more contested than assumed. The decision must be re-opened properly | **High** | [INF]/[EE] |
| F3. **The £100 ReSpeaker purchase does not resolve the uncertainty it is meant to.** Its small board aperture and the unresolved 16 kHz versus 48 kHz firmware question make it unrepresentative of both a glasses frame (about 14–17 cm; EasyCom frame mics span about 165 mm ([EasyCom](https://github.com/facebookresearch/EasyComDataset)) [VF]) and a larger table array. A free dataset already contains a **head-worn array on a real head-and-torso simulator**: LOCATA's hearing-aid dummies ([LOCATA paper](https://arxiv.org/pdf/1909.01008)) [EE]. **Remove the purchase** for now | High | [INF]/[EE] |
| F4. **Microphone simulation (T1) was over-weighted.** pyroomacoustics models rooms (image source plus ray tracing) [VF: [README](https://github.com/LCAV/pyroomacoustics)], but its README says nothing about modelling a **human head**. A free-field "glasses" array ignores head shadowing and diffraction, which dominate head-worn arrays [INF]. Simulation stays only as a cheap way to eliminate impossible designs | Medium | [VF]/[INF] |
| F5. **The device test (T0) had flawed logic.** "≥ 3 synchronised channels → no array needed" is wrong. A phone's mic geometry is tiny and unrepresentative, and Android's raw source **falls back silently to the default (processed) source** when unsupported ([Android docs](https://developer.android.com/reference/android/media/MediaRecorder.AudioSource#UNPROCESSED)) [VF]. Passing T0 proves very little about MONIQ sensing | Medium | [VF]/[INF] |
| F6. **The diarisation baselines (T3) would measure offline, batch performance** (pyannote is a batch pipeline [VF: [README](https://github.com/pyannote/pyannote-audio)]) and be read as live-caption feasibility. Live systems are usually worse [INF]. Must be labelled an **upper bound** | Medium | [VF]/[INF] |
| F7. **Licence statements in the roadmap were partly wrong or stale.** pyannote's current recommended pipeline (`community-1`) is reported as **CC BY 4.0**, not MIT ([model card via search](https://huggingface.co/pyannote/speaker-diarization-community-1)) [EE]. CHiME-5 also appears on a separate Sheffield licensing page ([Sheffield](https://licensing.sheffield.ac.uk/product/chime5/print)) [EE] that has not been reconciled with OpenSLR's CC BY-SA 4.0 listing. EasyCom is **confirmed CC BY-NC 4.0** [VF] | Medium | [VF]/[EE] |
| F8. **The "£0" scenario is not free.** It needs about 100–250 founder hours (§7), plus storage for large datasets, and several **account registrations** (Hugging Face gate, form or hosting tools, OSF), which the current brief forbids until approved | Medium | [INF] |
| F9. **£20/month has no willingness-to-pay basis.** It is an anchor near competitors' list prices (Ava $9.99–$14.99 for premium hours ([App Store](https://apps.apple.com/us/app/ava-transcribe-voice-to-text/id1030067058)) [EE]; XRAI $15/$30 [EE]). It is not evidence | Medium | [EE]/[INF] |

**What survives:**
- problem discovery (H1), shrunk and sharpened (§8);
- offline speech-to-text and diarisation baselines on licence-cleared public data, as upper-bound screens;
- LOCATA-based localisation screens (now including the head-worn dummies);
- the live Wizard-of-Oz pilot (H3), unchanged in principle but **gated** behind discovery;
- the integrity rules.

**Recommended first step** (§8): a **£0 evidence synthesis of published studies**, needing no participants and no accounts. Then, only with ethics approval, **10 text-based critical-incident interviews** with explicit decision rules. Neither assumes conversation-first.

---

## 2. Contradictions between documents and which proposal takes precedence

| # | Contradiction | Documents | Precedence and reason |
|---|---|---|---|
| C1 | Second Sight consumed as a **pinned dependency through an adapter**, versus **no dependency** | Integration Architecture §2.1 and §8.2 vs 2.0 §3.1 and the owner's 2.0 brief | **2.0 wins.** The owner explicitly ruled that Second Sight must not become a dependency [OD]. The architecture document's §2.1 is obsolete |
| C2 | First audio target: **smoke alarm first**, versus **speech attribution first**, versus **undecided until evidence** | Architecture §5 vs Independent Reassessment §5B vs 2.0 §2.3 | **2.0 wins: undecided.** The lean roadmap violates this in practice (F2). The smoke-alarm-first ordering is withdrawn: free phone features already cover it, and it carries the highest liability [EE]/[INF] |
| C3 | Direction-of-arrival requirement: **≥ 2 mics**, versus **≥ 3–4 mics**, versus **performance requirements, not mic count** | Architecture §2/§5 vs Independent Reassessment §2.1 #8 vs 2.0 §6.5 | **2.0 wins.** The lean roadmap partly re-imports mic-count thinking (T0's "≥ 3 channels" criterion; the 4-mic array purchase). Corrected in §9 |
| C4 | Hearing output: **five sink classes**, versus **one OS audio route** | Hearing Research §4 vs 2.0 §3.2 | **2.0 wins.** Third-party access to hearing-aid control profiles is not available on stock phones (AOSP marks HAP control as a system API; earlier research [EE]) |
| C5 | Phase 1 = **foundation platform** (event bus, clock, adapter), versus Phase 1 = **problem validation** | Architecture §9 vs 2.0 §10 | **2.0 wins.** No platform code before validated value |
| C6 | Feasibility research timing: **Experiment C after A and B (Phase 4)**, versus **C-lite at Phase 3 entry**, versus **T-series now, in parallel** | 2.0 §7.C vs 2.0 §10 vs Lean §6 | **Lean wins on timing** (offline screens are cheap and need no participants), **but** the results must not be presented as Phase 4 "technical validation". They are screens [INF] |
| C7 | Research budget **£34–61k** versus **£0–£1,000** | 2.0 §7 vs Lean §7 | **Lean wins**, by owner constraint [OD]. The corrected figures are in §7 of this audit |
| C8 | pyannote licence "MIT" (3.1) versus the current `community-1`, reported as CC BY 4.0 | Lean §3.1 vs pyannote sources | **Neither document is reliable here.** The owner must check the Hugging Face card for whichever pipeline is used [EE] |
| C9 | H2 "tests direction using AMI seat positions", versus no documented seating map found | Lean §5 H2 vs AMI sources | **Unsupported.** No source found documents per-meeting seat positions relative to the arrays [UNV]. Remove the direction arm (§3) |
| C10 | 2.0 lists **Ego4D** as research-licence-only; secondary sources disagree, saying some commercial uses are permitted under a draft licence ([CloudPano](https://www.cloudpano.com/blog/is-ego4d-free-for-commercial-use)) [EE] | 2.0 / Lean vs sources | **Unresolved.** Treat as unusable until the signed licence text is read [UNV] |
| C11 | Phase 0 audit: `second_sight_core` is "reusable unchanged by pinned commit", versus 2.0: "re-implement ideas, no shared code" | Phase 0 §4 vs 2.0 §3.1 | **2.0 wins** (C1). The Phase 0 test facts (about 50 core tests passing in the container; 34 dependency errors) remain [VF] for Second Sight only |

---

## 3. Audit of every experiment

Each experiment is assessed against ten questions:

| # | Question |
|---|---|
| Q1 | What uncertainty does it resolve? |
| Q2 | Does that matter to the first product? |
| Q3 | Does it measure what it claims? |
| Q4 | What could cause a misleading positive? |
| Q5 | What could cause a misleading negative? |
| Q6 | Confounds |
| Q7 | Minimum viable version |
| Q8 | What invalidates the result? |
| Q9 | Which decision does it change? |
| Q10 | Cheaper or better alternative? |

### 3.1 H1: discovery pilot (14–20 participants) + 7-day diary

| Q | Assessment |
|---|---|
| Q1 | Which situations cause the most missed information and exclusion; what fails in groups; current tools; payer [INF] |
| Q2 | **Yes, the most important question.** It decides the first product |
| Q3 | Partly. Interviews measure **reported** experience, and recall is biased towards memorable failures [INF]. The diary reduces recall bias, but only if completion is high |
| Q4 | Recruiting through the founder's network and hearing-tech enthusiasts; questions that mention MONIQ features; social desirability ("that would be great") [INF] |
| Q5 | Recruiting people who have already given up on group settings (they no longer report the problem because they avoid it); text interviews missing non-verbal frustration [INF] |
| Q6 | Degree of hearing loss; age; employment; current tools (Ava or Roger users differ); residual hearing; lipreading skill; recruitment channel |
| Q7 | **10 text-based critical-incident interviews** (about 45 min), with **no diary**. Ask about the last 3 times something important was missed, in any situation, not only conversation. Two independent coders |
| Q8 | Leading questions; one coder only; more than 25% recruited from the founder's network without separate analysis; no ethics review |
| Q9 | First-product choice (conversation versus environmental or attention versus "accuracy is the real problem"), and whether a larger study is justified |
| Q10 | **First do a £0 evidence synthesis** of published work. It needs no participants. Examples: SpeechCompass reports surveys of frequent caption users (sample sizes reported inconsistently as 263 and 494 across versions) ([arXiv](https://arxiv.org/abs/2502.08848v1)) [EE]; small-group captioning ([McDonnell et al. 2021](https://arxiv.org/abs/2109.10412)) [EE]; mobile sound recognition field study ([Huang et al. 2023](https://soundability.eecs.umich.edu/img/portfolio/Huang_MobileSoundRecog_ASSETS2023.pdf)) [EE]. It may already answer part of Q1, and it sharpens the interview guide |

**Verdict on the diary:** **remove from the first round.**
- The extra effort for participants and analysts is large.
- Unpaid diary studies usually suffer high attrition [INF].
- Seven days misses infrequent but important events.
- Re-introduce it only if interviews leave the frequency question unresolved.

**Verdict on 14–20 participants:** the number is defensible only as a **saturation-tracked pilot** (Guest et al. report most themes within 6–12 interviews in **homogeneous** groups ([Guest et al. 2006](https://doi.org/10.1177/1525822X05279903)) [EE]). Spread across 2–3 segments, 14–20 becomes 5–8 per segment, which is probably too few per segment [INF]. **Better: 10–12 in one segment first** (caption-reliant adults).

### 3.2 H2: online AMI experiment

See §4 for the full red team.

**Verdict:**
- **Remove the direction and addressee arms.**
- Optionally keep a much narrower **identity-label** pilot, only after H1, and only if H1 says attribution is a top failure.
- It is not the first experiment.

### 3.3 Plain captions versus identity, direction and addressee cues (conditions)

| Q | Assessment |
|---|---|
| Q1/Q2 | Which cue adds value over plain captions. Important **if** conversation is the first product |
| Q3 | Only in a **live** setting (H3) can direction and addressee cues be measured validly, because they need a participant who has a position and can be addressed [INF] |
| Q4 | Novelty effect; the wizard's labels are perfect (an upper bound); expectancy (the participant guesses the "enhanced" condition is "better") [INF] |
| Q5 | Too little training on the new display; poor glyph design; fatigue in later conditions [INF] |
| Q6 | Order (counterbalance); content difficulty per clip (balance or rotate clips); display size; residual hearing (audio on or off must be fixed and reported) |
| Q7 | Two conditions only: **C0 plain** versus **the single most promising cue identified by H1** |
| Q8 | Captions differ in accuracy between conditions; non-counterbalanced order; the experimenter scores their own data unblinded |
| Q9 | The v1 feature set |
| Q10 | No cheaper valid design exists for direction and addressee cues. That is why H3 stays, gated |

### 3.4 Deliberately degraded speaker labels

| Q | Assessment |
|---|---|
| Q1 | Users' error tolerance, which sets engineering targets. **Valuable** [INF] |
| Q3 | Valid only if the error **pattern** is realistic. Real diarisation errors cluster around overlap and turn boundaries; random label swaps would mislead [INF] |
| Q4 | Random errors may be easier to ignore than systematic swaps after overlap, overstating tolerance [INF] |
| Q5 | Too-high error rates overwhelm the benefit and understate it |
| Q7 | One degraded level, with errors placed at overlap and turn boundaries |
| Q9 | DER and addressee targets (2.0 R-DIA-1 and R-ADR-1) |
| Verdict | **Keep as an arm of H3. Do not run it in an AMI-only pilot first** |

### 3.5 T5: free competitor comparison

| Q | Assessment |
|---|---|
| Q1 | The real baseline MONIQ must beat |
| Q3 | **Weakly.** Loudspeaker playback adds room and loudspeaker colouring and loses the spatial cues the apps would get from live talkers [INF]. Ava's current free-tier limits and terms (including any restriction on benchmarking) **could not be checked**: the site was unreachable [UNV]. Ava requires an account, which the current brief prohibits [OD] |
| Q4/Q5 | Unrepresentative audio either way; app versions change monthly |
| Q8 | Terms of service that forbid benchmarking; uploading audio to a cloud service without checking where it is processed |
| Q10 | **Replace with a documented feature review** (vendor help pages, independent reviews) now, at £0. Hands-on use by real users happens naturally inside H1 ("what do you use, and where does it fail?") |
| Verdict | **Remove as a formal experiment** |

### 3.6 T1: microphone simulation

| Q | Assessment |
|---|---|
| Q1 | Which geometries are physically impossible; sensitivity to clock error |
| Q3 | Only for **table or free-standing** arrays. For head-worn arrays the model omits the head [INF], so it is unrealistic |
| Q4 | Idealised mics, perfect sync, simplified reverberation make results optimistic [INF] |
| Q5 | Rarely; mainly through poor parameter choices |
| Q7 | One script testing (a) front-back ambiguity for 2-mic versus non-collinear layouts and (b) tolerance to inter-channel skew. These are textbook-level facts, so even this may be unnecessary [INF] |
| Q10 | **LOCATA's hearing-aid dummies on a head-and-torso simulator** provide real head-worn recordings with optical-tracking ground truth ([LOCATA](https://arxiv.org/pdf/1909.01008)) [EE]. They are more informative than simulating a head |
| Verdict | **Demote** to an optional sanity check after the real-data screens |

### 3.7 T2/T3: LOCATA, AMI and CHiME-6 localisation and speech tests

| Dataset | What it can validly measure | What it cannot | Class |
|---|---|---|---|
| **LOCATA** | DOA error against optical-tracking ground truth. Four array types: 15-ch DICIT planar, 32-ch Eigenmike, 12-ch robot head, hearing-aid dummies on a head-torso simulator. Static loudspeakers (Tasks 1–2) and live talkers reading VCTK sentences, static and moving (Tasks 3–6) | Natural multi-party conversation, overlap patterns, café noise | [EE] ([Zenodo](https://zenodo.org/record/3630471); [paper](https://arxiv.org/pdf/1909.01008)) |
| **AMI** | Far-field ASR and diarisation in real (mostly role-played) meetings. Consistency of a **seat sector** with the active headset channel (who is talking is known from headsets) | Precise DOA error: no position ground truth found [UNV]. Room layouts by site are documented (e.g. TNO: one 8-mic circular array at the table centre; Idiap: an 8-mic 10 cm-radius circular array) ([AMI rooms via search](https://groups.inf.ed.ac.uk/ami/corpus/meetingrooms.shtml)) [EE] | [EE] |
| **CHiME-6** | ASR and diarisation in real home dinner parties with heavy overlap | Localisation: distributed devices, no position ground truth [INF] | [EE] |

- **Q3/Q8 (comparability):**
  - DER depends on scoring choices: collar, whether overlap is scored, reference segmentation.
  - Mixing datasets or scoring rules makes numbers incomparable [INF].
  - **Fix one scoring protocol** (e.g. no collar, overlap scored), report per dataset, and **never average across datasets**.
- **Q4:** using "official" test sets that the free models may have been trained on.
  - Whisper's training data is not public, so AMI or CHiME contamination cannot be excluded [UNV].
  - The result is optimistic.
- **Q5:** default model settings, untuned VAD.
- **Q9:** whether audio-only attribution is plausible at all, or whether v1 needs close-talk (others' phones, as in Ava's multi-device mode [EE]) or vision.
- **Verdict:** **keep T3 (AMI first, CHiME-6 second) and a LOCATA-based T2**, both labelled **upper-bound screens**, after licence confirmation.

### 3.8 T3 detail: local Whisper and pyannote baselines

| Q | Assessment |
|---|---|
| Q3 | Whisper is a 30-second-window model. whisper.cpp's real-time `stream` tool is described by its own README as **"a naive example"** that resamples every 0.5 s ([README](https://github.com/ggml-org/whisper.cpp)) [VF]. Batch WER is **not** live-caption latency or stability. pyannote is batch [VF] |
| Q4 | Batch processing sees future context, so the WER and DER are better than a live system would achieve [INF] |
| Q8 | Reporting batch numbers as live feasibility |
| Q10 | Measure batch accuracy first (cheap); measure latency separately with the stream tool (T4) and label it as naive |
| Verdict | **Keep**, but report separately: (a) batch accuracy (upper bound) and (b) naive streaming latency |

### 3.9 T0: device recording and synchronisation

| Q | Assessment |
|---|---|
| Q1 | Whether the owner's devices give independent, raw, synchronised channels |
| Q3 | Partly. A clap test shows coherence but not that the signal is unprocessed. OS voice processing (noise suppression, AGC, beamforming) can be on by default [INF]. Android's `UNPROCESSED` falls back to `DEFAULT` silently [VF], so the app must check `PROPERTY_SUPPORT_AUDIO_SOURCE_UNPROCESSED` ([AOSP CDD](https://android.googlesource.com/platform/compatibility/cdd/+/refs/tags/android-9.0.0_r9/5_multimedia/5_11_unprocessed-audio.md)) [EE]. Apple developer pages could not be read [UNV] |
| Q4 | Duplicated channels that look "multi-channel" (upmixed mono) [INF] |
| Q9 | Little. Phone geometry is not MONIQ geometry |
| Q10 | **Zero-build check:** use free audio software the owner already has (e.g. Audacity or the OS audio settings) to list the input channel count, and record a clap on each channel. No code is needed [INF/UNV] |
| Verdict | **Keep only as a 30-minute zero-build check.** Its result must **not** decide hardware purchases on its own |

### 3.10 H3 (live Wizard-of-Oz pilot), H4 (own recordings), H5 (waitlist)

| Experiment | Verdict | Reason |
|---|---|---|
| **H3** | **Keep, gated** behind H1 and the evidence synthesis | The only valid test of direction and addressee value. Requires a small wizard tool (a build) [OD], ethics approval and consented confederates |
| **H4** | **Keep, gated** behind T2/T3 | Own recordings of third parties need written consent from every talker and a DPIA [INF] |
| **H5** | **Remove for now** | Needs a domain or hosting account; stated sign-ups are weak evidence; risk of appearing to market a non-existent product [INF] |

---

## 4. Red team: the AMI online experiment

### 4.1 Licence

| Item | Finding | Class |
|---|---|---|
| Licence | Search excerpts of the official download page state that "signals and transcription, and some of the annotations" are released under **CC BY 4.0** ([AMI download](https://groups.inf.ed.ac.uk/ami/download)) | [EE]. The primary page was **unreachable** in this session |
| Commercial use | CC BY 4.0 permits commercial use with attribution ([CC BY 4.0 legal code](https://creativecommons.org/licenses/by/4.0/legalcode)) | [EE]; the licence text is standard |
| Attribution | Credit, licence link, indication of changes. Creating clips and captions is an "adaptation" that must be marked as modified | [INF] from CC BY 4.0 terms |
| Annotations | Only **some** annotations are CC BY 4.0, and the others are unidentified. Check each annotation file used, especially speaker segmentation and dialogue acts | [EE]/[UNV] |
| Hosting and streaming | Permitted under CC BY 4.0 with attribution. **But the licence does not address personality or privacy rights**; CC licences state they do not license those | [INF]; standard CC terms |

### 4.2 Personal data, consent and ethics

| Issue | Assessment | Class |
|---|---|---|
| Identifiable people | AMI contains close-up video and voices of identifiable participants [EE]. Under UK GDPR, identifiable voices and faces are personal data **even when publicly released** | [INF]; legal advice needed |
| Original consent | No source found describes AMI participants' consent terms (scope: research only? public display?) | **[UNV]** |
| MONIQ's role | Clipping, captioning and showing AMI recordings to new participants makes MONIQ a controller for that processing. A lawful basis (likely legitimate interests) and a light-touch balancing assessment are needed | [INF]; **legal advice needed** |
| Minimisation | Use **audio + captions only, no faces**, or abstract avatars. Use only scenario (role-play) meetings, where content is fictional design tasks | [INF] |
| Viewer participants | A human-participant study **needs ethics review** even when anonymous and online. Requirements: informed consent; clips carrying no distress risk; accessible instructions; a choice of audio on or off declared and recorded (residual hearing is a confound) | [INF] |
| Accessibility | Viewers rely on captions. Caption timing, size and contrast must follow accepted caption guidelines in **all** conditions; a BSL information sheet is needed if BSL users are invited | [INF] |

### 4.3 Validity

| Question | Finding | Class |
|---|---|---|
| Annotation accuracy | Manual transcripts and speaker segments [EE], but word timings and segment boundaries in such corpora often come from forced alignment, with known imperfections. AMI's specific error rates were **not found** | [UNV] |
| Representativeness | About **70%** of AMI is **role-played design-team meetings** with four participants ([AMI scenario](https://groups.inf.ed.ac.uk/ami/corpus/scenariomeetings.shtml); [Carletta 2005](https://infoscience.epfl.ch/record/83204/files/carletta-2005-mlmi.pdf?version=1)) [EE]. Over half the participants are **non-native English speakers** ([Renals 2010](https://www.cstr.ed.ac.uk/downloads/publications/2010/renals-naacl10.pdf)) [EE]. The setting is a quiet meeting room, unlike café noise or family meals | [EE]/[INF] |
| Can it separate identity from direction from addressee value? | **Identity: yes**, within limits. **Direction: no.** A viewer outside the room has no spatial relationship to the talkers; glyphs would map to screen positions, which is a different construct from "turn to look at the speaker". **Addressee: no.** No talker addresses the viewer | [INF] |
| Offline benchmark versus usability experiment | **They are different studies and must not be conflated.** Running models on AMI files (T3) is a **technical benchmark**: no participants, licence-governed, no ethics review needed beyond data-protection hygiene. Showing AMI clips to people (H2) is a **human-participant usability experiment**: ethics review, consent, accessibility and the privacy considerations above all apply | [INF] |

**Conclusion on AMI** [INF]:
- **Strongly suitable** for offline ASR and diarisation benchmarks, if the licence is confirmed.
- **Weakly suitable** for an identity-label comprehension pilot.
- **Unsuitable** for direction or addressee value testing.
- **The H2 experiment as specified must be withdrawn.**

---

## 5. Technical feasibility assessment

### 5.1 Audio capture

| Question | Finding | Class |
|---|---|---|
| Can the owner's Mac capture multiple independent mic channels? | Unknown. Built-in Mac mic arrays are commonly exposed to apps as processed input | **[UNV]** (physical test) |
| …the owner's phone? | Android: raw capture only if the device reports support; otherwise silent fallback [VF]; channel count is device-dependent [EE]. iPhone: not checked (Apple pages unreadable) | [VF]/[EE]/[UNV] |
| Shared clock | Channels from **one** ADC/codec normally share a sample clock; separate devices (phones, Bluetooth) do not | [INF]; needs a clap or chirp test [UNV] |
| OS processing | Voice processing (AGC, noise suppression, echo cancellation) can alter phase and level; it must be disabled or bypassed and verified | [INF]/[UNV] |
| ReSpeaker v2.0 channels | The 6-channel firmware is reported to give ch0 processed, ch1–4 **raw mics**, ch5 playback ([Seeed wiki via search](https://wiki.seeedstudio.com/ReSpeaker_Mic_Array_v2.0)) [EE]. The sample rate is unclear: 16 kHz versus a separate "48k" firmware variant ([forum](https://forum.seeedstudio.com/t/audio-output-quality-is-16-khz-on-v2/5879)) [EE]. Some users report anomalies [EE]. macOS compatibility is reported in forum threads [EE] | [EE]/[UNV] |
| Metadata | No source found describing timestamp or metadata output; DOA estimates exist on-chip (vendor) | [UNV] |

### 5.2 Audio processing

| Question | Finding | Class |
|---|---|---|
| Whisper licence | Code and weights under **MIT** ([GitHub](https://github.com/openai/whisper)) | **[VF]** |
| Whisper memory | Required VRAM: tiny ~1 GB, base ~1 GB, small ~2 GB, medium ~5 GB, large ~10 GB, turbo ~6 GB; speeds measured on an A100 ([GitHub](https://github.com/openai/whisper)) | [VF] |
| whisper.cpp | MIT. Memory: tiny ~273 MB, base ~388 MB, small ~852 MB, medium ~2.1 GB, large ~3.9 GB. Metal and Core ML on Apple Silicon. The streaming tool is "a naive example" ([GitHub](https://github.com/ggml-org/whisper.cpp)) | [VF] |
| faster-whisper | MIT. Benchmarks published on an RTX 3070 Ti and an i7-12700K only ([GitHub](https://github.com/SYSTRAN/faster-whisper)) | [VF] |
| Feasibility on the owner's M2 with 8 GB | Memory figures suggest small or medium whisper.cpp models fit [INF]. **Latency on this machine is unknown** | **[UNV]** |
| pyannote | Code under MIT. Recommended pipeline `community-1`, which needs accepted Hugging Face user conditions and an access token ([GitHub](https://github.com/pyannote/pyannote-audio)) [VF]. Weights licence reported as **CC BY 4.0** [EE]. A paid `precision-2` runs on pyannoteAI servers [VF]. Published speed figures are for an H100 (the table's attribution is ambiguous) [VF]. CPU/M2 speed unknown [UNV] | [VF]/[EE]/[UNV] |
| Code licence ≠ weights licence | Confirmed as a real issue: pyannote's code is MIT, while `community-1` weights are reportedly CC BY 4.0 and **gated** | [VF]/[EE] |
| Cross-dataset comparability | Only with a fixed scoring protocol, reported per dataset (§3.7) | [INF] |

### 5.3 Spatial audio

| Question | Finding | Class |
|---|---|---|
| What LOCATA measures | Localisation and tracking accuracy against OptiTrack ground truth; 6 tasks (static loudspeaker to multiple moving talkers with moving arrays); 4 array types including hearing-aid dummies on a head-torso simulator | [EE] |
| AMI arrays for localisation | Suitable for **sector-level** speaker-direction consistency, using headset channels to know who speaks. **Not** suitable for precise DOA error (no position ground truth found) | [EE]/[INF]/[UNV] |
| What pyroomacoustics can establish | Room-acoustic image-source and ray-tracing simulation; DOA algorithm comparisons in idealised rooms [VF]. It cannot represent head shadowing or diffraction (no head model mentioned in the README) [VF/INF], mic mismatch, real noise fields or movement realism | [VF]/[INF] |
| Are simulated glasses arrays realistic? | **Not in free field.** Real glasses arrays sit on a head; EasyCom's frame mics span about ±80 mm around the head [VF]. Head-worn feasibility should be screened on **LOCATA HA dummies** (free; licence to confirm) or EasyCom (**non-commercial**: permission needed) | [VF]/[EE]/[INF] |

---

## 6. Licensing and legal assessment

### 6.1 Datasets, models and tools

| Item | Licence or terms | Commercial use | Attribution | Redistribution | Weights | Registration or access | Needs written permission or clarification? | Class |
|---|---|---|---|---|---|---|---|---|
| **AMI** | CC BY 4.0 for signals, transcripts and *some* annotations | Permitted | Required | Permitted with attribution; privacy rights are not licensed | — | Download page; none known | Check each annotation file's licence; check participant-consent terms | [EE] (primary unreachable) |
| **LOCATA** | "Open Data Commons" (which variant is not stated in the excerpts seen) | Likely, depending on the variant | Likely required (ODC-By) | Depends on the variant | — | Open access | Identify the exact ODC licence (ODbL share-alike versus ODC-By) | [EE]/[UNV] |
| **CHiME-6** | OpenSLR lists **CC BY-SA 4.0**, inherited from CHiME-5. Sheffield also lists CHiME-5 as a licensing product | If CC BY-SA, permitted | Required; specific citations requested | Share-alike on adaptations | — | OpenSLR download | **Reconcile OpenSLR versus Sheffield terms** | [EE] |
| **EasyCom** | **CC BY-NC 4.0** ("for NonCommercial purposes only") ([LICENSE](https://github.com/facebookresearch/EasyComDataset/blob/main/LICENSE)) | **Not permitted** | Required | Non-commercial only | — | Clone the repository | **Yes**: permission from the authors (contact on the README) or a genuinely non-commercial academic partner | **[VF]** |
| **Ego4D** | A licence agreement must be accepted; secondary sources conflict on commercial scope; a draft PDF is referenced | Unclear | — | Restricted | — | Application and acceptance | **Yes**: read the signed agreement; legal advice if used commercially | [EE]/[UNV] |
| **Whisper** | MIT, code **and** weights | Permitted | Keep the licence notice | Permitted | MIT | None | No (training data provenance unknown, a separate question) | **[VF]** |
| **whisper.cpp / faster-whisper** | MIT | Permitted | Licence notice | Permitted | Uses Whisper weights (MIT) | None | No | **[VF]** |
| **pyannote.audio (code)** | MIT | Permitted | Licence notice | Permitted | — | — | No | [VF] |
| **pyannote `community-1` weights** | Reported CC BY 4.0; gated | Reported as permitted | Required | Permitted with attribution | **Licence differs from the code** | Hugging Face account, accepted conditions, contact details shared | Confirm on the model card; account creation is an owner decision | [EE] |
| **pyannote 3.1 weights** | Reported MIT; gated | Reported as permitted | — | — | — | Same gate | Confirm on the card | [EE] |
| **pyroomacoustics** | MIT | Permitted | Licence notice | Permitted | — | None | No | **[VF]** |
| **Ava** (free tier) | Terms **not read** (site unreachable) | — | — | — | — | Account required | Read the terms before any benchmarking or audio upload | [UNV] |
| Apple Live Captions, Google Live Transcribe | Platform terms not reviewed | — | — | — | — | Device account | Only informal personal use proposed | [UNV] |

### 6.2 UK GDPR, ethics, biometrics and consent

| Matter | Assessment | Advice needed? |
|---|---|---|
| Research with deaf and hard-of-hearing participants (interviews, Wizard-of-Oz) | Personal data, including probable health data (hearing status), which is **special-category** data under UK GDPR Art. 9 [INF]. Needs a lawful basis plus an Art. 9 condition (typically explicit consent, or research with safeguards), privacy notice, data minimisation and retention limits | **Yes**: data-protection advice or a university data-protection office |
| Recording third parties (H3 confederates, H4 talkers) | Consent from every recorded person; DPIA likely required for new technology plus voice data [INF] | Yes |
| Voice biometrics | Voice used to **uniquely identify** people is special-category biometric data, and explicit consent is likely the only basis ([ICO](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/guidance-on-biometric-data/biometric-recognition)) [EE]. Speaker **identification** stays out of scope | Yes, if ever introduced |
| Anonymous within-session diarisation | Probably not special-category data if never used to identify anyone [INF] | Yes, confirm |
| Public datasets shown to participants (AMI) | Still personal data of the original participants (§4.2) | Yes |
| Ethics review | No human-participant study without one. Routes: a university REC via a student or partner project (cost £0 to MONIQ, but slow); SRA appraisal (advisory, fee unknown) ([SRA](https://the-sra.org.uk/SRA/SRA/Ethics/Ethics-appraisal-service.aspx)) [EE]. A self-governed panel is acceptable **only** for anonymous, minimal-risk surveys [INF] | Ethics body decision |
| Unpaid participation | Acceptable if voluntary and non-coercive, with expenses reimbursed [INF]. Benchmark involvement rate about £27.50/h ([UCL/NIHR](https://www.ucl.ac.uk/joint-research-office/news/2025/dec/nihr-increases-payment-rates-public-involvement-research)) [EE] | Ethics body |
| Free tools for consent forms and data | Must check where data is stored and whether a data-processing agreement exists. Many free tiers host data outside the UK [INF] | Data-protection advice |

---

## 7. Commercial assumptions audit

| Question | Assessment | Class |
|---|---|---|
| Is the roadmap testing a commercially meaningful problem? | **Not yet.** It tests a **feature** (attribution cues) before establishing that the problem is a top, frequent, paid-for pain for a reachable segment | [INF] |
| Frequency and severity | No MONIQ-specific evidence. Published work suggests group conversation is hard with captions (SpeechCompass survey; McDonnell 2021) [EE], but neither study shows it is the **top** problem, or that users would pay | [EE]/[HYP] |
| Existing alternatives | Ava (multi-device and single-phone 5-speaker beta) [EE]; Roger table microphones [EE]; OS captions; caption glasses; **Apple Name Recognition (iOS 26)** for attention calls [EE]; OS sound recognition for household sounds [EE] | [EE] |
| Segments | Caption-reliant adults (best hypothesised fit); working-age adults with employer funding; hearing-aid users in groups; BSL users (distinct needs) | [HYP] |
| Does MONIQ need its own hardware? | **No evidence it does.** A phone (or tablet on the table) can show attributed captions, as Ava demonstrates | [EE]/[INF] |
| Can the first product be useful without glasses? | **Plausibly yes.** Phone or tablet presentation; glasses are an upgrade path | [HYP] |
| Is standalone software a better start? | **Probably**: lowest capital, fastest iteration, no hardware support burden. Risk: competing directly with free OS features and Ava | [INF]/[HYP] |
| Evidence needed before charging | (1) A defined segment reports the problem as top-2; (2) a live pilot shows a meaningful benefit over the free alternatives the participants already use; (3) repeated voluntary use in a field pilot; (4) a real payment signal (paid pilot, employer purchase order, or refundable deposits once a product exists) | [INF] |
| £20/month | **No evidential basis.** It sits near competitor list prices (Ava premium about $9.99–$14.99; XRAI $15/$30) [EE]. Treat it as an untested anchor | [EE]/[INF] |
| Is conversation-first correct? | **Unknown.** Points against it: a crowded space and Apple shipping attention features. Points for it: frequency and an existing paying category. **Must be decided by evidence (§8)** | [HYP] |

---

## 8. Corrected budget (realistic)

### 8.1 Hidden costs in the original scenarios

| Hidden cost | Finding | Class |
|---|---|---|
| Founder time | £0 cash ≠ free. Estimated effort (hypothesis): evidence synthesis 15–25 h; 10 interviews (recruitment, ethics, sessions, transcripts, coding) 50–80 h; offline benchmarks (environment setup on an 8 GB M2, data handling, scoring) 40–100 h; the H2 web build would have been 30–60 h (removed); Wizard tool 20–40 h | [HYP] |
| Storage | AMI array audio, CHiME-6 and LOCATA are large; sizes **not verified**. The 8 GB M2's free disk is unknown | [UNV] |
| Compute | Free cloud notebooks have usage limits and require accounts [INF]. Local-only is slower but private | [INF] |
| Accounts | Hugging Face (pyannote gate), OSF, form or hosting tools: **registration is currently prohibited**; each is an owner decision | [OD] |
| VAT and delivery | ReSpeaker list price about £57.62 **excluding VAT** ([RS via search](https://uk.rs-online.com/web/p/sensor-development-tools/1743287)) [EE], so about £69 including 20% VAT, plus delivery (not verified) | [EE]/[INF] |
| Accessibility | BSL: about £144–£201.60 minimum per interpreter per 3-hour booking; **two** interpreters for ≥ 1 hour continuous; travel extra ([Bristol](https://www.bristol.gov.uk/people-communities/guide-to-our-bsl-interpreting-service)) [EE]. So one session costs about £290–£400 + travel. Accessible venue: free (home or community) or unknown | [EE]/[INF] |
| Ethics administration | University route: £0 cash, but **weeks to months** of lead time and a willing supervisor [INF]. SRA fee unknown [UNV] | [INF]/[UNV] |
| Incentives | None budgeted at £0; ethically acceptable if voluntary, but slower recruitment and more bias [INF] | [INF] |
| Hardware compatibility | Unverified for the ReSpeaker on the owner's Mac (forum reports only) [EE]/[UNV] | [UNV] |

### 8.2 Corrected scenarios

| Scenario | Spend on | Why | Removed versus the lean roadmap |
|---|---|---|---|
| **£0** | Evidence synthesis; 10 text-based interviews (after ethics approval); offline AMI benchmark and LOCATA screen (after licence check and owner approval of downloads and accounts) | Answers the first-product question and the "is audio-only attribution plausible" question without cash | H2 web study, T5 formal teardown, H5 waitlist, the diary |
| **£100** | **Thank-you vouchers** for interview participants (e.g. 10 × £10) | Fairer to participants; improves recruitment and diversity. Resolves *who* we can reach, not technology | **ReSpeaker removed** (does not resolve head-worn or table feasibility; LOCATA covers head-worn for free) |
| **£500** | £100 above + **one BSL-interpreted group conversation** (about £290–£400 + travel) | The long-term vision includes BSL users. Generalising without them is invalid. Cheaper alternative first: a university deaf-studies partner or a charity providing interpretation | — |
| **£1,000** | **Hold in reserve.** Spend only if H3 (live pilot) is approved and needs travel reimbursement or confederate thank-yous (about £100–£200), or if a phone-based pilot shows strong benefit **and** borrowing glasses has failed (second-hand display glasses: price **not verified**) | Do not spend to complete a milestone | Glasses purchase is no longer default |

**Every proposed spend states:** the uncertainty resolved, the necessity, a cheaper alternative and the decision that depends on it. See the table above; nothing is approved.

---

## 9. Recommended £0 first experiment

### Step 0 (no participants, no accounts, no downloads beyond reading public papers): published-evidence synthesis

| Element | Specification |
|---|---|
| Question | Across published studies of deaf and hard-of-hearing adults, which situations and failure types are reported as most frequent and most consequential? How strong is the evidence for each? |
| Method | Structured review: predefined search terms; inclusion criteria (deaf and hard-of-hearing adults; primary data); extraction table (situation, failure type, sample, method, effect, quality). Second reviewer if available. Candidate sources include SpeechCompass ([arXiv](https://arxiv.org/abs/2502.08848v1)), McDonnell 2021 ([arXiv](https://arxiv.org/abs/2109.10412)), the mobile sound-recognition field study ([Huang 2023](https://soundability.eecs.umich.edu/img/portfolio/Huang_MobileSoundRecog_ASSETS2023.pdf)) and the HMD social-tension review ([Goodman 2019](https://soundability.eecs.umich.edu/img/portfolio/Goodman_SocialTensionsWithHMDS_2019.pdf)) [EE] |
| Cost | £0; about 15–25 founder hours [HYP] |
| Output | A ranked evidence table and gaps; the interview guide |
| Proves | What published evidence supports. **Does not prove** the views of MONIQ's target users or their willingness to pay |

### Step 1: critical-incident interview study, minimal version

Runs only after ethics approval and owner approval of outreach.

| Element | Specification |
|---|---|
| Question | Among caption-reliant adults, what was missed in the last three important situations, why, and with what consequence? Does group-conversation attribution, attention or environment, or caption accuracy dominate? |
| Participants | **10** caption-reliant adults, recruited through one or two approved channels (e.g. lipreading classes, charity research channels with permission). At most 3 from the founder's network, analysed separately |
| Method | Text-based or captioned-video interview, about 45 min, chosen by the participant. **The opening questions do not mention MONIQ, conversation or any feature.** A ranking card-sort at the end, including conversation, attention, environmental sounds and accuracy. Two coders, independent of each other and of this assistant; codebook pre-registered (can be a dated, hashed file; no account needed) |
| Equipment | Existing laptop or phone; free captioning of video calls if the participant prefers video |
| Software development | None |
| Outcomes | For each incident: situation category, failure type (who / where / addressed / content accuracy / environmental sound / pace), consequence severity (1–5), current workaround |
| **Success** (conversation-first supported) ⟨proposed⟩ | ≥ ⟨6 of 10⟩ participants report a group-conversation incident among their three; **and** in ≥ ⟨50%⟩ of those, the coded primary failure is "who is speaking" or "being addressed" rather than caption accuracy; **and** coders agree (κ ≥ ⟨0.6⟩) |
| **Failure** (conversation-first not supported) | Group conversation in ≤ ⟨3 of 10⟩; **or** the dominant failure is caption accuracy (then MONIQ has no edge on attribution); **or** environmental or attention incidents clearly dominate (switch focus) |
| **Inconclusive** | Results between those bands; coder agreement below threshold; participant mix skewed (e.g. > 3 from the founder's network) → refine the guide, add ⟨5–8⟩ interviews in the most informative segment, or PAUSE |
| What it proves | Reported incidents and failure types in a small, specific sample: enough to choose **which** value test to run next |
| What it does not prove | Prevalence; willingness to pay; that a MONIQ cue would help; generalisation to BSL users or other segments |
| Decision changed | The first-product focus (conversation, attention or environment, or "accuracy is the problem"), and whether H3 (live Wizard-of-Oz) is worth preparing |

**Why this beats the alternatives:**
- It is the only £0 step that can **change the first-product decision**.
- It requires no software and no data licences.
- It does not assume conversation-first.

The offline AMI benchmark (T3) can run in parallel **if approved**, but it answers a **secondary** question (feasibility of a feature not yet shown to matter). [INF]

---

## 10. Revised staged roadmap and decision framework

### 10.1 Stages (no stage authorises the next)

| Stage | Content | Entry | Exit evidence | Cost |
|---|---|---|---|---|
| **S0** | Owner decisions (§11); browser verification of the licences in §12 | This audit accepted | Decisions recorded | £0 |
| **S1** | Evidence synthesis (Step 0) | S0 | Evidence table | £0 |
| **S2** | 10 critical-incident interviews (Step 1) | Ethics approval; outreach approved | Success, failure or inconclusive per §9 | £0 (+£100 vouchers optional) |
| **S2-T** (parallel, optional) | Offline AMI ASR and diarisation upper-bound benchmark; LOCATA head-worn (HA-dummy) DOA screen | Licences confirmed; downloads and any accounts approved | Per-dataset WER, DER and DOA error, with fixed scoring, labelled upper bounds | £0 |
| **S3** | Value test matched to the S2 outcome. Conversation: **H3** live Wizard-of-Oz, C0 versus best cue + one degraded arm. Attention or environment: an equivalent live-scenario test | S2 success; wizard-tool build approved; ethics | Effect estimate with interval; preference; tolerance | £0–£200 |
| **S4** | Own recordings (H4) in a MONIQ-like setting, plus a decision on sensing | S3 positive; DPIA; consent | Requirement check against 2.0 §6.5 (proposed values) | £0 (hardware only if justified) |
| **S5** | Seek funding or a partner for a powered study and prototype | S3/S4 positive | Grant, partner or paid pilot | — |

### 10.2 Decision framework

| Outcome | Evidence required |
|---|---|
| **PROCEED** (to the next stage, with owner sign-off) | The stage's success criteria are met; coder agreement is adequate; no unresolved licence or ethics issue; the result is robust to excluding founder-network participants |
| **REVISE** | The problem is supported but the experiment or product framing is wrong. Examples: conversation incidents are frequent but the dominant failure is caption accuracy, not attribution; or attention or environment dominates. Redesign the next value test accordingly |
| **PAUSE** | Missing ethics approval, licence confirmation, owner approval or participants; inconclusive results; coder disagreement; or a key technical fact is still unverified (e.g. raw channel access) |
| **STOP** (for the current hypothesis) | Failure criteria are met **twice** (in S2 and in a follow-up of 5–8 further interviews); **or** S3 shows no benefit even with perfect wizard information; **or** a free incumbent already meets users' stated needs in S2 interviews. STOP applies to the hypothesis tested, not automatically to MONIQ's long-term vision; the owner decides what is next |

---

## 11. Risk register (ranked by severity)

| Rank | Risk | Severity | Likelihood | Mitigation | Class |
|---|---|---|---|---|---|
| 1 | Running a pseudo-experiment (H2 as specified) produces false confidence in direction or addressee value | Critical | High if run | Withdrawn (§4) | [INF] |
| 2 | Conversation-first locked in without evidence; attention space already partly served (Apple Name Recognition) | High | High | Step 1 asks neutrally; REVISE path | [EE]/[INF] |
| 3 | Licence misuse (EasyCom NC; unclear Ego4D/CHiME; gated weights) | High | Medium | Licence register; browser verification; permission requests (§12) | [VF]/[EE] |
| 4 | Data-protection breach in research (health data, third-party voices, AMI faces) | High | Medium | Ethics review; data-protection advice; minimisation; no faces | [INF] |
| 5 | Founder-time overrun ("£0" consumes months) | High | High | Cut to Step 0 + Step 1 first; time-box each stage | [HYP] |
| 6 | Offline benchmarks misread as live feasibility | Medium | Medium | Label as upper bounds; separate latency test | [VF]/[INF] |
| 7 | Volunteer and network bias | Medium | High | Cap and separate analysis; multiple channels | [INF] |
| 8 | Hardware bought that does not answer the question (ReSpeaker) | Medium | Medium | Removed; LOCATA HA dummies instead | [EE]/[INF] |
| 9 | BSL users excluded, while the vision claims to serve them | Medium | High at £0–£100 | State it explicitly; £500 session or a partner | [INF] |
| 10 | Self-audit blind spots (same author) | Medium | Certain | External reviewer before S3 | [VF] |

---

## 12. Owner decisions required before any execution

1. Accept, amend or reject this audit's verdict (REVISE + PAUSE) and the withdrawals: H2 as specified, T5 as an experiment, H5, the diary, the ReSpeaker purchase.
2. Confirm that the first-product decision stays **open** pending Step 1.
3. Approve Step 0 (evidence synthesis). It needs only reading public papers.
4. Choose the ethics route for Step 1 (a university partner is recommended).
5. Approve outreach channels and wording for 10 interview participants.
6. Decide on thank-you vouchers (£0 or £100).
7. Approve the proposed thresholds ⟨…⟩ in §9, or replace them.
8. Decide whether to run S2-T (offline benchmarks) in parallel. If yes, approve: dataset downloads, a Hugging Face account and pyannote gate acceptance, local-only processing, and storage.
9. Decide whether to request EasyCom permission from its authors, or to seek an academic partner.
10. Appoint an independent second coder or reviewer (not the founder, not this assistant).
11. Decide on the £500 BSL session, or pursue a partner.
12. Commission data-protection and ethics advice before any human study.

## 13. Explicitly unverified

| # | Item | Why unverified | How to verify |
|---|---|---|---|
| U1 | AMI licence wording, annotation-licence exceptions, participant-consent terms, seat positions, dataset size | Primary site unreachable | Owner reads groups.inf.ed.ac.uk/ami pages and the documentation |
| U2 | LOCATA exact ODC licence variant | Primary unreachable | Zenodo record 3630471 |
| U3 | CHiME-6 / CHiME-5 terms (OpenSLR CC BY-SA versus Sheffield licensing) | Primary unreachable | OpenSLR 150 LICENSE.txt; Sheffield page |
| U4 | Ego4D licence scope | Conflicting secondary sources | The signed licence text |
| U5 | pyannote `community-1` and 3.1 weight licences and gate terms | Hugging Face unreachable | Model cards |
| U6 | Ava free-tier limits and terms (benchmarking, cloud processing) | Site unreachable | ava.me terms |
| U7 | Owner's Mac and phone: channel count, raw access, shared clock, OS processing | **Physical test** | Zero-build check (§3.9), only after approval |
| U8 | ReSpeaker sample rate, raw channels on the owner's Mac, price including delivery | Vendor pages unreachable; physical test | Not needed unless re-justified |
| U9 | Whisper and pyannote latency and memory **on the owner's M2 8 GB** | **Physical test** | S2-T, if approved |
| U10 | Whether Whisper was trained on AMI or CHiME data (benchmark contamination) | Training data not public | Not resolvable; report as a limitation |
| U11 | Accuracy of AMI segment boundaries and word timings | Not found | AMI documentation |
| U12 | Second-hand display-glasses prices and SDK openness | Not researched | Only if needed later |
| U13 | SRA ethics-appraisal fee and turnaround | Not found | SRA enquiry (owner approval needed) |
| U14 | Apple Name Recognition reliability (reviewers report it as buggy and inconsistent) [EE] | Secondary reviews only | Informal owner use; not a study |
| U15 | Founder-hour estimates | Hypotheses | Track actual time in S1 |

---

**Final status: AUDIT ONLY. NO EXECUTION AUTHORISED. Awaiting explicit owner approval.**

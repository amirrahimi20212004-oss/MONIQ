# MONIQ lean validation roadmap

| | |
|---|---|
| Date | 2026-12-03 |
| Status | **PLANNING ONLY. AWAITING OWNER REVIEW.** Nothing implemented, run, downloaded or purchased |
| Replaces | The **budget and experiment-execution parts** of `MONIQ-STRATEGIC-REASSESSMENT-2.0.md` (§7 budgets, §10 costs). Everything else in 2.0 (product definition, architecture, speaker-intelligence analysis, regulatory boundaries) still stands. Earlier documents are unchanged |
| Constraint | No research budget. Spending scenarios: **£0, £100, £500 and £1,000 in total** |
| Principle | **Reduce the cost of finding out, not the ambition, and not the rigour.** |
| Reviewer caveat | Same author as all earlier MONIQ documents: a self-review |

**Evidence tags** (as in 2.0):

| Tag | Meaning |
|---|---|
| **[EST]** | Established in this project |
| **[EXT]** | External source, linked |
| **[INF]** | Technical inference |
| **[HYP]** | Product or commercial hypothesis |
| **[OWN]** | Owner decision |

Thresholds written **⟨…⟩** are proposals needing owner approval.

---

## 0. Summary

1. **Most early uncertainty can be reduced for £0.** It needs public, licensed datasets, free open-source models, simulation, the owner's existing Mac and phone, free tiers of competitor apps, and volunteer participants recruited ethically.
2. **The order changes.**
   - Cheap **technical** screens on public recordings now run **in parallel** with problem discovery, because they need no participants.
   - The Wizard-of-Oz study gets a **£0 online pre-screen**. It uses real, CC BY 4.0-licensed meeting recordings (AMI) that already carry human speaker labels.
   - The expensive live studies are run only if the cheap screens justify them.
3. **The money is reserved for things that genuinely cannot be learned for free:**
   - a synchronised multi-microphone array, **only if** the owner's devices cannot record synced multi-channel audio;
   - thank-you payments where volunteers' time is substantial;
   - BSL interpretation, so that Deaf BSL users are not excluded by running an inaccessible study;
   - optionally, one second-hand pair of display glasses, **only if** the phone-screen studies leave a glasses-specific question open.
4. **Integrity rules are not relaxed.** Small, cheap studies are labelled **pilots/exploratory**. Their purpose is to decide whether a larger study is justified, **not** to prove benefit. They are pre-registered for free (OSF), and their analysis is separated from data collection. Negative results are reported.

---

## 1. Integrity rules that do not change with budget

| # | Rule | Low-cost way to keep it |
|---|---|---|
| I1 | Pre-register questions, measures and decision rules before collecting data | Free [OSF](https://osf.io) pre-registration, or a dated, hashed document in the MONIQ repository [INF] |
| I2 | Separate exploratory from confirmatory claims | Small studies report **effect estimates with uncertainty intervals**, not "proven" [INF] |
| I3 | Independent annotation and coding | A second coder who is not the owner and not this assistant: a volunteer peer, a student partner or a reciprocal swap with another founder. The assistant must **never** be the sole judge (the Second Sight lesson: S1 was assistant-judged) [EST] |
| I4 | Sealed hold-outs | Choose hold-out recordings or sessions before any tuning; log every access (the method from `second_sight_lab`, re-implemented, not imported) [EST]/[INF] |
| I5 | Ethics review before any human study | §5.2 lists low-cost routes. **No human study runs without one** [OWN] |
| I6 | Accessibility of the research itself | Offer a text, captioned-video or (when funded) BSL route. **Do not run a BSL-excluding study and generalise it to BSL users** [INF] |
| I7 | Licences respected | Check each dataset's and model's licence before use (§3). Non-commercial data is not used by a commercial venture without permission or a qualifying academic partner [INF] |
| I8 | Private recordings never leave the owner's devices | Free cloud compute (e.g. Colab) only for **public** datasets [INF] |
| I9 | Report negative results | Every experiment has written failure criteria and a decision attached |

---

## 2. What can and cannot be validated without money

### 2.1 Can be validated (or meaningfully de-risked) for £0

| Question | How | Type |
|---|---|---|
| Is the group-conversation problem real, frequent and painful for a defined segment? | Literature, publicly available community discussions (aggregated, no identifying quotes), volunteer text and video interviews, a lightweight diary | Human, £0 |
| Do speaker labels or direction cues help comprehension, **as a screen**? | An online study using AMI meeting video and human-transcribed, speaker-labelled captions | Human, remote, £0 |
| How good are free ASR and diarisation models on real multi-party audio? | Whisper and pyannote on AMI and CHiME-6 | No human, £0 |
| How accurate is localisation on real arrays in real rooms? | Classical direction-of-arrival methods on LOCATA and the AMI arrays | No human, £0 |
| Which microphone geometries are plausible (glasses frame versus table; 2, 3 or 4 mics; aperture; sync tolerance)? | Room simulation (pyroomacoustics) | No human, £0 |
| Can the owner's existing phone or laptop record synchronised multi-channel raw audio? | Device capability check | Owner's device, £0 |
| Can streaming ASR run on the owner's Mac or phone within latency? | whisper.cpp / faster-whisper benchmarks | No human, £0 |
| What do competitors actually do (versus claim)? | Free tiers: Ava, Google Live Transcribe, Apple Live Captions, run on owned phones | No human, £0 |
| Early willingness-to-pay **signals** (not proof) | Interview price questions; a waitlist page showing indicative prices (no money taken) | Human, about £0 |

### 2.2 Cannot be validated properly without some money (or a partner)

| Question | Why £0 is insufficient | Cheapest route |
|---|---|---|
| Real-room localisation **with MONIQ's candidate geometry** | Needs a sample-synchronised multi-mic recorder if owned devices fail the capability check | One commodity 4-mic USB array (£100 scenario) |
| BSL users' needs | Requires qualified interpreters | One interpreted group session (£500 scenario) or a charity or university partner |
| Head-worn display experience (glance behaviour, social acceptability) | Phone-screen studies cannot answer it | One second-hand display-glasses unit (£1,000 scenario), or borrowing |
| Hearing-aid compatibility | Needs real devices | Participants' **own** aids, with consent, using only standard phone audio (no modification): £0 equipment, but needs ethics approval |
| Confirmatory effect sizes | Needs adequately powered samples (about 15–34 participants, 2.0 §7.B) | Grant-funded or partner-run later |
| Actual willingness to pay | Only real transactions prove it | Paid pilot or refundable deposits later, after a product exists |
| Regulatory status, DPIA sign-off | Specialist judgement | Free first-line routes (§5.4), then paid advice when there is revenue or a grant |

---

## 3. Open-source models and public datasets (licence-checked)

**Licences must be re-checked at the source before any download.** [OWN]

### 3.1 Models and software

| Tool | Use | Licence (as found) | Notes | Tag |
|---|---|---|---|---|
| OpenAI Whisper | ASR baseline | **MIT** for code and weights ([GitHub](https://github.com/openai/whisper)) | One discussion questions commercial use of the weights ([discussion](https://github.com/openai/whisper/discussions/1216)); the repository states MIT | [EXT] |
| whisper.cpp / faster-whisper | Efficient on-device ASR | MIT (from memory; **search did not confirm**: check the LICENSE files) | whisper.cpp runs on Apple Silicon CPU and GPU | [INF] verify |
| Silero VAD | Voice activity detection | **MIT** ([Praat manual copy](https://www.fon.hum.uva.nl/praat/manual/Silero_VAD_MIT_License.html)) | Silero's **ASR** models are **not** MIT (CC BY-NC-SA) ([Echogarden licences](https://unpkg.com/echogarden@2.9.0/docs/Licenses.md)) | [EXT] |
| pyannote `speaker-diarization-3.1` | Diarisation | **MIT**, but **gated** on Hugging Face: accepting conditions shares contact details ([HF](https://huggingface.co/pyannote/speaker-diarization-3.1)) | Gate acceptance uses the owner's account; owner decision | [EXT] / [OWN] |
| sherpa-onnx | On-device streaming ASR, diarisation, speaker ID on Android/iOS | Apache-2.0 (from memory; **check LICENSE**). Functions confirmed ([pkg.go.dev](https://pkg.go.dev/github.com/k2-fsa/sherpa-onnx)) | Pre-built Android demos exist | [EXT] / [INF] |
| pyroomacoustics | Room simulation; DOA (MUSIC, SRP-PHAT, FRIDA); beamforming | MIT (directory listing; [paper](https://arxiv.org/pdf/1710.04196)) | Core simulation tool for §4.1 | [EXT] |
| Ultralytics YOLO | — | AGPL-3.0 / enterprise ([Ultralytics](https://www.ultralytics.com/license)) | **Not needed** in early MONIQ (2.0 §3) | [EXT] |

### 3.2 Datasets

| Dataset | What it gives MONIQ | Licence (as found) | Usable by a commercial venture? | Tag |
|---|---|---|---|---|
| **AMI Meeting Corpus** | About 100 h of real 4-person meetings: headset (close-talk) + **two 8-mic table arrays** + video + speaker-labelled transcripts | **CC BY 4.0** for signals, transcripts and some annotations ([AMI download](https://groups.inf.ed.ac.uk/ami/download)) | **Yes**, with attribution; check each annotation file | [EXT] |
| **CHiME-6** (dinner parties) | Real home dinner parties, distributed arrays, overlap-heavy | **CC BY-SA 4.0** per OpenSLR, inherited from CHiME-5 ([OpenSLR 150](https://openslr.org/150)) | Yes for evaluation; share-alike applies to adapted datasets; verify the licence file | [EXT] |
| **LOCATA** | Localisation and tracking with **ground-truth positions**; static and moving sources; several arrays | **Open Data Commons** ([LOCATA](https://www.locata.lms.tf.fau.de/corpus/); [Zenodo](https://zenodo.org/record/3630471)) | Likely yes; confirm which ODC licence | [EXT] |
| **NOTSOFAR-1** | Real office meetings, many speakers, short turns | A CC BY 4.0 change was proposed; merge **not confirmed** ([HF discussion](https://huggingface.co/datasets/microsoft/NOTSOFAR/discussions/9)) | Unclear: verify | [EXT] |
| **EasyCom** | **Glasses-mounted 4-mic array** + egocentric video in restaurant noise: closest to MONIQ | **CC BY-NC 4.0** (secondary source: [EgoSpeak card](https://huggingface.co/datasets/kjunh/EgoSpeak)) | **Not without permission**, or via a non-commercial academic partner | [EXT] / [OWN] |
| **Ego4D** ("talking to me") | Addressee detection benchmark | Own research licence (as I recall; the search was inconclusive) | **Not assumed**; verify; likely needs an academic partner | [INF] |
| **STARSS23** | Spatial sound-event localisation (for the later environmental-sound phase) | "Open" on Zenodo; licence name not confirmed ([Zenodo](https://zenodo.org/records/7880637)) | Verify | [EXT] |

**Key point:** AMI alone supports **three** zero-cost workstreams (§4.2, §4.3, §6.2), and its licence permits commercial R&D with attribution. [EXT]/[INF]

---

## 4. Experiments without human participants (£0)

Each experiment has the same structure:
- **Q:** the question it answers;
- **Method;**
- **Measures;**
- **Go / Stop** rules ⟨proposed⟩;
- **Decision:** what depends on the result;
- **Limits:** what it cannot tell us.

### T0: device capability audit (owner's existing devices)

- **Q:** Can the owner's Mac or phone record **≥ 3 sample-synchronised raw microphone channels**?
- **Method:**
  - On Android, check `PROPERTY_SUPPORT_AUDIO_SOURCE_UNPROCESSED` and request a channel-index mask. The platform expects one channel per microphone for unprocessed capture on multi-mic devices, but support varies by manufacturer ([Android CDD](https://android.googlesource.com/platform/compatibility/cdd/+/refs/tags/android-9.0.0_r9/5_multimedia/5_11_unprocessed-audio.md); [AudioSource](https://developer.android.com/reference/android/media/MediaRecorder.AudioSource?hl=it)) [EXT].
  - On the Mac and iPhone, inspect the available input channels.
  - Requires a tiny test script: **owner approval, because it is a small build.**
- **Measures:** channel count; sample rate; whether channels are independent (not duplicated or processed); inter-channel coherence on a clap test.
- **Go:** ≥ 3 independent synchronised channels → the £100 array is **not needed**. **Stop / Spend:** ≤ 2 → justifies the array (§7).
- **Limits:** phone mic geometry is fixed and small; useful for feasibility, not the final product.

### T1: geometry simulation

- **Q:** Which geometries can plausibly meet the 2.0 §6.5 requirements?
  - glasses frame with 2, 3 or 4 mics (≈ 14 cm aperture);
  - table circular array;
  - phone.
- **Method:** pyroomacoustics image-source simulation.
  - Rooms with RT60 ⟨0.2–0.8 s⟩; 3–5 talkers; babble at ⟨0–10 dB⟩ SNR.
  - Inject **clock skew and jitter** to find the synchronisation tolerance.
  - Algorithms: GCC-PHAT, SRP-PHAT, MUSIC.
  - Head rotation simulated.
- **Measures:** bearing-error median and p90; front-back confusion; two-talker resolution; sensitivity to skew.
- **Go:** ≥ 1 wearable or table geometry meets the requirements **in simulation** with margin ⟨≥ 30%⟩. **Stop:** none meets them even in simulation, so rethink sensing (add vision; table device only).
- **Decision:** which geometry to test in real recordings; whether to spend on an array.
- **Limits:** **simulation can rule designs out, never in.** Real-world reverberation, diffraction around the head and mic mismatch are not fully modelled. [INF]

### T2: localisation on real public recordings

- **Q:** How large is the gap between simulation and real rooms?
- **Method:** the same algorithms on LOCATA (ground-truth positions) and AMI table arrays (seat positions known per room layout). Per-condition error. EasyCom only if permission or a partner allows (§3.2).
- **Measures:** as T1, per reverberation and overlap condition.
- **Go / Stop:** compare with T1. A large gap (⟨> 2× error⟩) means simulation-based design is unreliable, so prioritise real recordings (T4/H4).
- **Limits:** no glasses-mounted array in the commercially usable datasets.

### T3: free-model ASR and diarisation baseline

- **Q:** What WER, DER and speaker-attributed WER do free models reach on real multi-party audio? Does adding direction information improve diarisation?
- **Method:** Whisper (several sizes) + Silero VAD + pyannote 3.1 on AMI (headset versus far-field array) and CHiME-6. Direction-informed clustering compared with audio-only. Use **official evaluation splits as sealed hold-outs**. Free Colab or the M2 Mac for compute.
- **Measures:** WER, DER (miss, false alarm, confusion), cpWER, speaker-count error, real-time factor.
- **Go:** far-field DER is within the error tolerance that H2 suggests users accept (§6.2). **Stop:** DER is far beyond tolerance, and direction does not help. Attribution would then need close-talk input (for example, others' phones, as Ava's multi-device mode does ([Ava](https://help.ava.me/en/articles/6407811-how-to-caption-different-people-using-one-ava-account-in-group-conversations))) or vision.
- **Decision:** whether audio-only attribution is a credible v1, or whether MONIQ v1 must use a multi-device or vision design.
- **Limits:** AMI is a meeting room, not a café; CHiME-6 is a home.

### T4: latency and compute on owned hardware

- **Q:** Can streaming ASR, VAD and DOA run in real time on the owner's M2 Mac and phone?
- **Method:** whisper.cpp / sherpa-onnx benchmarks on AMI clips; measure end-of-word-to-text latency and CPU.
- **Go:** p95 caption latency ≤ ⟨1.5 s⟩ at ≤ ⟨50%⟩ CPU on a phone-class device. **Stop:** if not met, a cloud-optional design is needed, which has privacy consequences (2.0 §8).
- **Limits:** the owner's phone is not every phone.

### T5: competitor teardown (free tiers, owned phones)

- **Q:** What do Ava (free tier), Live Transcribe and Apple Live Captions actually do with 3–4 speakers?
- **Method:** play the **same AMI clips** through a speaker to each app.
  - Score attribution and WER against AMI transcripts.
  - A second person scores independently.
- **Measures:** WER, speaker-attribution accuracy, latency, offline behaviour.
- **Decision:** the real baseline MONIQ must beat. If a free app already reaches the users' tolerance, MONIQ's differentiation must lie elsewhere.
- **Limits:** loudspeaker playback is not live speech; the result is a relative comparison only.

---

## 5. Experiments with human participants (lean versions)

### 5.1 Free and ethical recruitment routes (all need owner approval and permission from the organisation)

| Route | Fit | Notes | Tag |
|---|---|---|---|
| **University partnership**: a student project (HCI, audiology, deaf studies, speech technology MSc or PhD) | **Best value**: brings ethics review, supervision and sometimes participant funds | A clear project brief is needed; data ownership and IP must be agreed in writing. UK university RECs typically review their own students' studies [INF] | [INF] / [OWN] |
| **Lipreading classes and teachers** (late-deafened adults) | Strong fit for the target segment | Ask teachers to share an invitation; never pressure | [HYP] |
| **Hearing-loss charities' research-participation channels** (e.g. RNID, Hearing Link) | Broad reach | Many charities circulate research calls; whether they will for a start-up is **unverified** | [HYP] |
| **Online communities** (deaf and hard-of-hearing forums, subreddits, hearing-loss groups) | Free, wide | Post **only with moderator permission**; disclose the commercial interest | [INF] |
| **Personal and community network** (family, colleagues, local hard-of-hearing clubs) | Easy | Risk of bias and of over-friendly feedback. Cap at ⟨25%⟩ of the sample and flag it in analysis | [INF] |
| **Hearing volunteers as confederates** (talkers in group sessions) | Needed for live Wizard and recordings | Friends and family acceptable; consent still required | [INF] |

**Unpaid participation** [INF]:
- It is ethically acceptable if it is voluntary, informed and free of coercion, with no hidden costs (travel reimbursed if they travel).
- Offer reciprocal value: findings summary, credit, early access.
- **Do not** offer "free product forever" as an inducement that biases answers.
- Where a participant gives substantial time (a diary study, 2+ hour sessions), small thank-you payments are fairer. NIHR involvement rates (about £27.50/hour) are a benchmark for involvement, not a legal minimum ([UCL/NIHR](https://www.ucl.ac.uk/joint-research-office/news/2025/dec/nihr-increases-payment-rates-public-involvement-research)) [EXT]. This is where the £100–£500 scenarios spend money.

### 5.2 Low-cost ethics routes

| Route | Cost | Status | Tag |
|---|---|---|---|
| University partner's REC (via the student project) | £0 to MONIQ | Strongest option | [INF] |
| Social Research Association ethics appraisal service | Advisory opinion from volunteer researchers; fee **not found** | Advisory only, not a formal approval ([SRA](https://the-sra.org.uk/SRA/SRA/Ethics/Ethics-appraisal-service.aspx); [UKRIO](https://ukrio.org/?p=9136)) | [EXT] |
| Self-governed review against the UKRIO code, with an independent volunteer panel (ideally including a deaf or hard-of-hearing person and someone with research-ethics experience) | £0 | Weaker. Acceptable **only** for minimal-risk studies (anonymous online survey, text interview). **Not** for recordings of third parties | [INF] |

### H1: problem discovery (replaces 2.0 Experiment A at pilot scale)

- **Q:** As in 2.0 §7.A (RQ-A1 to A5), with the comparison of conversation and environmental awareness kept.
- **Participants:** ⟨8–12⟩ caption-reliant or late-deafened adults (G1) and ⟨6–8⟩ hearing-aid users who struggle in groups (G3). G2 (working-age) overlaps both and is tagged.
  - G4 (BSL users) only if interpretation is funded (£500 scenario) or a partner provides it. **Otherwise the report states clearly that BSL users are not represented.**
- **Sample-size rationale:** first-pass saturation check. Guest et al. found most themes appear within the first 6–12 interviews in homogeneous groups ([Guest, Bunce & Johnson 2006](https://doi.org/10.1177/1525822X05279903)) [EXT]. Report new-theme counts per interview, to show whether saturation was reached.
- **Method (low cost):**
  - Interviews by **text chat, email or video with free automatic captions**, as the participant prefers. This is often *more* accessible for caption-reliant users. [INF]
  - "Diary-lite": 7 days, a 2-minute form after each group conversation (free form tools; check the data location).
  - A card-sort of 10 capabilities, including environmental awareness.
  - A second coder codes independently.
- **Measures, success and failure criteria:** as 2.0 §7.A. Thresholds stay ⟨proposed⟩ and are applied as **signals for a larger study**, not as proof.
- **Privacy:** text-first means no voice data; video calls not recorded unless consented (notes instead); pseudonymised; retention ⟨12 months⟩.
- **Cost:** £0 (or vouchers in the £100+ scenarios).
- **Decision:** continue or change the first-product focus; design H2 around the top failure types.

### H2: online value pre-screen using AMI (new, £0)

- **Q:** With **perfect** speaker information, does adding speaker identity or direction to captions improve comprehension of real multi-party conversation for caption-reliant viewers, compared with plain captions?
- **Stimuli:**
  - ⟨8–12⟩ AMI meeting excerpts of ⟨2–3 min⟩ each (CC BY 4.0; attribution required ([AMI](https://groups.inf.ed.ac.uk/ami/download))) [EXT].
  - Captions built from AMI's **human transcripts**, so caption accuracy is identical across conditions.
  - Speaker labels come from AMI's annotation, so they are perfect "wizard" data at £0.
  - Direction glyphs are derived from known seat positions. Only the room view is shown, or audio only with captions, to mimic not being able to see everyone.
- **Conditions:** C0 plain captions; C1 + speaker colour or label; C2 + direction glyph; optionally D1, C1 with ⟨10–15%⟩ injected label errors. Within-subject, counterbalanced, different clips per condition.
- **Platform:** a static web page (free hosting) or a free form tool with embedded video. No account required; no personal data beyond optional demographics.
- **Measures:** attribution questions ("who suggested X?"), content questions, missed key points, a short workload rating (raw NASA-TLX items), preference ranking.
- **Sample:** as many volunteers as recruitment allows. ⟨Aim ≥ 15⟩ caption-reliant viewers. Report effect sizes with 95% intervals. **No confirmatory claim.**
- **Go to the live study:** the mean improvement on attribution questions is ⟨≥ 10 points⟩ with an interval that excludes 0, **or** a clear preference ⟨≥ 65%⟩.
- **Stop:** no benefit even with perfect labels. That is a strong negative signal against prioritising speaker attribution. Revisit with H1 data.
- **Limits:** it is passive viewing (no participation measure), uses a screen rather than glasses, and AMI is British/European meeting talk from about 2005.
- **Ethics:** minimal risk; anonymous. Self-governed review is acceptable **if** fully anonymous; the university route is preferred.

### H3: live Wizard-of-Oz pilot (lean version of 2.0 Experiment B)

- **Run only if H2 shows a signal.**
- **Q:** Do the cues that helped in H2 also help in **live** conversation, including participation and response when addressed?
- **Set-up (£0):**
  - Owner's laptop (wizard keyboard tool: **a small build that needs approval**) and owner's phone as display.
  - Captions from a free on-device captioner, or the wizard-corrected transcript.
  - Volunteer confederates (3), a planning game, a home or free community room.
- **Participants:** ⟨6–10⟩ caption-reliant adults; within-subject C0 versus the best H2 cue; addressee cue (glyph + phone vibration) as an extra condition.
- **Measures:** as 2.0 §7.B. Video-coded participation if consented, coded by an independent volunteer coder.
- **Purpose:** **estimate effect size and feasibility** (recruitment, fatigue, wizard accuracy) to decide whether a powered study (2.0 §7.B, about 15–34 participants) is worth funding.
- **Cost:** £0. Travel and thank-you payments in the £500+ scenarios.

### H4: own-recording feasibility with volunteers

- **Run only if T1–T3 leave real-room uncertainty.**
- **Q:** How does localisation and attribution perform on **MONIQ-like** recordings: a café-like table conversation, with the target device position?
- **Set-up:**
  - The owner's device(s) that passed T0, or the £100 array.
  - **Ground truth at £0:** each talker's own phone records near them as a close-talk reference, synced by a clap marker. Seats are measured with a tape measure.
  - All talkers consent.
  - **No public recording:** home or private room, with café babble played back.
- **Measures:** 2.0 §6.5 metrics. One session is chosen before analysis as the sealed hold-out.
- **Cost:** £0–£70.

### H5: willingness-to-pay signals

- **Method:**
  - Price questions inside H1.
  - Optionally, a waitlist page describing the concept with indicative price tiers. **No money taken; nothing misrepresented as available.**
- **Measures:** sign-ups per tier, and stated payer (self, employer, other).
- **Limits:** **stated** intention is weak evidence. It is labelled as such. [INF]

---

## 6. Sequencing and decision gates

```
               ┌──────────── no participants (start now, after approval) ───────────┐
Week 0–6   T0 device audit · T1 simulation · T3 ASR/diarisation baseline · T4 latency · T5 teardown
Week 2–8   T2 real-array localisation                                    (parallel)
               └───────────────────────────────────────────────────────────────────────┘
               ┌──────────── participants (after ethics route agreed) ─────────────────┐
Week 2–10  H1 problem discovery (+H5 signals)
Week 6–12  H2 AMI online value pre-screen      (needs H1 early themes for question design)
               └───────────────────────────────────────────────────────────────────────┘
GATE 1 (owner): is the problem real (H1), does perfect info help (H2), is audio-only attribution
                technically plausible (T1–T3)?
   ├─ all yes  → H3 live pilot + H4 own recordings → GATE 2 → seek funding/partner for powered study + prototype
   ├─ H1 yes, H2 no → reconsider first product (environmental/attention focus) — re-run H2-style screen for it
   ├─ H2 yes, T-series no → v1 needs multi-device (others' phones) or vision; redesign; re-screen
   └─ H1 no  → stop Conversation-first; re-examine MONIQ thesis
```

Week numbers assume part-time founder effort and are **[HYP]**. **No gate opens the next phase automatically.** [OWN]

### 6.1 Lean roadmap mapped to the 2.0 phases

| 2.0 phase | Lean version | Entry | Exit (signal to continue) | Failure condition | Cost |
|---|---|---|---|---|---|
| 0. Audit | Done (documents) | — | Owner accepts the lean plan | — | £0 |
| 1. Problem validation | H1 + H5 + desk research | Ethics route agreed | Problem ranked top-2 in ≥ 1 segment ⟨proposed⟩; themes approaching saturation | Problem not prioritised by users | £0–£150 |
| 2. Value validation | H2 (screen) → H3 (pilot) | Phase 1 signal | Effect estimate justifies a powered study | No benefit with perfect information | £0–£300 |
| (Technical screen, new and parallel) | T0–T5 | Licences checked | Audio-only attribution plausible within tolerance | Far beyond tolerance with no alternative design | £0–£70 |
| 3. Prototype | **Not funded in any scenario here.** Needs a grant, partner or revenue | Gates 1 and 2 | — | — | — |
| 4–5. Technical and independent user validation | Requires external funding or a partner (university, charity, grant) | Phase 3 | — | — | — |
| Later (Sound, Vision, Hearing) | Desk research and T-style dataset screens only (e.g. STARSS23 for sound localisation, licence permitting) | Owner gate | — | — | £0 |

---

## 7. Budget scenarios

### 7.1 £0 scenario

| Includes | Excludes (stated as limitations) |
|---|---|
| T0–T5, H1 (text/video, volunteers), H2 (online AMI screen), H5, desk research, OSF pre-registration, university-partner outreach | BSL users (not represented); any test needing a synchronised array if T0 fails; head-worn display questions; payments for participants' time |

**What it can decide:** whether the problem is real enough, whether perfect attribution helps (screen), and whether audio-only attribution is technically plausible on public data. **This is most of Gate 1.** [INF]

### 7.2 £100 scenario

Every expenditure carries a justification:

| Item | Cost (approx.) | Uncertainty resolved | Why necessary | Cheaper alternative? | Decision depending on it |
|---|---|---|---|---|---|
| **Seeed ReSpeaker Mic Array v2.0** (4 mics, USB, XMOS), **only if T0 fails** | About £58 ex VAT ([RS UK](https://uk.rs-online.com/web/p/sensor-development-tools/1743287)), about $67 ([RobotShop](https://www.robotshop.com/en/seeedstudio-respeaker-mic-array-v20-far-field-4-pdm-microphones.html)) | Real-room localisation with a known 4-mic geometry and a shared clock (H4; R-LOC and R-SYNC in 2.0 §6.5) | Owned phones and laptops typically give ≤ 2 processed channels; separate phones are **not** sample-synchronised, so time-difference methods fail [INF] | Yes, if T0 shows ≥ 3 raw synced channels on the owner's device: then buy nothing. Raw per-mic output over USB needs firmware verification (the search did not confirm it) | Whether a table-placed array meets requirements; whether to pursue table versus head-worn sensing |
| Remainder (about £30) | — | — | Reserve; or thank-you vouchers for ⟨3⟩ diary participants (H1) | — | Retention in the diary study |

If T0 passes, the £100 goes to **H1 thank-you vouchers** (e.g. ⟨8 × £10⟩). That reduces drop-out in the diary-lite and respects participants' time.

### 7.3 £500 scenario (cumulative)

| Item | Cost | Uncertainty resolved | Why necessary | Cheaper alternative? | Decision |
|---|---|---|---|---|---|
| £100 scenario | ≤ £100 | as above | | | |
| **BSL-interpreted session** with ⟨4–6⟩ Deaf BSL users (one 2–3 hour group) | About £290–£400 for **two** interpreters (Bristol: about £144–£202 minimum per interpreter per 3-hour booking; two are needed for ≥ 1 h of continuous work ([Bristol](https://www.bristol.gov.uk/people-communities/guide-to-our-bsl-interpreting-service))) | Whether the MONIQ vision serves BSL users at all, and what they would need (2.0 §4 segment S4) | Without it, MONIQ's long-term vision makes claims about a group it has not heard from; running it without interpreters would be unethical and invalid | Partner charity or a university deaf-studies department providing interpretation, or a Deaf co-researcher who is BSL-fluent | Whether BSL-related capabilities enter the long-term roadmap, and how |
| Thank-you vouchers for H3 participants | ⟨8 × £10–15⟩ ≈ £100 | Recruitment and retention for the live pilot | 2+ hour sessions are a substantial ask | Volunteers only (risks bias towards enthusiasts) | H3 feasibility |

### 7.4 £1,000 scenario (cumulative)

| Item | Cost | Uncertainty resolved | Why necessary | Cheaper alternative? | Decision |
|---|---|---|---|---|---|
| £500 scenario | ≤ £500 | | | | |
| **One second-hand display-glasses unit with a third-party SDK** (model chosen by SDK openness), **only if** H2/H3 succeed on a phone screen | ⟨£300–450⟩ second-hand; **prices not verified** | Whether glancing at head-worn captions with cues keeps the benefit seen on the phone screen; social acceptability; SDK reality (2.0 T2 risk) | Phone-screen results may not transfer: head-worn displays change attention and social dynamics [INF] | Borrow from a participant, university lab or manufacturer demo programme; **try borrowing first** | Whether the first product is glasses-based or phone-first |
| Travel reimbursement for in-person sessions | ⟨£100⟩ | — | Removes a cost barrier to participation | Remote sessions | Sample diversity |

**Not funded in any scenario:**
- paid ethics consultancy;
- regulatory or legal advice (use free first-line routes, §7.5);
- CART;
- powered studies;
- custom hardware;
- hearing-aid purchases (participants' own devices, with consent and ethics approval, are used instead).

### 7.5 Free first-line advice routes (to investigate; none verified as available to MONIQ)

- MHRA's published guidance on software as a medical device ([MHRA](https://www.gov.uk/government/publications/medical-devices-software-applications-apps)).
- The ICO's published guidance, including the biometric guidance ([ICO](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/guidance-on-biometric-data/biometric-recognition)), and the ICO's SME support services.
- University law or innovation clinics.
- Regional health-innovation networks.
- Accelerator programmes.

These **do not replace** formal advice before launch. [INF]

---

## 8. What each scenario can and cannot decide

| Decision | £0 | £100 | £500 | £1,000 |
|---|---|---|---|---|
| Is group conversation a top problem? (pilot level) | ✓ (excl. BSL users) | ✓ (better retention) | ✓ incl. BSL voices | ✓ |
| Does perfect attribution help? (screen) | ✓ (H2 online) | ✓ | ✓ + live pilot | ✓ |
| Is audio-only attribution plausible on public data? | ✓ (T1–T3) | ✓ | ✓ | ✓ |
| Does a real 4-mic array work in a MONIQ-like setting? | Only if T0 passes | ✓ | ✓ | ✓ |
| Head-worn display experience | ✗ | ✗ | ✗ | ✓ (one unit; small n) |
| Powered, confirmatory benefit | ✗ | ✗ | ✗ | ✗: needs funding or a partner |
| Real willingness to pay | Signals only | Signals only | Signals only | Signals only |
| Hearing-aid interoperability | ✗ (desk only) | ✗ | ~ participants' own aids, earcon test, if ethics allows | ~ |

---

## 9. Changes to earlier recommendations

| Earlier (2.0) | Now | Reason |
|---|---|---|
| Experiment A with 36–44 paid interviews + a 14-day paid diary | H1 pilot with 14–20 volunteers, text-first, 7-day diary-lite | Budget. The saturation check is reported so the adequacy of the sample is visible |
| Experiment B with produced stimuli + CART + lab | H2 online screen using AMI (perfect labels for free) → H3 small live pilot | AMI provides real, licensed, human-labelled multi-party conversation |
| Experiment C after A and B, with £8–17k of equipment | T0–T3 on public data and simulation **now**, in parallel; H4 with £0–£70 hardware | Technical screens need no participants and are free |
| EasyCom as a key dataset | **Only with permission or an academic partner** | CC BY-NC (secondary source) |
| Powered studies before a prototype | **Still required** before any efficacy claim; to be funded through a grant, partner or revenue after the lean gates | Integrity |

---

## 10. Risks of the lean approach

| Risk | Mitigation |
|---|---|
| Volunteer bias (enthusiasts, the owner's network) | Cap network recruits; record the source; analyse by source |
| Underpowered pilots read as proof | Pre-registered "pilot" labelling; intervals, not p-values alone; the decision is "is a larger study justified?" |
| AMI is passive, dated, and not café-like | Treat H2 as a screen only; confirm in H3 and H4 |
| Simulation optimism | T2 real-data check; T1 is used only to rule designs out |
| Founder-as-researcher bias | Independent second coder; blinded scoring where possible; pre-registration |
| Licence mistakes | Check each LICENSE file at the source before download; keep a licence register |
| BSL users excluded at £0 and £100 | State the exclusion explicitly; prioritise the £500 interpreted session or a partner |

---

## 11. Activities requiring owner approval

1. Adopt this lean roadmap in place of the 2.0 budgets.
2. Choose the ethics route: a university partner (recommended), SRA appraisal, or self-governed review for minimal-risk studies only.
3. Approve outreach to universities, charities, lipreading teachers and online communities (with moderator permission).
4. Approve downloading the public datasets (AMI, CHiME-6, LOCATA), after a licence re-check at the source.
5. Approve accepting pyannote's gated-model conditions with the owner's Hugging Face account.
6. Approve the small builds: T0 device-capability script, T1–T5 analysis scripts, the H2 study web page, and the H3 wizard tool. **All are builds, so none starts without approval.**
7. Approve using free cloud compute for **public** data only.
8. Approve the T0 run on the owner's own devices.
9. Approve any spending scenario (£0, £100, £500, £1,000) and each item in it, **after** its precondition (e.g. T0 fails → array).
10. Approve pre-registration (OSF) and the proposed ⟨thresholds⟩.
11. Approve seeking permission from Meta for EasyCom, or an academic partner, if needed.
12. Approve the waitlist page (H5) and its wording.
13. Approve each gate decision (Gate 1, Gate 2) separately.

---

## Appendix: limitations

- Licences marked "from memory" or "secondary source" **must be verified** at the source:
  - whisper.cpp, faster-whisper and sherpa-onnx licences;
  - Ego4D terms;
  - the EasyCom licence;
  - STARSS23;
  - NOTSOFAR-1;
  - the ReSpeaker raw-channel firmware.
- Prices are indicative listings found on 2026-12-03 and exclude VAT and shipping where noted.
- Second-hand glasses prices were **not** researched.
- No recruitment route has been contacted. Their availability is a hypothesis.
- This plan is not ethics or legal advice.

**Status: PLANNING ONLY. AWAITING OWNER REVIEW.**

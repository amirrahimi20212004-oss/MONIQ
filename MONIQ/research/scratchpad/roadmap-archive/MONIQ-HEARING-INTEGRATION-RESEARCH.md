# MONIQ Hearing: hearing-aid integration research and architecture

| | |
|---|---|
| Date | 2026-12-03 |
| Status | **Research and architecture proposal.** Nothing built, bought or tested. A separate track that **does not delay MONIQ Vision** |
| Evidence labels | **[standard]** a published Bluetooth SIG specification · **[platform-source]** observed in OS source code or developer docs · **[published]** vendor or press statement, not verified by us · **[unverified]** background knowledge; must be checked · **[hypothesis]** untested · **[unknown]** not found |

**Bottom line.**
- MONIQ does **not** need to make hearing aids.
- The realistic, manufacturer-independent path is the **open Bluetooth LE Audio standards** (HAP, HAS, VCP, Auracast), implemented **on the glasses themselves**.
- Phone apps are mostly locked out of hearing-aid control. Manufacturer SDKs are not publicly available.
- Hearing-aid microphones, internal processing and hearing profiles are **not accessible** through any public interface we found.

---

## 1. What can be controlled, accessed, or not

| Capability | Through open standards | Through a phone app (iOS / Android) | Needs manufacturer cooperation | Not accessible publicly |
|---|---|---|---|---|
| **Stream audio to the aids** | Yes: LE Audio unicast (BAP) or **Auracast broadcast**, if the aid supports LE Audio [standard] | Only as ordinary phone audio routed by the OS (MFi on iOS; ASHA or LE Audio on Android) [platform-source]. Routing the phone's own microphone to the aids from a third-party app is not supported on iOS (forum evidence only) | — | — |
| **Volume of the stream or aid** | Yes: Volume Control Profile (VCP), within the aid's own limits [standard] | System volume only | — | — |
| **Select listening programme (preset)** | Yes: **Hearing Access Service** preset control point: read the preset list, select the active preset [standard] | **Android: system-only** (`BluetoothHapClient` is `@SystemApi` and needs `BLUETOOTH_PRIVILEGED`) [platform-source]. **iOS: no public API** found [unknown] | Manufacturer apps do this today | — |
| **Mute the aid microphones** | Microphone Control Profile (MICP) is part of HAP [standard] | No public API found | — | — |
| **Hearing-aid microphone audio (as input to MONIQ)** | **No** general mechanism. LE Audio bidirectional (call) mode might carry a mic uplink on some aids [hypothesis; test needed] | No | Yes | **Effectively not accessible** |
| **Hearing profile / audiogram / fitting** | No | No | Yes: fitting is done in proprietary manufacturer software by audiologists | **Not accessible** |
| **Internal processing (noise reduction, beamforming, gain)** | Only indirectly, by choosing a preset the manufacturer defined | No | Yes | **Not accessible** |
| **Battery level** | Battery Service is common in LE devices [unverified per model] | Shown by the OS | — | — |

**Do not assume** Bluetooth connectivity gives access to microphones or processing. On the evidence found, it does not.

---

## 2. Integration pathways ranked by realism

| Path | How | Pros | Cons and risks |
|---|---|---|---|
| **P1 (recommended first): glasses as an LE Audio device** | The glasses' Bluetooth controller acts as **Unicast Client plus HAP Remote Controller** (or as an **Auracast broadcast source**). Standards: HAP v1.0.1, HAS v1.0.1, VCP, BAP, CAP, CSIP [standard] | Manufacturer-independent. No phone OS gate. Preset, volume and streaming control in one place | Needs LE Audio aids (Bluetooth Core ≥ 5.2). **Unverified whether commercial aids accept a non-phone central, or both phone and glasses connected at once.** Must be tested |
| **P2: Auracast broadcast only** | Glasses broadcast a MONIQ audio stream (alerts, a cleaned-up speaker stream); the aids join it | Simplest pairing model. Works across brands that support Auracast | Auracast support in aids is **uneven and often firmware-gated** [published]. No preset control. The user must select the stream |
| **P3: phone bridge** | A MONIQ phone app plays alert audio, and the OS routes it to the aids (MFi, ASHA or LE Audio) | Works with many existing aids | No preset control, no microphone access, OS-dependent routing. Added latency through the phone |
| **P4: manufacturer partnership** | Agreements with a manufacturer (for example GN/ReSound, Sonova/Phonak, Demant/Oticon, WS Audiology/Signia, Starkey) | Possible deeper access (programmes, perhaps streaming modes) | **No public SDK found for any of them**; business development needed. Lock-in risk |
| **P5: own hearing device** | — | — | **Out of scope** (medical device manufacture; the owner said not to) |

**Manufacturer readiness for Auracast [published, mixed sources, 2025–2026, to re-verify per model]:**
- GN/ReSound: clearest leader, with Auracast-enabled models shipping.
- Oticon: some models Auracast-ready, some needing firmware.
- Phonak: mixed reports.
- Starkey: reported as testing or shipping.
- Signia: least clear.

---

## 3. Technical considerations

1. **Latency and echo** [hypothesis, must be measured].
   - LC3 coding is about 10 ms; best-case LE Audio end-to-end is about 25 ms [published].
   - An aid user hears **direct sound** (through the aid's microphones, a few milliseconds) and the **streamed sound** (tens of milliseconds) together. That can cause echo or comb filtering.
   - Streaming processed speech **to augment** live listening is therefore much harder than streaming **alerts**.
   - Design MONIQ audio to the aids as **short alerts and cues first**. Speech augmentation only after latency tests.
2. **Coexistence.** Aids typically pair with one phone. The glasses must not break phone calls or the manufacturer app [unverified; test].
3. **Battery.** Streaming drains aid batteries. Measure the drain per hour of MONIQ use.
4. **Safe levels.**
   - MONIQ must only use the aid's own volume range (VCP) and the aid's own processing, which keeps its maximum output limits [unverified per model; confirm with the manufacturer].
   - MONIQ must **never** attempt its own amplification of sound delivered into the ear canal.
5. **Security.** LE Audio pairing and encryption; protection against a rogue Auracast source (encrypted broadcasts with a code).
6. **Spatial cues.** Binaural aids (a CSIP coordinated set) could receive left- or right-weighted alert tones, giving directional audio cues. Test whether manufacturers' processing preserves the interaural difference [hypothesis].

---

## 4. Architecture: modular output channels

Same MONIQ intelligence; two configurations differ only in which **output sinks** are present.

```
event_engine / attention ──► OutputPlanner  (decides channel per event: visual | haptic | audio | combination)
                                 │
          ┌──────────────────────┼──────────────────────────┬────────────────────────┐
          ▼                      ▼                          ▼                        ▼
   VisualSink (glasses)    HapticSink            HearingDeviceSink (interface)    TranscriptSink
                                                  ├─ LeAudioHapSink      (P1: stream + presets + volume via HAP/VCP)
                                                  ├─ AuracastSink        (P2: broadcast only)
                                                  ├─ PhoneBridgeSink     (P3: OS-routed playback)
                                                  ├─ VendorSink[X]       (P4: only if a partnership exists)
                                                  └─ NullSink            (MONIQ Vision: no hearing aid)
```

**HearingDeviceSink contract** (manufacturer-independent):
- `capabilities()` → `{le_audio, hap_presets, vcp_volume, auracast_rx, battery, bidirectional}`, discovered at connection and never assumed;
- `play_alert(cue, direction, priority)`;
- `stream(source, gain_request)`, where `gain_request` is always clamped to the device-reported range;
- `list_presets()` / `select_preset(index, reason)`, available only if `hap_presets`; every change is logged and reversible;
- `status()` → connection, battery, link quality.

**Rules:**
- Safety-class alerts are **always** also delivered visually and haptically; audio is never the only channel.
- A preset change made by MONIQ requires a user setting allowing it, and is announced on the display.
- Nothing in the sink can raise output beyond the device-reported maximum.
- Losing the hearing-aid link degrades **visibly** ("hearing-aid link lost"); MONIQ Vision behaviour continues.

**Configuration table:** as in the owner's brief. MONIQ Hearing = MONIQ Vision + a `HearingDeviceSink` other than `NullSink`.

---

## 5. Regulatory and claims (requires qualified review)

1. **Hearing aids are medical devices** in the UK, the EU and the US.
   - The US has an OTC hearing aid category for perceived mild to moderate loss in adults, and the FDA authorised Apple's hearing-aid software as an OTC device [published].
   - The UK policy now permits direct-to-consumer sale with self-assessment [published].
2. **Software that controls a hearing aid** (presets, volume) or changes what it delivers may itself be regulated as medical device software or an accessory. The UK MHRA has guidance on when apps are medical devices [published]. **A regulatory assessment is needed before MONIQ Hearing goes beyond streaming alerts.**
3. **Claims.** No claim of restoring or improving hearing. Allowed framing [recommendation]: "delivers MONIQ alerts and captions to compatible hearing aids using standard Bluetooth features".
4. **Privacy.** Speech captured near the user includes third parties. On-device processing, no retention by default, and consent rules all apply (shared with MONIQ Vision).

---

## 6. Development track (does not block MONIQ Vision)

| Step | Content | Exit criterion (values to be frozen) |
|---|---|---|
| H0 | This research; confirm the per-model LE Audio, HAP and Auracast support list from manufacturer documentation | A verified compatibility table for 3 or more brands |
| H1 | **Bench rig:** an LE Audio-capable development board as a stand-in for the glasses (for example an LE Audio reference kit [unverified choice]). Implement the `HearingDeviceSink` for HAP and Auracast | Connects to 2 or more commercial LE Audio aids from different brands; reads presets; streams an alert |
| H2 | Measurements | Alert latency p95 ≤ L ms; coexistence with phone; battery drain per hour; no level beyond the device range (logged) |
| H3 | Supervised testing with users and an audiologist (ethics, consent) | Usability and comfort; no adverse events; preferences recorded |
| H4 | Partnership exploration (business), if the standards path leaves gaps | — |

---

## 7. Owner decisions

1. Approve the **standards-first strategy** (P1/P2), with partnerships (P4) as optional later work.
2. A budget to buy 2–3 LE Audio hearing aids from different brands for bench testing. **Fitting needs an audiologist; never wear test units unfitted.**
3. Which LE Audio development hardware to use for the bench rig.
4. Engage a regulatory adviser before any preset or volume control is shipped.
5. Audiologist and ethics arrangements for H3.

## Sources

- Bluetooth SIG specifications:
  - [HAP v1.0.1](https://files.bluetooth.com/download/hap_v1-0-1)
  - [HAP v1.0 (HTML)](https://www.bluetooth.com/wp-content/uploads/Files/Specification/HTML/12014-HAP-html5/out/en/index-en.html)
  - [HAS v1.0.1](https://files.bluetooth.com/download/has_v1-0-1)
  - [HAS (HTML)](https://www.bluetooth.com/wp-content/uploads/Files/Specification/HTML/13249-HAS-html5/out/en/index-en.html)
  - [LE Audio specifications](https://www.bluetooth.com/learn-about-bluetooth/feature-enhancements/le-audio/le-audio-specifications/)
  - [Introduction to LE Audio 2.0](https://bluetooth.com/wp-content/uploads/2025/01/Introduction-to-LE-Audio-2.0.pdf)
- Android:
  - [AOSP: LE Audio system APIs (HAP)](https://android.googlesource.com/platform/packages/modules/Bluetooth/+/a89f2e1a02%5E%21/)
  - [ASHA spec announcement](https://android-developers.googleblog.com/2018/08/streaming-support-spec-for-hearing-aids_16.html)
  - [BluetoothHearingAid reference](https://developer.android.com/reference/android/bluetooth/BluetoothHearingAid?hl=nl)
- iOS:
  - [Apple developer forum: MFi audio routing](https://developer.apple.com/forums/thread/46618)
  - [TidBITS: hearing-aid integration in iOS](https://tidbits.com/2020/05/30/exploring-hearing-aid-integration-in-ios/)
- Latency:
  - [Ezurio: LE Audio latency](https://www.ezurio.com/support/faqs/what-latency-le-audio)
  - [Sound On Sound: LE Audio](https://www.soundonsound.com/sound-advice/le-audio-evolution-bluetooth)
- Auracast readiness:
  - [HearingTracker: Bluetooth hearing aids](https://www.hearingtracker.com/bluetooth-hearing-aids)
  - [Avantree: Auracast readiness 2025](https://avantree.com/de/blogs/nachricht/auracast-hearing-aids-2025-readiness)
- Regulation:
  - [UK hearing aids policy statement](https://www.gov.uk/government/publications/hearing-aids-in-the-uk/hearing-aids-in-the-uk-policy-statement)
  - [MHRA medical device apps guidance](https://www.gov.uk/government/publications/medical-devices-software-applications-apps)
  - [FDA OTC hearing aid rule](https://www.federalregister.gov/documents/2022/08/17/2022-17230/medical-devices-ear-nose-and-throat-devices-establishing-over-the-counter-hearing-aids)
  - [FDA: first OTC hearing aid software](https://www.fda.gov/news-events/press-announcements/fda-authorizes-first-over-counter-hearing-aid-software)

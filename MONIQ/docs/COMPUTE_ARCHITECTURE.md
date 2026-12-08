# MONIQ V1 — Compute and wearable-host assessment (AP-C)

| Item | Value |
|---|---|
| Version | **0.2 — AP-C evidence, recommendation and D-11 outcome** (2026-12-08) |
| Status | **Reviewed.** Owner selected D-11 option A: phone-first hybrid is the working portable-core direction, conditional on G-1…G-6. No exact phone, audio product, glasses platform or cloud path is selected; CP-3 implementation evidence remains open. This document does not authorise AP-D or procurement. |
| Governs | Evidence for CP-3 / new owner decision D-11; deployment boundaries; wearable-to-host transport assessment; glasses paper evaluation; cloud-use assessment frame |
| Read with | TECHNICAL_ARCHITECTURE.md §§3, 5–7; HARDWARE_SPECIFICATION.md; MASTER_PROJECT_PLAN.md §9; SYSTEM_REQUIREMENTS.md v0.1 |
| Evidence tags | **[SRC]** cited external source checked 2026-12-08 · **[EST]** engineering estimate, not measured · **[MEAS]** measured result (none in this document) |
| Spending | **£0.00.** Listed prices are research snapshots only, not quotations, BOM lines, purchase requests, or permission to buy. |

## 1. Scope, constraints, and decision boundary

AP-C compares portable compute placement, not models. The existing owner conditions remain in force:

1. The portable core path means captions, anonymous diarisation, environmental alerts, and haptics. It must not depend on the MacBook (D-09 Option B).
2. Conversational context may temporarily use a nearby computer in the final demonstration, but that computer is never a permanent dependency.
3. Processing stays local by default; no cloud path is approved or used.
4. Final model selection stays benchmark-gated in Stage 2. No performance assertion below is a model benchmark.
5. Display glasses are researched on paper only; no purchase is authorised (CR-004).
6. The owner reports an iPhone 15 Pro Max and a working iPhone 12. Start audio-input checks on the 15 Pro Max because its USB-C port supports compatible microphones. The iPhone 12 can serve as a secondary candidate with a compatible Lightning connection. See [equipment inventory](HARDWARE_SPECIFICATION.md#14-other-devices), [Apple USB-C guidance](https://support.apple.com/en-gb/105099) and [iPhone 12 specifications](https://support.apple.com/en-gb/111876).

AP-C creates no new system requirement and changes none. It makes the physical deployment assumptions explicit so that later measurements can either validate or reject them.

## 2. Executive finding

### Proposed direction H-REC-01 — phone-first hybrid, subject to gates

Use an existing compatible smartphone as the **portable core host and caption display**; keep the wearable focused on microphone, haptic actuator, button, battery, and link health; keep heavy context behind the location-transparent interface already defined in TECHNICAL_ARCHITECTURE.md §6. During V1 it may run on a nearby computer only under D-09 Option B, preferably over a local network and with transcript text rather than raw audio.

This is a **proposed deployment architecture, not a hardware purchase decision**. It wins because it starts at £0 if a compatible phone is already owned, puts the heaviest battery/thermal engineering inside a mature consumer device, and gives the shortest path to a portable core demo. Android LiteRT and Apple Core ML are both documented on-device inference paths; Core ML explicitly uses CPU/GPU/Neural Engine and notes that on-device execution avoids a network dependency, while LiteRT provides on-device CPU/GPU acceleration. [Apple Core ML](https://developer.apple.com/documentation/coreml) · [Android LiteRT](https://developer.android.com/ai/custom)

It is accepted only if the gates in §3.5 pass. In particular, the actual phone must sustain the V1 core pipeline and accept the selected audio input path. AP-C has not measured either fact.

### What AP-C does not recommend for the V1 baseline

| Option | AP-C position | Reason |
|---|---|---|
| Raspberry Pi 5 worn as the primary V1 host | Do not choose before measurement; retain only as a bench / pack-host fallback | It is flexible Linux hardware but has a 5 V/5 A recommended supply and needs active cooling under heavy load; that is a substantial wearable battery/thermal integration problem. |
| Jetson Orin Nano Super worn as the primary V1 host | Do not choose for V1 | It has substantial local-AI capability but its published 7–25 W module power range and current UK price make it a high-cost, high-thermal developer-kit option for a 4-hour body-worn demonstrator. |
| Custom ESP32-S3 BLE audio as the V1 audio baseline | Reject as baseline; future experiment only | The chip supports Bluetooth LE 5 and a 2 Mbps PHY, but the cited platform material does not provide a ready standardised LE Audio / ISO path. Custom audio transport, buffering, reconnection and phone compatibility would consume Stage 3 risk budget. |
| Any cloud inference on the core path | Not permitted / not evaluated | It conflicts with local-first default and has not passed the assessment framework in §6 or D-05 owner decision. |

## 3. Portable compute-host comparison

### 3.1 Evidence-based comparison

| Criterion | Smartphone host (owned iPhone candidates) | Raspberry Pi 5 dedicated module | Jetson Orin Nano Super dedicated module | Hybrid: phone core + wearable I/O + nearby context only |
|---|---|---|---|---|
| Primary role | Core inference, event coordination, caption display, BLE control | Linux benchmark / integration host; possible pack host | Local AI benchmark / heavy edge experimentation | **Proposed V1 deployment:** portable core on phone; nearby computer only for temporary heavy context |
| Compute / runtime evidence | Apple documents Core ML on CPU/GPU/Neural Engine; Android documents LiteRT on device CPU/GPU. Actual model speed is unknown until benchmark. | 2.4 GHz quad-core Cortex-A76; 1–16 GB LPDDR4X options; Linux and general I/O. [SRC] | 6-core Cortex-A78AE, 8 GB LPDDR5, 67 INT8 TOPS claimed, JetPack ecosystem. [SRC] | Reuses each host for the role it can evidence; avoids placing the core on the temporary computer |
| Power / thermal evidence | Device-specific and unmeasured. No generic battery-life claim is made. | Official guidance recommends a 27 W supply / 5 V 5 A; active cooling is recommended under heavy load. [SRC] | Published module power range 7–25 W. [SRC] | Adds link/display activity to phone load; must be measured on the actual device |
| Cost / availability snapshot | £0 for the test phones already owned. Microphone and adapter compatibility is unverified. | Current official product brief lists US$175 for 8 GB; Pi 5 is stated to remain in production until at least Jan 2036. UK delivered price and accessories were not quoted because no purchase is proposed. [SRC] | RS listed the dev kit at £320 ex VAT / £384 inc VAT and in stock when checked. This is a volatile retail snapshot, not a budget approval. [SRC] | £0 extra for the architecture; any device or accessory still needs a separate approved purchase request |
| Privacy / offline | Strong fit if all core inference is local. OS telemetry, model-download policy and app permissions still need review. | Local Linux gives direct control; security patching and disk encryption become project responsibilities. | Local Linux gives direct control; same patching/storage responsibilities, with a larger software stack. | Core stays local; the optional nearby context path must be disableable and visibly unavailable when absent |
| Availability risk | iPhone 15 Pro Max identified with iOS 26.7.3. Available memory, sustained microphone capture and background-audio behaviour still need checking. | Widely supported board, but accessory / cooling / power pack changes total integration scope | Current UK stock observed, but cost, power and size make it a poor V1 wearable fit | Two-host failure modes and phone compatibility must be tested |
| AP-C judgement | **Best V1 candidate if gates pass** | Viable engineering fallback, not a default purchase | Valuable research host, not V1 wearable default | **Best fit for D-09 Option B, conditional on phone gates** |

Sources for the table: [Raspberry Pi 5 product and specifications](https://www.raspberrypi.com/products/raspberry-pi-5/) · [current Raspberry Pi 5 product brief](https://pip-assets.raspberrypi.com/categories/892-raspberry-pi-5/documents/RP-008348-DS-10-raspberry-pi-5-product-brief.pdf?disposition=inline) · [NVIDIA Jetson Orin Nano Super specifications](https://www.nvidia.com/en-gb/autonomous-machines/embedded-systems/jetson-orin/nano-super-developer-kit/) · [RS UK Jetson listing](https://uk.rs-online.com/web/p/processor-development-tools/2647384).

### 3.2 Power interpretation — deliberately not a battery design

The Raspberry Pi recommendation is a **supply rating**, not a measured consumption. The Jetson range is module power, not whole-system runtime. As an illustration only, four hours at the endpoints would imply 28–100 Wh at the Jetson module before conversion, display, radio and wearable overhead; a 27 W Pi supply rating would correspond to 108 Wh if continuously drawn. These are [EST] arithmetic checks, **not** a battery-size recommendation and cannot satisfy SR-HW-05.

The next factual step is a host-level power trace under a declared core-workload duty cycle. It must include the phone screen, audio input, radio, haptic commands, host temperature and any power-bank conversion loss. Until then, the only honest status for all portable runtime claims is unmeasured.

### 3.3 Why the dedicated-host options remain useful

A Pi-class system gives a portable Linux integration path, exposes I2S/USB/BLE/Wi-Fi interfaces, and avoids app-store or phone background-execution constraints. It becomes reasonable only if a measured phone gate fails and the owner approves a costed pack-host experiment.

A Jetson-class system is stronger evidence that a larger local model may be feasible at the edge, but it is not evidence of a wearable solution. Its price, required storage, cooling and 7–25 W power range put it outside the default V1 path; purchase would require a separately justified request after model feasibility evidence. Neither board is a substitute for the microphone/haptic wearable.

### 3.4 Deployment split for the proposed hybrid

~~~text
Wearable:  microphone -> audio link -> phone
           button / battery / heartbeat <- BLE control -> phone
           haptic <- pattern ID <- phone

Portable phone: shared audio front end, ASR, anonymous diarisation,
                environmental path, coordinator, caption display

Nearby computer (temporary only, D-09 Option B):
                heavy context implementation behind the same event interface;
                not in the caption / diarisation / alert / haptic path
~~~

This placement makes loss of the nearby computer a visible context degradation, not loss of the core. It preserves the architecture’s resource governor and event envelope rather than creating a second product architecture.

### 3.5 Compatibility gates before CP-3 can be marked met

| Gate | Evidence required | Result today |
|---|---|---|
| G-1: phone identified | Record model, iOS version, free storage and battery condition in HARDWARE_SPECIFICATION.md §1.4 | **Partial.** Primary candidate is iPhone 15 Pro Max with iOS 26.7.3 and 512 GB total capacity. Available storage and battery condition are pending. |
| G-2: native runtime path | A minimal local ASR or equivalent model runs with no network dependency using the candidate OS runtime | **Not run** |
| G-3: sustained core feasibility | 30-minute core-path run with memory, thermal state, latency and crash/restart log | **Not run** |
| G-4: audio-input compatibility | Selected receiver or link enumerates and delivers stable audio to the actual phone; permissions and background behaviour checked | **Partial.** Owner reports the brief tap-recording check worked before, during and after screen lock on the iPhone 15 Pro Max. Longer capture and audio routing, permissions and background behaviour in the MONIQ app still need verification. |
| G-5: wearable control link | Paired BLE haptic/button/heartbeat control works while audio flows; link-loss state is shown | **Not run** |
| G-6: energy | A measured phone + wearable duty cycle predicts or demonstrates the proposed use period; no extrapolation from vendor battery claims | **Not run** |
| G-7: fallback decision | If any gate fails, record why and bring a Pi-class or other dedicated-host proposal to the owner with a costed approval request | **Not needed yet** |

The owner adopted the phone-first hybrid as the working direction under D-11 option A. The checks above determine whether the actual phone and wearable can meet the V1 requirements.

## 4. Wearable-to-processor audio transport

### 4.1 Boundary and bandwidth

The proposed V1 capture stream is mono PCM at 16 kHz and 16 bits. Its raw payload is 16,000 × 16 × 1 = **256 kbit/s** before framing, retransmission, encryption or codec metadata. This is a calculation, not a radio measurement.

Audio transport is separate from the low-rate haptic/button/status channel. The wearable should send haptic pattern identifiers, battery and heartbeat over BLE control; it should not carry raw audio over that same control implementation unless the transport is explicitly proven. This separation keeps a failed audio stream from preventing a “wearable disconnected — haptics off” state.

### 4.2 Options

| Option | Technical evidence | Latency / power evidence | AP-C assessment |
|---|---|---|---|
| **A. Pre-certified 2.4 GHz digital wireless microphone with USB-C receiver** | A representative, not selected, DJI Mic Mini transmitter is 10 g; its receiver and transmitter use a 2 Mbps GFSK wireless mode. The UK store listed 1 TX + 1 RX at £42 when checked. [SRC] | DJI publishes up to 11.5 h transmitter / 10.5 h receiver operation under its stated test conditions. Its cited specifications do **not** establish MONIQ end-to-end latency or phone compatibility. | **Preferred V1 candidate class** because it avoids custom realtime radio firmware. Validate USB Audio Class / actual-phone input, packet-loss, dropouts, background operation and end-to-end latency before any purchase request. |
| **B. ESP32-S3 + I2S microphone over Wi-Fi** | ESP32-S3 exposes I2S and IEEE 802.11 b/g/n Wi-Fi with a stated maximum PHY rate of 150 Mbps, so raw 256 kbit/s is not a throughput argument against it. [SRC] | Wi-Fi current, range, retransmission jitter, AP/hotspot behaviour and complete wearable power are not measured here. | Feasible future engineering path; **not** the V1 baseline because it requires custom audio framing, reconnection and power validation. |
| **C. Purpose-built Bluetooth LE Audio / LC3, e.g. nRF5340 path** | Nordic’s current nRF Audio material demonstrates LC3 over isochronous channels and lists it as experimental. [SRC] | ISO/LC3 is a relevant standard path but phone interoperability, microphone capture profile, end-to-end latency and battery have not been shown for MONIQ. | Future engineering / prototyping path, not a Stage 3 dependency. It must not be represented as a drop-in smartphone microphone solution. |
| **D. ESP32-S3 BLE GATT stream (raw or custom compressed)** | ESP32-S3 documents Bluetooth LE 5 with a 2 Mbps PHY, not a complete off-the-shelf LE Audio application path. [SRC] | Effective throughput and latency depend on connection interval, MTU, retransmission, coexistence and phone behaviour; none are measured. | **Highest schedule risk.** Do not make it the V1 path; retain only as a later experiment after a working A or B path. |
| **E. Bluetooth headset / HFP microphone** | Uses consumer phone pairing rather than MONIQ-controlled audio and transport. | No end-to-end characterization in this project; codec, gain control and background behaviour vary by phone. | Do not rely on it for benchmarkable diarisation input or MONIQ hardware evidence. It may be a convenience input only. |

Sources: [DJI Mic Mini specifications](https://www.dji.com/mic-mini/specs) · [DJI UK store listing](https://store.dji.com/uk/product/dji-mic-mini-tx-rx?set_region=GB) · [ESP32-S3 datasheet](https://documentation.espressif.com/esp32_s3_datasheet_en.pdf) · [Nordic nRF Audio documentation](https://nrfconnectdocs.nordicsemi.com/ncs/latest/nrf/applications/nrf_audio/index.html) · [Bluetooth LE Audio overview](https://www.bluetooth.com/wp-content/uploads/2022/01/Introducing-Bluetooth-LE-Audio-book.pdf).

### 4.3 Transport decision proposal T-REC-01

Use **Option A as the V1 transport category to validate**, with BLE retained for haptics, button, battery and heartbeat. The wording is deliberately “category”: no make/model has been selected, ordered or approved.

Before a purchase can be requested, the actual candidate must meet all of these evidence gates:

1. the receiver works as an audio input on the owner’s identified phone / chosen host;
2. a 60-minute logged soak test satisfies the existing SR-HW-02 measurement requirements;
3. end-to-end audio-to-caption latency is measured alongside packet loss/dropout and reconnect behaviour;
4. the transmitter’s microphone response is suitable for the ASR and diarisation benchmark input; and
5. physical mounting, charging and safety are reviewed without treating a consumer microphone as the final wearable enclosure.

The existing target timing budget assigns 0.05–0.25 s to capture plus link [EST]. That remains an architecture estimate until this test; AP-C does not alter SR-COM-02 or SR-ENV-03.

## 5. Smart-glasses evaluation — paper only

A glasses path is credible only if it acts as a **presentation adapter** to the same event interface; it must not silently introduce cloud processing, replace the portable core host, or assume access to a raw microphone stream.

| Platform | Current published evidence | Cost / availability snapshot | Fit and AP-C conclusion |
|---|---|---|---|
| **XREAL Air 2** | Display accessory with USB-C DisplayPort; official SDK documentation lists the Air 2 at about 72 g with 1920×1080 per-eye resolution. The SDK’s phone support matrix is constrained, so compatibility needs checking against the actual host. [SRC] | XREAL UK shop listed Air 2 from £169 and available when checked. [SRC] | Lowest-cost display exploration. It is a tethered display route, not a self-contained MONIQ host or a proven microphone source. It could be evaluated only after D-03 and host compatibility are resolved. |
| **Vuzix Z100** | Vuzix describes it as a Bluetooth peripheral to Android/iOS. Its Ultralite SDK can send text, images and simple animations; it can report battery state and taps. Vuzix announced 38 g and US$499 at general availability. [SRC] | US launch price is a historical public reference, not a current UK quote. UK supply, prescription option, support and delivered cost are **unverified**. | Strongest cited “phone drives simple heads-up captions” architecture. It merits a later SDK / availability check, not a purchase or V1 dependency. |
| **Meta Ray-Ban Display** | Meta’s current developer FAQ describes a mobile Device Access Toolkit and web-app route; capability availability varies by device and country. The UK shop listed the display product from £749; the UK is listed as supported. [SRC] | UK list price is above the project’s normal monthly target and may consume the hard cap once prescription/other equipment is considered. | Technically interesting for display/audio integration, but platform policy, data route, developer access, accessibility and pricing need a separate due-diligence review. Not selected. |

Sources: [XREAL device specifications](https://docs.xreal.com/XREALDevices/XREAL%20Glasses) · [XREAL SDK compatibility](https://docs.xreal.com/XREALDevices/Compatibility) · [XREAL UK listing](https://uk.shop.xreal.com/products/xreal-air-2) · [Vuzix Z100 SDK overview](https://support.vuzix.com/docs/overview-28) · [Vuzix Z100 availability announcement](https://ir.vuzix.com/news-events/press-releases/detail/2104/vuzix-announces-general-availability-of-z100-smart-glasses) · [Meta Wearables developer FAQ](https://developers.meta.com/wearables/faq/) · [Meta UK shop](https://www.meta.com/gb/ai-glasses/shop-all/).

**Glasses conclusion:** AP-C fulfils CR-004’s paper evaluation. It does **not** override D-03, create a glasses BOM, or make glasses an M1 purchase. For V1, phone/laptop display remains the working assumption until the owner decides D-03. A future glasses review must verify SDK terms, UK availability, display readability, prescription/fit, host compatibility, raw-audio ownership, battery/charging, privacy indicators and the fallback UI.

## 6. Cloud-use assessment framework

### 6.1 Current status

No cloud provider, account, audio transfer, API test or spend is authorised. The nearby computer allowed by D-09 is not automatically “cloud”: it remains a temporary local implementation only if it is reachable through the same event interface and can be turned off without losing the core path.

This framework is a **future decision gate**, not permission to use cloud services.

### 6.2 Required assessment pack before a cloud proposal

| Area | Evidence that must be supplied | Pass condition |
|---|---|---|
| Purpose / minimisation | Exact task, data fields, whether raw audio, transcript, embeddings or metadata leave the device, retention and deletion design | The task cannot be met locally; minimum data is used; raw audio and speaker embeddings are excluded unless separately justified |
| Governance / legal | Named controller/processor roles, provider DPA, sub-processors, locations, training/retention terms, lawful basis, transfer mechanism where applicable, DPIA trigger assessment | Owner and appropriate legal review agree the documented basis. ICO notes that overseas cloud use can be a restricted transfer and a high-risk transfer may require a DPIA. [SRC] |
| Biometric boundary | Written proof that the proposal does not identify people from voice; handling rule for any exception | No voiceprint, enrolment or identity mapping. ICO says voice becomes special-category biometric data when technically processed to uniquely identify someone. [SRC] |
| Security | Transport encryption, at-rest encryption, access control / MFA, secrets handling, key ownership, audit logs, breach process and secure deletion | Evidence mapped to the NCSC Cloud Security Principles; no anonymous/public data access by default. [SRC] |
| Latency and resilience | Instrumented p50 / p95 / p99 capture-to-result latency on Wi-Fi and mobile connectivity; outage, DNS failure and provider-error tests | Cloud is not in the core caption/alarm/haptic path. Failure produces visible degraded state and local core remains usable |
| Cost | Provider’s dated pricing page, free-tier assumptions, per-minute / per-token / egress / storage / support charges, monthly worst-case and 2× sensitivity calculation | Total cost is explicit and within an owner-approved budget. No unbounded automatic spend |
| Availability / exit | Regional availability, SLA/status history, rate limit, account lockout behaviour, export/delete procedure and a no-cloud fallback | The architecture can revert to local-only without data loss or a false claim of service |
| Review / approval | Completed pack, owner decision D-05, and any revised risk/DPIA record | Written approval precedes any account configuration or data transfer |

Sources: [ICO international-transfer guidance](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/international-transfers/a-brief-guide-to-international-transfers/) · [ICO cloud-transfer FAQ](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/international-transfers/quick-reference-faqs/) · [ICO special-category / biometric guidance](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/lawful-basis/special-category-data/what-is-special-category-data/) · [NCSC choosing a cloud provider](https://www.ncsc.gov.uk/collection/cloud/choosing-a-cloud-provider) · [NCSC secure use of a cloud service](https://www.ncsc.gov.uk/collection/cloud/the-cloud-security-principles/principle-14-secure-use-of-the-service).

### 6.3 Explicit non-approval

The framework has no “assumed pass” rows. It neither changes SR-PRIV-01 nor decides D-05. If any assessment row fails or is not evidenced, the outcome is **local-only**. No raw audio, transcript, speaker embedding, telemetry or credentials may be sent to a cloud provider on the strength of this document.

## 7. Risks and uncertainties carried forward

| Item | Why it matters | Required next evidence |
|---|---|---|
| Sustained audio input and phone readiness | The owner reports the wireless mic with a plug-in USB-C receiver passed a brief screen-lock recording check on the iPhone 15 Pro Max. This matches transport category A. | Record the mic model if identifiable, available storage and battery condition. For G-4, verify sustained capture and background behaviour in the intended setup. |
| Phone ASR/diarisation ability | Framework support is not a measured end-to-end capability | Stage 2 benchmark on the actual phone after AP-D model shortlist is approved |
| Audio-link latency and resilience | Vendor battery/runtime data does not prove MONIQ latency, packet loss or reconnection | Stage 3 60-minute soak and timestamped end-to-end test |
| Dedicated-host battery/thermal feasibility | Published supply / module ratings are not worn runtime | Instrumented power and thermal trace only if a dedicated-host proposal is approved |
| Smart-glasses data access and UK supply | SDK pages do not guarantee raw mic access, a suitable prescription fit or current stock | Separate paper due diligence after D-03; no purchasing |
| Cloud privacy/security | A framework is not a vendor assessment | D-05 pack and owner approval before any use |
| Schedule | Phone app, audio integration and wearable transport are material Stage 2/3 work | AP-D is not started; if later authorised, it must benchmark the approved direction against the actual phone and must not treat G-1…G-6 as passed |

## 8. Owner review — decision D-11

**Original review request:** approve the following as the working V1 compute direction, with no purchase authority:

> Use a phone-first hybrid architecture for the portable core path, subject to G-1…G-6. Retain a local, temporary nearby-computer context path under D-09 Option B. Validate a pre-certified USB-receiver wireless-microphone category for audio and retain BLE for wearable control only. Do not use cloud services, custom BLE audio, or glasses as a V1 dependency.

Possible responses:

| Option | Effect |
|---|---|
| **A — approve proposed direction** | CP-3 becomes provisionally selected, conditional on measured gates. AP-D can later shortlist software runtimes/models against the phone and existing development host; no hardware purchase is implied. |
| **B — keep research-only** | Do not choose a portable host yet. CP-3 remains open and AP-D must not assume a phone runtime. |
| **C — request a dedicated-host comparison trial** | Bring a separately costed, purchase-free proposal for the owner to approve or reject; no item is ordered. |

**Decision recorded — 2026-12-08:** the owner selected **D-11 option A**. The phone-first hybrid is the working compute direction, conditional on G-1…G-6. This is an architecture decision, not evidence that an unnamed phone can sustain the core path.

**AP-C review:** closed. D-11 approves the working direction. AP-C and CP-3 remain open pending an evidence-backed portable route (G-1…G-6).

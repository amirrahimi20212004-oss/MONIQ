# MONIQ V1 — Hardware specification

| Item | Value |
|---|---|
| Version | 0.4 (2026-12-08) |
| Status | §1 inventory: **partially filled** (S0-05). D-11 option A establishes phone-first hybrid as the working direction, conditional on G-1…G-6. **No exact hardware is selected, bought or ordered.** CP-3 implementation evidence remains open. |

## 1. Existing equipment inventory (Stage 0 deliverable)

Nothing in this section may be filled in from assumption. Record only what physically exists. Unknown = write "unknown", not a guess.

### 1.1 Development computer

Paste the output of `python3 tools/moniq_env_check.py` (run on the MacBook from the repository root) below. The tool omits serial numbers and hardware UUIDs and replaces your home path and the possessive in device names.

Recorded 2026-12-08 11:37 UTC by the owner (task S0-03). One device name was user-chosen and is replaced below; the shell prompt was not recorded.

```
OS: Darwin 15.0.1 (Darwin 24.0.0)
Architecture (Python build): arm64
Running under Rosetta: no
CPU: Apple M2
Logical CPUs: 8
machine_name: MacBook Air
machine_model: Mac14,2
chip_type: Apple M2
number_processors: proc 8:4:4
physical_memory: 8 GB
Disk free (home volume): 10.1 GB
Python: 3.13.5 at /Library/Frameworks/Python.framework/Versions/3.13/bin/python3
In virtualenv: no

Tools on PATH: git=yes, brew=yes, ffmpeg=no, cmake=no, code=yes, pycharm=no
Python packages: numpy=2.4.6, sounddevice=absent, torch=absent, onnxruntime=absent

Audio input devices:
  - <user-named device> Microphone | 1 ch | 48000 Hz | unknown
  - MacBook Air Microphone | 1 ch | 48000 Hz | builtin | DEFAULT
```

**Engineering reading**

| Fact | Consequence |
|---|---|
| Apple M2 (4 performance + 4 efficiency cores), native arm64 Python | On-device ASR is plausible with Metal/Core ML-accelerated runtimes (to be measured, not assumed) |
| **8 GB unified memory** | The binding constraint **of the development host** (not of the product, CR-001). Running ASR + diarisation + sound classifier + IDE + browser together in ~8 GB shared with the GPU needs scheduling, model unloading and per-host model tiers (`TECHNICAL_ARCHITECTURE.md` §5). Which models run live is decided by benchmark per target host (CR-005), not by this laptop (R-02) |
| **10.1 GB free disk** | Enough for Stage 0. **Not enough for Stage 2**: staged targets ≈ 15 GB minimum / ≈ 25 GB recommended free by 18 Dec (CR-006, estimates to be replaced by measurements; task S0-11, risk R-14) |
| Python 3.13.5 (python.org build) | Meets the ≥ 3.11 rule. Some ML wheels may lag on 3.13; check per package in Stage 1 |
| No `ffmpeg`, no `cmake` | Needed in Stage 2 (audio conversion; building native ASR runtimes). Install via Homebrew **after** S0-11 |
| Second input, transport "unknown", user-named | Probably an iPhone Continuity microphone. Owner to confirm. Not to be used for tests: its availability and processing are outside our control |


### 1.2 Electronics

| Item | Model / part no. | Qty | Condition | Notes (voltage, interface) |
|---|---|---|---|---|
| Microcontroller boards (ESP32, Arduino, Pico, nRF52 …) | | | | |
| Single-board computers (Raspberry Pi …) | | | | |
| Wireless microphone (owner-reported third-party unit) | Unknown | At least 1 | Owner reports prior use and a successful brief screen-lock check on the iPhone 15 Pro Max | Wireless transmitter with a USB-C receiver plugged into the phone. Longer capture and MONIQ app behaviour remain unverified. |
| Haptic actuators (ERM, LRA) and drivers (DRV2605L …) | | | | |
| Batteries (LiPo, 18650) and protection/charge boards | | | | |
| Buttons, switches, LEDs, displays | | | | |
| Breadboards, jumper wires, headers, perfboard | | | | |
| Bluetooth / USB audio devices, earbuds | | | | |

### 1.3 Tools and test equipment

| Item | Model | Notes |
|---|---|---|
| Soldering station | | Temperature controlled? |
| Multimeter | | Can it measure mA reliably? |
| USB power meter (inline) | | Needed for SR-HW-05 power measurements |
| Bench power supply | | Current limit? |
| Oscilloscope / logic analyser | | |
| 3D printer (or access to one) | | Needed for Stage 4 enclosure |
| Sound level meter / phone SPL app | | Needed for TC-* test conditions |
| Hot-air station, heat-shrink, glue gun | | |

### 1.4 Other devices

| Item | Model | Relevance |
|---|---|---|
| Phone | iPhone 15 Pro Max | iOS 26.7.3, 512 GB total capacity, confirmed in Settings. First candidate for a USB audio-input check. Owner-reported available storage: 92.19 GB. Battery maximum capacity: 80%. [Apple specifications](https://support.apple.com/en-us/111828) · [Apple USB-C microphone support](https://support.apple.com/en-gb/105099) |
| Phone | iPhone 12 | Owner reports it working. Secondary test candidate. Lightning connection. iOS version, free storage and battery condition pending. [Apple specifications](https://support.apple.com/en-gb/111876) |
| Development computer | MacBook Air (M2) | Owner reconfirmed availability. Existing machine report in §1.1. |
| Tablet / smartwatch | | Possible display |
| Headphones / speakers for playing test audio | | Reproducible test playback |

## 2. Stage 0 working hypothesis (for Stage 1 to confirm or reject)

The block diagram below exists to expose decisions, not to make them.

```
 [Body-worn unit]                              [Host: MacBook now; portable host TBD (CP-3)]
  mic ──► audio link ─────────────────────────► ASR · diarisation · sound classifier · rules
  MCU (BLE) ◄── control link (events) ─────────── notification engine
   ├─ haptic driver + LRA/ERM                      │
   ├─ button(s)                                    ▼
   └─ LiPo + charger                           [Display: phone / laptop screen (D-03)]
```

### 2.1 The hardest decision: how audio gets from the wearer to the host

| Option | Description | For | Against |
|---|---|---|---|
| A | Off-the-shelf wireless lavalier mic (USB receiver) → host; separate MCU wearable for haptics and buttons over BLE | Solves the hardest link with a proven product; fastest path to Stage 3 exit; good audio | Two wearable parts; less "own" hardware; receiver tethered to host |
| B | ESP32-S3 + I2S MEMS mic streaming over Wi-Fi (UDP/TCP) to host | One custom device; cheap; ample bandwidth | Wi-Fi power draw (likely > 100 mA) cuts battery life; network dependence when portable |
| C | ESP32-S3 + I2S mic streaming over BLE | One device, lower power than Wi-Fi | 16 kHz/16-bit mono = 256 kbit/s raw; feasible only with good BLE 2M PHY throughput or compression (ADPCM/Opus). Highest schedule risk |
| D | Bluetooth headset/earbud mic (HFP) | Zero hardware work | HFP narrowband audio, high latency, poor diarisation input; not "MONIQ hardware" |

**Engineering view at day 0:** Option A or B for V1; C only as a stretch once A/B works. Building a custom low-latency BLE audio stream is a common way to lose a month. Stage 1 must decide with a measured or cited justification.

## 3. AP-C deployment and transport assessment (review gate)

The detailed cited assessment is in COMPUTE_ARCHITECTURE.md. It adds no part number, BOM line or purchase request.

| Area | AP-C evidence / proposed direction | Status |
|---|---|---|
| Portable core host | Phone-first hybrid is the owner-approved working direction. Start audio-input checks with the owned iPhone 15 Pro Max. Host selection remains conditional on G-1…G-6. | **CP-3 conditionally selected; implementation evidence open** |
| Dedicated compute | Raspberry Pi 5 and Jetson Orin Nano Super were compared as Linux / edge-AI alternatives. Neither is selected or approved to buy; power, thermal and cost make them research / fallback options only. | No action |
| Audio transport | Validate a pre-certified wireless microphone with USB receiver as a **candidate class**; use BLE only for haptic, button, battery and heartbeat control. Custom Wi-Fi / BLE audio remains future engineering. | No product selected |
| Smart glasses | XREAL, Vuzix and Meta display paths were evaluated on paper. Phone/laptop display stays the working V1 assumption until D-03. | No purchase / no SDK work |
| Cloud | Not approved, not used. A privacy/security/latency/cost/availability assessment framework exists in COMPUTE_ARCHITECTURE.md §6. | D-05 remains open |

### 3.1 AP-C physical boundary (proposed, not an implementation)

~~~text
wearable microphone -> audio transport -> portable host
wearable button / battery / heartbeat <-> BLE control <-> portable host
wearable haptic <- pattern ID <- portable host
nearby computer (temporary context only, D-09 Option B)
~~~

The final hardware specification cannot be written until the owner completes the physical inventory and D-11 is resolved. Any battery, enclosure, link budget or part-number claim before that point would be an unverified assumption.

## 4. Specification (Stage 1 onwards)

Not started. After owner review, this section may hold a final block diagram, part numbers, pinout, power budget, link budget, enclosure drawings and Stage 3 measured power consumption. No entry is added without evidence and any purchase needs its own written approval.

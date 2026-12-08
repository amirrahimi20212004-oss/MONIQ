# MONIQ V1 — Hardware specification

| Item | Value |
|---|---|
| Version | 0.1 (2026-12-08) |
| Status | §1 inventory: **template, owner to fill (tasks S0-03, S0-05)**. §2: Stage 0 working hypothesis, **not a decision**. Hardware architecture is decided in Stage 1 (M1) |

## 1. Existing equipment inventory (Stage 0 deliverable)

Nothing in this section may be filled in from assumption. Record only what physically exists. Unknown = write "unknown", not a guess.

### 1.1 Development computer

Paste the output of `python3 tools/moniq_env_check.py` (run on the MacBook from the repository root) below. The tool omits serial numbers and hardware UUIDs and replaces your home path and the possessive in device names.

```
(not yet recorded)
```

### 1.2 Electronics

| Item | Model / part no. | Qty | Condition | Notes (voltage, interface) |
|---|---|---|---|---|
| Microcontroller boards (ESP32, Arduino, Pico, nRF52 …) | | | | |
| Single-board computers (Raspberry Pi …) | | | | |
| Microphones (I2S MEMS, electret, USB, wireless lavalier) | | | | |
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
| Phone (iOS/Android, model) | | Candidate caption display and portable host (D-03, CP-3) |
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

## 3. Specification (Stage 1 onwards)

Not started. Will hold: final block diagram, part numbers, pinout, power budget, link budget, enclosure drawings, and measured power consumption (Stage 3).

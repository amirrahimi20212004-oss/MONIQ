# MONIQ V1 — Testing protocol

| Item | Value |
|---|---|
| Version | 0.1 (2026-12-08) |
| Status | Evidence rules in force from Stage 0. Detailed test procedures are written in Stage 2 (software) and Stage 5 (system), **before** the tests they govern are run |

## 1. Evidence rules (apply to every result in every MONIQ document)

1. **No number without a source.** Every metric cites the run: commit hash, command, input data identifier, date, machine.
2. **Test sets are declared before tuning.** A test set used to choose a model or threshold becomes a development set; final numbers come from a set not used for choices. The repository's existing `second_sight_lab` manifest and sealed-split tools (`manifest.py`, `splits.py`) are the intended mechanism (component map: ADAPT for MONIQ Eval).
3. **Failures are recorded, not deleted.** A failed run stays in the log with its cause.
4. **Realistic conditions are mandatory.** Quiet-room-only results are reported as such and never as headline figures (`SYSTEM_REQUIREMENTS.md` §1).
5. **Self-evaluation is labelled.** Results judged only by the owner or by Claude are marked "self-assessed".
6. **No user feedback is invented or paraphrased beyond what was said.** User testing happens only within decision D-02.
7. **Container results ≠ MacBook results.** Tests run in a cloud container prove code correctness only; performance numbers come from the target host.

## 2. Test levels

| Level | What | When | Tooling |
|---|---|---|---|
| Unit | Pure functions, rules, parsers | Every commit | `python -m unittest` (repository standard) |
| Component | ASR / diarisation / classifier on recorded files | Stage 2 | Scripts writing hash-verified run directories |
| Integration | Wearable ↔ host link, haptics, buttons | Stage 3 | Logged soak tests (≥ 60 min) |
| System | Wearable demonstrator end to end, latency, battery | Stages 4–5 | Procedures written before execution |
| Usability | Wearability, readability, haptic discrimination | Stages 4–5 | Within D-02 |

## 3. Metrics (definitions fixed now so results are comparable later)

| Metric | Definition | Requirement |
|---|---|---|
| WER | (S + D + I) / N words, after a fixed text normalisation (lower-case, punctuation removed, numbers as words); normaliser version recorded | SR-COM-01 |
| DER | Diarisation error rate = (missed speech + false alarm + speaker confusion) / total speech time, 0.25 s collar, overlap **included**; collar and overlap policy always stated | SR-COM-03 |
| Caption latency | Time from the end of a word in the reference audio (forced alignment or manual mark) to its first appearance on screen; report p50/p95 | SR-COM-02 |
| Event latency | Sound onset (annotated) → haptic actuation (logged on the MCU); p50/p95 | SR-ENV-03 |
| Per-class precision / recall | On event level, an event counts as detected if any detection overlaps it | SR-ENV-01/02 |
| False alerts per hour | Detections with no matching event / hours of audio | SR-ENV-02 |
| Real-time factor | Processing time / audio duration on the target host | SR-PERF-01 |
| Battery runtime | Full charge → shutdown under a scripted duty cycle; current measured with an inline meter | SR-HW-05 |

## 4. Procedures

Not yet written. Stage 2 adds component procedures (target: by 2026-12-24, checkpoint CP-5). Stage 5 adds system and usability procedures (target: by 2027-02-04).

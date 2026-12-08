# MONIQ V1 — Risk register

| Item | Value |
|---|---|
| Version | 0.1 (2026-12-08) |
| Scale | Likelihood (L) and Impact (I): 1 low – 5 high. Score = L × I. **≥ 15 = red**, 8–14 = amber, ≤ 7 = green |
| Review | Every weekly report; on any stage exit |

Strategic and commercial risks from earlier work are in Strategic Reassessment 2.0 §11.1 (T1–T3, C1–C3, R1–R2). They are referenced here, not copied, except where they bite inside the 90 days.

| ID | Risk | Category | L | I | Score | Trigger / early sign | Mitigation | Owner | Status |
|---|---|---|---|---|---|---|---|---|---|
| R-01 | Hardware parts arrive late because of Christmas post; Stage 3 starts with nothing to integrate | Schedule | 4 | 4 | **16** | BOM not approved by 17 Dec | Approve BOM at M1; order from UK stock suppliers by ~18 Dec; prefer parts already in the inventory | Owner + Claude | Open |
| R-02 | The MacBook cannot run ASR + diarisation + sound classification in real time together | Technical | 3 | 5 | **15** | **Triggered 2026-12-08: 8 GB RAM confirmed** (M2, so compute is adequate; memory is not) | Small/quantised models only; measure peak memory per component in Stage 2; run one heavy model at a time if needed; offline diarisation for evaluation only. Budget option (needs approval, not proposed yet): none cheap — RAM is not upgradable | Claude | Open — raised from 10 |
| R-03 | Diarisation accuracy on a single body-worn mic in noise is poor (2.0 T1) | Technical | 4 | 4 | **16** | DER > 40% on TC-G in Stage 2 | Report honestly; limit V1 claim to 2–3 talkers in quiet; direction-based attribution is backlog BL-03 | Claude | Open |
| R-04 | Stage 5 "user testing" cannot legally or ethically involve deaf/HoH participants by Feb (Phase 0.9: 15 blockers; owner restriction of 2026-12-07) | Legal / schedule | 5 | 4 | **20** | D-02 not decided by 17 Dec | Decide D-02 now. Default plan: owner-only usability testing plus scripted recordings with consenting adults; no health data collected | Owner | Open |
| R-05 | Wireless audio link (custom BLE) consumes Stage 3 | Technical / schedule | 3 | 4 | 12 | Option C chosen in Stage 1 | Choose option A or B (`HARDWARE_SPECIFICATION.md` §2.1) | Claude | Open |
| R-06 | No portable host: V1 "wearable" depends on a laptop | Technical | 3 | 4 | 12 | CP-3 unresolved at M1 | Decide in Stage 1: phone app is expensive in time; Raspberry Pi 5 limits models; laptop-in-bag is honest but weak | Claude + Owner | Open |
| R-07 | Environmental alerts are mistaken for a safety feature | Safety / legal | 2 | 5 | 10 | Any wording like "alerts you to danger" | SR-SAFE-01/02, SR-ENV-05; review every UI string and demo script | Claude | Open |
| R-08 | Scope creep (vision, glasses, enrolled ID, summaries with LLM) | Schedule | 4 | 3 | 12 | New feature requests mid-stage | Backlog rule (directive §11); `MILESTONE_REGISTER.md` §4 | Claude | Open |
| R-09 | Christmas–New Year availability below 30 h/week during Stage 2 | Schedule | 3 | 3 | 9 | D-07 answer | Plan Stage 2 around confirmed hours; front-load ASR | Owner | Open |
| R-10 | LiPo battery incident during development | Safety | 1 | 5 | 5 | Swelling, heat | Protected cells, current-limited bench supply, never charge unattended, fire-safe storage | Owner | Open |
| R-11 | Gated or restrictively licensed models (e.g. pyannote needs a Hugging Face account and licence acceptance; Ultralytics AGPL) | Legal / technical | 3 | 2 | 6 | Licence review in Stage 1 | Record licence of every model in `SOFTWARE_SPECIFICATION.md`; prefer MIT/Apache | Claude | Open |
| R-12 | Single-person evaluation (owner judges own system) inflates results | Evidence | 4 | 3 | 12 | All metrics come from owner-made recordings | Use public benchmark subsets alongside own recordings; pre-declare test sets before tuning (`TESTING_PROTOCOL.md`) | Claude | Open |
| R-14 | MacBook free disk (10.1 GB) too low for ML tooling, models and swap; machine slows or installs fail | Technical / schedule | 5 | 3 | **15** | Confirmed 2026-12-08 | Task S0-11: clean up to ≥ 30 GB before Stage 2 installs. If cleanup fails, an external SSD (≈ £50–70) is the fallback, **only with owner approval** | Owner | Open |
| R-13 | Budget overrun from repeated hardware iterations | Budget | 2 | 3 | 6 | Monthly spend > £300 | Expenditure register; reuse inventory | Owner | Open |

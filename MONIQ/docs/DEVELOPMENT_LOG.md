# MONIQ V1 — Development log

## 2026-12-09 — Session 21 (Codex) — iPhone deployment preflight

Read the new shared `AGENTS.md` and `HANDOFF.md` from the current branch at `e3e8eba39c62be1c5c536fcf88e08a061631b708`. The owner replied “oksy go” to the iPhone next step. The Stage 0 deadline remains 10 December and the early S1-01 deployment check is due 11 December.

The development Mac reports macOS 15.0.1 and about 20 GB available. Command Line Tools are selected. The iPhoneOS SDK and deployment tool are unavailable. Prepared the [single-screen iPhone deployment check](../../experiments/moniq/2026-12-09-ios-deployment/README.md) and recorded the prerequisites and pass criteria. No participant data is involved.

**Verification on the MacBook:** 32 targeted MONIQ tests passed and all 35 requirements remain traceable. The new project file passed `plutil -lint`; Swift source passed a syntax parse with implicit modules disabled. The host type check failed in Command Line Tools with conflicting `SwiftBridging` module definitions. No physical iOS build or run was possible.

**Schedule:** S1-01 is blocked at the Mac setup step. The 11 December checkpoint is at risk. Stage dates, milestones and spend remain unchanged (£0). The owner can check available macOS updates or use another compatible Mac. S1-02 can proceed independently from the workshop inventory.

---

## 2026-12-08 — Session 20 — First merge to main (Claude)

The owner asked to merge the working branch into `main` ("okay merge please"). Pull request https://github.com/amirrahimi20212004-oss/MONIQ/pull/1 was opened and merged (merge commit `472a4ca`, 20 commits, fast-forwardable). Before merging, the MONIQ tests passed (2 skipped) and the traceability check returned exit 0 in the container. The working branch was fast-forwarded to `main`. `AGENTS.md`, `CLAUDE.md` and `HANDOFF.md` are now on the default branch.

Not verified: the full Second Sight suite (container lacks its packages; no Second Sight file changed); second-agent review of Codex-authored documents and code.

---

## 2026-12-08 — Session 19 — Agent handoff protocol (Claude)

The owner said Claude and Codex both work on code and benchmarks, one at a time: when Claude's usage limit runs out, Codex takes over, and the reverse. Neither agent sees the other's session, so the repository must carry the full state.

Added `AGENTS.md` (shared rules: session start and end, commit and push often, agent labels, no force-push, checks, owner rules). Codex reads this file automatically. Added `CLAUDE.md`, which imports `AGENTS.md` so Claude Code loads the same rules. Added `MONIQ/docs/HANDOFF.md`, the current-state file each agent rewrites before stopping.

**Verification:** `python3 -m unittest discover -s tests -p "test_moniq_*.py" -t .` OK, 2 skipped (container). `tools/moniq_trace_check.py` exit 0. Not yet verified: that Codex picks up `AGENTS.md` in its own session. The first Codex session should confirm this in its log entry.

---

## 2026-12-08 — Session 18 — Schedule check (Claude)

The owner asked to make sure the project is on schedule. The remote branch held 13 commits (14:22–16:45 UTC) that this session did not have: AP-C partial, AP-D and AP-E approved, AP-F started, inventory and microphone checks. A local, unpushed schedule plan written before seeing them was out of date and was **discarded**, kept only on the local branch `backup/session5-schedule-plan`.

**Findings:**

1. Stage 1 documents are ahead of baseline.
2. Stage 0 still needs owner items due 12-10: workshop inventory, environment check and unit tests run inside the MacBook venv, and decisions D-01, D-04, D-06, D-07, D-08.
3. **The iOS toolchain is absent, but D-11 chose phone-first.** Its feasibility and disk cost are unknown, so new task S1-01 is due 12-11.
4. There is no BOM and no workshop electronics are recorded, while the order deadline is 12-18 (CP-2).

The remaining work is sequenced in `MILESTONE_REGISTER.md` §3b.

**Verification:** 32 tests across the six MONIQ test modules: 30 passed, 2 skipped, 0 failed (container). `tools/moniq_trace_check.py` exit 0, 35/35 requirements traced.

**Schedule:** ON TRACK. CP-2 (hardware order) and S1-01 (iOS toolchain) are AT RISK if not started by 12-11.

---

## 2026-12-08 — Session 17 — Matched Whisper comparison

Whisper tiny.en and Zipformer INT8 decoded identical generated PCM on the M2 MacBook. Both Whisper repeats made zero errors across 48 words. Zipformer repeated its eight edits. Whisper ran whole clips, and Zipformer used streaming frame replay. The [comparison record](../../experiments/moniq/2026-12-08-whisper-comparison/README.md) separates timings by scope and records both configurations and fingerprints.

**Verification:** 32 targeted unit tests passed, with all 35 requirements traceable. The iPhoneOS SDK and device deployment tool are unavailable in the selected Mac toolchain. The iPhone caption test still needs a compatible full Xcode installation and a signed local pilot. AP-F remains open. £0 spent.

---

## 2026-12-08 — Session 16 — First speech model ran on the MacBook

Storage was rechecked after the owner freed space. The workload drive showed about 23 GB available at entry and 22 GB after staging the pilot, above the approximate 15 GB minimum. The staged runtime stays in a separate local environment. Only the shortlisted Zipformer INT8 files were extracted for inference.

The first model run decoded 6 generated utterances on the M2 MacBook Air. Both runs scored 8 edits over 48 reference words (16.7% WER). The first run decoded about 12.8 seconds of input in 0.46 seconds after load. See the [pilot record](../../experiments/moniq/2026-12-08-zipformer-pilot/README.md) for timing, input and model fingerprints and scope. This is a clean synthetic pilot, with AP-E results awaiting the declared held-out tests.

**Verification:** 30 targeted tests passed. All 35 requirements remain traceable. No participant recordings were used. AP-F is in progress. £0 spent.

---

## 2026-12-08 — Session 15 — AP-F started early

The owner authorised work ahead of the scheduled Stage 2 start. Added the standard-library benchmark CLI and unit tests. Generated PCM validates frame activity scoring, pacing, timing and process measurements. The ASR scorer accumulates substitutions, deletions and insertions by condition for normalized tokens, without emitting transcript text.

**MacBook evidence.** M2 MacBook Air, 8 GB RAM, Darwin 24.0.0 arm64, Python 3.13.5. Both runs used fixture version 1 and default RMS threshold 200. Tool SHA-256: `57a174d8a0403125a255d84b7e137031ea735131bfa1b62c54bddd0b154a5820`. Starting branch revision: `7954e0369447748f16a6a5e206f4c736e62f2759`.

| Command | PCM and labels SHA-256 | Observed |
|---|---|---|
| `python3 tools/moniq_benchmark.py --scene noisy --seconds 1800` | `ec7d0428a5c37d9c2bc8fa6b1e7a7103b9259a4540ad85e2c133443fa716e220` | 90,000 generated frames processed in 1.03 s elapsed, 1.03 s CPU, 20.2 MiB peak process RSS. Activity F1 0.714, 14,400 false positives and 14,400 misses on repeated cues. |
| `python3 tools/moniq_benchmark.py --scene quiet --seconds 2 --paced` | `f224cc7a1987484b03f9a92e3790830db08e8ea64ae876aedfbb8a942ea8b2f2` | All 100 frame labels matched. P95 frame compute 0.157 ms and input scheduling lateness 4.84 ms. |

The first quiet-fixture test failed because its activity frames were below the default threshold. Fixed the fixture and retained the deliberate noisy-case errors. Re-ran the targeted suite: 28 passed. Traceability: 35/35, zero unknown references. The replay used synthetic tones and included no model, microphone, caption display or haptics. The 30 minutes is simulated input duration. AP-E verified results remain blank.

**Next evidence.** About 14 GB free on the MacBook in this run (rounded decimal filesystem report). S0-11 remains open against the existing approximate 15 GB minimum for Stage 2 model setup. Use the approved disk plan before installing model runtimes and pin permitted speech fixtures before live model comparison. AP-F remains in progress. The official stage dates and M1 status are unchanged. £0 spent.

---

## 2026-12-08 — Session 14 — AP-E criteria approved

The owner approved the v0.2 requirements and benchmark gates. The approval is recorded in the requirements, test protocol, technical architecture, project plan and milestone register. The 35 requirement rows and all gate values are unchanged from the reviewed draft. Result cells remain blank pending evidence.

**Verification:** 35/35 requirements traced with zero undefined references. All 20 targeted unit tests passed in a local copy of the relevant branch files.

**Status:** AP-E is complete at the work-package level. AP-F is scheduled for Stage 2, starting 18 December. M1 and portable-host feasibility still need their remaining evidence. £0 spent.

---

## 2026-12-08 — Session 13 — AP-E acceptance draft and MacBook mic playback

The owner approved the AP-D shortlist and benchmark plan and authorised AP-E. The owner also reported crisp playback from the MacBook's built-in mic after a short local recording. The setup record reflects this playback observation. The MONIQ virtual environment, scripted mic verdict and local setup test results are still outstanding.

The system requirements v0.2 draft adds the previously approved architecture and privacy clauses, preserves the 30 existing requirements and sets proposed gates across the six intelligence layers. The protocol and logical architecture now map those gates and new requirements to checks. Verified result cells are blank.

**Verification:** 35/35 requirements traced, zero undefined references, and 20 targeted unit tests passed in a local copy of the relevant branch files. The existing requirement rows were checked for preservation. No model, runtime, battery or full MacBook setup test results were inferred from these checks.

**Status:** AP-E is at owner review. AP-F and M1 retain their prior status. £0 spent.

---

## 2026-12-08 — Session 12 — AP-D model shortlist and benchmark plan

The owner authorised AP-D. The software specification now compares local candidates for voice activity, captions, anonymous speaker labels, environmental events, keyword cues and optional context. It records publisher artifact sizes, runtime choices to test and unresolved checkpoint or export terms. The testing protocol defines comparable runs on the M2 MacBook and iPhone 15 Pro Max, including USB-C receiver checks, mixed-workload measurements, offline operation and a selection rule. The owned wireless mic remains the first test candidate.

**Verification:** all 30 requirements traced with zero undefined references. All 20 targeted unit tests passed using the existing tools, tests and documents retrieved from the branch. Candidate tables and requirement references also passed consistency checks. Device and model benchmarks have yet to run. £0 spent.

**Status:** AP-D evidence is ready for owner review. AP-E remains at its prior gate. Actual host feasibility and final model selection depend on later runs.

---

## 2026-12-08 — Session 11 — Primary phone inventory completed

The owner reports 92.19 GB free out of 512 GB and 80% battery maximum capacity on the iPhone 15 Pro Max. G-1 is met as an inventory check. G-6 still requires workload and runtime measurements. AP-C and CP-3 remain open pending portable-host feasibility evidence.

---

## 2026-12-08 — Session 10 — Initial audio-input check

The owner reported that the brief tap-recording check worked on the iPhone 15 Pro Max with the wireless mic and USB-C receiver, including across screen lock and unlock. The precise duration and app used were not reported. G-4 remains partial pending a longer capture and checks in the MONIQ app. AP-C and CP-3 retain their status.

---

## 2026-12-08 — Session 9 — Wireless receiver confirmed

The owner confirmed the microphone is wireless and uses a USB-C receiver plugged into the iPhone 15 Pro Max. This is an owned candidate for AP-C transport category A. Prior use is owner-reported. G-4 remains partial pending sustained capture and background behaviour in the intended setup. £0 spent.

---

## 2026-12-08 — Session 8 — Primary phone and USB-C mic details

Settings confirms iPhone 15 Pro Max, iOS 26.7.3 and 512 GB total capacity. The owner reports the USB-C microphone has worked on this iPhone before. G-1 is partial pending available storage and battery condition. G-4 is partial based on prior use reported by the owner. A sustained capture and background audio check on the intended configuration is still needed. AP-C and CP-3 retain their status.

---

## 2026-12-08 — Session 7 — Equipment inventory started

The owner reported an iPhone 15 Pro Max, a working iPhone 12, a MacBook and a third-party microphone. The MacBook Air M2 remains the development host from the earlier machine report.

The iPhone 15 Pro Max is the first candidate for testing the existing mic because compatible USB-C microphones can connect directly. The iPhone 12 provides a second candidate with a compatible Lightning connection. Mic identity, connector and any receiver are pending, along with installed iOS, free storage and battery condition.

**Evidence:** owner inventory and Apple device documentation. S0-05 and G-1 are partial. Hardware checks and benchmarks remain pending. £0 spent.

---

## 2026-12-08 (day −1) — Session 6 — D-11 option A recorded; AP-C review gate closed

| Item | Value |
|---|---|
| Stage | Pre-start; AP-C review / owner decision |
| Objective | Record the owner’s D-11 decision without starting AP-D, selecting a product, buying hardware or changing requirements |
| Where | Repository documents and local reconstructed document checkout |

**Owner decision:** D-11 **option A**. A phone-first hybrid is the working portable-core direction, conditional on compatibility gates G-1…G-6. This is a direction decision, not evidence that an unnamed phone, receiver or wearable can satisfy the V1 core path.

**Applied:** AP-C assessment status changed from review-pending to reviewed; TECHNICAL_ARCHITECTURE.md now describes the direction and its unmeasured gates; HARDWARE_SPECIFICATION.md records that no exact hardware is selected; CP-3 records conditional selection but remains implementation-open; risk R-06 and R-15 retain the unmeasured-host risk; D-11 and the plan change log record option A.

**Not changed:** system requirements; model selection; BOM; expenditure register; cloud status; glasses status; human-testing restrictions. No hardware was purchased, ordered or added to the BOM. AP-D was not started.

**Tests**

| Check | Where | Result |
|---|---|---|
| python3 tools/moniq_trace_check.py | Local reconstructed document checkout | **Pass** — 30/30 requirements traced; 0 undefined references |
| python3 -m unittest tests.test_moniq_trace_check tests.test_moniq_env_check tests.test_moniq_mic_check | Local reconstructed document checkout | **20 passed** |

**Status:** D-11 review closed. AP-C remains partially complete while the phone, audio transport and G-1…G-6 evidence for CP-3 are outstanding. M0 and M1 retain their prior status.

**Next evidence:** record the owner’s phone model and OS in the equipment inventory (S0-05, G-1).

---

## 2026-12-08 (day −1) — Session 5 — AP-C compute and wearable-host assessment

| Item | Value |
|---|---|
| Stage | Pre-start; architecture-preservation package AP-C (Stage 1 content brought forward) |
| Objective | Compare smartphone, dedicated compute and hybrid deployment; assess glasses on paper; assess wearable-to-host audio transport; define cloud-use assessment framework |
| Where | Repository documents; current public vendor, standards and UK privacy/security sources |

**Repository state checked first:** branch claude/brave-galileo-6dguw0, commit cdd55951b8ef453dd4293b3bec21596fafb1bddb (AP-B). The current chat directory contained no checkout, so the source branch was inspected through the connected repository before preparing this update.

**Work completed:** Created COMPUTE_ARCHITECTURE.md v0.1 with dated citations and a non-procurement assessment. Updated the technical architecture’s physical deployment boundary and trace notes; added an AP-C summary to the hardware specification; opened owner decision D-11; updated CP-3, AP-C tracking and risks R-05/R-06 plus R-15/R-16.

**Evidence findings:**

- Proposed, **not approved**, route: phone-first hybrid for the portable core, conditioned on seven compatibility / measurement gates. A nearby computer remains context-only under D-09 Option B.
- Raspberry Pi 5 and Jetson Orin Nano Super remain cited dedicated-host alternatives, not purchases or V1 selections. Published power/cost facts make them poor assumptions for an unmeasured four-hour wearable route.
- Audio recommendation is a pre-certified wireless microphone with USB receiver as a *candidate class* to validate, with BLE reserved for wearable control. No product, supplier or purchase is selected.
- XREAL, Vuzix and Meta glasses were evaluated only as future presentation paths. D-03 remains open; no glasses are an M1 dependency.
- Cloud remains unapproved and unused. The new framework requires purpose/minimisation, UK-GDPR/transfer evidence, biometric boundary, security, latency/resilience, cost and availability evidence plus D-05 before any use.

**Preserved conditions:** no requirement was changed; no model was selected; no hardware was purchased, ordered or added to the BOM; no human testing/data collection was initiated; no cloud account/API was used; AP-D was not started; AP-C is not marked complete.

**Tests**

| Check | Where | Result |
|---|---|---|
| python3 tools/moniq_trace_check.py | Local reconstructed document checkout | **Pass** — 30/30 v0.1 requirements traced; 0 undefined requirement references |
| python3 -m unittest tests.test_moniq_trace_check tests.test_moniq_env_check tests.test_moniq_mic_check | Local reconstructed document checkout | **20 passed** |
| Technical/cost/availability figures | Document review | Every external figure is cited in COMPUTE_ARCHITECTURE.md; prices are dated snapshots only, not quotes. No latency/power/runtime result is claimed as measured. |

**Schedule status:** AP-C research is ahead of the baseline dates, but CP-3 remains **not met** and AP-C is at the owner review gate. M0 and M1 remain incomplete. The lack of a phone inventory and host measurements is now explicitly tracked as R-15.

**Next:** owner reviews D-11. Stop here: do not start AP-D, procure hardware, or make a cloud / glasses commitment.

---

One entry per working session, newest first. Each entry: stage, objective, work done, files changed, test results (with where they ran), decisions, open items, schedule status. Unfinished work is never assumed done between sessions.

---

## 2026-12-08 (day −1) — Session 4 — owner approvals; work package AP-B

| Item | Value |
|---|---|
| Stage | Pre-start; architecture-preservation package AP-B (Stage 1 content brought forward) |
| Objective | Apply approved change records; produce the six-layer logical architecture |
| Where | Cloud container (documents and tooling) |

**Owner decisions:** CR-001 … CR-008 approved; CR-002 with a three-tier qualification (vision / V1 acceptance / future engineering; no LLM forced into V1 before benchmarking); D-09 Option B with conditions. Standing conditions recorded in `MASTER_PROJECT_PLAN.md` §9.

**Applied:** CR-001 (HARDWARE_SPECIFICATION §1.1, R-02 rewritten as development-host limits), CR-003 (plan §1 objective, R-06), CR-004 (plan §2.2), CR-005 (plan §4, M1/M2), CR-006 (S0-06 no longer waits for S0-11; S0-11 retargeted to 17 Dec; A0.2 loses the 30 GB clause; R-14). CR-002, CR-007, CR-008 change requirement text and are scheduled for AP-E.

**AP-B work:** `TECHNICAL_ARCHITECTURE.md` v0.1: shared front end + six layers, event envelope, activation cascade, timing split, resource strategy, governor policy, per-host tiers, degradation ladder, Option B exit plan, privacy, failure model, 7 architecture decisions, traceability for all 30 v0.1 requirements. New `tools/moniq_trace_check.py` + tests.

**Tests**

| Check | Where | Result |
|---|---|---|
| `python3 tools/moniq_trace_check.py` | Container | First run **failed**: architecture cited `SR-ARCH-02`, which does not exist until AP-E. Fixed by citing CR-002(d). Re-run: exit 0, 30/30 traced, 0 undefined |
| `python3 -m unittest tests.test_moniq_trace_check tests.test_moniq_env_check tests.test_moniq_mic_check` | Container | 20 passed |
| Timing budget arithmetic (§4.1, upper estimates) | Review | Caption 0.25 + 0.05 + 1.0 + 0.1 = 1.40 s ≤ 1.5 s; alert 1.0 + 0.3 + 0.1 = 1.40 s ≤ 2 s. **Estimates only; margin at the upper bound is 0.1 s for captions** |

**Not verified:** nothing in the architecture is measured. Every [EST] figure needs a Stage 2 measurement.

**Schedule status:** Stage 0 ON TRACK (owner tasks outstanding). Stage 1 content ahead of baseline (AP-B done before Stage 1 starts), which reduces the Stage 1 load risk noted in Session 3.

**Next:** AP-C, deployment hosts (development / portable / wearable; phone vs dedicated vs hybrid; glasses evaluation; cloud assessment frame). Needs web research for cited figures.

---

## 2026-12-08 (day −1) — Session 3 — work package AP-A

| Item | Value |
|---|---|
| Stage | Pre-start; architecture-preservation directive, package AP-A (governance) |
| Objective | Record the new directive; inspect what it affects; write a change record; reassess storage; ask for decisions before changing any requirement |
| Where | Cloud container (documents only) |

**Inspected:** both governance files, `SYSTEM_REQUIREMENTS.md` v0.1, `HARDWARE_SPECIFICATION.md` §1.1, `RISK_REGISTER.md` R-02/R-14, `MILESTONE_REGISTER.md` S0-06/S0-11/A0.2, `MASTER_PROJECT_PLAN.md` §2/§4/§7.

**Finding:** two Claude-written entries from Session 2 stated development-machine limits as product limits ("large models ruled out for live use"; "offline diarisation for evaluation only"). Recorded as CR-001 for correction. Not edited yet, per the directive's approval rule.

**Work done:** `MONIQ/governance/MONIQ-V1-ARCHITECTURE-PRESERVATION-DIRECTIVE-2026-12-08.md` (verbatim); `MONIQ/governance/MONIQ-V1-CHANGE-RECORD.md` (CR-001 … CR-008, all Proposed; storage estimate tagged [EST]); work packages AP-A … AP-F added to `MILESTONE_REGISTER.md` §3a; decisions D-09, D-10 added to `MASTER_PROJECT_PLAN.md` §7.

**Tests:** no code changed. `python3 -m unittest tests.test_moniq_env_check tests.test_moniq_mic_check` re-run in container: 13 passed (confirms nothing broke; no new tests needed).

**Schedule status:** ON TRACK for Stage 0. **Stage 1 load is now AT RISK**: AP-B … AP-E add architecture depth to a 7-day stage that already holds competitor research, user problem definition and the BOM, and CP-2 (hardware order by 18 Dec) depends on AP-C.

**Next:** owner decisions D-09, D-10. Owner may proceed with S0-06 now if CR-006 is approved.

---

## 2026-12-08 (day −1) — Session 2

| Item | Value |
|---|---|
| Stage | Pre-start; Stage 0 tasks |
| Objective | Record the MacBook environment report (S0-03); prepare the microphone check (S0-06) |
| Where | Owner's MacBook (env check); cloud container (new tool and tests) |

**Work done**

- Owner ran `tools/moniq_env_check.py` on the MacBook. Recorded in `HARDWARE_SPECIFICATION.md` §1.1 with one user-chosen device name replaced. **CP-1 met.**
- Findings: Apple M2, native arm64 Python 3.13.5, **8 GB RAM**, **10.1 GB free disk**, no ffmpeg/cmake. Risk R-02 raised to 15 (memory); new risk R-14 (disk, 15). New owner task S0-11 (free ≥ 30 GB).
- Tool limitation found: the env check redacts possessive device names ("X's AirPods") but not other user-chosen names. Handled by manual replacement in the record; not worth more code now.
- Wrote `tools/moniq_mic_check.py` and `tests/test_moniq_mic_check.py` (S0-12). It detects digital silence, which is how macOS reports a missing microphone permission.

**Files changed:** `tools/moniq_mic_check.py` (new), `tests/test_moniq_mic_check.py` (new), `MONIQ/docs/HARDWARE_SPECIFICATION.md`, `MILESTONE_REGISTER.md`, `RISK_REGISTER.md`, `SOFTWARE_SPECIFICATION.md`, `DEVELOPMENT_LOG.md`

**Test results**

| Command | Where | Result |
|---|---|---|
| `python3 tools/moniq_env_check.py` | **Owner's MacBook** | Report above; 3 findings |
| `python3 -m unittest tests.test_moniq_mic_check tests.test_moniq_env_check` | Cloud container | 13 passed. Mic tests use synthetic signals only; **no real microphone tested yet** |

**Schedule status:** ON TRACK. Stage 0 acceptance: A0.1 met; A0.2 partial; A0.3 not met; A0.4 partial.

**Next task:** S0-11 (free disk), then S0-06 (venv + mic check).

---

## 2026-12-08 (day −1, before the baseline start) — Session 1

| Item | Value |
|---|---|
| Stage | Pre-start; Stage 0 tasks brought forward (Stage 0 runs 9–10 Dec) |
| Objective | Adopt the owner directive; review the repository; establish tracking documents; define the Stage 0 task list and first owner task |
| Where | Claude Code cloud container (Linux x86_64, Python 3.13.18). **Not the MacBook** |

**Work done**

- Recorded the directive verbatim: `MONIQ/governance/MONIQ-V1-MASTER-DIRECTIVE-2026-12-08.md`.
- Reviewed existing MONIQ work: README, takeover record, migration log, component map, Strategic Reassessment 2.0 (§1, §5, §6.5, §8, §10–12), Phase 0.9 reconciled register (§1). Found a direct conflict between the directive (build-first, 90 days) and the recorded roadmap (validation-first, participant research before any prototype) and an owner restriction on participant testing that is still in force. Recorded in `MASTER_PROJECT_PLAN.md` §3 and decisions D-02, D-08.
- Created the 12 tracking documents in `MONIQ/docs/`. Stage 1+ documents are deliberately short and point to existing evidence rather than duplicating it.
- Wrote `SYSTEM_REQUIREMENTS.md` v0.1 (draft; thresholds proposed, not validated).
- Wrote `tools/moniq_env_check.py` (stdlib only) and `tests/test_moniq_env_check.py`.
- Updated `README.md` "Where MONIQ stands".

**Files changed**

`MONIQ/governance/MONIQ-V1-MASTER-DIRECTIVE-2026-12-08.md` (new) · `MONIQ/docs/*.md` (12 new) · `tools/moniq_env_check.py` (new) · `tests/test_moniq_env_check.py` (new) · `README.md`

**Test results**

| Command | Where | Result |
|---|---|---|
| `python3 -m unittest tests.test_moniq_env_check -v` | Cloud container | 8 passed, 0 failed |
| `python3 tools/moniq_env_check.py` | Cloud container | Runs; correctly reports "Not macOS". Proves nothing about the MacBook |
| Full repository suite | — | **Not run** this session: the container lacks the pinned environment (`cv2` missing). Last recorded result: 368 passed on 2026-12-07 (`MONIQ/migration/MIGRATION-LOG.md` §3). No existing code was changed |

**Decisions taken:** none by the owner. Working positions recorded as open decisions D-01 … D-08.

**Open items:** S0-03, S0-05, S0-06, S0-08 (all owner). See `MILESTONE_REGISTER.md` §3.

**Schedule status:** ON TRACK. Stage 0 has not formally started; 5 of 10 Stage 0 tasks done ahead of time. Acceptance criteria A0.2 and A0.3 depend entirely on owner work on 9–10 Dec.

**Next task:** owner runs the environment check on the MacBook (S0-03).

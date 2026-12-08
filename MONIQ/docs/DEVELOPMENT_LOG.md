# MONIQ V1 — Development log

One entry per working session, newest first. Each entry: stage, objective, work done, files changed, test results (with where they ran), decisions, open items, schedule status. Unfinished work is never assumed done between sessions.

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

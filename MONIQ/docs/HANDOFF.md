# MONIQ — Agent handoff

**Rewritten by the outgoing agent at the end of every session** (`AGENTS.md` §4). Keep the headings. This file holds *current state only*; history belongs in `DEVELOPMENT_LOG.md`.

| Item | Value |
|---|---|
| Updated | 2026-12-08 ~21:15 UTC |
| Written by | Claude (Session 20) |
| Branch | `claude/brave-galileo-6dguw0` (shared by both agents; one at a time). `main` receives it by pull request at stage exits |
| Last merge to `main` | 2026-12-08: https://github.com/amirrahimi20212004-oss/MONIQ/pull/1 (merge commit `472a4ca`), owner-requested ("okay merge please"). Working branch fast-forwarded to it |
| Working tree | Clean after the handoff commit |

## 1. Where the project is

- Day −1. Stage 0 (9–10 Dec) open: every agent task done; owner tasks remain.
- Stage 1 (11–17 Dec) documents ahead of baseline: AP-B, AP-D, AP-E complete and approved; AP-C partial (D-11 option A: phone-first hybrid, conditional on G-1…G-6).
- AP-F (Stage 2 benchmarking) started early on the MacBook: Zipformer INT8 and Whisper tiny.en on generated audio (`experiments/moniq/2026-12-08-*`). Held-out trials and the iPhone caption-delay test are open.
- Spend: £0.

## 2. In progress (unfinished)

| Task | State | Where |
|---|---|---|
| AP-F benchmarks | Two pilots on synthetic audio only; no held-out set run yet | `tools/moniq_benchmark.py`, `experiments/moniq/` |
| AP-C closure (S1-05) | Needs evidence for G-1…G-6, starting with the iOS toolchain | `COMPUTE_ARCHITECTURE.md` |

## 3. Next steps, in order

1. **S1-02 (owner, due 12-10):** workshop electronics inventory into `HARDWARE_SPECIFICATION.md` §1.2–1.3. Remind the owner.
2. **S1-01 (owner with agent guidance, due 12-11):** Xcode + iOS platform; build and run a trivial app on the iPhone 15 Pro Max; log free disk before and after. If it cannot fit or deploy, revisit D-11 before the BOM.
3. **S1-03 (agent, due 12-15):** initial BOM for the wearable unit + purchase approval request in `BILL_OF_MATERIALS.md` §1–2. Depends on 1 and 2.
4. Stage 1 documents still to write (agent): competitor research gaps (S1-06), desk-based user problem definition (S1-07).
5. AP-F may continue only after 1–3 are moving.

## 4. Waiting on the owner

- Stage 0: environment check + unit tests run inside the MacBook `.venv`; decisions D-01, D-04, D-06, D-07, D-08 (due 12-10/11).
- Stage 1: D-02 (who may test; highest-risk open decision), D-03 (caption display), BOM approval (12-16), order (12-18).

## 5. Known issues and traps

- iOS SDK and device-deployment tool are **not installed** on the MacBook (Session 17).
- MacBook free disk ≈ 22 GB (Session 16). Recheck before any large download; Xcode may need 10–20 GB [EST].
- Commits made by Codex carry the owner's Git identity; use the `Agent:` line and log headings to tell agents apart.
- Container test runs prove code correctness only; performance numbers must come from the MacBook or iPhone.
- A local branch `backup/session5-schedule-plan` exists only in a Claude cloud container (superseded plan). Ignore it; it is not on the remote.

## 6. Do not redo

- AP-A, AP-B, AP-D, AP-E: complete and approved. Change them only through the change record.
- Storage reassessment (CR-006) and the 30 GB question: settled.

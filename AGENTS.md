# Instructions for AI coding agents (Claude Code and Codex)

This repository is worked on by **two AI agents in turn**: Claude Code and OpenAI Codex. Only one works at a time (owner decision, 2026-12-08: "keep it one at a time for now"; working in parallel may be revisited at the start of Stage 2, 18 Dec, and needs the owner's say-so). When one stops (usage limit, end of session), the other takes over from the repository alone. Neither remembers the other's session. **Everything the next agent needs must be in Git.**

Owner: the repository owner (human). "Owner" in any document means them, never an agent. In task tables, an owner column saying "Claude" means "an AI agent": either agent may do the task.

## 1. Governing documents (read in this order)

| File | What it is |
|---|---|
| `MONIQ/docs/HANDOFF.md` | **Current state: read first, rewrite last** |
| `MONIQ/governance/MONIQ-V1-MASTER-DIRECTIVE-2026-12-08.md` | Owner directive: role, 90-day schedule, budget, rules |
| `MONIQ/governance/MONIQ-V1-ARCHITECTURE-PRESERVATION-DIRECTIVE-2026-12-08.md` | Owner directive: preserve capability, engineer around constraints |
| `MONIQ/docs/MASTER_PROJECT_PLAN.md` | Scope, schedule, budget rules, open decisions (§7), standing owner conditions (§9) |
| `MONIQ/docs/MILESTONE_REGISTER.md` | Single source of status and tasks |
| `MONIQ/docs/DEVELOPMENT_LOG.md` | One entry per session, newest first |
| `MONIQ/governance/MONIQ-V1-CHANGE-RECORD.md` | Changes to approved requirements/decisions |

## 2. Session start (every time, before any change)

1. `git fetch origin && git status`. Work on the branch named in `HANDOFF.md`. Pull it (`git pull --ff-only`); if that fails, stop and report.
2. Read `HANDOFF.md`, then the newest 2–3 entries of `DEVELOPMENT_LOG.md`, then the current-stage rows of `MILESTONE_REGISTER.md`.
3. Re-run the checks (§5). If they do not match what `HANDOFF.md` claims, record the discrepancy in the log before doing anything else. **Do not trust the previous agent's claims without re-running them.**
4. Tell the owner: current stage, deadline, what the last session left, and what you will do now.

## 3. While working

- **Commit and push small and often** (at least every ~30–60 minutes of work, and after every passing test run). An agent can be cut off without warning; unpushed work is lost work.
- Unfinished work may be pushed as a commit starting `wip:`; describe it in `HANDOFF.md`.
- Commit messages and log entries name the agent: log heading `Session N (Claude)` or `Session N (Codex)`; commit body line `Agent: Claude` / `Agent: Codex`.
- Never force-push, rebase or amend commits that are already pushed. If a push is rejected: `git fetch`, merge, re-run checks, push.
- Do not edit the two governance directive files. Record changes to approved items through `MONIQ-V1-CHANGE-RECORD.md`.

## 4. Session end (or as soon as a usage limit is near)

1. Run the checks (§5).
2. Add a `DEVELOPMENT_LOG.md` entry: what was done, files changed, test results **with where they ran** (cloud container vs the owner's MacBook vs iPhone), schedule status.
3. Update task/milestone status in `MILESTONE_REGISTER.md`, only with evidence.
4. **Rewrite `MONIQ/docs/HANDOFF.md`** (keep its headings): state, last commit, in-progress work, exact next step, blockers, things not to redo.
5. Commit, push, and confirm `git status` is clean and the branch matches the remote.

## 5. Checks

```bash
python3 -m unittest discover -s tests -p "test_moniq_*.py" -t .
python3 tools/moniq_trace_check.py
```

The full Second Sight suite (`python -m unittest discover`) needs the pinned Second Sight environment; do not install it into the MONIQ environment (below).

## 6. Non-negotiable rules (from the owner directives)

1. No milestone or task marked complete without evidence that is linked from the register.
2. No invented results, measurements or user feedback. Estimates are tagged [EST]; measured values cite the run.
3. No purchase or order without the owner's explicit approval.
4. No human testing, recruitment or collection of identifiable participant data (decision D-02 is open; restriction of 2026-12-07 is in force).
5. Approvals: an entry saying the owner approved something must quote or point to the owner's own words. An agent never approves on the owner's behalf.
6. Development-machine limits (8 GB M2 MacBook) are not product limits. Do not lower accuracy or capability targets to meet the schedule; report the conflict.
7. Not a medical, safety or clinically validated device; no such wording anywhere.
8. No audio, recordings, model weights or personal data in Git (`.gitignore`). Data and models live outside the repository.
9. MONIQ code uses only MONIQ dependencies. Do not install Second Sight's `requirements.txt` (PyTorch, Ultralytics, OpenCV) into the MONIQ environment.
10. Stop and ask the owner at approval gates. Do not move into the next work package silently.
11. Write documents in British English, plainly; keep one source of truth (link, don't duplicate).

## 7. Where code goes

`tools/moniq_*.py` for CLI tools; `moniq_*` packages when stable code needs them; experiments in `experiments/moniq/<date>-<name>/` with a README (question, method, result). Tests in `tests/test_moniq_*.py`. See `MONIQ/docs/SOFTWARE_SPECIFICATION.md` §1.

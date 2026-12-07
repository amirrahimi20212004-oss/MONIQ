# MONIQ migration: readiness checklist and log

| Item | Value |
|---|---|
| Date | 2026-12-07 |
| Status | Migration branch prepared and verified; **not merged**. Finalisation (merge, default branch, repository name) is a separate owner action |
| Branch | `moniq/migration` from `2131a92` |

## 1. Readiness checklist

| # | Item | Evidence | Result |
|---|---|---|---|
| A1 | Write access to the repository | GitHub API: `permissions.push` and `admin` true; repository private; default branch `main` | Met |
| A2 | Every branch inventoried, ancestry known | 12 remote heads; all lines fork from `main` @ `6e68f36`; chains recorded in `SECOND-SIGHT-COMPONENT-MAP.md` §2 | Met |
| A3 | No unrecorded uncommitted work | No stashes. Untracked files: `docs/IVP-SPATIAL-001-INDEPENDENT-AUDIT.md` (byte-identical to the copy on `ivp-spatial-002-docs`, SHA-256 `95be4292…14b824b76`, so already preserved); `docs/IVP-001-PHASE-1-REPORT.md` and the Phase 0.9 consolidated reconciliation register (both held back by explicit owner instructions; reported, not committed) | Met (two items reported as at risk) |
| A4 | Base branch chosen without merges | `2131a92` = `main` + MONIQ research only, linear (`git merge-base --is-ancestor 6e68f36 2131a92`) | Met |
| B1 | Roadmap of record recovered | Strategic Reassessment 2.0 §10, refined by Phase 0.5 §10.1 | Met |
| B2 | Current position determined | Phase 0 not exited; no engineering phase active (`MONIQ/governance/MONIQ-REPOSITORY-TAKEOVER-RECORD.md` §3) | Met |
| B3 | Conflicts recorded | 2.0 §3.1 and the integration architecture vs the 2026-12-07 instruction; Lean roadmap vs Phase 0.5; missing Phase 0.8 D1–D5 text | Met |
| **B4** | *Added with evidence:* roadmap documents preserved in Git | The roadmap of record and ten related documents existed only in temporary storage; the scratchpad README requires publication | Met by commit "archive the local-only MONIQ roadmap…" (hashes verified) |
| C1 | Reproducible test environment | Python 3.13.18 + `requirements.txt` + `requirements-lab.txt` (hash-verified) + pytest | Met |
| C2 | Baselines recorded on every code line | Component map §4 | Met |
| **C3** | *Added with evidence:* the manifest test must check the same thing whatever user runs it | `tests/test_lab_infra.py:31` used `os.access(W_OK)`, always true for root | Met by the test commit (§3) |
| D1 | Scope limited to identity and organisation | Owner: "without superficial mass renaming"; 2.0 §3.1–3.2: build order and no speculative interfaces | Met |
| D2 | No participant-facing or external action | No recruitment, contact, deployment or external research performed | Met |

## 2. Commits on `moniq/migration`

1. Archive the local-only roadmap and Phase 0 planning documents (`MONIQ/research/scratchpad/roadmap-archive/`).
2. Governance record, component map and this log (`MONIQ/governance/`, `MONIQ/migration/`).
3. Repository identity: MONIQ `README.md`; the Second Sight README moved to `docs/second-sight/` with history; dev-container display name.
4. Test robustness: the manifest read-only check uses the file mode.
5. Retire the three unreferenced legacy backup scripts.

## 3. Verification

Recorded in §4 after the final test run.

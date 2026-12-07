# MONIQ migration: readiness checklist and log

| Item | Value |
|---|---|
| Date | 2026-12-07 |
| Status | Migration branch verified. On 2026-12-07 the owner authorised a fast-forward merge into `main` and renaming the repository to `MONIQ`, keeping `main` as the default branch. This file does not record whether the merge happened; check with `git merge-base --is-ancestor <commit> origin/main` |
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

| Commit | Change |
|---|---|
| `0f1d81d` | Archive the 11 local-only roadmap and Phase 0 planning documents (`MONIQ/research/scratchpad/roadmap-archive/`), byte-identical, with SHA-256 provenance |
| `6535856` | Governance record, component map and this log (`MONIQ/governance/`, `MONIQ/migration/`) |
| `4437218` | Pure rename: `README.md` → `docs/second-sight/README-SECOND-SIGHT-V0.3.md` (history follows) |
| `12bfe01` | New MONIQ `README.md`; dev-container display name |
| `21a3fe7` | `tests/test_lab_infra.py`: read-only check by mode bits (checklist C3) |
| `3b2aec9` | Retire three unreferenced legacy backup scripts (restorable from `6e68f36`) |
| this commit | Verification results below |

## 3. Verification (2026-12-07)

Run on a fresh clone of `moniq/migration` @ `3b2aec9`, Python 3.13.18, pinned `requirements.txt` + `requirements-lab.txt` + pytest, as root.

| Check | Result |
|---|---|
| Full suite (`python -m pytest -q`) | **368 passed, 0 failed**, 4 skipped, 4 xfailed, 6018 subtests passed (11.25 s). `main` baseline: 367 passed, 1 failed (the root-only manifest check) |
| Skips (unchanged from `main`) | `test_diagnostics.py:188` and `test_lab_cache.py:65` need local `yolo11n.pt` and `camera1.jpg`; `test_lab_coco.py:72` needs COCO annotations and model; `test_lab_scientific.py:100` needs local Phase 0 cache-check runs. **Not run; not counted as passes** |
| Runtime compiles | `python -m py_compile second_sight.py second_sight_v03.py`: OK |
| C3 diagnosis | With `CAP_DAC_OVERRIDE` and `CAP_DAC_READ_SEARCH` dropped (`setpriv`), the **unchanged** `main` test also passes (16/16), confirming a root-capability artefact, not a code defect. The adapted test passes both ways and fails when `RunDirectory` skips its `chmod` (mutation killed) |
| Archive integrity | `sha256sum -c` against the archive README: 11/11 OK |
| Scope | Against `main` @ `6e68f36`, the only changed or removed `main` files are `README.md` (renamed), `.devcontainer/devcontainer.json` (one line), `tests/test_lab_infra.py` and the three retired backups. Every other `main` file is byte-identical |
| Not verified | The live macOS runtime (camera, `say`, `afplay`): no macOS or camera in this environment. Not affected by this migration: no runtime file changed |

## 4. Remaining migration actions (owner)

1. Review `moniq/migration` and decide whether to merge it into `main`.
2. After merge, decide whether to rename the GitHub repository (for example to `MONIQ`) and set its description and topics. GitHub redirects the old name, but local clones and the dev-container docs should be updated.
3. Decide on the two untracked documents held back by explicit instruction (`docs/IVP-001-PHASE-1-REPORT.md`; the Phase 0.9 consolidated reconciliation register). They exist only in temporary storage.
4. Commission the independent reviews that the spatial and learning branches require before any MONIQ use.
5. Take the outstanding Phase 0 decisions (2.0 §12) before any phase transition.

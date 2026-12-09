# MONIQ — Agent handoff

**Rewritten by the outgoing agent at the end of every session** (`AGENTS.md` §4). Keep the headings. This file holds *current state only*; history belongs in `DEVELOPMENT_LOG.md`.

| Item | Value |
|---|---|
| Updated | 2026-12-09 |
| Written by | Codex (Session 21) |
| Branch | `claude/brave-galileo-6dguw0` (shared by both agents, one at a time). `main` receives it by pull request at stage exits. |
| Starting revision | `e3e8eba39c62be1c5c536fcf88e08a061631b708` |
| Last merge to `main` | 2026-12-08 via [PR #1](https://github.com/amirrahimi20212004-oss/MONIQ/pull/1) (merge commit `472a4ca`). |
| Working tree | Deployment preflight committed directly to the shared branch from a verified snapshot. |

## 1. Where the project is

- Stage 0 is active and due 10 December. MacBook mic playback is reported clear. Scripted setup evidence, workshop inventory and owner decisions remain open.
- AP-B, AP-D and AP-E are complete and approved. AP-C is partial under D-11 option A. Stage 1 is due 17 December.
- MacBook pilots compared Zipformer INT8 and Whisper tiny.en on the same generated audio. Held-out trials and iPhone caption delay remain open. Spend £0.

## 2. In progress (unfinished)

| Task | State | Where |
|---|---|---|
| S1-01 | Blocked at Mac setup. The unsigned one-screen target and run guide are ready. iOS build and physical launch are unverified. | [Deployment check](../../experiments/moniq/2026-12-09-ios-deployment/README.md) |
| S1-02 | Owner workshop inventory outstanding. | HARDWARE_SPECIFICATION.md §§1.2–1.3 |
| AP-C / CP-3 | G-1 phone inventory met. G-4 partial from owner USB-C mic check. Remaining feasibility evidence pending. | COMPUTE_ARCHITECTURE.md |
| AP-F | Two model pilots on generated audio. Continue after S1-01 through S1-03 are moving. | experiments/moniq |

## 3. Next steps, in order

1. Owner checks available updates for the M2 Mac or identifies another available compatible Mac. Check free disk before choosing Xcode and the iOS platform. Then sign and launch the [deployment check](../../experiments/moniq/2026-12-09-ios-deployment/README.md) on the actual iPhone.
2. In parallel, owner records workshop electronics (MCUs, haptics, power/charging, controls and test gear) for S1-02, due 10 December.
3. Prepare the initial BOM and purchase approval request after S1-01 and S1-02. Continue remaining Stage 1 desk research under the existing restrictions.

## 4. Waiting on the owner

- Choice of compatible Mac for S1-01, free disk before/after installation, and launch confirmation. No signing credentials or serials needed in the log.
- Workshop inventory and remaining Stage 0 setup evidence and decisions. D-02 and D-03 remain open. Ordering requires explicit approval.

## 5. Known issues and traps

- On 9 December macOS was 15.0.1 with about 20 GB free. Command Line Tools were selected and had no iPhone SDK. Choose a compatible full Xcode and reassess remaining disk for Stage 2.
- Swift source parsed and project plist lint passed. Host type checking hit a Command Line Tools module conflict. The iOS project still needs real build, signing and launch.
- AP-F results on generated audio are pilot evidence. Keep the held-out performance and iPhone measurements separate.

## 6. Do not redo

- AP-A, AP-B, AP-D and AP-E are approved. Apply change control for any requirement changes.
- Existing MacBook model comparison and owner USB-C mic check are recorded. The next phone evidence is a physical app launch.

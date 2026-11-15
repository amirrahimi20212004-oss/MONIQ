# SS-PERCEPTION-002 P2-B single-observer exploratory pilot: evidence

Protocol: `docs/SS-PERCEPTION-002-P2B-PILOT.md` (amendment P2-B.3). Exploratory, single observer, not the formal P2-B study.

| Path | Contents |
|---|---|
| `locks/P0.json`, `locks/P0_protocol_bundle.json` | P0: SHA-256 of the protocol, observer guide, scorer, synthetic world, tool and tests at the protocol commit, recorded **before any image was downloaded** |
| `selection/` | Stage 1: manifest (ids, file names, SHA-256, S3 ETags, licences, frozen Phase-1 presentation order), practice manifest, checksums and provenance. **No images**: COCO images are never committed or redistributed |

| `registry/observer.json` | The single pseudonymous observer, `P2B-R8VKM3`, role O. No personal identity |
| `locks/P-sel.json` | P-sel: SHA-256 of `selection/manifest.json` and `registry/observer.json`, verified as a chain after P0 |
| `workspace/P2B-pilot-workspace.zip` | The observer's offline Part-1 workspace: P0-locked tool and guide, study and practice manifests, checksums, START-HERE, `get-photos.command` (fetches from COCO and verifies). **No photos** |
| `workspace/workspace_check.json` | Browser check of the shipped tool on synthetic photos, 22 checks |

Locks still to come, each needing separate approval:
- P1: Phase-1 lock (starts the 48-hour gap);
- P-inf, P2, P3.

"""Second Sight continuous self-improving perception engine (SS-LEARNING-001).

A governed human-in-the-loop active-learning system. It never touches the
runtime: `second_sight.py` and `second_sight_core` do not import it, and it
has no deployment path. A model reaches the runtime only through a separate,
approved runtime proposal.

Invariants (enforced in code and pinned by tests):
- A model never verifies its own predictions; only registered humans verify.
- Label authority never increases without a human action.
- Pseudo-labels are never used for calibration, validation or sealed evaluation.
- Sealed evaluation data is read only for an approved decision, once, through
  `second_sight_lab.splits.AccessLog`.
- Protected research data (P2-B pilot, P2-TEST, X4 holdout, COCO val2017 and
  test2017, LVIS val) is refused at ingest.
- Promotion, rollback and threshold changes need a human approval record.

See docs/SS-LEARNING-001.md.
"""

ENGINE_VERSION = "0.1.0"
SCHEMA_VERSION = 1

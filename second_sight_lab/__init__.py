"""SS-003 evaluation laboratory (Phase 0).

Scores detector, tracker and V0.3 temporal-memory behaviour against ground
truth. Nothing here is imported by the Second Sight runtime, and nothing here
changes perception, tracking, memory or audio behaviour.

Result categories are kept apart on purpose:

- detector quality      (boxes and classes, per image)
- tracking quality      (identity over a sequence)
- temporal memory       (V0.3 lifecycle events against ground-truth visibility)
- real-world validity   (only from approved, annotated real recordings)

Synthetic and hand-constructed data are engineering tests. They never count
as evidence of real-world accuracy.
"""

LAB_VERSION = "0.1.0"

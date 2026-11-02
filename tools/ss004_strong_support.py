"""SS-004 E1 post-hoc analysis: how much strong evidence stood behind each announcement?

For every announcement in an ss004-e1 run, counts the tracker outputs of the
same ID and the announced label that scored > 0.55, up to and including the
announcement frame. Reads an existing run only; descriptive, selects nothing.

  python tools/ss004_strong_support.py lab_results/<ss004-e1 run>
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    args = parser.parse_args()
    announcements = json.loads((args.run / "announcements.json").read_text())
    out = {}
    for rec, by_config in announcements.items():
        for cfg, items in by_config.items():
            frames = json.loads((args.run / f"frames_{rec}_{cfg}.json").read_text())["frames"]
            counts = Counter()
            for a in items:
                tid = a.get("tracker_id")
                if tid is None:
                    counts["untracked"] += 1
                    continue
                n = sum(1 for log in frames[: a["frame"] + 1] for o in log["outputs"]
                        if o[0] == tid and o[1] == a["label"] and o[2] > 0.55)
                counts[str(min(n, 3)) if n < 3 else "3+"] += 1
            out[f"{rec}/{cfg}"] = dict(sorted(counts.items()))
    print(json.dumps({"run": args.run.name, "strong_same_label_outputs_before_announcement": out}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

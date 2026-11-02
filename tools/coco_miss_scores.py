"""Phase 1 supplementary analysis: how far below the live threshold were missed objects?

For each household class, every non-crowd object missed at the live setting
gets the best score of a same-class cached detection overlapping it at
IoU >= 0.5 (or none). Reads an existing coco-evaluate run and its caches;
does not re-run inference. Descriptive only: it must not be used to pick a
threshold on COCO val2017 (see docs/SS-003-phase1.md).

  python tools/coco_miss_scores.py lab_results/<coco-evaluate run>
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from second_sight_lab import coco, phase1  # noqa: E402
from second_sight_lab.detcache import load_cache  # noqa: E402
from second_sight_lab.detection import TP, match_frame  # noqa: E402
from second_sight_lab.schema import iou  # noqa: E402

BINS = (0.0, 0.1, 0.25, 0.4, 0.55)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("evaluate_run", type=Path)
    args = parser.parse_args()
    manifest = json.loads((args.evaluate_run / "manifest.json").read_text())
    infer_run = args.evaluate_run.parent / manifest["config"]["infer_run"]
    inference = json.loads((infer_run / "inference.json").read_text())
    rows, live = load_cache(Path(inference["cache"]["path"])), load_cache(Path(inference["live"]["path"]))
    gt = phase1._gt(coco.DATA_DIR)
    image_ids, _ = phase1._images(gt, None)
    mapping = inference["class_map"]["model_index_to_coco_id"]
    names = {i: gt.loadCats(cid)[0]["name"] for i, cid in enumerate(mapping)}
    out = {c: {"missed": 0, "no_same_class_box": 0, **{f"{a}-{b}": 0 for a, b in zip(BINS[:-1], BINS[1:])},
               "above_0.55_but_capped": 0} for c in coco.HOUSEHOLD}
    for image_id, full, lv in zip(image_ids, rows, live):
        frame = coco.lab_frames(gt, [lv], [image_id], names)[0]
        matched = {m.gt_index for m in match_frame(frame, 0.5) if m.outcome == TP}
        for k, g in enumerate(frame.ground_truth):
            if g.ignore or g.label not in out or k in matched:
                continue
            o = out[g.label]
            o["missed"] += 1
            scores = [float(r[4]) for r in full if names[int(r[5])] == g.label
                      and iou(tuple(map(float, r[:4])), g.box) >= 0.5]
            if not scores:
                o["no_same_class_box"] += 1
                continue
            best = max(scores)
            if best > 0.55:
                o["above_0.55_but_capped"] += 1
                continue
            for a, b in zip(BINS[:-1], BINS[1:]):
                if a < best <= b:
                    o[f"{a}-{b}"] += 1
    print(json.dumps({"evaluate_run": manifest["run_id"], "bins": out}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

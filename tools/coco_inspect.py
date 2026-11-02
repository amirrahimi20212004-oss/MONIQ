"""Draw Phase 1 failure examples for visual review (SS-003 Phase 1).

Reads failure_examples.json from a coco-evaluate run and the live-setting
detections from its infer run, and writes annotated crops to
~/Second-Sight-data/coco/derived/inspection/<run_id>/ (outside Git; COCO
images are not redistributed). Green: the ground-truth object in question.
Red: live-setting detections (conf > 0.55) with class and score.

  python tools/coco_inspect.py lab_results/<coco-evaluate run> --class "cell phone" --cause miss_not_recognised -n 6
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from second_sight_lab import coco  # noqa: E402
from second_sight_lab.detcache import load_cache  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("evaluate_run", type=Path)
    parser.add_argument("--class", dest="label", required=True)
    parser.add_argument("--cause", required=True, help="e.g. miss_not_recognised, fp_background")
    parser.add_argument("-n", type=int, default=6)
    args = parser.parse_args()

    examples = json.loads((args.evaluate_run / "failure_examples.json").read_text())[args.label][args.cause][: args.n]
    manifest = json.loads((args.evaluate_run / "manifest.json").read_text())
    infer_run = next(args.evaluate_run.parent.glob(f"{manifest['config']['infer_run']}"))
    inference = json.loads((infer_run / "inference.json").read_text())
    live = load_cache(Path(inference["live"]["path"]))
    gt = json.loads((coco.DATA_DIR / "raw" / "annotations" / "instances_val2017.json").read_text())
    ids = sorted(im["id"] for im in gt["images"])
    files = {im["id"]: im["file_name"] for im in gt["images"]}
    names = {i: c["name"] for i, c in enumerate(sorted(gt["categories"], key=lambda c: c["id"]))}
    out_dir = coco.DATA_DIR / "derived" / "inspection" / manifest["run_id"]
    out_dir.mkdir(parents=True, exist_ok=True)
    tiles = []
    for ex in examples:
        image = cv2.imread(str(coco.DATA_DIR / "raw" / "val2017" / files[ex["image_id"]]))
        x1, y1, x2, y2 = map(int, ex["box"])
        colour = (0, 200, 0) if args.cause.startswith("miss") else (0, 0, 255)
        cv2.rectangle(image, (x1, y1), (x2, y2), colour, 3)
        for r in live[ids.index(ex["image_id"])]:
            a, b, c, d = map(int, r[:4])
            cv2.rectangle(image, (a, b), (c, d), (0, 0, 255), 1)
            cv2.putText(image, f"{names[int(r[5])]} {r[4]:.2f}", (a, max(12, b - 3)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 255), 1)
        cv2.putText(image, f"{ex['image_id']} {args.cause}", (5, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)
        tiles.append(cv2.resize(image, (480, int(480 * image.shape[0] / image.shape[1]))))
    height = max(t.shape[0] for t in tiles)
    tiles = [cv2.copyMakeBorder(t, 0, height - t.shape[0], 0, 4, cv2.BORDER_CONSTANT) for t in tiles]
    rows = [np.hstack(tiles[i:i + 3] + [np.zeros_like(tiles[0])] * (3 - len(tiles[i:i + 3])))
            for i in range(0, len(tiles), 3)]
    path = out_dir / f"{args.label.replace(' ', '_')}-{args.cause}.jpg"
    cv2.imwrite(str(path), np.vstack(rows))
    print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

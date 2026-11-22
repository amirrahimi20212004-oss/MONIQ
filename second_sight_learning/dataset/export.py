"""Export a training snapshot to a YOLO dataset directory (for the Ultralytics trainer).

Ultralytics has no per-object weights, so two approximations are recorded in
`export.json`: class balance by listing images `ceil(repeat factor)` times,
and pseudo-label weight by keeping teacher-bounded images with probability
`pseudo_weight` (deterministic per seed). Images are symlinked, never copied
into Git; the export lives under the engine home.
"""

from __future__ import annotations

import hashlib
import math
import os
from pathlib import Path

from ..util import atomic_write_json, atomic_write_text


def export_yolo(manifest: dict, out_dir: Path, seed: int) -> dict:
    out_dir = Path(out_dir)
    (out_dir / "images").mkdir(parents=True, exist_ok=True)
    (out_dir / "labels").mkdir(parents=True, exist_ok=True)
    names = sorted({o["label"] for it in manifest["items"] for o in it["objects"]})
    index = {n: i for i, n in enumerate(names)}
    lines, kept, dropped = [], 0, 0
    pseudo_weight = manifest["policy"]["pseudo_weight"]
    for it in manifest["items"]:
        if it["tier"] == "teacher_bounded":
            draw = int(hashlib.sha256(f"{seed}:{it['item_id']}".encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
            if draw >= pseudo_weight:
                dropped += 1
                continue
        src = Path(it["path"])
        dst = out_dir / "images" / f"{it['item_id']}{src.suffix.lower()}"
        if not dst.exists():
            os.symlink(src, dst)
        w, h = it["width"], it["height"]
        rows = []
        for o in it["objects"]:
            x1, y1, x2, y2 = o["box"]
            rows.append(f"{index[o['label']]} {(x1 + x2) / 2 / w:.6f} {(y1 + y2) / 2 / h:.6f} "
                        f"{(x2 - x1) / w:.6f} {(y2 - y1) / h:.6f}")
        atomic_write_text(out_dir / "labels" / f"{it['item_id']}.txt", "\n".join(rows) + ("\n" if rows else ""))
        repeat = max([manifest["repeat_factors"].get(o["label"], 1.0) for o in it["objects"]] or [1.0])
        lines.extend([str(dst)] * int(math.ceil(repeat)))
        kept += 1
    atomic_write_text(out_dir / "train.txt", "\n".join(lines) + "\n")
    yaml_text = "path: {}\ntrain: train.txt\nval: train.txt\nnames:\n{}".format(
        out_dir, "".join(f"  {i}: {n!r}\n" for i, n in enumerate(names)))
    atomic_write_text(out_dir / "data.yaml", yaml_text)
    info = {"snapshot_id": manifest["snapshot_id"], "names": names, "images": kept, "list_entries": len(lines),
            "teacher_bounded_dropped_by_weight": dropped,
            "approximations": ["class balance by image repetition", "pseudo weight by deterministic image subsampling"]}
    atomic_write_json(out_dir / "export.json", info)
    return info

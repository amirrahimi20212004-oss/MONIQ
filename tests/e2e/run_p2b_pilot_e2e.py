"""Run the P2-B pilot tool browser test on synthetic fixtures (requires .venv-x4 for OpenCV, node + playwright).

Usage: .venv-x4/bin/python tests/e2e/run_p2b_pilot_e2e.py <empty scratch dir>
"""
import hashlib, json, subprocess, sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from second_sight_lab import p2b, p2b_pilot as pl  # noqa: E402

OBS = {"schema": pl.SCHEMAS["observer"], "observer": {"participant_id": "P2B-H4RT7Q", "role": "O"}}
ROOT = Path(__file__).resolve().parents[2]
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(0)
images, man = [], {"schema": pl.SCHEMAS["manifest"], "images": [], "slots": []}
for k in (1, 2):
    img = np.full((480, 640, 3), 235, np.uint8)
    for _ in range(4):
        x, y = rng.integers(20, 500), rng.integers(20, 360)
        cv2.rectangle(img, (int(x), int(y)), (int(x) + 90, int(y) + 70), tuple(int(v) for v in rng.integers(0, 200, 3)), -1)
    name = f"{900000 + k:012d}.jpg"
    cv2.imwrite(str(out / name), img)
    man["images"].append({"image_id": 900000 + k, "file_name": name, "width": 640, "height": 480, "part": "study",
                          "sha256": hashlib.sha256((out / name).read_bytes()).hexdigest()})
    images.append(name)
man["slots"] = [{"slot": 1, "image_id": 900001}, {"slot": 2, "image_id": 900002}, {"slot": 3, "image_id": 900001}]   # slot 3: hidden repeat
(out / "tamper").mkdir(exist_ok=True)
cv2.imwrite(str(out / "tamper" / images[1]), np.zeros((480, 640, 3), np.uint8))
(out / "manifest.json").write_text(json.dumps(man))
phase1 = [{"width": 640, "scene": "indoor", "objects": [
              {"box": [40, 50, 160, 140], "kind": "coco", "value": "cup", "flags": []},
              {"box": [300, 200, 420, 330], "kind": "household", "value": "keys", "flags": ["occluded", "ambiguous"]}]},
          {"width": 640, "scene": "mixed", "objects": [{"box": [100, 100, 220, 260], "kind": "other", "value": "lamp", "flags": ["truncated"]}]},
          {"width": 640, "scene": "indoor", "objects": [{"box": [42, 52, 158, 141], "kind": "unknown", "value": "", "flags": []}]}]
items = [{"review_id": "r000000000001", "image_id": 900001, "box": [10, 10, 200, 150]},
         {"review_id": "r000000000002", "image_id": 900001, "box": [400, 20, 600, 120]},
         {"review_id": "r000000000003", "image_id": 900002, "box": [50, 300, 300, 470]},
         {"review_id": "r000000000004", "image_id": 900002, "box": [380, 60, 520, 200]}]
review = {"schema": pl.SCHEMAS["review"], "not_before": "2020-01-01T00:00:00Z", "items": items}
(out / "review.json").write_text(json.dumps(review))
(out / "review_future.json").write_text(json.dumps({**review, "not_before": "2999-01-01T00:00:00Z"}))
(out / "review_with_model.json").write_text(json.dumps({**review, "items": [{**items[0], "arm": "C2", "score": 0.91}] + items[1:]}))
phase2 = [{"category": "part", "key": "3", "width": 640},
          {"category": "missed_object", "drawBox": [420, 30, 580, 110], "width": 640},
          {"category": "missed_object", "width": 640},                       # no box drawn: the region's box is used
          {"category": "background_stuff", "width": 640}]
(out / "fixtures.json").write_text(json.dumps({"images": images, "tampered": "tamper/" + images[1], "phase1": phase1, "phase2": phase2}))
subprocess.run(["node", str(ROOT / "tests" / "e2e" / "p2b_pilot_e2e.js"), str(ROOT / "tools" / "p2b_pilot_annotator.html"), str(out)],
               check=True, cwd=str(out))
rep = json.loads((out / "browser_report.json").read_text())
d1, d1r, d2 = (json.loads((out / f).read_text()) for f in ("out_part1.json", "out_part1_restored.json", "out_part2.json"))
v1 = pl.validate_export(json.dumps(d1), "phase1", manifest=man, observer=OBS)
v2 = pl.validate_export(json.dumps(d2), "phase2", review=review, observer=OBS)
close = lambda a, b: max(abs(x - y) for x, y in zip(a, b)) <= 3
checks = {
    "readable_text_at_least_18px": rep["fontPx"] >= 18,
    "touch_size_buttons_at_least_40px": rep["minButtonPx"] >= 40,
    "export_refused_without_participant_id": "participant ID" in rep["pidRefusal"],
    "tampered_photo_refused": "refused" in rep["status"],
    "zoom_enlarges_photo": rep["zoomLabel"] == "Zoom 200%" and rep["zoomCanvasWidth"] >= 1200,
    "box_drawn_while_zoomed_is_accurate": close(d1["slots"][0]["objects"][0]["box"], phase1[0]["objects"][0]["box"]),
    "part1_valid_pilot_export": v1["ok"],
    "part1_has_all_slots_including_hidden_repeat": [s["slot"] for s in d1["slots"]] == [1, 2, 3] and all(s["complete"] for s in d1["slots"]),
    "part1_types_and_flags": [o["type"] for o in d1["slots"][0]["objects"]] == [{"kind": "coco", "value": "cup"}, {"kind": "household", "value": "keys"}]
                             and d1["slots"][0]["objects"][1]["flags"] == {"occluded": True, "truncated": False, "ambiguous": True, "group": False}
                             and d1["slots"][1]["objects"][0]["type"] == {"kind": "other", "value": "lamp"},
    "photo_ids_never_shown": not any(str(i) in rep["pageTextPart1"] + rep["pageTextPart2"] for i in (900001, 900002)),
    "progress_shown": "3 photos finished" in rep["posText"],
    "autosave_restored_after_reload": rep["restoreVisible"] and d1r["slots"] == d1["slots"],
    "formal_p2b_scorer_rejects_pilot_export": not p2b.validate_export(json.dumps(d1), "phase1", manifest={"schema": p2b.SCHEMAS["manifest"], "images": man["images"]})["ok"],
    "box_list_with_model_identity_refused": "refused" in rep["modelInfoRefusal"],
    "part2_refused_before_48h_opening_time": "opens on" in rep["tooEarlyRefusal"],
    "part2_valid_pilot_export": v2["ok"],
    "part2_categories": [l["category"] for l in d2["labels"]] == [p["category"] for p in phase2],
    "part2_drawn_box_close": close(d2["labels"][1]["box"], phase2[1]["drawBox"]),
    "part2_default_box_is_region_box": d2["labels"][2]["box"] == items[2]["box"],
    "part2_start_time_recorded": pl._iso(d2["started_at"]) is not None,
    "part2_no_model_fields": all(set(l) <= {"review_id", "category", "box"} for l in d2["labels"]),
    "no_network_requests": rep["requests"] == [],
    "no_page_errors": rep["errors"] == [],
    "attack_no_response": rep["attack"]["answered"] == [],
    "attack_every_started_request_blocked_by_csp": all(any(u == b[0] and b[1] == "csp" for b in rep["attack"]["blocked"])
                                                         for u in rep["attack"]["attempted_request_events"]),
}
(out / "e2e_result.json").write_text(json.dumps({"checks": checks, "validation": {"part1": v1["errors"], "part2": v2["errors"]},
                                                 "browser": {k: v for k, v in rep.items() if not k.startswith("pageText")}}, indent=1))
print(json.dumps(checks, indent=1))
sys.exit(0 if all(checks.values()) else 1)

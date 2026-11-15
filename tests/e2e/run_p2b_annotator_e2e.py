"""Run the P2-B annotator browser test on synthetic fixtures (requires .venv-x4 for OpenCV, node + playwright).

Usage: .venv-x4/bin/python tests/e2e/run_p2b_annotator_e2e.py <empty scratch dir>
"""
import hashlib, json, subprocess, sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from second_sight_lab import p2b  # noqa: E402
PARTS = {"schema": p2b.SCHEMAS["participants"], "participants": [{"participant_id": "P2B-K7M4QR", "role": "A"},
         {"participant_id": "P2B-W9T3HC", "role": "B"}, {"participant_id": "P2B-N5FD8V", "role": "J"}]}

ROOT = Path(__file__).resolve().parents[2]
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(0)
images, man = [], {"schema": p2b.SCHEMAS["manifest"], "images": []}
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
tampered = "000000900099.jpg"                      # listed under a manifest name, wrong content
(out / "tamper").mkdir(exist_ok=True)
cv2.imwrite(str(out / "tamper" / images[1]), np.zeros((480, 640, 3), np.uint8))
(out / "manifest.json").write_text(json.dumps(man))
phase1 = [{"width": 640, "height": 480, "scene": "indoor", "exhaustive": True, "objects": [
              {"box": [40, 50, 160, 140], "kind": "coco", "value": "cup", "flags": []},
              {"box": [300, 200, 420, 330], "kind": "household", "value": "keys", "flags": ["occluded", "ambiguous"]}]},
          {"width": 640, "height": 480, "scene": "mixed", "exhaustive": False, "objects": [
              {"box": [100, 100, 220, 260], "kind": "other", "value": "lamp", "flags": ["truncated"]}]}]
review = {"schema": p2b.SCHEMAS["review"], "items": [
    {"review_id": "r000000000001", "image_id": 900001, "box": [10, 10, 200, 150]},
    {"review_id": "r000000000002", "image_id": 900001, "box": [400, 20, 600, 120]},
    {"review_id": "r000000000003", "image_id": 900002, "box": [50, 300, 300, 470]}]}
(out / "review.json").write_text(json.dumps(review))
phase2 = [{"category": "part", "width": 640, "height": 480},
          {"category": "missed_object", "box": [420, 30, 580, 110], "width": 640, "height": 480},
          {"category": "background_stuff", "width": 640, "height": 480}]
(out / "fixtures.json").write_text(json.dumps({"images": images, "tampered": "tamper/" + images[1], "phase1": phase1, "phase2": phase2}))
subprocess.run(["node", str(ROOT / "tests" / "e2e" / "p2b_annotator_e2e.js"), str(ROOT / "tools" / "p2b_annotator.html"), str(out)], check=True,
               cwd=str(out))
rep = json.loads((out / "browser_report.json").read_text())
d1, d2 = json.loads((out / "out_phase1.json").read_text()), json.loads((out / "out_phase2.json").read_text())
checks = {
    "export_refused_without_participant_id": "participant ID" in rep.get("pidRefusal", ""),
    "participant_id_exported": d1.get("participant_id") == "P2B-K7M4QR" and d2.get("participant_id") == "P2B-K7M4QR",
    "no_network_requests": rep["requests"] == [],
    "no_page_errors": rep["errors"] == [],
    "attack_no_response": rep["attack"]["answered"] == [],
    "attack_every_started_request_blocked_by_csp": all(any(u == b[0] and b[1] == "csp" for b in rep["attack"]["blocked"])
                                                         for u in rep["attack"]["attempted_request_events"]),
    "tampered_image_rejected": "rejected" in rep["status"],
    "phase1_valid": p2b.validate_export(json.dumps(d1), "phase1", manifest=man, participants=PARTS)["ok"],
    "phase1_objects": [len(im["objects"]) for im in d1["images"]] == [2, 1],
    "phase1_types": [o["type"] for o in d1["images"][0]["objects"]] == [{"kind": "coco", "value": "cup"}, {"kind": "household", "value": "keys"}],
    "phase1_flags": d1["images"][0]["objects"][1]["flags"] == {"occluded": True, "truncated": False, "ambiguous": True, "group": False},
    "phase1_box_close": max(abs(a - b) for a, b in zip(d1["images"][0]["objects"][0]["box"], phase1[0]["objects"][0]["box"])) <= 3,
    "phase1_scene_exhaustive": [(im["scene"], im["exhaustive"]) for im in d1["images"]] == [("indoor", True), ("mixed", False)],
    "phase2_valid": p2b.validate_export(json.dumps(d2), "phase2", review=review, participants=PARTS)["ok"],
    "phase2_categories": [l["category"] for l in d2["labels"]] == ["part", "missed_object", "background_stuff"],
    "phase2_missed_box_close": max(abs(a - b) for a, b in zip(d2["labels"][1]["box"], phase2[1]["box"])) <= 3,
    "phase2_no_model_fields": all(set(l) <= {"review_id", "category", "box"} for l in d2["labels"]),
}
(out / "e2e_result.json").write_text(json.dumps({"checks": checks, "browser": rep}, indent=1))
print(json.dumps(checks, indent=1))
sys.exit(0 if all(checks.values()) else 1)

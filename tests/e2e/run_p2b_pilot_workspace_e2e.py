"""Phase-1 workspace check for the P2-B pilot on SYNTHETIC photos (requires .venv-x4 for OpenCV, node + playwright).

Builds a synthetic workspace with the real structure (5 practice, 80 study, 88 slots from the frozen
p2b_pilot.phase1_slots rule) around the SHIPPED tool copy, then runs the browser check.
Usage: .venv-x4/bin/python tests/e2e/run_p2b_pilot_workspace_e2e.py <shipped workspace dir> <empty scratch dir>
"""
import hashlib, json, shutil, subprocess, sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from second_sight_lab import p2b_pilot as pl  # noqa: E402

shipped, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
registry = json.loads((ROOT / "research_evidence/ss-perception-002-p2b-pilot/registry/observer.json").read_text())
pid = registry["observer"]["participant_id"]
colour = lambda k: (40 + 2 * k, 255 - 2 * k, 128)                         # RGB per synthetic photo, unique for k < 100
ids = list(range(910001, 910086))                                          # synthetic ids, not COCO ids
W, H = 640, 480
images = []
for k, i in enumerate(ids):
    part = "practice" if k < 5 else "study"
    img = np.zeros((H, W, 3), np.uint8); img[:] = colour(k)[::-1]           # OpenCV is BGR
    (out / part / "photos").mkdir(parents=True, exist_ok=True)
    name = f"{i:012d}.jpg"
    cv2.imwrite(str(out / part / "photos" / name), img, [cv2.IMWRITE_JPEG_QUALITY, 100])
    images.append({"image_id": i, "file_name": name, "width": W, "height": H, "part": part,
                   "sha256": hashlib.sha256((out / part / "photos" / name).read_bytes()).hexdigest()})
study = [im for im in images if im["part"] == "study"]
man = {"schema": pl.SCHEMAS["manifest"], "images": images, "slots": pl.phase1_slots([im["image_id"] for im in study])}
prac = {"schema": pl.SCHEMAS["manifest"], "images": images[:5], "slots": [{"slot": k + 1, "image_id": im["image_id"]} for k, im in enumerate(images[:5])]}
(out / "study" / "manifest.json").write_text(json.dumps(man)); (out / "practice" / "practice-manifest.json").write_text(json.dumps(prac))
(out / "tamper").mkdir(exist_ok=True)
cv2.imwrite(str(out / "tamper" / study[0]["file_name"]), np.zeros((H, W, 3), np.uint8))
(out / "annotator").mkdir(exist_ok=True)
shutil.copy2(shipped / "annotator" / "p2b_pilot_annotator.html", out / "annotator" / "p2b_pilot_annotator.html")
(out / "fixtures.json").write_text(json.dumps({"pid": pid, "practice": [im["file_name"] for im in images[:5]],
                                                "study": [im["file_name"] for im in study], "slots": len(man["slots"]), "width": W}))
subprocess.run(["node", str(ROOT / "tests/e2e/p2b_pilot_workspace_e2e.js"), str(out / "annotator/p2b_pilot_annotator.html"), str(out)],
               check=True, cwd=str(out))
rep = json.loads((out / "browser_report.json").read_text())
restored = json.loads((out / "out_restored.json").read_text())
expected = [colour(ids.index(s["image_id"])) for s in man["slots"]]
order_ok = all(max(abs(a - b) for a, b in zip(got, want)) <= 3 for got, want in zip(rep["order"], expected))
reps = [s["slot"] for s in man["slots"] if s["slot"] != pl.primary_slots(man)[s["image_id"]]]
# Visited-but-unfinished slots carry scene "" and fail validation as a whole (frozen scorer, fail-closed). For the
# identity check, finish them in a copy and require no remaining error; identity errors must be absent either way.
v_raw = pl.validate_phase1(restored, man, registry)
finished = {**restored, "slots": [{**s, "scene": s["scene"] or "indoor"} for s in restored["slots"]]}
v_ok = [e for e in v_raw if "participant_id" in e or "$.role" in e] + pl.validate_phase1(finished, man, registry)
unfinished_rejected = any(".scene" in e for e in v_raw)
v_wrong = pl.validate_phase1({**restored, "participant_id": "P2B-W9T3HC"}, man, registry)
contents = sorted(str(p.relative_to(shipped)) for p in shipped.rglob("*") if p.is_file())
box = restored["slots"][0]["objects"][0]["box"] if restored["slots"] and restored["slots"][0]["objects"] else [0, 0, 0, 0]
checks = {
    "shipped_tool_is_p0_locked_copy": hashlib.sha256((shipped / "annotator/p2b_pilot_annotator.html").read_bytes()).hexdigest()
        == json.loads((ROOT / "research_evidence/ss-perception-002-p2b-pilot/locks/P0_protocol_bundle.json").read_text())["files"]["tools/p2b_pilot_annotator.html"],
    "registration_export_refused_without_id": "participant ID" in rep["pidRefusal"],
    "registration_export_matches_registered_observer": v_ok == [] and restored["participant_id"] == pid,
    "registration_other_id_rejected_by_scorer": any("not the registered observer" in e for e in v_wrong),
    "unfinished_photos_make_export_fail_closed": unfinished_rejected,
    "integrity_tampered_photo_refused": "80 photos checked" in rep["loadStatus"] and "1 refused" in rep["loadStatus"],
    "practice_manifest_loads_5": rep["practicePos"].startswith("Photo 1 of 5"),
    "ordering_88_slots": len(rep["order"]) == 88 and rep["lastPos"].startswith("Photo 88 of 88"),
    "ordering_every_slot_shows_manifest_photo_incl_8_repeats": order_ok and len(reps) == 8,
    "hidden_repeat_and_photo_ids_never_shown": not any(str(i) in rep["pageText"] for i in ids) and "repeat" not in rep["pageText"].lower(),
    "zoom_controls": rep["zoom"] == "Zoom 300%" and rep["zoomWidth"] >= 1800 and rep["zoomFit"] == "Zoom 100%",
    "annotation_box_accurate_at_300pct": max(abs(a - b) for a, b in zip(box, [60, 60, 180, 150])) <= 3,
    "annotation_type_flags_delete": restored["slots"][0]["objects"][0]["type"] == {"kind": "household", "value": "keys"}
        and restored["slots"][0]["objects"][0]["flags"]["occluded"] and len(restored["slots"][0]["objects"]) == 1,
    "completion_requires_scene": "where the photo was taken" in rep["noSceneRefusal"] and rep["afterDonePos"].startswith("Photo 2 of 88"),
    "autosave_recovered_after_reload": rep["restoreVisible"] and restored["slots"][0]["complete"] is True,
    "phase1_box_list_step_hidden": rep["reviewStepHiddenInPart1"],
    "phase1_part2_unusable_without_box_list": "open the box list first" in rep["part2WithoutBoxList"],
    "workspace_has_no_proposal_review_or_key_files": not any(w in c.lower() for c in contents for w in ("review", "key", "proposal", "result")),
    "workspace_has_no_photos": not any(c.endswith(".jpg") for c in contents),
    "offline_no_requests": rep["requests"] == [],
    "offline_attack_blocked_by_csp_no_response": rep["attack"]["answered"] == [] and
        all(any(u == b[0] and b[1] == "csp" for b in rep["attack"]["blocked"]) for u in rep["attack"]["attempted"]),
    "no_page_errors": rep["errors"] == [],
}
(out / "workspace_check.json").write_text(json.dumps({"checks": checks, "workspace_files": contents}, indent=1))
print(json.dumps(checks, indent=1))
sys.exit(0 if all(checks.values()) else 1)

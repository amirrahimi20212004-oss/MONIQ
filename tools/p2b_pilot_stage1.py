"""P2-B single-observer pilot, STAGE 1 only: lock P0, then download COCO test2017 metadata and the selected images.

Approved scope (owner, 2026-11-15): metadata plus about 95 selected photographs (5 practice, 80 study, 10 reserve),
with the frozen selection and integrity checks. NOT in scope: inference, annotation, the model-proposal mapping,
the Phase-1 lock or the 48-hour timer. Images are never committed or redistributed; only ids, hashes, ETags and
licences are recorded (formal P2-B sampling rule 4, inherited by the pilot).

Usage (pinned venv for the JPEG decode check):
  .venv-x4/bin/python -I tools/p2b_pilot_stage1.py lock-p0
  .venv-x4/bin/python -I tools/p2b_pilot_stage1.py download
"""
import hashlib, io, json, subprocess, sys, time, urllib.request, zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from second_sight_lab import p2b, p2b_pilot as pl  # noqa: E402

S3 = "https://s3.amazonaws.com/images.cocodataset.org"
ZIP_URL = f"{S3}/annotations/image_info_test2017.zip"
ZIP_MEMBER = "annotations/image_info_test2017.json"
EXPECTED_ZIP = {"etag": "85da7065e5e600ebfee8af1edb634eb5", "bytes": 1144034}     # observed at protocol time
IMG_URL = f"{S3}/test2017/{{name}}"
DATA = Path.home() / "Second-Sight-data" / "p2b-pilot"                           # outside the repository
EVID = ROOT / "research_evidence" / "ss-perception-002-p2b-pilot"
CAP_BYTES = 50 * 1024 * 1024
P0_FILES = ("docs/SS-PERCEPTION-002-P2B-PILOT.md", "docs/p2b-pilot/observer-guide.md", "second_sight_lab/p2b_pilot.py",
            "second_sight_lab/p2b_pilot_synthetic.py", "tools/p2b_pilot_annotator.html", "tests/test_lab_p2b_pilot.py",
            "tests/e2e/run_p2b_pilot_e2e.py", "tests/e2e/p2b_pilot_e2e.js")


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def p0_bundle():
    commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    return {"schema": "p2b-pilot-p0-bundle-v1", "protocol_commit": commit,
            "files": {f: sha((ROOT / f).read_bytes()) for f in P0_FILES}}


def lock_p0():
    out = EVID / "locks"
    if (out / "P0.json").exists():
        sys.exit("P0 already locked; re-locking is not allowed")
    bundle = p0_bundle()
    raw = pl.blob(bundle)
    out.mkdir(parents=True, exist_ok=True)
    (out / "P0_protocol_bundle.json").write_bytes(raw)
    (out / "P0.json").write_text(json.dumps(pl.lock_record("P0", {"protocol": raw}, now()), indent=1))
    print(json.dumps(bundle, indent=1))


def verify_p0():
    rec = json.loads((EVID / "locks" / "P0.json").read_text())
    raw = (EVID / "locks" / "P0_protocol_bundle.json").read_bytes()
    pl.check_locks([rec], "P0", {"protocol": raw})
    bundle = json.loads(raw)
    changed = [f for f, h in bundle["files"].items() if sha((ROOT / f).read_bytes()) != h]
    if changed:
        raise SystemExit(f"protocol files changed since P0: {changed}")
    return rec


def fetch(url, tries=4):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "research-client/1.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read()
                return body, {"etag": (r.headers.get("ETag") or "").strip('"'), "last_modified": r.headers.get("Last-Modified"),
                              "content_length": int(r.headers.get("Content-Length") or -1), "status": r.status}
        except Exception as err:                                  # network errors: retry with backoff
            last = err
            time.sleep(2 ** k)
    raise RuntimeError(f"{url}: {last}")


def download():
    import cv2
    import numpy as np
    p0 = verify_p0()
    sel_dir = EVID / "selection"
    if (sel_dir / "manifest.json").exists():
        sys.exit("selection already recorded; a second selection is not allowed")
    (DATA / "images").mkdir(parents=True, exist_ok=True)
    log, total = {"started": now(), "events": []}, 0
    # ---- 1. metadata
    zbytes, zh = fetch(ZIP_URL)
    total += len(zbytes)
    (DATA / "image_info_test2017.zip").write_bytes(zbytes)
    zcheck = {"etag_matches_protocol": zh["etag"] == EXPECTED_ZIP["etag"], "bytes_match_protocol": len(zbytes) == EXPECTED_ZIP["bytes"],
              "etag_is_md5_of_bytes": hashlib.md5(zbytes).hexdigest() == zh["etag"], "length_matches_header": len(zbytes) == zh["content_length"]}
    if not all(zcheck.values()):
        raise SystemExit(f"metadata zip failed integrity checks: {zcheck}")
    with zipfile.ZipFile(io.BytesIO(zbytes)) as z:
        members = z.namelist()
        info = json.loads(z.read(ZIP_MEMBER))
    # ---- 2. frozen selection (pilot salt; formal P2-B selection computed read-only and excluded)
    formal = p2b.select_images(info)
    formal_ids = {im["image_id"] for part in formal.values() for im in part}
    sel = pl.select_images(info)
    meta = {im["id"]: im for im in info["images"]}
    lic = {l["id"]: l for l in info.get("licenses", [])}
    # ---- 3. download and verify every image (replacement only for decode failure or duplicate SHA-256)
    used_ids, used_sha = p2b.previous_image_sets()
    records, seen_sha, replacements = {}, {}, []
    reserve_queue = list(sel["reserve"])
    parts = [("practice", im) for im in sel["practice"]] + [("study", im) for im in sel["study"]] + [("reserve", im) for im in sel["reserve"]]

    def get(im):
        nonlocal total
        name = im["file_name"]
        body, h = fetch(IMG_URL.format(name=name))
        total += len(body)
        if total > CAP_BYTES:
            raise SystemExit(f"download cap of {CAP_BYTES} bytes exceeded")
        digest = sha(body)
        arr = cv2.imdecode(np.frombuffer(body, np.uint8), cv2.IMREAD_COLOR)
        rec = {"image_id": im["image_id"], "file_name": name, "url": IMG_URL.format(name=name), "bytes": len(body), "sha256": digest,
               "s3_etag": h["etag"], "etag_is_md5_of_bytes": hashlib.md5(body).hexdigest() == h["etag"],
               "length_matches_header": len(body) == h["content_length"], "last_modified": h["last_modified"],
               "decoded": arr is not None, "decoded_wh": [int(arr.shape[1]), int(arr.shape[0])] if arr is not None else None,
               "metadata_wh": [meta[im["image_id"]].get("width"), meta[im["image_id"]].get("height")],
               "licence": meta[im["image_id"]].get("license"), "date_captured": meta[im["image_id"]].get("date_captured")}
        rec["dimensions_match_metadata"] = rec["decoded_wh"] == rec["metadata_wh"]
        log["events"].append({"at": now(), "image_id": im["image_id"], "bytes": len(body), "sha256": digest})
        return body, rec

    final = {"practice": [], "study": [], "reserve": []}
    for part, im in parts:
        if part == "reserve" and im not in reserve_queue:
            continue                                              # consumed as a replacement
        body, rec = get(im)
        bad = (not rec["decoded"]) and "decode failure" or (rec["sha256"] in seen_sha and "duplicate SHA-256") or None
        while bad and part != "reserve":
            replacements.append({"part": part, "replaced": im["image_id"], "reason": bad})
            if not reserve_queue:
                raise SystemExit("reserve exhausted")
            im = reserve_queue.pop(0)
            body, rec = get(im)
            bad = (not rec["decoded"]) and "decode failure" or (rec["sha256"] in seen_sha and "duplicate SHA-256") or None
            replacements[-1]["replacement"] = im["image_id"]
        if part == "reserve" and im in reserve_queue:
            reserve_queue.remove(im)
        seen_sha[rec["sha256"]] = im["image_id"]
        (DATA / "images" / im["file_name"]).write_bytes(body)
        rec["part"] = part
        records[im["image_id"]] = rec
        final[part].append({**im, "width": rec["decoded_wh"][0] if rec["decoded"] else im.get("width"),
                            "height": rec["decoded_wh"][1] if rec["decoded"] else im.get("height")})
    # ---- 4. independence
    image_sha = {i: r["sha256"] for i, r in records.items()}
    problems = pl.independence_problems(final, used_ids, used_sha, image_sha, formal_ids)
    if problems:
        raise SystemExit(f"independence problems: {problems}")
    # ---- 5. manifests (study manifest with the frozen Phase-1 presentation order; separate practice manifest)
    entry = lambda im, part: {"image_id": im["image_id"], "file_name": im["file_name"], "sha256": records[im["image_id"]]["sha256"],
                              "width": records[im["image_id"]]["decoded_wh"][0], "height": records[im["image_id"]]["decoded_wh"][1],
                              "licence": records[im["image_id"]]["licence"], "etag_md5": records[im["image_id"]]["s3_etag"], "part": part}
    manifest = {"schema": pl.SCHEMAS["manifest"],
                "images": [entry(im, p) for p in ("practice", "study", "reserve") for im in final[p]],
                "slots": pl.phase1_slots([im["image_id"] for im in final["study"]])}
    practice = {"schema": pl.SCHEMAS["manifest"], "images": [entry(im, "practice") for im in final["practice"]],
                "slots": [{"slot": k + 1, "image_id": im["image_id"]} for k, im in enumerate(final["practice"])]}
    for name, m in (("manifest", manifest), ("practice manifest", practice)):
        errs = pl.validate_manifest(m)
        if errs:
            raise SystemExit(f"{name} invalid: {errs}")
    # ---- 6. evidence (no images)
    sel_dir.mkdir(parents=True, exist_ok=True)
    (sel_dir / "manifest.json").write_bytes(pl.blob(manifest))
    (sel_dir / "practice_manifest.json").write_bytes(pl.blob(practice))
    (sel_dir / "checksums.sha256").write_text("".join(f"{records[im['image_id']]['sha256']}  {im['file_name']}\n"
                                                      for p in ("practice", "study", "reserve") for im in final[p]))
    log["finished"] = now()
    prov = {
        "stage": "P2-B pilot Stage 1 (download and integrity only)", "p0_lock": p0,
        "dataset": {"name": "COCO test2017", "info": info.get("info"), "images_in_metadata": len(info["images"]),
                    "metadata_url": ZIP_URL, "metadata_zip_sha256": sha(zbytes), "metadata_zip_bytes": len(zbytes),
                    "metadata_zip_headers": zh, "metadata_zip_checks": zcheck, "zip_members": members, "member_used": ZIP_MEMBER,
                    "member_sha256": sha(json.dumps(info, sort_keys=True).encode()), "licences": list(lic.values())},
        "selection": {"rule": "p2b_pilot.select_images: SHA-256('ss-perception-002-p2b-pilot-v1:<id>') ascending, excluding the 95 "
                              "images of the formal P2-B selection (p2b.select_images, salt 'ss-perception-002-p2b-v1', unchanged); "
                              "first 5 practice, next 80 study, next 10 reserve",
                      "formal_p2b_selection_excluded": sorted(formal_ids), "replacements": replacements,
                      "phase1_slots": "p2b_pilot.phase1_slots: 88 slots, 8 hidden repeats"},
        "independence": {"previous_ids_checked": len(used_ids), "previous_sha256_checked": len(used_sha),
                         "id_overlap": sorted(set(records) & used_ids), "content_overlap": sorted(i for i, s in image_sha.items() if s in used_sha),
                         "formal_p2b_overlap": sorted(set(records) & formal_ids), "duplicate_sha256_within_selection": len(seen_sha) != len(records),
                         "problems": problems},
        "images": [records[im["image_id"]] for p in ("practice", "study", "reserve") for im in final[p]],
        "totals": {"files": 1 + len(records), "bytes": total, "image_bytes": sum(r["bytes"] for r in records.values()), "cap_bytes": CAP_BYTES},
        "not_done": ["inference", "annotation", "model-proposal mapping (does not exist)", "Phase-1 lock / 48-hour timer",
                     "P-sel lock (needs the observer registry)"],
        "log": log,
    }
    (sel_dir / "provenance.json").write_text(json.dumps(prov, indent=1))
    print(json.dumps({"totals": prov["totals"], "replacements": replacements, "independence": prov["independence"],
                      "zip_checks": zcheck}, indent=1))


if __name__ == "__main__":
    {"lock-p0": lock_p0, "download": download}[sys.argv[1]]()

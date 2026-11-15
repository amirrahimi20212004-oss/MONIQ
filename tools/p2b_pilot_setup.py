"""P2-B single-observer pilot, PHASE-1 SETUP only: observer registry, P-sel lock, and the observer's workspace package.

Approved (owner, 2026-11-15): register the pseudonymous observer, lock P-sel (manifest + registry), prepare the offline
workspace. NOT in scope: annotation, inference, proposals, the model mapping, the Phase-1 lock or the 48-hour timer.

Frozen rule kept (formal P2-B sampling rule 4, inherited by the pilot): images are never redistributed; the observer
fetches them from the public COCO source. The workspace therefore ships a fetch-and-verify script, not the photos.

Usage:
  python3 -I tools/p2b_pilot_setup.py lock-psel P2B-XXXXXX
  python3 -I tools/p2b_pilot_setup.py workspace <output dir> [--with-photos-from <dir>]   (photos only for local testing)
"""
import hashlib, json, shutil, sys, zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from second_sight_lab import p2b, p2b_pilot as pl  # noqa: E402

EVID = ROOT / "research_evidence" / "ss-perception-002-p2b-pilot"
TOOL = ROOT / "tools" / "p2b_pilot_annotator.html"
GUIDE = ROOT / "docs" / "p2b-pilot" / "observer-guide.md"
S3_TEST2017 = "https://s3.amazonaws.com/images.cocodataset.org/test2017"
FIXED_ZIP_TIME = (2026, 11, 15, 0, 0, 0)                      # deterministic zip entries


def sha(b):
    return hashlib.sha256(b).hexdigest()


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def lock_psel(pid):
    locks = EVID / "locks"
    if (locks / "P-sel.json").exists():
        sys.exit("P-sel already locked; re-locking is not allowed")
    registry = {"schema": pl.SCHEMAS["observer"], "observer": {"participant_id": pid, "role": pl.ROLE}}
    errs = pl.validate_observer(registry)
    if errs:
        sys.exit(f"observer registry invalid: {errs}")
    manifest = (EVID / "selection" / "manifest.json").read_bytes()
    if pl.validate_manifest(json.loads(manifest)):
        sys.exit("manifest invalid")
    reg = pl.blob(registry)
    (EVID / "registry").mkdir(exist_ok=True)
    (EVID / "registry" / "observer.json").write_bytes(reg)
    p0 = json.loads((locks / "P0.json").read_text())
    rec = pl.lock_record("P-sel", {"manifest.json": manifest, "observer.json": reg}, now())
    pl.check_locks([p0, rec], "P-sel", {"protocol": (locks / "P0_protocol_bundle.json").read_bytes(),
                                        "manifest.json": manifest, "observer.json": reg})
    (locks / "P-sel.json").write_text(json.dumps(rec, indent=1))
    print(json.dumps(rec, indent=1))


GET_PHOTOS = r"""#!/bin/bash
# Second Sight photo study pilot: fetch the practice and study photos from the public COCO source and verify each one
# against the locked SHA-256 fingerprints. Safe to run again: verified photos are kept, anything else is re-fetched.
# Usage (Terminal):  bash get-photos.command        or, to only check:  bash get-photos.command --verify-only
set -u
cd "$(dirname "$0")" || exit 1
BASE="${P2B_PHOTO_BASE:-__BASE__}"
if command -v shasum >/dev/null 2>&1; then H() { shasum -a 256 "$1" | cut -d' ' -f1; }; else H() { sha256sum "$1" | cut -d' ' -f1; }; fi
ok=0; bad=0; total=0
for part in practice study; do
  mkdir -p "$part/photos"
  while read -r want name; do
    [ -z "$name" ] && continue
    total=$((total + 1)); f="$part/photos/$name"
    if [ -f "$f" ] && [ "$(H "$f")" = "$want" ]; then ok=$((ok + 1)); continue; fi
    if [ "${1:-}" = "--verify-only" ]; then echo "NOT VERIFIED: $f"; bad=$((bad + 1)); continue; fi
    rm -f "$f.part"
    for try in 1 2 3 4; do
      curl -fsS --max-time 120 -o "$f.part" "$BASE/$name" && break
      sleep $((try * 2))
    done
    if [ -f "$f.part" ] && [ "$(H "$f.part")" = "$want" ]; then mv "$f.part" "$f"; ok=$((ok + 1)); echo "verified: $name"
    else rm -f "$f.part" "$f"; bad=$((bad + 1)); echo "FAILED (missing or fingerprint mismatch, not kept): $name"; fi
  done < "checksums/$part.sha256"
done
echo ""
echo "$ok of $total photos present and verified."
if [ "$bad" -ne 0 ]; then echo "$bad photos are NOT ready. Please run this again, or tell the operator."; exit 1; fi
echo "All photos are ready. Open annotator/p2b_pilot_annotator.html in Google Chrome."
"""

START = """SECOND SIGHT PHOTO STUDY PILOT - START HERE
=============================================

Participant ID: {pid}
(Pseudonymous. Never type your name into the tool or any file.)

This folder is your complete Part 1 workspace. It works offline; nothing is
sent anywhere. Please read observer-guide.md first.


A. ONE-TIME SETUP ON YOUR MAC (about 2 minutes, needs internet once)
--------------------------------------------------------------------
1. Unzip this folder somewhere permanent, e.g. Documents
   (not Downloads, which some tidy-up tools empty).
2. Open the Terminal app (Applications > Utilities > Terminal).
3. Type   bash   followed by a space, drag the file "get-photos.command"
   from this folder into the Terminal window, and press Return.
4. It downloads the 5 practice and 80 study photos directly from the public
   COCO source and checks every one against its locked fingerprint. Wait for:
       "85 of 85 photos present and verified."
   If any photo fails, simply run it again.

The photos come from COCO, not from us: the study rules say the photos are
never redistributed, and each copy is verified byte-for-byte instead.


B. OPEN THE TOOL
----------------
Use Google Chrome (recommended and tested). Drag
    annotator/p2b_pilot_annotator.html
onto the Chrome icon, or in Chrome press Cmd+O and choose the file.
(Safari has not been tested; if photos are refused or saving does not work
there, use Chrome.)


C. PRACTICE FIRST (5 photos, discarded afterwards)
-------------------------------------------------
Do the practice in a Chrome INCOGNITO window (File > New Incognito Window,
then Cmd+O). This keeps practice work completely separate from the study.
  1. Participant ID: {pid}
  2. Choose "Part 1: mark the objects".
  3. Study file: practice/practice-manifest.json
  4. Photos: open practice/photos and select all 5 (Cmd+A).
Close the incognito window when you are done. Practice work is not used.


D. THE STUDY (only after the operator confirms Phase 1 may begin)
-----------------------------------------------------------------
Use a NORMAL Chrome window.
  1. Participant ID: {pid}
  2. Choose "Part 1: mark the objects".
  3. Study file: study/manifest.json
  4. Photos: open study/photos and select all 80 (Cmd+A).
The tool shows 88 photos in a fixed order. Do them in order; some may feel
familiar later - mark them fresh each time.

Your work saves automatically in Chrome. To continue another day, open the
tool again, choose Part 1, press "Restore my saved work", then open the study
file and photos again.

At the END OF EVERY SESSION press "Save my work to a file" and keep the file
(e.g. copy it into iCloud Drive). Those files are your backup.

When all 88 photos are finished, save to a file and send that file to the
operator. That file is then locked; it cannot be changed afterwards.

IMPORTANT: every photo must be finished before you send the final file
(press "I have marked every object" on each one; the counter at the top must
read "88 photos finished"). A file with an unfinished photo is refused at the
lock, and you would be asked to finish it first.


PLEASE DO NOT
-------------
- open the .json files in other programs (they hold the presentation order);
- use AI tools, search engines or other people's help while annotating;
- start Part 2: it does not exist yet and opens no earlier than 48 hours
  after your Part 1 is locked.

Integrity: CHECKSUMS-PACKAGE.sha256 lists every file in this package.
"""


def workspace(out, with_photos=None):
    out = Path(out)
    name = "P2B-pilot-workspace"
    ws = out / name
    if ws.exists():
        shutil.rmtree(ws)
    p0 = json.loads((EVID / "locks" / "P0_protocol_bundle.json").read_text())
    tool, guide = TOOL.read_bytes(), GUIDE.read_bytes()
    if sha(tool) != p0["files"]["tools/p2b_pilot_annotator.html"] or sha(guide) != p0["files"]["docs/p2b-pilot/observer-guide.md"]:
        sys.exit("tool or guide differs from the P0-locked version")
    psel = json.loads((EVID / "locks" / "P-sel.json").read_text())
    manifest = (EVID / "selection" / "manifest.json").read_bytes()
    practice = (EVID / "selection" / "practice_manifest.json").read_bytes()
    reg = json.loads((EVID / "registry" / "observer.json").read_text())
    if sha(manifest) != psel["files"]["manifest.json"]:
        sys.exit("manifest differs from the P-sel lock")
    man = json.loads(manifest)
    files = {"START-HERE.txt": START.format(pid=reg["observer"]["participant_id"]).encode(),
             "observer-guide.md": guide, "annotator/p2b_pilot_annotator.html": tool,
             "study/manifest.json": manifest, "practice/practice-manifest.json": practice,
             "get-photos.command": GET_PHOTOS.replace("__BASE__", S3_TEST2017).encode()}
    for part, m in (("practice", json.loads(practice)), ("study", man)):
        files[f"checksums/{part}.sha256"] = "".join(f"{im['sha256']}  {im['file_name']}\n" for im in m["images"] if im["part"] == part).encode()
    files["CHECKSUMS-PACKAGE.sha256"] = "".join(f"{sha(b)}  {n}\n" for n, b in sorted(files.items())).encode()
    for n, b in files.items():
        (ws / n).parent.mkdir(parents=True, exist_ok=True)
        (ws / n).write_bytes(b)
    (ws / "get-photos.command").chmod(0o755)
    for part in ("practice", "study"):
        (ws / part / "photos").mkdir(parents=True, exist_ok=True)
    if with_photos:                                           # local testing only: never shipped
        for part, m in (("practice", json.loads(practice)), ("study", man)):
            for im in m["images"]:
                if im["part"] == part:
                    shutil.copy2(Path(with_photos) / im["file_name"], ws / part / "photos" / im["file_name"])
    zpath = out / f"{name}.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for n in sorted(files):
            zi = zipfile.ZipInfo(f"{name}/{n}", FIXED_ZIP_TIME)
            zi.external_attr = (0o755 if n.endswith(".command") else 0o644) << 16
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, files[n])
        for part in ("practice", "study"):
            zi = zipfile.ZipInfo(f"{name}/{part}/photos/", FIXED_ZIP_TIME); zi.external_attr = 0o40755 << 16
            z.writestr(zi, b"")
    print(json.dumps({"workspace": str(ws), "zip": str(zpath), "zip_bytes": zpath.stat().st_size,
                      "zip_sha256": sha(zpath.read_bytes()), "files": len(files)}, indent=1))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "lock-psel":
        lock_psel(sys.argv[2])
    elif cmd == "workspace":
        workspace(sys.argv[2], sys.argv[4] if len(sys.argv) > 4 and sys.argv[3] == "--with-photos-from" else None)

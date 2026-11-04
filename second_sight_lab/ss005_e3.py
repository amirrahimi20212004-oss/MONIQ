"""SS-005 E3: can a local second model (Moondream via Ollama) tell correct YOLO11n claims from wrong ones?

Lab-only, development data only (S1). Pre-registered in docs/SS-005-E3.md
before any verifier response was obtained. Nothing here touches the live
application.

Privacy: the client only ever talks to Ollama on the loopback interface, never
through a proxy. Every query is bracketed by a socket check of the Ollama
server and runner processes; any non-loopback connection or listener aborts the
run. Crops and raw responses stay in git-ignored lab_cache/ and lab_results/.

Resources: queries are strictly sequential. Swap and memory pressure are
sampled after every query; a sustained rise aborts the run (see ABORT).
On Linux the measurement differs (container limits, often no swap), so E3 runs
there only under an approved amendment (LINUX_AMENDMENT_APPROVED; proposal in
docs/SS-CLOUD-002.md) and only when monitoring can be established.
"""

from __future__ import annotations

import base64
import html
import json
import random
import re
import resource
import statistics
import subprocess
import sys
import time
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

import numpy as np

from .detcache import load_cache
from .errors import ScoringError
from . import resources_linux
from .manifest import PROJECT_DIR, RESULTS_DIR, RunDirectory, build_manifest, sha256_file, sha256_json, verify_run
from .splits import DEVELOPMENT, AccessLog
from .ss004 import EVIDENCE_WINDOW_S, MIN_STRONG, STRONG, canonical, run_config
from .ss004_e2 import run_tests, strong_support

# ----------------------------------------------------------- pre-registered constants
OLLAMA_URL = "http://127.0.0.1:11434"
MODEL = "moondream:latest"
MODEL_DIGEST = "55fc3abd386771e5b5d1bbcc732f3c3f4df6e9f9f08f1131f9cc27ba2d1eec5b"
PROMPTS = {
    "decision": "Is there a {label} in this image? Answer with one word: yes, no, or unsure.",
    "describe": "What is the main object in this image? Answer with a short phrase.",
}
OPTIONS = {"temperature": 0, "top_k": 1, "seed": 0}
NUM_PREDICT = {"decision": 8, "describe": 24}
PAD = 0.20
MIN_SIDE = 64
MAX_SIDE = 768
JPEG_QUALITY = 95
DEDUP_FRAMES = 5
UNCERTAIN_WORDS = {"unsure", "uncertain", "maybe", "possibly", "perhaps", "unclear"}
UNCERTAIN_PHRASES = ("not sure", "i'm not sure", "i am not sure", "it is unclear", "it's unclear", "hard to tell",
                     "cannot tell", "can't tell", "cannot determine", "can't determine")
ABORT = {"swap_rise_mb": 1024, "min_free_percent": 10, "consecutive": 3}
# Not pre-registered. The Linux rule (resources_linux.LINUX_RULE) is a proposed
# amendment; E3 refuses to run on Linux until it is explicitly approved.
LINUX_AMENDMENT_APPROVED = False
CORRECT = {"correct", "person_poor_box"}
INCORRECT = {"wrong", "false", "roll_as_toilet"}
DECISIONS = ("SUPPORTED", "REJECTED", "UNCERTAIN", "UNPARSEABLE")
CRITERIA = {
    "F1_min_rejected_share_of_p1_passing_incorrect": 0.25, "F1_min_rejected_count": 10,
    "F2_min_supported_share_of_correct": 0.70, "F2_max_rejected_share_of_correct": 0.20,
    "F3_max_unparseable_share": 0.10,
    "F4_min_repeat_agreement": 0.95,
}
E1_RUN = "20261102T124301520421Z-ss004-e1-e7e4b478"
E2_RUN = "20261102T140152094199Z-ss004-e2-d6a32656"
CACHE_RUN = "20261102T122808214300Z-ss004-cache-cae5d5d5"
REFERENCE = PROJECT_DIR / "lab_cache" / "ss005" / "reference_verdicts.json"
REFERENCE_SHA256 = "691d126d154ff9e718063709674699d23e4ccd82b99387f968305be18dadc6e1"
SOURCES = (("E1", E1_RUN, "A"), ("E1", E1_RUN, "B"), ("E1", E1_RUN, "C"), ("E2", E2_RUN, "Bp"))
DIAGNOSTIC = {"id": "D1", "run": "E2", "recording": "S1-rep2-20261101-214439", "config": "Bp", "frame": 780,
              "track_id": "bt:116", "label": "person", "bbox": None,  # read from the E2 frame log
              "reference": "screen_content",
              "note": "weak (0.20) tracker output on the figure in the phone's lit wallpaper; never announced; "
                      "diagnostic only, excluded from every metric"}


# ------------------------------------------------------------------- parsing
def parse_decision(text: str) -> str:
    t = (text or "").strip().lower().lstrip("\"'*`.:- ")
    if any(t.startswith(p) for p in UNCERTAIN_PHRASES):
        return "UNCERTAIN"
    m = re.match(r"[a-z]+", t)
    if not m:
        return "UNPARSEABLE"
    word = m.group(0)
    if word == "yes":
        return "SUPPORTED"
    if word == "no":
        return "REJECTED"
    if word in UNCERTAIN_WORDS:
        return "UNCERTAIN"
    return "UNPARSEABLE"


# --------------------------------------------------------------------- crops
def crop_box(box, width: int, height: int) -> tuple[int, int, int, int]:
    x1, y1, x2, y2 = box
    w, h = x2 - x1, y2 - y1
    x1, x2 = x1 - PAD * w, x2 + PAD * w
    y1, y2 = y1 - PAD * h, y2 + PAD * h
    cx1, cy1, cx2, cy2 = x1, y1, x2, y2
    if cx2 - cx1 < MIN_SIDE:
        c = (cx1 + cx2) / 2
        cx1, cx2 = c - MIN_SIDE / 2, c + MIN_SIDE / 2
    if cy2 - cy1 < MIN_SIDE:
        c = (cy1 + cy2) / 2
        cy1, cy2 = c - MIN_SIDE / 2, c + MIN_SIDE / 2
    cx1, cy1 = max(0, int(round(cx1))), max(0, int(round(cy1)))
    cx2, cy2 = min(width, int(round(cx2))), min(height, int(round(cy2)))
    return cx1, cy1, cx2, cy2


def encode_crop(frame: np.ndarray, box) -> bytes:
    import cv2

    h, w = frame.shape[:2]
    x1, y1, x2, y2 = crop_box(box, w, h)
    crop = frame[y1:y2, x1:x2]
    longest = max(crop.shape[:2])
    if longest > MAX_SIDE:
        scale = MAX_SIDE / longest
        crop = cv2.resize(crop, (max(1, round(crop.shape[1] * scale)), max(1, round(crop.shape[0] * scale))),
                          interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", crop, [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY])
    if not ok:
        raise ScoringError("JPEG encoding failed")
    return buf.tobytes()


# -------------------------------------------------------------------- sample
def build_sample(sources: list[tuple[str, str, dict]], reference: dict) -> list[dict]:
    """sources: ordered (run tag, config, {recording: [announcement traces]}).

    An announcement is the same claim event as an already selected one when it
    is on the same recording, has the same label and is within DEDUP_FRAMES
    frames. The first occurrence in source order is kept. Nothing is chosen by
    hand; the reference verdict is joined afterwards and never shown to the verifier.
    """
    selected: list[dict] = []
    for run_tag, config, by_rec in sources:
        for recording in sorted(by_rec):
            for a in by_rec[recording]:
                if any(s["recording"] == recording and s["label"] == a["label"]
                       and abs(s["frame"] - a["frame"]) <= DEDUP_FRAMES for s in selected):
                    continue
                key = (run_tag, recording, config, a["frame"], a["track_id"], a["label"])
                if key not in reference:
                    raise ScoringError(f"no reference verdict for {key}")
                selected.append({"run": run_tag, "recording": recording, "config": config, "frame": a["frame"],
                                 "t": a["t"], "track_id": a["track_id"], "label": a["label"], "bbox": a["bbox"],
                                 "message": a["message"], "label_max_score": a.get("label_max_score"),
                                 "reference": reference[key]})
    for i, s in enumerate(selected, 1):
        s["id"] = f"S{i:03d}"
    return selected


def load_reference() -> dict:
    if sha256_file(REFERENCE) != REFERENCE_SHA256:
        raise ScoringError("reference verdict file changed since pre-registration")
    doc = json.loads(REFERENCE.read_text())
    return {(i["run"], i["recording"], i["config"], i["frame"], i["track_id"], i["label"]): i["verdict"]
            for i in doc["items"]}


# ------------------------------------------------------- privacy and resources
LOOPBACK = ("127.0.0.1", "::1", "[::1]", "localhost")


def _is_loopback(endpoint: str) -> bool:
    host = endpoint.rsplit(":", 1)[0]
    return host in LOOPBACK


def ollama_sockets() -> dict:
    """Internet sockets of every Ollama process, split into the server/runner and the desktop GUI."""
    ps = subprocess.run(["ps", "-axo", "pid=,command="], capture_output=True, text=True).stdout
    groups = {"server": [], "gui": []}
    for line in ps.splitlines():
        pid, _, command = line.strip().partition(" ")
        if "ollama" not in command.lower() or "ss005" in command:
            continue
        group = "gui" if "/Contents/MacOS/Ollama" in command else "server"
        out = subprocess.run(["lsof", "-nP", "-a", "-p", pid, "-i"], capture_output=True, text=True).stdout
        for row in out.splitlines()[1:]:
            parts = row.split()
            name = " ".join(parts[8:]) if len(parts) > 8 else ""
            groups[group].append({"pid": int(pid), "name": name})
    return groups


def socket_violations(groups: dict) -> list[str]:
    bad = []
    for s in groups["server"]:
        name = s["name"]  # lsof NAME, e.g. "127.0.0.1:11434 (LISTEN)" or "a:1->b:2 (ESTABLISHED)"
        if not name:
            continue
        if "->" in name:
            remote = name.split("->", 1)[1].split()[0]
            if not _is_loopback(remote):
                bad.append(f"server connection to non-loopback {name}")
        elif not _is_loopback(name.split()[0]):
            bad.append(f"server socket bound to non-loopback {name}")
    return bad


def gui_remotes(groups: dict) -> set:
    return {s["name"].split("->", 1)[1].split()[0] for s in groups["gui"] if "->" in s["name"]}


def memory_sample() -> dict:
    """macOS: the pre-registered measurement. Linux: the cgroup-aware analogue."""
    if sys.platform == "darwin":
        return _memory_sample_macos()
    if sys.platform.startswith("linux"):
        return resources_linux.linux_memory_sample(lab_peak_rss_mb=_lab_peak_rss_mb, now=time.time)
    raise resources_linux.MonitoringUnavailable(f"no memory monitoring for platform {sys.platform}")


def _lab_peak_rss_mb() -> float:
    """Peak RSS of this process in MB (ru_maxrss is bytes on macOS, kB on Linux)."""
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return round(peak * (1 if sys.platform == "darwin" else 1024) / 2**20, 1)


def _memory_sample_macos() -> dict:
    swap = subprocess.run(["sysctl", "-n", "vm.swapusage"], capture_output=True, text=True).stdout
    used = float(re.search(r"used = ([\d.]+)M", swap).group(1))
    mp = subprocess.run(["memory_pressure", "-Q"], capture_output=True, text=True).stdout
    free = int(re.search(r"free percentage: (\d+)%", mp).group(1))
    ps = subprocess.run(["ps", "-axo", "rss=,command="], capture_output=True, text=True).stdout
    ollama_rss = sum(int(l.split()[0]) for l in ps.splitlines() if "ollama" in l.lower() and "ss005" not in l) / 1024
    lab = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1 if sys.platform == "darwin" else 1024) / 2**20
    return {"swap_used_mb": used, "free_percent": free, "ollama_rss_mb": round(ollama_rss, 1),
            "lab_peak_rss_mb": round(lab, 1), "time": time.time()}


class ResourceMonitor:
    def __init__(self, baseline: dict) -> None:
        self.baseline, self.samples, self.strikes = baseline, [baseline], 0

    def check(self, sample: dict) -> Optional[str]:
        self.samples.append(sample)
        rise = sample["swap_used_mb"] - self.baseline["swap_used_mb"]
        bad = rise > ABORT["swap_rise_mb"] or sample["free_percent"] < ABORT["min_free_percent"]
        self.strikes = self.strikes + 1 if bad else 0
        if self.strikes >= ABORT["consecutive"]:
            return f"memory abort: swap rise {rise:.0f} MB, free {sample['free_percent']}%"
        return None


def monitor_for(baseline: dict):
    """The pre-registered monitor on macOS; the (amendment) Linux monitor on Linux."""
    if sys.platform == "darwin":
        return ResourceMonitor(baseline)
    return resources_linux.LinuxResourceMonitor(baseline)


def require_platform_monitoring(platform: Optional[str] = None, approved: Optional[bool] = None,
                                check=None) -> Optional[dict]:
    """Refuse to start E3 where adequate monitoring or an approved rule is missing.

    macOS: no change (returns None). Linux: monitoring must be established
    (memory, cgroup limit and OOM events, ps and lsof) and the Linux rule
    amendment must be approved. Anything else: refused.
    """
    platform = platform or sys.platform
    approved = LINUX_AMENDMENT_APPROVED if approved is None else approved
    if platform == "darwin":
        return None
    if not platform.startswith("linux"):
        raise ScoringError(f"E3 has no resource monitoring for platform {platform}; refusing to run")
    state = (check or (lambda: resources_linux.readiness(memory_sample)))()
    if not state["ready"]:
        raise ScoringError("cannot establish E3 resource monitoring on Linux: " + "; ".join(state["problems"]))
    if not approved:
        raise ScoringError("the Linux resource rule differs from the pre-registered macOS measurement and is a "
                           "proposed amendment (docs/SS-CLOUD-002.md); it has not been approved, so E3 will not run")
    return state


# ------------------------------------------------------------------- verifier
class OllamaVerifier:
    """Sequential, loopback-only Moondream queries with privacy and memory checks around each one."""

    def __init__(self, monitor: Optional[ResourceMonitor] = None, post=None, sockets=None, memory=None) -> None:
        host = urlparse(OLLAMA_URL).hostname
        if host not in ("127.0.0.1", "::1"):
            raise ScoringError(f"refusing non-loopback Ollama URL {OLLAMA_URL}")
        self._post = post or self._http_post
        self._sockets = sockets or ollama_sockets
        self._memory = memory or memory_sample
        self.monitor = monitor
        self.log: list[dict] = []
        self.progress: Optional[Path] = None  # local, git-ignored JSON-lines copy of every query, written as it happens
        self.gui_seen: set = set()
        self.gui_new: list = []

    @staticmethod
    def _http_post(path: str, payload: dict, timeout: float = 300) -> dict:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # never via a proxy
        req = urllib.request.Request(OLLAMA_URL + path, data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json"})
        with opener.open(req, timeout=timeout) as r:
            return json.loads(r.read())

    def _guard(self) -> None:
        groups = self._sockets()
        bad = socket_violations(groups)
        if bad:
            raise ScoringError("PRIVACY ABORT: " + "; ".join(bad))
        remotes = gui_remotes(groups)
        if self.gui_seen and remotes - self.gui_seen:
            self.gui_new.append({"time": time.time(), "new": sorted(remotes - self.gui_seen)})
        self.gui_seen |= remotes

    def ask(self, kind: str, label: str, jpeg: bytes, tag: str) -> dict:
        prompt = PROMPTS[kind].format(label=label)
        payload = {"model": MODEL, "prompt": prompt, "images": [base64.b64encode(jpeg).decode()], "stream": False,
                   "keep_alive": "10m", "options": {**OPTIONS, "num_predict": NUM_PREDICT[kind]}}
        self._guard()
        t0 = time.perf_counter()
        reply = self._post("/api/generate", payload)
        wall = (time.perf_counter() - t0) * 1000
        self._guard()
        mem = self._memory()
        entry = {"tag": tag, "kind": kind, "label": label, "prompt": prompt, "response": reply.get("response", ""),
                 "wall_ms": round(wall, 1), "total_duration_ms": round(reply.get("total_duration", 0) / 1e6, 1),
                 "load_duration_ms": round(reply.get("load_duration", 0) / 1e6, 1),
                 "eval_count": reply.get("eval_count"), "image_sha256": sha256_bytes(jpeg), "memory": mem}
        if kind == "decision":
            entry["decision"] = parse_decision(entry["response"])
        self.log.append(entry)
        if self.progress is not None:
            with self.progress.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry) + "\n")
        if self.monitor is not None:
            reason = self.monitor.check(mem)
            if reason:
                raise ScoringError(reason)
        return entry


def sha256_bytes(data: bytes) -> str:
    import hashlib

    return hashlib.sha256(data).hexdigest()


def model_check(post=None) -> dict:
    post = post or OllamaVerifier._http_post
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(OLLAMA_URL + "/api/tags", timeout=30) as r:
        tags = json.loads(r.read())
    entry = next((m for m in tags.get("models", []) if m.get("name") == MODEL), None)
    if entry is None:
        raise ScoringError(f"{MODEL} not installed; not downloading a replacement")
    if entry.get("digest") != MODEL_DIGEST:
        raise ScoringError(f"{MODEL} digest {entry.get('digest')} != pre-registered {MODEL_DIGEST}")
    show = post("/api/show", {"model": MODEL})
    caps = show.get("capabilities", [])
    if "vision" not in caps:
        raise ScoringError(f"{MODEL} lacks vision capability: {caps}")
    lic = show.get("license", "")
    if "Apache License" not in lic:
        raise ScoringError("licence is not Apache-2.0 as pre-registered")
    return {"name": MODEL, "digest": entry["digest"], "size": entry.get("size"), "details": show.get("details"),
            "capabilities": caps, "license_head": lic.strip().splitlines()[0], "parameters": show.get("parameters")}


# ------------------------------------------------------------- permission layers
def _speakable(event) -> bool:
    """The events SpeechPolicy can voice (its stateful 10 s repeat check is left to it)."""
    from second_sight_core import EventType

    if event.type is EventType.APPEARED:
        return True
    return (event.type is EventType.STARTED_MOVING and event.details.get("direction") in ("moving_left", "moving_right")
            and event.certainty == "supported")


class StrongHistoryPermission:
    """P1: >= MIN_STRONG observations of the announced label > STRONG on the record within the window."""

    name = "P1"

    def __init__(self) -> None:
        self.decisions: list[dict] = []

    def permit(self, event, memory, frame: int, now: float) -> bool:
        if not _speakable(event):
            return True
        record = memory.records.get(event.track_id)
        frames = sorted({o.frame_index for o in (record.history if record else [])
                         if o.label == event.label and o.confidence > STRONG
                         and o.timestamp >= now - EVIDENCE_WINDOW_S})
        ok = len(frames) >= MIN_STRONG
        self.decisions.append({"frame": frame, "track_id": event.track_id, "label": event.label,
                               "event": event.type.value, "permitted": ok, "support_frames": frames})
        return ok


class VerifierPermission:
    """V1: the claim is voiced only if the verifier answers SUPPORTED for its crop."""

    name = "V1"

    def __init__(self, recording: str, frames_source, verifier: OllamaVerifier, cache: dict) -> None:
        self.recording, self.frames, self.verifier, self.cache = recording, frames_source, verifier, cache
        self.decisions: list[dict] = []

    def permit(self, event, memory, frame: int, now: float) -> bool:
        if not _speakable(event):
            return True
        record = memory.records.get(event.track_id)
        box = [round(v, 1) for v in record.last_observation.bbox]
        key = (self.recording, frame, event.track_id, event.label, tuple(box))
        if key in self.cache:
            entry, source = self.cache[key], "sample"
        else:
            jpeg = encode_crop(self.frames.get(frame), box)
            entry, source = self.verifier.ask("decision", event.label, jpeg, f"replay:{self.recording}:{frame}"), \
                "replay_extra"
            self.cache[key] = entry
        ok = entry["decision"] == "SUPPORTED"
        self.decisions.append({"frame": frame, "track_id": event.track_id, "label": event.label, "bbox": box,
                               "event": event.type.value, "decision": entry["decision"],
                               "response": entry["response"], "source": source, "permitted": ok})
        return ok


class SequentialFrames:
    """Decodes a recording forwards on demand, exactly as the cache stage did."""

    def __init__(self, video: Path) -> None:
        from second_sight_v03 import VideoSource

        self.source, self.index, self.frame = VideoSource(video), -1, None

    def get(self, index: int) -> np.ndarray:
        if index < self.index:
            raise ScoringError("frames must be requested in increasing order")
        while self.index < index:
            ok, frame, _ = self.source.read()
            if not ok:
                raise ScoringError(f"video ended before frame {index}")
            self.index, self.frame = self.index + 1, frame
        return self.frame

    def close(self) -> None:
        self.source.release()


def frames_identical_except_speech(a: dict, b: dict) -> bool:
    keys = ("frame", "t", "inputs", "outputs", "records", "events")
    return len(a["frames"]) == len(b["frames"]) and all(
        {k: x[k] for k in keys} == {k: y[k] for k in keys} for x, y in zip(a["frames"], b["frames"]))


# ------------------------------------------------------------------ metrics
def wilson(k: int, n: int) -> Optional[list]:
    if n == 0:
        return None
    z, p = 1.96, k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return [round(c - h, 3), round(c + h, 3)]


def rate(k: int, n: int) -> dict:
    return {"k": k, "n": n, "rate": round(k / n, 4) if n else None, "wilson95": wilson(k, n)}


def best_threshold_balanced_accuracy(values: list, correct: list) -> dict:
    """Oracle single-threshold rule 'accept iff value >= tau', tau chosen on this sample (favours the baseline)."""
    best = {"balanced_accuracy": 0.5, "tau": None}
    pos, neg = sum(correct), len(correct) - sum(correct)
    for tau in sorted(set(values)):
        tp = sum(1 for v, c in zip(values, correct) if c and v >= tau)
        tn = sum(1 for v, c in zip(values, correct) if not c and v < tau)
        ba = ((tp / pos if pos else 0) + (tn / neg if neg else 0)) / 2
        if ba > best["balanced_accuracy"]:
            best = {"balanced_accuracy": round(ba, 4), "tau": tau}
    return best


def evaluate(sample: list[dict]) -> dict:
    scored = [s for s in sample if s["reference"] in CORRECT | INCORRECT]
    ref = ["correct" if s["reference"] in CORRECT else "incorrect" for s in scored]
    dec = [s["decision"] for s in scored]
    matrix = {r: {d: sum(1 for x, y in zip(ref, dec) if x == r and y == d) for d in DECISIONS}
              for r in ("correct", "incorrect")}
    by_subtype = {}
    for s in scored:
        by_subtype.setdefault(s["reference"], Counter())[s["decision"]] += 1
    nc, ni = len([r for r in ref if r == "correct"]), len([r for r in ref if r == "incorrect"])
    m = {"n": len(scored), "n_correct": nc, "n_incorrect": ni, "confusion": matrix,
         "confusion_by_reference_subtype": {k: dict(v) for k, v in by_subtype.items()},
         "correct_supported": rate(matrix["correct"]["SUPPORTED"], nc),
         "false_rejection": rate(matrix["correct"]["REJECTED"], nc),
         "correct_uncertain": rate(matrix["correct"]["UNCERTAIN"] + matrix["correct"]["UNPARSEABLE"], nc),
         "wrong_claim_acceptance": rate(matrix["incorrect"]["SUPPORTED"], ni),
         "incorrect_rejected": rate(matrix["incorrect"]["REJECTED"], ni),
         "incorrect_uncertain": rate(matrix["incorrect"]["UNCERTAIN"] + matrix["incorrect"]["UNPARSEABLE"], ni),
         "coverage_definitive": rate(sum(d in ("SUPPORTED", "REJECTED") for d in dec), len(dec)),
         "unparseable": rate(sum(d == "UNPARSEABLE" for d in dec), len(dec))}
    is_correct = [r == "correct" for r in ref]
    accept = [d == "SUPPORTED" for d in dec]
    tpr = sum(a and c for a, c in zip(accept, is_correct)) / nc if nc else 0
    tnr = sum((not a) and (not c) for a, c in zip(accept, is_correct)) / ni if ni else 0
    m["verifier_balanced_accuracy"] = round((tpr + tnr) / 2, 4)
    m["confidence_oracle"] = best_threshold_balanced_accuracy([s["label_max_score"] or 0 for s in scored], is_correct)
    m["temporal_oracle"] = best_threshold_balanced_accuracy([s["strong_in_window"] for s in scored], is_correct)
    p1_inc = [s for s in scored if s["reference"] in INCORRECT and s["strong_in_window"] >= MIN_STRONG]
    m["p1_passing_incorrect_rejected"] = rate(sum(s["decision"] == "REJECTED" for s in p1_inc), len(p1_inc))
    return m


def feasibility(m: dict, repeat_agreement: float, aborted: bool) -> dict:
    c = CRITERIA
    f = {
        "F1": m["p1_passing_incorrect_rejected"]["n"] > 0
        and m["p1_passing_incorrect_rejected"]["rate"] >= c["F1_min_rejected_share_of_p1_passing_incorrect"]
        and m["p1_passing_incorrect_rejected"]["k"] >= c["F1_min_rejected_count"],
        "F2": (m["correct_supported"]["rate"] or 0) >= c["F2_min_supported_share_of_correct"]
        and (m["false_rejection"]["rate"] or 0) <= c["F2_max_rejected_share_of_correct"],
        "F3": (m["unparseable"]["rate"] or 0) <= c["F3_max_unparseable_share"],
        "F4": repeat_agreement >= c["F4_min_repeat_agreement"],
        "F5": not aborted,
        "F6": m["verifier_balanced_accuracy"] > m["confidence_oracle"]["balanced_accuracy"]
        and m["verifier_balanced_accuracy"] > m["temporal_oracle"]["balanced_accuracy"],
    }
    return {"criteria": f, "promising": all(f.values())}


def ms_stats(values: list) -> Optional[dict]:
    if not values:
        return None
    return {"n": len(values), "median": round(statistics.median(values), 1),
            "p95": round(float(np.percentile(values, 95)), 1), "max": round(max(values), 1)}


# --------------------------------------------------------------------- stage
def stage_e3(results_dir: Path = RESULTS_DIR) -> Path:
    linux_monitoring = require_platform_monitoring()  # before tests, model check or any inference
    tests = run_tests()
    if not all(t["returncode"] == 0 for t in tests.values()):
        raise ScoringError(f"tests failing: {tests}")
    cache_run, e1_run, e2_run = (RESULTS_DIR / r for r in (CACHE_RUN, E1_RUN, E2_RUN))
    verified = {r.name: verify_run(r)["authoritative"] for r in (cache_run, e1_run, e2_run)}
    if not all(verified.values()):
        raise ScoringError(f"source runs not authoritative: {verified}")
    gate0 = {"model": model_check(), "sockets_before": ollama_sockets(), "memory_before": memory_sample()}
    bad = socket_violations(gate0["sockets_before"])
    if bad:
        raise ScoringError("PRIVACY ABORT before start: " + "; ".join(bad))
    config = {"stage": "ss005-e3", "model": MODEL, "digest": MODEL_DIGEST, "prompts": PROMPTS, "options": OPTIONS,
              "num_predict": NUM_PREDICT, "crop": {"pad": PAD, "min_side": MIN_SIDE, "max_side": MAX_SIDE,
                                                    "jpeg_quality": JPEG_QUALITY},
              "dedup_frames": DEDUP_FRAMES, "abort": ABORT, "criteria": CRITERIA,
              "reference_sha256": REFERENCE_SHA256, "sources": [list(s) for s in SOURCES]}
    if linux_monitoring is not None:
        config["resource_rule_linux"] = {"rule": resources_linux.LINUX_RULE, "amendment": "docs/SS-CLOUD-002.md"}
    started = datetime.now(timezone.utc).isoformat()
    run = RunDirectory("ss005-e3", config, results_dir)
    access = [AccessLog(Path(results_dir) / "access_log.jsonl").request(
        dataset="second_sight_recordings", split=DEVELOPMENT, purpose="development_report", run_id=run.run_id,
        reason="SS-005 E3 verifier feasibility on S1 announcement crops (development only)")]
    crop_dir = PROJECT_DIR / "lab_cache" / "ss005" / run.run_id / "crops"
    crop_dir.mkdir(parents=True, exist_ok=True)
    monitor = monitor_for(gate0["memory_before"])
    verifier = OllamaVerifier(monitor)
    verifier.progress = crop_dir.parent / "progress.jsonl"
    aborted, abort_reason = False, None

    # sample (frozen procedure)
    reference = load_reference()
    sources = [(tag, cfg, {rec: items[cfg] for rec, items in
                           json.loads((RESULTS_DIR / run_id / "announcements.json").read_text()).items()})
               for tag, run_id, cfg in SOURCES]
    sample = build_sample(sources, reference)
    for s in sample:  # temporal agreement behind the claim, from that run's own frame logs
        frames = json.loads((RESULTS_DIR / (E1_RUN if s["run"] == "E1" else E2_RUN) /
                             f"frames_{s['recording']}_{s['config']}.json").read_text())["frames"]
        tid = int(s["track_id"][3:]) if s["track_id"].startswith("bt:") else None
        trace = {"frame": s["frame"], "label": s["label"], "t": s["t"], "tracker_id": tid}
        sup = strong_support(frames, trace)
        s["strong_in_window"], s["strong_total"] = sup["in_window"], sup["total"]
    diagnostic = dict(DIAGNOSTIC)
    d_frames = json.loads((RESULTS_DIR / E2_RUN / f"frames_{diagnostic['recording']}_Bp.json").read_text())["frames"]
    diagnostic["bbox"] = next(o[3] for o in d_frames[diagnostic["frame"]]["outputs"] if o[0] == 116)

    # crops, decoded exactly as the cache stage decoded them
    needed: dict[str, list] = {}
    for s in sample + [diagnostic]:
        needed.setdefault(s["recording"], []).append(s)
    for recording, items in needed.items():
        reader = SequentialFrames(PROJECT_DIR / "recordings" / "S1" / f"{recording}.mp4")
        try:
            for s in sorted(items, key=lambda x: x["frame"]):
                jpeg = encode_crop(reader.get(s["frame"]), s["bbox"])
                (crop_dir / f"{s['id']}.jpg").write_bytes(jpeg)
                s["crop_sha256"] = sha256_bytes(jpeg)
        finally:
            reader.close()

    try:
        # warm-up (pre-registered, excluded): loads the model so latency excludes the first load
        import cv2
        grey = cv2.imencode(".jpg", np.full((64, 64, 3), 128, np.uint8))[1].tobytes()
        warm = verifier.ask("decision", "cup", grey, "warmup")
        # pass 1: decision then description, sample order
        for s in sample + [diagnostic]:
            jpeg = (crop_dir / f"{s['id']}.jpg").read_bytes()
            d = verifier.ask("decision", s["label"], jpeg, f"pass1:{s['id']}")
            s.update(decision=d["decision"], response=d["response"], decision_ms=d["wall_ms"])
            e = verifier.ask("describe", s["label"], jpeg, f"describe:{s['id']}")
            s.update(description=e["response"], describe_ms=e["wall_ms"])
        # pass 2: decision repeat (determinism check only)
        for s in sample + [diagnostic]:
            jpeg = (crop_dir / f"{s['id']}.jpg").read_bytes()
            d = verifier.ask("decision", s["label"], jpeg, f"pass2:{s['id']}")
            s.update(repeat_decision=d["decision"], repeat_response=d["response"])
        # replays: A, P1, V1 with identical detection, tracking, memory and events
        replay = run_replays(sample, verifier)
    except ScoringError as error:
        aborted, abort_reason, replay = True, str(error), None
    agreement = sum(s.get("decision") == s.get("repeat_decision") for s in sample) / len(sample)
    metrics = evaluate(sample) if not aborted else None
    verdict = feasibility(metrics, agreement, aborted) if metrics else {"criteria": {}, "promising": False}
    decisions_ms = [e["wall_ms"] for e in verifier.log if e["kind"] == "decision" and e["tag"] != "warmup"]
    describe_ms = [e["wall_ms"] for e in verifier.log if e["kind"] == "describe"]
    mem = monitor.samples
    resources = {"decision_latency_ms": ms_stats(decisions_ms), "describe_latency_ms": ms_stats(describe_ms),
                 "warmup": verifier.log[0] if verifier.log else None,
                 "ollama_rss_mb_max": max(s["ollama_rss_mb"] for s in mem),
                 "lab_peak_rss_mb": max(s["lab_peak_rss_mb"] for s in mem),
                 "swap_used_mb_baseline": mem[0]["swap_used_mb"],
                 "swap_used_mb_max": max(s["swap_used_mb"] for s in mem),
                 "swap_rise_mb_max": round(max(s["swap_used_mb"] for s in mem) - mem[0]["swap_used_mb"], 1),
                 "free_percent_min": min(s["free_percent"] for s in mem), "samples": len(mem)}
    privacy = {"sockets_before": gate0["sockets_before"], "sockets_after": ollama_sockets(),
               "gui_new_remote_hosts_during_run": verifier.gui_new,
               "client": "urllib, ProxyHandler({}), fixed URL " + OLLAMA_URL,
               "violations": []}
    out = {"gate0": {k: v for k, v in gate0.items() if k != "sockets_before"}, "privacy": privacy,
           "tests": tests, "aborted": aborted, "abort_reason": abort_reason, "repeat_agreement": round(agreement, 4),
           "metrics": metrics, "feasibility": verdict, "resources": resources, "replay": replay,
           "sample": sample, "diagnostic": diagnostic,
           "evidence_types": {"measured": "verifier responses, latency, memory, replay announcements",
                              "reference": "assistant post-hoc visual verdicts (NOT independent)",
                              "synthetic_expected": "unit tests only (tests/test_lab_ss005_e3.py)"}}
    run.write_json("metrics.json", out)
    run.write_json("verifier_log.json", verifier.log)
    write_review_sheet(run, sample, crop_dir)
    run.write_text("report.md", render(out))
    manifest = build_manifest(
        experiment="ss005-e3", config=config,
        datasets=[{"name": "second_sight_recordings", "sample_sha256": sha256_json(
            [{k: s[k] for k in ("id", "recording", "frame", "track_id", "label", "bbox", "crop_sha256")}
             for s in sample])}],
        seeds=[OPTIONS["seed"]], model={"name": MODEL, "digest": MODEL_DIGEST},
        tracker={"replay": "ss004 ByteTrackReplay (A path)"}, thresholds={"strong": STRONG, "min_strong": MIN_STRONG,
                                                                         "window_s": EVIDENCE_WINDOW_S},
        preprocessing=config["crop"], split_access=access, started=started,
        finished=datetime.now(timezone.utc).isoformat())
    run.finalise(manifest)
    return run.path


def run_replays(sample: list[dict], verifier: OllamaVerifier) -> dict:
    cache_info = json.loads((RESULTS_DIR / CACHE_RUN / "cache.json").read_text())
    e1 = json.loads((RESULTS_DIR / E1_RUN / "metrics.json").read_text())
    verdict_cache = {}
    for s in sample:
        verdict_cache[(s["recording"], s["frame"], s["track_id"], s["label"], tuple(s["bbox"]))] = {
            "decision": s["decision"], "response": s["response"]}
    out = {}
    for recording, rec in cache_info["recordings"].items():
        frames = load_cache(Path(rec["cache"]["path"]))
        names = {int(k): v for k, v in rec["names"].items()}
        shape = tuple(rec["shape"])
        a = run_config("A", frames, rec["timestamps"], shape, names, None)
        p1_perm = StrongHistoryPermission()
        p1 = run_config("A", frames, rec["timestamps"], shape, names, None, permission=p1_perm)
        reader = SequentialFrames(PROJECT_DIR / "recordings" / "S1" / f"{recording}.mp4")
        try:
            v1_perm = VerifierPermission(recording, reader, verifier, verdict_cache)
            v1 = run_config("A", frames, rec["timestamps"], shape, names, None, permission=v1_perm)
        finally:
            reader.close()
        e1_hash = e1["reproducibility"][f"{recording}/A"]["sha256"][0]
        out[recording] = {
            "A_matches_E1": canonical(a) == e1_hash,
            "P1_identical_except_speech": frames_identical_except_speech(a, p1),
            "V1_identical_except_speech": frames_identical_except_speech(a, v1),
            "announcements": {k: [{f: x[f] for f in ("frame", "t", "track_id", "label", "message", "bbox")}
                                  for x in r["announcements"]] for k, r in (("A", a), ("P1", p1), ("V1", v1))},
            "P1_decisions": p1_perm.decisions, "V1_decisions": v1_perm.decisions}
    return out


# ------------------------------------------------------------- review sheet
def write_review_sheet(run, sample: list[dict], crop_dir: Path) -> None:
    """Blinded sheet: crops in shuffled order, no YOLO label, no verifier output, no reference verdict."""
    order = list(sample)
    random.Random(20261102).shuffle(order)
    rows, csv = [], ["blind_id,main_object_in_crop,physical_or_on_screen_or_nothing,notes"]
    key = {}
    for i, s in enumerate(order, 1):
        bid = f"R{i:03d}"
        key[bid] = s["id"]
        data = base64.b64encode((crop_dir / f"{s['id']}.jpg").read_bytes()).decode()
        rows.append(f'<figure><img src="data:image/jpeg;base64,{data}"><figcaption>{html.escape(bid)}</figcaption></figure>')
        csv.append(f"{bid},,,")
    page = ("<!doctype html><meta charset=utf-8><title>Blind review</title><style>body{font-family:sans-serif;"
            "display:flex;flex-wrap:wrap;gap:12px}figure{margin:0;width:260px}img{max-width:260px;max-height:260px}"
            "</style><p style='width:100%'>For each image: name the main object, and say whether it is a physical "
            "object, something shown on a screen, or nothing in particular. Write your answers in "
            "review_sheet.csv. Do not open any other file in this folder.</p>" + "".join(rows))
    run.write_text("review_sheet.html", page)  # through the run directory, so the manifest lists them
    run.write_text("review_sheet.csv", "\n".join(csv) + "\n")
    run.write_json("review_key.json", key)


# ------------------------------------------------------------------- report
def render(out: dict) -> str:
    L = ["# SS-005 E3: Moondream verifier feasibility on S1 (development only)", "",
         "> Reference labels are the assistant's own post-hoc visual verdicts, **not independent**. S1 was already "
         "examined; nothing here is evidence of generalisation, deployment readiness or safety.", ""]
    if out["aborted"]:
        L += [f"**ABORTED:** {out['abort_reason']}", ""]
    m = out["metrics"]
    if m:
        L += [f"Claims evaluated: {m['n']} ({m['n_correct']} correct, {m['n_incorrect']} incorrect)", "",
              "| Reference \\ verifier | " + " | ".join(DECISIONS) + " |", "|---|" + "---|" * len(DECISIONS)]
        for r in ("correct", "incorrect"):
            L.append(f"| {r} | " + " | ".join(str(m["confusion"][r][d]) for d in DECISIONS) + " |")
        L += [""] + [f"- {k}: {json.dumps(m[k])}" for k in (
            "correct_supported", "false_rejection", "correct_uncertain", "wrong_claim_acceptance",
            "incorrect_rejected", "incorrect_uncertain", "coverage_definitive", "unparseable",
            "p1_passing_incorrect_rejected", "verifier_balanced_accuracy", "confidence_oracle", "temporal_oracle",
            "confusion_by_reference_subtype")]
        L += ["", f"Repeat agreement: {out['repeat_agreement']}",
              f"Feasibility: {json.dumps(out['feasibility'])}", ""]
    L += ["## Resources", "", "```", json.dumps(out["resources"], indent=1, default=str), "```", ""]
    if out["replay"]:
        L += ["## A / P1 / V1 replays", ""]
        for rec, r in out["replay"].items():
            L.append(f"- {rec}: A matches E1 {r['A_matches_E1']}; P1 identical except speech "
                     f"{r['P1_identical_except_speech']}; V1 identical except speech {r['V1_identical_except_speech']}; "
                     f"announcements A {len(r['announcements']['A'])}, P1 {len(r['announcements']['P1'])}, "
                     f"V1 {len(r['announcements']['V1'])}")
    L += ["", "## Per-claim decisions", "", "| ID | Recording | Frame | Label | Reference | Strong in 1 s | "
          "Decision | Response | Repeat | Description |", "|---|---|---|---|---|---|---|---|---|---|"]
    for s in out["sample"] + [out["diagnostic"]]:
        L.append(f"| {s['id']} | {s['recording'][3:7]} | {s['frame']} | {s['label']} | {s['reference']} | "
                 f"{s.get('strong_in_window', '-')} | {s.get('decision')} | {html.escape(str(s.get('response', '')))[:60]} | "
                 f"{s.get('repeat_decision')} | {html.escape(str(s.get('description', '')))[:60]} |")
    return "\n".join(L) + "\n"

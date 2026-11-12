"""SS-PERCEPTION-001 X4 pilot: frozen design data (docs/SS-PERCEPTION-001-X4.md).

Stage 1 only: no model, no image and no inference code is in this module. It
fixes, before any X4 output exists:
  - the candidate and its pins (weights SHA-256 to be pinned at approval);
  - the prompt vocabulary, derived by rule from public annotation names;
  - the familiar / unfamiliar / ambiguous category sets (LVIS v1 names);
  - the sealed DEV / HOLDOUT image split.

Familiar classes and their ACCEPT / AMBIGUOUS sets are the frozen X2a taxonomy
(second_sight_lab/x2a_taxonomy.py), reused unchanged.
"""

from __future__ import annotations

import hashlib
import re

from .x2a_taxonomy import EXACT_SYNSET, HOUSEHOLD_OOV

# ------------------------------------------------------------------ candidate (exactly one)
CANDIDATE = {
    "arm": "E1",
    "weights": "yoloe-26s-seg.pt",
    "url": "https://github.com/ultralytics/assets/releases/download/v8.4.0/yoloe-26s-seg.pt",
    "bytes": 31072171,                 # Content-Length, HEAD 2026-11-11
    "last_modified": "2026-04-16T07:47:57Z",  # replaced in place after the v8.4.0 release date
    "sha256": "48f24206bc8680d60cbbfa296b0140da849669b9515058b72f5a945142df0654",
    "sha256_source": "official ultralytics/assets v8.4.0 release metadata (api.github.com/repos/ultralytics/assets/releases/tags/v8.4.0), verified by the owner 2026-11-12; size 31,072,171 B matches the HEAD observation",
    "licence": "AGPL-3.0 (Ultralytics distribution; same as the runtime)",
    "mode": "text prompts (set_classes); prompt-free and visual prompts not used",
    "imgsz": 640, "precision": "FP32", "device": "cpu",
    "head": "default (one-to-many head with NMS), recorded from the loaded model",
}
TEXT_ENCODER = {
    "file": "mobileclip2_b.ts",
    "url": "https://github.com/ultralytics/assets/releases/download/v8.4.0/mobileclip2_b.ts",
    "bytes": 253794476,
    "last_modified": "2026-01-13T18:13:38Z",
    "sha256": "35d7f213e4d75f38514e4656ad3cb91158bd33e3805d8ac349f23b186f66982f",
    "sha256_source": "official ultralytics/assets v8.4.0 release metadata, verified by the owner 2026-11-12 (twice); not independently re-read (release metadata is refused to this session)",
    "use": "once, in the embed stage, to compute and freeze prompt embeddings; never at inference",
}
TOKENIZER = {
    "package": "clip (ultralytics/CLIP)", "commit": "7ffa84b3bfa40c42ecc1c77147a855e69cb2dd40",
    "licence": "AGPL-3.0", "deps": ("ftfy", "regex", "tqdm"),
    "install": "pinned commit archive, --no-deps, with hash-pinned ftfy, regex, tqdm, wcwidth",
}
ULTRALYTICS = {"version": "8.4.192", "wheel_sha256": "ebca69963cdd07e5a197a25dd04f8db9a685f947143b8defefc75c868bdfdb4d",
               "uploaded": "2026-10-28"}
BASELINE = {"arm": "B0", "source": "X1 archived live-setting claims (YOLO11n, conf > 0.55, max_det 10)",
            "inference": False}

# ------------------------------------------------------------------ vocabulary
COCO_PROMPTS = tuple(EXACT_SYNSET)     # the 80 COCO class names, exactly as YOLO11n names them


def lvis_prompt(name: str) -> str:
    """Prompt text from an LVIS category name: drop a parenthetical qualifier, underscores to spaces."""
    return re.sub(r"\s+", " ", re.sub(r"\(.*?\)", "", name).replace("_", " ")).strip()


# Unfamiliar items: coco.NOT_IN_COCO resolved in X2a (measurable items only), one prompt per LVIS category.
UNFAMILIAR_GROUPS = {item: tuple(cats) for item, cats in HOUSEHOLD_OOV.items()}
UNFAMILIAR_PROMPTS = {lvis_prompt(c): (item, c) for item, cats in UNFAMILIAR_GROUPS.items() for c in cats}
PROMPTS = COCO_PROMPTS + tuple(UNFAMILIAR_PROMPTS)

# Naming an annotated object of these categories with this item's prompt is neither right nor wrong.
UNFAMILIAR_AMBIGUOUS = {
    "toilet roll (SS-002 recordings)": ("paper_towel", "tissue_paper", "napkin"),
    "keys": ("keycard",),
    "wallet": ("pouch", "clutch_bag", "wristlet", "checkbook", "handbag"),
    "glasses": ("goggles",),
    "medicine packaging": ("bottle", "box", "packet", "carton", "canister", "jar"),
    "shoes": ("ski_boot", "ice_skate", "roller_skate", "Rollerblade", "sock", "flipper_(footwear)",
              "arctic_(type_of_shoe)"),
    "coat": ("jacket", "raincoat", "parka", "trench_coat", "lab_coat", "blazer", "cape", "cloak", "poncho",
             "ski_parka", "person"),
    "pen": ("pencil", "marker", "Sharpie", "crayon"),
    "plate": ("dish", "platter", "saucer", "tray", "bowl"),
}

# ------------------------------------------------------------------ operating rules (fixed)
LIVE_MAX_DET = 10
CACHE = {"conf": 0.001, "max_det": 300, "iou": 0.7}
ABSTAIN_MIN_SCORE = 0.25               # "object" without a name: [0.25, t_name); 0.25 = ByteTrack's new-track threshold
THRESHOLD_GRID = tuple(round(0.05 + 0.01 * i, 2) for i in range(91))   # 0.05 .. 0.95
MATCH_IOU, NEAR_IOU = 0.5, 0.1
B0_NAME_THRESHOLD = 0.55
BOOTSTRAP = {"resamples": 2000, "seed": 0}

# ------------------------------------------------------------------ split (sealed)
SPLIT_SALT = "ss-perception-001-x4-split-v1"
DEV_MODULUS = 4                        # DEV: hash mod 4 == 0 (about 25%); HOLDOUT: the rest


def split_of(image_id: int) -> str:
    h = int(hashlib.sha256(f"{SPLIT_SALT}:{int(image_id)}".encode()).hexdigest()[:16], 16)
    return "dev" if h % DEV_MODULUS == 0 else "holdout"


def split(image_ids) -> dict:
    out = {"dev": [], "holdout": []}
    for i in sorted(int(x) for x in image_ids):
        out[split_of(i)].append(i)
    return out


def split_digest(ids: list[int]) -> str:
    return hashlib.sha256(",".join(str(i) for i in sorted(ids)).encode()).hexdigest()

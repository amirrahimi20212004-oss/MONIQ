"""Teacher catalogue: candidates, their evidence, and whether they can load.

Facts come from the repository's own records (SS-LEARNING-001 §5.2). Digests
are the owner-verified official v8.4.0 release digests recorded by P2-A
(SS-PERCEPTION-002, commit 7bf8987). A teacher is loadable only with a pinned
digest and file size; nothing here downloads anything.

Families matter: teachers sharing training ancestry make correlated errors,
so their agreement is down-weighted and never counts as verification.
"""

from __future__ import annotations

from .base import TeacherSpec

COCO80 = (
    "person", "bicycle", "car", "motorcycle", "airplane", "bus", "train", "truck", "boat", "traffic light",
    "fire hydrant", "stop sign", "parking meter", "bench", "bird", "cat", "dog", "horse", "sheep", "cow",
    "elephant", "bear", "zebra", "giraffe", "backpack", "umbrella", "handbag", "tie", "suitcase", "frisbee",
    "skis", "snowboard", "sports ball", "kite", "baseball bat", "baseball glove", "skateboard", "surfboard",
    "tennis racket", "bottle", "wine glass", "cup", "fork", "knife", "spoon", "bowl", "banana", "apple",
    "sandwich", "orange", "broccoli", "carrot", "hot dog", "pizza", "donut", "cake", "chair", "couch",
    "potted plant", "bed", "dining table", "toilet", "tv", "laptop", "mouse", "remote", "keyboard", "cell phone",
    "microwave", "oven", "toaster", "sink", "refrigerator", "book", "clock", "vase", "scissors", "teddy bear",
    "hair drier", "toothbrush",
)

# The P2-A preprocessing (frozen there; reused here as the default teacher setting).
P2A_PREDICT = {"imgsz": 640, "conf": 0.001, "iou": 0.7, "max_det": 300, "agnostic_nms": True, "retina_masks": False}

CATALOGUE: dict[str, dict] = {
    "yolo11n-coco": {
        "spec": TeacherSpec(
            teacher_id="yolo11n-coco", version="v8.4.0", family="ultralytics-coco", task="detect",
            licence="AGPL-3.0", vocabulary=COCO80,
            weights={"name": "yolo11n.pt", "bytes": 5_613_764,
                     "sha256": "0ebbc80d4a7680d14987a577cd21342b65ecfd94632bd9a8da63ae6417644ee1"},
            config={**P2A_PREDICT, "agnostic_nms": False, "max_det": 100, "conf": 0.05}),
        "loader": "ultralytics.YOLO",
        "evidence": "production model; COCO indoor-class recall 35.1% (small 9.1%) X3 A0; ~32 ms/frame M2 CPU (SS-005)",
        "recommendation": "use",
    },
    "yolo26s-o365-seg": {
        "spec": TeacherSpec(
            teacher_id="yolo26s-o365-seg", version="v8.4.0", family="ultralytics-o365", task="segment",
            licence="AGPL-3.0", vocabulary=None,
            weights={"name": "yolo26s-objv1-seg.pt", "bytes": 24_002_461,
                     "sha256": "de0f73b0338e9cffbf7e4a505a0d715230192b7229db7a67e520564e92e041ef"},
            config={**P2A_PREDICT, "agnostic_nms": False}),
        "loader": "ultralytics.YOLO",
        "evidence": "P2-A pass on discovery headroom; median 0.187 s, peak 1,362 MB (P2-A A4); 365 Objects365 classes",
        "recommendation": "use (discovery and broad vocabulary hints)",
    },
    "yoloe-26s-pf": {
        "spec": TeacherSpec(
            teacher_id="yoloe-26s-pf", version="v8.4.0", family="ultralytics-yoloe", task="agnostic",
            licence="AGPL-3.0", class_agnostic=True,
            weights={"name": "yoloe-26s-seg-pf.pt", "bytes": 40_003_064,
                     "sha256": "01605da3f2e0e5325df45d5f5eef8e40b5b5c7d085399be3c33ac638258b150a"},
            config=dict(P2A_PREDICT)),
        "loader": "ultralytics.YOLOE",
        "evidence": "P2-A pass; median 0.339 s, peak 1,557 MB; naming NOT PROMISING (X4), so labels are ignored",
        "recommendation": "use for discovery only (weights replaced in place 2026-09-17: digest pin mandatory)",
    },
    "fastsam-s": {
        "spec": TeacherSpec(
            teacher_id="fastsam-s", version="v8.4.0", family="ultralytics-sam", task="agnostic",
            licence="AGPL-3.0 (Ultralytics distribution; original weights unverified)", class_agnostic=True,
            weights={"name": "FastSAM-s.pt", "bytes": 23_851_578,
                     "sha256": "c9f78716a81c7aff0d608ccc73e1b82ab3aaad86005049f6a92106a0be6d0844"},
            config=dict(P2A_PREDICT)),
        "loader": "ultralytics.FastSAM",
        "evidence": "P2-A pass; median 0.325 s, peak 1,367 MB; many background segments (walls, tables)",
        "recommendation": "optional discovery teacher",
    },
    "yolo11s-coco": {
        "spec": None, "loader": "ultralytics.YOLO",
        "evidence": "+5.0 recall points at matched precision over YOLO11n (X3)",
        "recommendation": "use one of YOLO11s/YOLO26s after an owner digest pin and download approval",
    },
    "grounding-dino-t": {
        "spec": None, "loader": None,
        "evidence": "SS-005: possible annotation pre-labeller with human correction; seconds per image on CPU [hypothesis]",
        "recommendation": "later: new dependency tree (transformers) needs approval; offline only",
    },
    "yolo-world": {
        "spec": None, "loader": None,
        "evidence": "licence conflict (GPL-3.0 vs Apache metadata), superseded by YOLOE (SS-005)",
        "recommendation": "not recommended",
    },
    "clip-verifier": {
        "spec": None, "loader": None,
        "evidence": "X1 NOT PROMISING: AUROC 0.695 < detector score 0.757",
        "recommendation": "not a correctness teacher",
    },
}


def loadable() -> dict[str, TeacherSpec]:
    return {k: v["spec"] for k, v in CATALOGUE.items() if v["spec"] is not None and v["spec"].weights}

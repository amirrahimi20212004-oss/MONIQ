"""The ten SS-002 controlled scenes.

Number keys pressed in the preview window are saved as markers on the frame
where they were pressed. Each scene lists what its markers mean, so the
recording carries the experimenter's own timing for ground-truth annotation.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Scene:
    scene_id: str
    title: str
    seconds: int
    camera: str
    steps: tuple[str, ...]
    markers: dict


COMMON_MARKERS = {"1": "action starts", "2": "action ends", "9": "anything unexpected"}

SCENES: dict[str, Scene] = {
    s.scene_id: s
    for s in (
        Scene(
            "S1", "Static tabletop: phone + toilet roll", 60, "fixed on stand",
            ("Plain tabletop. Phone screen-up, entirely in frame. Toilet roll standing apart from it.",
             "Camera fixed; no hands in view; nothing moves for 60 s."),
            {"9": "anything unexpected"},
        ),
        Scene(
            "S2", "Seated person at right edge", 60, "fixed on stand",
            ("Sit so roughly half your body is cut off by the right edge (as in the bt:55-72 run).",
             "Stay still for 60 s."),
            {"9": "anything unexpected"},
        ),
        Scene(
            "S3", "Seated person centred", 60, "fixed on stand",
            ("Sit centred with head and shoulders fully in frame.", "Stay still for 60 s."),
            {"9": "anything unexpected"},
        ),
        Scene(
            "S4", "Phone held in front of body", 60, "fixed on stand",
            ("Sit centred. At ~10 s raise a phone in front of your chest (press 1).",
             "Hold 10 s, lower it out of view (press 2). Repeat twice more."),
            COMMON_MARKERS,
        ),
        Scene(
            "S5", "Phone occluded by hand", 60, "fixed on stand",
            ("Phone alone on the desk.",
             "Cover it fully with a hand for ~1 s, then ~3 s, then ~6 s, 8 s apart.",
             "Press 1 when the hand covers it and 2 when it is uncovered."),
            {"1": "occlusion starts", "2": "occlusion ends", "9": "anything unexpected"},
        ),
        Scene(
            "S6", "Phone slid with still reference", 45, "fixed on stand",
            ("Phone and a cup on the desk; the cup never moves.",
             "Slide the phone slowly left to right over ~3 s (press 1 at start, 2 at stop).",
             "Wait 5 s, slide right to left. Repeat once."),
            COMMON_MARKERS,
        ),
        Scene(
            "S7", "Two identical cups swap places", 45, "fixed on stand",
            ("Two identical cups ~15 cm apart.",
             "Slowly swap their positions by hand, crossing paths (press 1 at start, 2 at end).",
             "Wait 10 s and swap back."),
            COMMON_MARKERS,
        ),
        Scene(
            "S8", "Camera pan over static objects", 45, "hand-held or stand rotated",
            ("Three static objects in view; nothing in the scene moves.",
             "Pan the camera slowly left ~20 degrees and back (press 1 at start, 2 at end).",
             "Wait 10 s and repeat."),
            COMMON_MARKERS,
        ),
        Scene(
            "S9", "Phone close to the lens", 45, "fixed on stand",
            ("Hold a phone ~20 cm from the lens, screen facing the camera, for 10 s (press 1, 2).",
             "Move it back to ~60 cm for 10 s. Repeat."),
            COMMON_MARKERS,
        ),
        Scene(
            "S10", "Empty scene", 30, "fixed on stand",
            ("Clear desk or empty wall; no people in view for 30 s.",),
            {"9": "anything unexpected"},
        ),
    )
}

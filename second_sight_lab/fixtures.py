"""Hand-constructed scoring fixtures with hand-calculated expected values.

Every expected number below was worked out by hand (derivations inline).
The example experiment re-scores these fixtures and fails if any score
disagrees, so a scoring regression cannot silently produce a report.
"""

from __future__ import annotations

from .schema import Frame, GroundTruth as G, Prediction as P

# ---------------------------------------------------------------- detection
# Frame A: two cups and a phone. Predictions: an exact cup, a duplicate of
#   the same cup (IoU 0.818 but already claimed -> FP), the second cup, and a
#   'remote' on the phone (wrong class -> FP; phone missed).
# Frame B: annotated but empty -> its cup prediction is a false positive.
# Frame C: NOT annotated -> skipped entirely, its prediction is not scored.
# Frame D: a cup ignore region absorbs a prediction; a person is found at 0.5.
TOY_DETECTION_V1 = (
    Frame("A", (G("cup", (0, 0, 10, 10)), G("cup", (20, 0, 30, 10)), G("phone", (50, 50, 60, 70))),
          (P("cup", (0, 0, 10, 10), 0.9), P("cup", (1, 0, 11, 10), 0.8),
           P("cup", (20, 0, 30, 10), 0.7), P("remote", (50, 50, 60, 70), 0.6))),
    Frame("B", (), (P("cup", (0, 0, 10, 10), 0.95),)),
    Frame("C", (), (P("cup", (0, 0, 10, 10), 0.99),), annotated=False),
    Frame("D", (G("cup", (100, 100, 200, 200), ignore=True), G("person", (0, 0, 50, 100))),
          (P("cup", (110, 110, 150, 150), 0.85), P("person", (0, 0, 50, 100), 0.5))),
)

# cup: positives 2; scored predictions by score: .95 FP, .9 TP, .8 FP, .7 TP
#   recall [0, .5, .5, 1], precision [0, .5, .333, .5] -> envelope all .5 -> AP .5
#   All TPs have IoU 1, so the same at every IoU threshold -> AP50:95 .5
# person: 1 positive, one exact TP -> AP 1.0. phone: 1 positive, none -> AP 0.
# remote: no ground truth -> AP None.  mAP over classes with GT = (0.5+1+0)/3.
# Operating threshold 0.55 (strict >): cup TP2 FP2 FN0; person .5 excluded
#   -> TP0 FN1; phone FN1; remote FP1.
# Confusion (class-agnostic optimal, > .55): cup->cup 2, phone->remote 1,
#   background->cup 2 (duplicate in A, frame B), person->background 1;
#   the cup inside the ignore region is excluded.
# Calibration, 10 bins, predictions excluding ignored/unannotated:
#   [.9,1): .95 F, .9 T -> |.5-.925| = .425 (n2); [.8,.9): .8 F -> .8;
#   [.7,.8): .7 T -> .3; [.6,.7): .6 F -> .6; [.5,.6): .5 T -> .5
#   ECE = (2*.425 + .8 + .3 + .6 + .5) / 6 = 0.508333...
TOY_DETECTION_V1_EXPECTED = {
    "summary.frames_scored": 3,
    "summary.frames_skipped_unannotated": 1,
    "summary.map50": 0.5,
    "summary.map50_95": 0.5,
    "summary.ignored_predictions": 1,
    "per_class.cup.ap50": 0.5,
    "per_class.cup.ap50_95": 0.5,
    "per_class.person.ap50": 1.0,
    "per_class.phone.ap50": 0.0,
    "per_class.remote.ap50": None,
    "per_class.cup.operating_point.tp": 2,
    "per_class.cup.operating_point.fp": 2,
    "per_class.cup.operating_point.fn": 0,
    "per_class.cup.operating_point.precision": 0.5,
    "per_class.person.operating_point.tp": 0,
    "per_class.person.operating_point.precision": None,
    "per_class.remote.operating_point.fp": 1,
    "per_class.remote.operating_point.recall": None,
    "confusion.cells": {"background": {"cup": 2}, "cup": {"cup": 2},
                        "person": {"background": 1}, "phone": {"remote": 1}},
    "calibration.ece": 3.05 / 6,
}

# ---------------------------------------------------------------- tracking
_a, _b, _far = (0, 0, 10, 10), (100, 0, 110, 10), (300, 300, 310, 310)


def _f(i, gts, preds):
    return Frame(f"t{i}", tuple(G("obj", box, track_id=tid) for tid, box in gts),
                 tuple(P("obj", box, 0.9, track_id=tid) for tid, box in preds))


# GT A in t0-t5; GT B in t0-t3. Tracker: id1 on A at t0,t1,t3 (missing t2),
# id3 on A at t4,t5 (switch), id2 on B t0-t3, false track id4 at t5.
#   TP 9, FN 1 (A at t2), FP 1 (id4), IDSW 1 (A: 1 -> 3), MOTA (9-1-1)/10 = .7
#   Frag: A tracked t0-t1, gap t2, t3-t5 -> 2 segments -> 1; B 0.  MT 2 (5/6, 4/4).
#   Identity: A-1 3 frames, A-3 2, B-2 4 -> best map A->1, B->2: IDTP 7;
#   IDFN 10-7 = 3, IDFP 10-7 = 3, IDF1 = 7/(7+1.5+1.5) = .7
TOY_TRACKING_V1 = (
    _f(0, [("A", _a), ("B", _b)], [("1", _a), ("2", _b)]),
    _f(1, [("A", _a), ("B", _b)], [("1", _a), ("2", _b)]),
    _f(2, [("A", _a), ("B", _b)], [("2", _b)]),
    _f(3, [("A", _a), ("B", _b)], [("1", _a), ("2", _b)]),
    _f(4, [("A", _a)], [("3", _a)]),
    _f(5, [("A", _a)], [("3", _a), ("4", _far)]),
)
TOY_TRACKING_V1_EXPECTED = {
    "clear.TP": 9, "clear.FN": 1, "clear.FP": 1, "clear.IDSW": 1, "clear.Frag": 1,
    "clear.MT": 2, "clear.PT": 0, "clear.ML": 0, "clear.MOTA": 0.7, "clear.MOTP": 1.0,
    "identity.IDTP": 7, "identity.IDFN": 3, "identity.IDFP": 3, "identity.IDF1": 0.7,
}


def lookup(result: dict, dotted: str):
    value = result
    for part in dotted.split("."):
        value = value[part]
    return value

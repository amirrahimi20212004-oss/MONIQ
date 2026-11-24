"""Spatial relationships: image-frame only, computed ON DEMAND (SS-SPATIAL-002).

Semantics are unchanged from SS-SPATIAL-001. "A left_of B" means A's box lies
entirely to the left of B's box in the IMAGE (A.x2 <= B.x1; touching counts). It
is not a physical statement: perspective, depth and camera roll all break that.
Physical relations (in_front_of, behind, inside, near, far) need depth and are
never produced; they are listed as unassessed, with the reason.

What changed: relations are no longer precomputed for every pair on every frame.
They are a pure function of the consumer view's objects, so a consumer asks for
what it needs:

- `derive_relations(objects, cfg)`              all relations among the given objects
- `derive_relations(objects, cfg, kinds=...)`   only some kinds
- `relations_of(target, objects, cfg)`          only those involving one object: O(n)

Callers select objects first (for example the few a haptic encoder will render),
which bounds the cost. Ordering is deterministic. This module does not import the
schema: it works on any objects with `entity_id`, `box` and `depth` attributes.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations, permutations
from typing import Iterable, Optional

from .coords import ImageBox
from .errors import CoordinateFrameError, ValidationError

RELATION_KINDS = ("left_of", "right_of", "above", "below", "overlapping", "adjacent_to", "contained_in", "between")
PAIR_KINDS = RELATION_KINDS[:-1]
DEPTH_RELATION_KINDS = ("in_front_of", "behind", "inside", "near", "far")


@dataclass(frozen=True)
class Relation:
    kind: str
    subject_id: str
    object_id: str
    frame: str                       # always "image": a relationship between image regions
    evidence: tuple                  # sorted (key, value) pairs
    third_id: Optional[str] = None   # for "between": subject lies between object_id and third_id

    def __post_init__(self) -> None:
        if self.kind not in RELATION_KINDS:
            raise ValidationError(f"relation kind must be one of {RELATION_KINDS}")
        if self.frame != "image":
            raise ValidationError("only image-frame relations exist")
        if self.subject_id == self.object_id or (self.kind == "between") != (self.third_id is not None):
            raise ValidationError(f"malformed {self.kind} relation")

    def as_dict(self) -> dict:
        return {"kind": self.kind, "subject": self.subject_id, "object": self.object_id, "third": self.third_id,
                "frame": self.frame, "evidence": dict(self.evidence)}


@dataclass(frozen=True)
class RelationConfig:
    # Adjacent: no overlap, overlap on the other axis, and gap <= this fraction of the
    # smaller box's size on the gap axis.
    adjacency_fraction: float = 0.25
    # "between" is evaluated over triples; above this many objects it is skipped (and reported).
    max_between_objects: int = 12

    def __post_init__(self) -> None:
        if not 0 <= self.adjacency_fraction <= 1:
            raise ValidationError("adjacency_fraction must lie in [0, 1]")
        if self.max_between_objects < 3:
            raise ValidationError("max_between_objects must be at least 3")


def _same_frame(a: ImageBox, b: ImageBox) -> None:
    if a.frame is not b.frame or a.size != b.size:
        raise CoordinateFrameError(f"cannot compare boxes from different frames ({a.size} vs {b.size})")


def _overlap_1d(a1: float, a2: float, b1: float, b2: float) -> float:
    return min(a2, b2) - max(a1, b1)


def pair_relations(a_id: str, a: ImageBox, b_id: str, b: ImageBox, cfg: RelationConfig,
                   kinds: Optional[frozenset] = None) -> list:
    """Directed relations from a to b that the boxes support (optionally only `kinds`)."""
    _same_frame(a, b)
    want = (lambda k: True) if kinds is None else kinds.__contains__
    out = []
    x_overlap = min(a.x2, b.x2) - max(a.x1, b.x1)
    y_overlap = min(a.y2, b.y2) - max(a.y1, b.y1)
    if a.x2 <= b.x1 and want("left_of"):
        out.append(Relation("left_of", a_id, b_id, "image", (("gap_px", round(b.x1 - a.x2, 6)),)))
    if a.x1 >= b.x2 and want("right_of"):
        out.append(Relation("right_of", a_id, b_id, "image", (("gap_px", round(a.x1 - b.x2, 6)),)))
    if a.y2 <= b.y1 and want("above"):  # image y grows downwards
        out.append(Relation("above", a_id, b_id, "image", (("gap_px", round(b.y1 - a.y2, 6)),)))
    if a.y1 >= b.y2 and want("below"):
        out.append(Relation("below", a_id, b_id, "image", (("gap_px", round(a.y1 - b.y2, 6)),)))
    if x_overlap > 0 and y_overlap > 0:
        if want("overlapping"):
            inter = x_overlap * y_overlap
            union = a.width * a.height + b.width * b.height - inter
            out.append(Relation("overlapping", a_id, b_id, "image", (("iou", round(inter / union, 6)),)))
        if want("contained_in") and a.x1 >= b.x1 and a.y1 >= b.y1 and a.x2 <= b.x2 and a.y2 <= b.y2:
            out.append(Relation("contained_in", a_id, b_id, "image",
                                (("note", "box containment in the image; not physical inside"),)))
    elif want("adjacent_to"):
        for gap, other_overlap, size in ((-x_overlap, y_overlap, min(a.width, b.width)),
                                         (-y_overlap, x_overlap, min(a.height, b.height))):
            if gap >= 0 and other_overlap > 0 and gap <= cfg.adjacency_fraction * size:
                out.append(Relation("adjacent_to", a_id, b_id, "image", (("gap_px", round(gap, 6)),)))
    return out


def _between(current: list) -> list:
    out = []
    for s in current:
        others = [o for o in current if o is not s]
        for left, right in combinations(others, 2):
            if right.box.x2 <= left.box.x1:
                left, right = right, left
            if (left.box.x2 <= s.box.x1 and s.box.x2 <= right.box.x1
                    and _overlap_1d(s.box.y1, s.box.y2, left.box.y1, left.box.y2) > 0
                    and _overlap_1d(s.box.y1, s.box.y2, right.box.y1, right.box.y2) > 0):
                out.append(Relation("between", s.entity_id, left.entity_id, "image",
                                    (("axis", "horizontal"),), third_id=right.entity_id))
    return out


def _sort(relations: list) -> tuple:
    relations.sort(key=lambda r: (r.kind, r.subject_id, r.object_id, r.third_id or ""))
    return tuple(relations)


def _kinds(kinds: Optional[Iterable[str]]) -> Optional[frozenset]:
    if kinds is None:
        return None
    kinds = frozenset(kinds)
    unknown = kinds - set(RELATION_KINDS)
    if unknown:
        raise ValidationError(f"unknown relation kind(s) {sorted(unknown)}"
                              + (" (physical relations need depth and are never produced)"
                                 if unknown & set(DEPTH_RELATION_KINDS) else ""))
    return kinds


def derive_relations(objects: Iterable, cfg: RelationConfig, kinds: Optional[Iterable[str]] = None) -> tuple:
    """All supported relations among `objects` (optionally only `kinds`), deterministically ordered."""
    want = _kinds(kinds)
    current = sorted(objects, key=lambda o: o.entity_id)
    pair_kinds = None if want is None else want - {"between"}
    out: list = []
    if pair_kinds is None or pair_kinds:
        for a, b in permutations(current, 2):
            out.extend(pair_relations(a.entity_id, a.box, b.entity_id, b.box, cfg, pair_kinds))
    if (want is None or "between" in want) and 3 <= len(current) <= cfg.max_between_objects:
        out.extend(_between(current))
    return _sort(out)


def relations_of(target, objects: Iterable, cfg: RelationConfig, kinds: Optional[Iterable[str]] = None) -> tuple:
    """Pairwise relations with `target` as subject or object: O(n). ("between" is not included.)"""
    want = _kinds(kinds)
    pair_kinds = None if want is None else want - {"between"}
    out: list = []
    for other in sorted(objects, key=lambda o: o.entity_id):
        if other.entity_id == target.entity_id:
            continue
        out.extend(pair_relations(target.entity_id, target.box, other.entity_id, other.box, cfg, pair_kinds))
        out.extend(pair_relations(other.entity_id, other.box, target.entity_id, target.box, cfg, pair_kinds))
    return _sort(out)


def unassessed(objects: tuple, cfg: RelationConfig, excluded: int = 0) -> tuple:
    """(kind, reason) pairs for relations the evidence cannot support among `objects`."""
    out = []
    if len(objects) > cfg.max_between_objects:
        out.append(("between", f"skipped: {len(objects)} objects exceeds max_between_objects "
                               f"({cfg.max_between_objects})"))
    if len(objects) >= 2:
        missing_depth = sum(1 for o in objects if not o.depth.known)
        if missing_depth:
            for kind in DEPTH_RELATION_KINDS:
                out.append((kind, f"requires depth; depth is unknown for {missing_depth} of {len(objects)} objects"))
    if excluded:
        out.append(("*", f"{excluded} object(s) not in the current view are excluded from relations"))
    return tuple(out)

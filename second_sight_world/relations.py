"""Spatial relationships, emitted only where the evidence supports them.

Every relation in ss.world/0.1 is an IMAGE-frame relation: a statement about
where two boxes lie in the picture. "A left_of B" means A's box lies entirely
to the left of B's box in the image. It does not mean A is physically to the
left of B in the room (perspective, depth and camera roll all break that).

Physical relations (in_front_of, behind, inside, near, far) need depth. No
depth source exists, so they are never emitted; the snapshot lists them as
unassessed, with the reason.

Relations are computed only between objects observed in the CURRENT frame.
A lost object's last-known box is from another moment and is never related
to current boxes.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations, permutations

from .coords import ImageBox
from .errors import CoordinateFrameError, ValidationError
from .schema import DEPTH_RELATION_KINDS, Relation, SpatialObject


@dataclass(frozen=True)
class RelationConfig:
    # Two boxes are adjacent if they do not overlap, overlap on the other axis,
    # and the gap is at most this fraction of the smaller box's size on the gap axis.
    adjacency_fraction: float = 0.25
    # "between" is evaluated over ordered triples; above this many objects it is skipped (and reported).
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


def pair_relations(a_id: str, a: ImageBox, b_id: str, b: ImageBox, cfg: RelationConfig) -> list[Relation]:
    """Directed relations from a to b that the boxes support."""
    _same_frame(a, b)
    out = []
    x_overlap = _overlap_1d(a.x1, a.x2, b.x1, b.x2)
    y_overlap = _overlap_1d(a.y1, a.y2, b.y1, b.y2)
    if a.x2 <= b.x1:
        out.append(Relation("left_of", a_id, b_id, "image", (("gap_px", round(b.x1 - a.x2, 6)),)))
    if a.x1 >= b.x2:
        out.append(Relation("right_of", a_id, b_id, "image", (("gap_px", round(a.x1 - b.x2, 6)),)))
    if a.y2 <= b.y1:  # image y grows downwards
        out.append(Relation("above", a_id, b_id, "image", (("gap_px", round(b.y1 - a.y2, 6)),)))
    if a.y1 >= b.y2:
        out.append(Relation("below", a_id, b_id, "image", (("gap_px", round(a.y1 - b.y2, 6)),)))
    if x_overlap > 0 and y_overlap > 0:
        inter = x_overlap * y_overlap
        union = a.width * a.height + b.width * b.height - inter
        out.append(Relation("overlapping", a_id, b_id, "image", (("iou", round(inter / union, 6)),)))
        if a.x1 >= b.x1 and a.y1 >= b.y1 and a.x2 <= b.x2 and a.y2 <= b.y2:
            out.append(Relation("contained_in", a_id, b_id, "image",
                                (("note", "box containment in the image; not physical inside"),)))
    else:
        for gap, other_overlap, size in ((-x_overlap, y_overlap, min(a.width, b.width)),
                                         (-y_overlap, x_overlap, min(a.height, b.height))):
            if gap >= 0 and other_overlap > 0 and gap <= cfg.adjacency_fraction * size:
                out.append(Relation("adjacent_to", a_id, b_id, "image", (("gap_px", round(gap, 6)),)))
    return out


def derive_relations(objects: tuple, cfg: RelationConfig) -> tuple[tuple, tuple]:
    """Return (relations, unassessed) for the given snapshot objects, deterministically ordered."""
    current = sorted((o for o in objects if isinstance(o, SpatialObject) and o.is_current and o.observed_now),
                     key=lambda o: o.object_id)
    relations: list[Relation] = []
    for a, b in permutations(current, 2):
        relations.extend(pair_relations(a.object_id, a.box, b.object_id, b.box, cfg))
    unassessed: list[tuple] = []
    if len(current) <= cfg.max_between_objects:
        for s in current:
            others = [o for o in current if o is not s]
            for left, right in combinations(others, 2):
                if right.box.x2 <= left.box.x1:
                    left, right = right, left
                if (left.box.x2 <= s.box.x1 and s.box.x2 <= right.box.x1
                        and _overlap_1d(s.box.y1, s.box.y2, left.box.y1, left.box.y2) > 0
                        and _overlap_1d(s.box.y1, s.box.y2, right.box.y1, right.box.y2) > 0):
                    relations.append(Relation("between", s.object_id, left.object_id, "image",
                                              (("axis", "horizontal"),), third_id=right.object_id))
    elif len(current) >= 3:
        unassessed.append(("between", f"skipped: {len(current)} objects exceeds max_between_objects "
                                      f"({cfg.max_between_objects})"))
    if len(current) >= 2:
        missing_depth = [o.object_id for o in current if not o.depth.known]
        if missing_depth:
            for kind in DEPTH_RELATION_KINDS:
                unassessed.append((kind, "requires depth; depth is unknown for "
                                         f"{len(missing_depth)} of {len(current)} current objects"))
    not_current = sum(1 for o in objects if not (o.is_current and o.observed_now))
    if not_current:
        unassessed.append(("*", f"{not_current} object(s) not observed in the current frame are excluded "
                                "from relations"))
    relations.sort(key=lambda r: (r.kind, r.subject_id, r.object_id, r.third_id or ""))
    return tuple(relations), tuple(unassessed)

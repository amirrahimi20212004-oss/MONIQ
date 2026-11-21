"""Protected-research guard (directive §16, SS-LEARNING-001 §0.1).

Every public image used by Second Sight research comes from COCO val2017
(P2-DEV, the sealed P2-TEST, X4 DEV and the sealed X4 HOLDOUT, all inside
LVIS minival) or COCO test2017 (the 80 P2-B study photographs of the P2-B.3
pilot). The guard therefore refuses those datasets as a whole, which needs no
protected id list and never opens one.

Three independent checks, all fail-closed:
1. dataset names (register names and aliases);
2. path patterns (research evidence, research caches and result folders,
   val2017/test2017 folders, COCO-style 12-digit file names);
3. optional SHA-256 deny lists the owner places in `<home>/protected/*.sha256`
   (sha256sum format). The engine never creates or reads protected ids itself.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable, Optional

from .util import ProtectedDataViolation

PROTECTED_DATASETS: dict[str, str] = {
    "coco_val2017": "COCO val2017 holds P2-DEV, the sealed P2-TEST and the sealed X4 holdout",
    "coco_test2017": "COCO test2017 is the source of the 80 P2-B study photographs (P2-B.3 pilot)",
    "lvis_v1_val": "LVIS v1 val (minival) holds X4 DEV and the sealed X4 holdout",
    "lvis_minival": "LVIS minival holds X4 DEV and the sealed X4 holdout",
    "x4_dev": "X4 DEV images (P2-DEV and P2-TEST are drawn from them)",
    "x4_holdout": "sealed X4 HOLDOUT (3,564 images)",
    "p2_dev": "P2-DEV (P2-A evidence)",
    "p2_test": "sealed P2-TEST (631 images)",
    "p2_gt": "P2-GT human exhaustiveness benchmark",
    "p2b_pilot_selection": "the 80 P2-B study photographs and practice images",
    "p2b_study": "P2-B study images",
    "ss_d1_holdout": "sealed SS-D1 holdout recordings",
}

ALIASES = {re.sub(r"[^a-z0-9]", "", k): k for k in PROTECTED_DATASETS}

PATH_PATTERNS: tuple[tuple[re.Pattern, str], ...] = tuple(
    (re.compile(p, re.I), why) for p, why in (
        (r"(^|/)research_evidence(/|$)", "committed research evidence archive"),
        (r"(^|/)lab_cache/(x1|x2a|x3|x4|p2a|p2b|ss004|ss005)(/|$)", "research cache"),
        (r"(^|/)lab_results/(x1|x2a|x3|x4|p2a|p2b)", "research results"),
        (r"(^|/)(val2017|test2017)(/|$)", "COCO val2017/test2017 folder"),
        (r"p2b[-_ ]?pilot", "P2-B pilot material"),
        (r"(^|/)(p2b|p2-b)(/|$)", "P2-B material"),
        (r"(^|/)Second-Sight-data/(coco|lvis)(/|$)", "research COCO/LVIS data folder"),
        (r"x4[-_ ]?holdout|p2[-_ ]?test|ss[-_ ]?d1[-_ ]?holdout", "sealed set"),
    )
)

COCO_FILE_NAME = re.compile(r"^\d{12}\.(jpe?g|png)$", re.I)
SHA256_LINE = re.compile(r"^([0-9a-f]{64})\b")


def normalise_dataset(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


class ProtectedGuard:
    def __init__(self, deny_sha256: Iterable[str] = (), deny_sources: Iterable[str] = ()) -> None:
        self.deny_sha256 = {d.lower() for d in deny_sha256}
        self.deny_lists: list[str] = []
        self.extra_sources = {normalise_dataset(s) for s in deny_sources}

    @classmethod
    def from_home(cls, home: Optional[Path]) -> "ProtectedGuard":
        guard = cls()
        folder = Path(home) / "protected" if home else None
        if folder and folder.is_dir():
            for path in sorted(folder.glob("*.sha256")):
                for line in path.read_text().splitlines():
                    m = SHA256_LINE.match(line.strip().lower())
                    if m:
                        guard.deny_sha256.add(m.group(1))
                guard.deny_lists.append(path.name)
        return guard

    def check_dataset(self, name: Optional[str]) -> None:
        if not name:
            return
        key = normalise_dataset(name)
        if key in ALIASES:
            raise ProtectedDataViolation(f"dataset {name!r} is protected research data: {PROTECTED_DATASETS[ALIASES[key]]}")
        if key in self.extra_sources:
            raise ProtectedDataViolation(f"dataset {name!r} is on the owner's protected list")
        for alias, canonical in ALIASES.items():
            if alias in key and len(alias) >= 6:
                raise ProtectedDataViolation(f"dataset {name!r} looks like protected {canonical!r}: {PROTECTED_DATASETS[canonical]}")

    def check_path(self, path: Path, allow_coco_file_names: bool = False) -> None:
        text = str(Path(path).expanduser()).replace("\\", "/")
        for pattern, why in PATH_PATTERNS:
            if pattern.search(text):
                raise ProtectedDataViolation(f"{path}: path matches protected research location ({why})")
        if not allow_coco_file_names and COCO_FILE_NAME.match(Path(text).name):
            raise ProtectedDataViolation(
                f"{path}: COCO-style file name; COCO val2017 and test2017 are protected research data. "
                "Register a non-protected COCO split explicitly (allow_coco_file_names, with an approval) if intended")

    def check_sha256(self, digest: str) -> None:
        if digest.lower() in self.deny_sha256:
            raise ProtectedDataViolation(f"image SHA-256 {digest[:12]}… is on a protected deny list")

    def check_item(self, *, path: Path, sha256: str, dataset: Optional[str], allow_coco_file_names: bool = False) -> None:
        self.check_dataset(dataset)
        self.check_path(path, allow_coco_file_names)
        self.check_sha256(sha256)

"""Check requirement traceability between MONIQ documents.

    python3 tools/moniq_trace_check.py

Every requirement ID defined in MONIQ/docs/SYSTEM_REQUIREMENTS.md (a table row
starting "| SR-XXX-NN |") must appear in the traceability section of
MONIQ/docs/TECHNICAL_ARCHITECTURE.md, and every SR ID the architecture cites
must be defined. Exit status 0 when consistent, 1 otherwise.
"""

from __future__ import annotations

import os
import re
import sys
from typing import Iterable, Optional, Sequence, Set, Tuple

DEFINE = re.compile(r"^\|\s*(SR-[A-Z]+-\d+)\s*\|", re.M)
CITE = re.compile(r"\bSR-[A-Z]+-\d+\b")
TRACE_HEADING = re.compile(r"^##\s+\d+\.\s+Requirement traceability\s*$", re.M)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REQS = os.path.join(ROOT, "MONIQ", "docs", "SYSTEM_REQUIREMENTS.md")
ARCH = os.path.join(ROOT, "MONIQ", "docs", "TECHNICAL_ARCHITECTURE.md")


def defined_ids(text: str) -> Set[str]:
    return set(DEFINE.findall(text))


def trace_section(text: str) -> str:
    match = TRACE_HEADING.search(text)
    if not match:
        raise ValueError("no '## N. Requirement traceability' section")
    rest = text[match.end():]
    nxt = re.search(r"^##\s", rest, re.M)
    return rest[: nxt.start()] if nxt else rest


def check(reqs_text: str, arch_text: str) -> Tuple[Set[str], Set[str]]:
    """Return (untraced, undefined)."""
    defined = defined_ids(reqs_text)
    traced = set(CITE.findall(trace_section(arch_text)))
    cited_anywhere = set(CITE.findall(arch_text))
    return defined - traced, cited_anywhere - defined


def _sorted(ids: Iterable[str]) -> str:
    return ", ".join(sorted(ids)) or "none"


def main(argv: Optional[Sequence[str]] = None) -> int:
    with open(REQS, encoding="utf-8") as f:
        reqs = f.read()
    with open(ARCH, encoding="utf-8") as f:
        arch = f.read()
    untraced, undefined = check(reqs, arch)
    print("Requirements defined: %d" % len(defined_ids(reqs)))
    print("Untraced (defined, not in architecture traceability): %s" % _sorted(untraced))
    print("Undefined (cited in architecture, not defined): %s" % _sorted(undefined))
    return 1 if untraced or undefined else 0


if __name__ == "__main__":
    sys.exit(main())

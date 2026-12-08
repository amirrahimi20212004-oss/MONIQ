"""Tests for tools/moniq_trace_check.py, plus the live check on the real documents."""

from __future__ import annotations

import unittest

from tools import moniq_trace_check as trace

REQS = """
| ID | Requirement |
|---|---|
| SR-COM-01 | captions |
| SR-ENV-02 | alarm |
Text mentioning SR-XYZ-99 is not a definition.
"""

ARCH_OK = """
## 2. Layers
Uses SR-COM-01.
## 10. Requirement traceability
| SR-COM-01 | L1 |
| SR-ENV-02 | L3 |
## 11. Next
"""


class TraceTests(unittest.TestCase):
    def test_definitions_only_from_table_rows(self):
        self.assertEqual(trace.defined_ids(REQS), {"SR-COM-01", "SR-ENV-02"})

    def test_consistent(self):
        self.assertEqual(trace.check(REQS, ARCH_OK), (set(), set()))

    def test_untraced_requirement_detected(self):
        arch = ARCH_OK.replace("| SR-ENV-02 | L3 |\n", "")
        self.assertEqual(trace.check(REQS, arch), ({"SR-ENV-02"}, set()))

    def test_citation_outside_trace_section_does_not_count_as_traced(self):
        arch = ARCH_OK.replace("| SR-ENV-02 | L3 |\n", "") + "\nSR-ENV-02 mentioned later.\n"
        self.assertEqual(trace.check(REQS, arch)[0], {"SR-ENV-02"})

    def test_undefined_citation_detected(self):
        arch = ARCH_OK.replace("Uses SR-COM-01.", "Uses SR-COM-09.")
        self.assertEqual(trace.check(REQS, arch)[1], {"SR-COM-09"})

    def test_missing_section_is_an_error(self):
        with self.assertRaises(ValueError):
            trace.check(REQS, "## 1. Nothing\n")

    def test_repository_documents_are_consistent(self):
        self.assertEqual(trace.main(), 0)


if __name__ == "__main__":
    unittest.main()

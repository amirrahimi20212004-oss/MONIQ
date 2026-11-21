"""SS-LEARNING-001 isolation: the engine adds files and never changes existing ones.

Pins directive §16 ("do not change production behaviour", "do not modify
protected research artefacts") as a test: relative to the base commit, the
only differences are added files under the engine's own paths, and nothing in
the runtime or lab imports the engine.
"""

from __future__ import annotations

import re
import subprocess
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
BASE_COMMIT = "6e68f36ab955e2a5e2e7e3378f453b52e4a5bd0c"  # main when SS-LEARNING-001 started
ALLOWED = (re.compile(r"^second_sight_learning/"), re.compile(r"^tests/test_learning_[a-z0-9_]+\.py$"),
           re.compile(r"^docs/SS-LEARNING-001\.md$"))
RUNTIME_AND_LAB = ("second_sight.py", "second_sight_v03.py", "second_sight_core", "second_sight_diag",
                   "second_sight_lab", "tools", "benchmarks")
RESEARCH_MODULES = ("p2a", "p2b", "p2b_pilot", "p2b_pilot_synthetic", "p2b_synthetic", "x1", "x2a", "x2a_taxonomy",
                    "x3", "x3_posthoc", "x4", "x4_design", "x4_stages")


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=PROJECT, capture_output=True, text=True, check=True).stdout


class IsolationTests(unittest.TestCase):
    def setUp(self) -> None:
        try:
            git("cat-file", "-e", f"{BASE_COMMIT}^{{commit}}")
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("base commit not available (shallow or non-Git checkout)")

    def test_only_added_files_under_engine_paths(self) -> None:
        changed = [line.split("\t") for line in git("diff", "--name-status", BASE_COMMIT).splitlines() if line]
        untracked = [["A", p] for p in git("ls-files", "--others", "--exclude-standard").splitlines() if p]
        problems = []
        for status, *paths in changed + untracked:
            path = paths[-1]
            if status != "A":
                problems.append(f"{status} {path} (existing file changed)")
            elif not any(p.match(path) for p in ALLOWED):
                problems.append(f"A {path} (outside the engine's paths)")
        self.assertEqual(problems, [], "SS-LEARNING-001 may only add files under its own paths")

    def test_runtime_and_lab_never_import_the_engine(self) -> None:
        offenders = []
        for root in RUNTIME_AND_LAB:
            target = PROJECT / root
            files = [target] if target.is_file() else sorted(target.rglob("*.py")) if target.exists() else []
            for path in files:
                if "second_sight_learning" in path.read_text(encoding="utf-8", errors="replace"):
                    offenders.append(str(path.relative_to(PROJECT)))
        self.assertEqual(offenders, [])

    def test_engine_never_imports_research_modules(self) -> None:
        pattern = re.compile(r"(from\s+second_sight_lab(\.|\s+import\s+)|import\s+second_sight_lab\.)"
                             r"\s*(" + "|".join(RESEARCH_MODULES) + r")\b")
        offenders = [str(p.relative_to(PROJECT)) for p in sorted((PROJECT / "second_sight_learning").rglob("*.py"))
                     if pattern.search(p.read_text(encoding="utf-8"))]
        self.assertEqual(offenders, [])


if __name__ == "__main__":
    unittest.main()

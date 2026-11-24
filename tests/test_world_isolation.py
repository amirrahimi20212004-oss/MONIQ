"""SS-SPATIAL-001: the world model is isolated from the runtime, the lab and the learning engine."""

from __future__ import annotations

import ast
import re
import subprocess
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
BASE_COMMIT = "6e68f36ab955e2a5e2e7e3378f453b52e4a5bd0c"  # main when SS-SPATIAL-001 began (also the base of 002)
ALLOWED = (re.compile(r"^second_sight_world/"), re.compile(r"^tests/test_world_[a-z0-9_]+\.py$"),
           re.compile(r"^tests/world_support\.py$"), re.compile(r"^benchmarks/bench_world\.py$"),
           re.compile(r"^docs/SS-SPATIAL-001-IMPLEMENTATION\.md$"),
           re.compile(r"^docs/SS-SPATIAL-002-REMEDIATION\.md$"),
           re.compile(r"^docs/IVP-SPATIAL-001-INDEPENDENT-AUDIT\.md$"))
FORBIDDEN_IMPORTS = ("cv2", "ultralytics", "torch", "numpy", "requests", "urllib", "http", "socket",
                     "second_sight_lab", "second_sight_learning", "second_sight_diag", "second_sight_v03")


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=PROJECT, capture_output=True, text=True, check=True).stdout


def imported_modules(path: Path) -> set:
    tree = ast.parse(path.read_text())
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.add(node.module.split(".")[0])
    return names


class IsolationTests(unittest.TestCase):
    def test_only_added_files_under_spatial_paths(self) -> None:
        try:
            git("cat-file", "-e", f"{BASE_COMMIT}^{{commit}}")
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("base commit not available")
        changed = [line.split("\t") for line in git("diff", "--name-status", BASE_COMMIT).splitlines() if line]
        untracked = [["A", p] for p in git("ls-files", "--others", "--exclude-standard").splitlines() if p]
        problems = [f"{s} {p[-1]}" for s, *p in changed + untracked
                    if s != "A" or not any(r.match(p[-1]) for r in ALLOWED)]
        self.assertEqual(problems, [], "SS-SPATIAL-001 may only add files under its own paths")

    def test_existing_code_never_imports_the_world_model(self) -> None:
        offenders = []
        for path in PROJECT.rglob("*.py"):
            rel = path.relative_to(PROJECT).as_posix()
            if rel.startswith(("second_sight_world/", ".venv/")) or rel.startswith("tests/test_world_") \
                    or rel in ("tests/world_support.py", "benchmarks/bench_world.py"):
                continue
            if "second_sight_world" in imported_modules(path):
                offenders.append(rel)
        self.assertEqual(offenders, [])

    def test_world_model_has_no_hardware_model_or_network_imports(self) -> None:
        for path in (PROJECT / "second_sight_world").rglob("*.py"):
            bad = imported_modules(path) & set(FORBIDDEN_IMPORTS)
            self.assertEqual(bad, set(), f"{path.name} imports {bad}")


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""Pure-stdlib unit tests for render_myosuite_natural_gait_biomechanics.py."""
from __future__ import annotations

import ast
import pathlib
import subprocess
import sys
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
TARGET = SCRIPT_DIR / "render_myosuite_natural_gait_biomechanics.py"


class TestRenderMyoSuiteNaturalGaitBiomechanics(unittest.TestCase):
    def test_pure_stdlib_top_level_imports(self) -> None:
        tree = ast.parse(TARGET.read_text(encoding="utf-8"))
        stdlib = set(sys.stdlib_module_names)
        for node in tree.body:
            if isinstance(node, ast.Import):
                for a in node.names:
                    self.assertIn(a.name.split(".")[0], stdlib)
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                self.assertIn(node.module.split(".")[0], stdlib)

    def test_cli_help_works_without_heavy_deps(self) -> None:
        proc = subprocess.run([sys.executable, str(TARGET), "--help"], capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("7-principle", proc.stdout.lower())


if __name__ == "__main__":
    unittest.main()

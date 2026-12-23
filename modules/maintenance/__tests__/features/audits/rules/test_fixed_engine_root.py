"""Tests of the audit `fixed_engine_root`: a script that works on the engine's files at a place of its own finding is a finding, and one that can be given the place, or asks nothing of the files, is none."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import List

from baseline.features.modules.module_code import import_module_file
from lib.runs.runs import ENTRY_SCRIPT_FILE_NAME

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

fixed_engine_root = import_module_file(RULES_FOLDER / "fixed_engine_root.py")

# CONSTANTS ---------------------------------------------------------------- #

IMPORTS = "import argparse, os, sys\nfrom pathlib import Path\nfrom baseline.file_names import ENGINE_ROOT\n"
GUARD = '\nif __name__ == "__main__":\n    main()\n'

# HELPERS ---------------------------------------------------------------- #


def lines_of(code: str, guard: str = GUARD, name: str = "modules/shop/tidy.py") -> List[int]:
    """Write a script two folders below a made-up engine, and give the line of each finding on it, counted from the end of its imports."""
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(IMPORTS + code + "\n" + guard, encoding="utf-8")
        return [finding.line - IMPORTS.count("\n") for finding in fixed_engine_root.fixed_engine_root_findings([folder / name], folder, folder)]


# CORE - TESTS ---------------------------------------------------------------- #


class FixedEngineRootTest(unittest.TestCase):
    def test_a_script_that_works_the_folder_out_itself_is_found(self) -> None:
        for code, line in (
            ("def main():\n    print(list(Path(ENGINE_ROOT).iterdir()))", 2),
            ('def main():\n    tidy(os.path.join(ENGINE_ROOT, "docs"))', 2),
            ('ROOT = Path(__file__).resolve().parents[2]\n\n\ndef main():\n    print(ROOT / "docs")', 5),
            ("def main():\n    here = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))\n    print(os.listdir(here))", 3),
            ('def main():\n    tidy(os.environ["ENGINE_ROOT"])', 2),
            ("def main():\n    tidy(script_engine_root(os.environ))", 2),
            ('def main():\n    parser = argparse.ArgumentParser()\n    parser.add_argument("--dry-run")\n    tidy(ENGINE_ROOT)', 4),
        ):
            with self.subTest(code=code):
                self.assertEqual(lines_of(code), [line])

    def test_a_script_that_can_be_given_the_place_is_no_finding(self) -> None:
        for code in (
            'def main():\n    parser.add_argument("--engine-root", default=ENGINE_ROOT)\n    tidy(parser.parse_args().engine_root)',
            'def main():\n    parser.add_argument("--profile")\n    tidy(ENGINE_ROOT, parser.parse_args().profile)',
            "def main(argv=None, engine_root=None):\n    tidy(engine_root or ENGINE_ROOT)",
        ):
            with self.subTest(code=code):
                self.assertEqual(lines_of(code), [])

    def test_a_use_that_asks_nothing_of_the_engines_files_is_no_finding(self) -> None:
        for code in (
            "sys.path.insert(0, ENGINE_ROOT)\n\n\ndef main():\n    pass",
            'def main():\n    start([sys.executable, os.path.join(ENGINE_ROOT, "engine.py")])',
            "def main():\n    print(is_inside(os.getcwd(), ENGINE_ROOT))",
            'def main():\n    print(Path(__file__).resolve().parents[1] / "docs")',
        ):
            with self.subTest(code=code):
                self.assertEqual(lines_of(code), [])

    def test_a_file_that_is_no_script_and_the_entry_script_are_no_finding(self) -> None:
        code = "def main():\n    tidy(ENGINE_ROOT)"
        self.assertEqual(lines_of(code, guard=""), [])
        self.assertEqual(lines_of(code, name=ENTRY_SCRIPT_FILE_NAME), [])


if __name__ == "__main__":
    unittest.main()

"""Tests of the audit `newer_python`: a line that a given oldest version of Python cannot read or run is a finding, and a line that asks for the version, handles the absence, or is never evaluated is none."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import List, Tuple

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

newer_python = import_module_file(RULES_FOLDER / "newer_python.py")

# CONSTANTS ---------------------------------------------------------------- #

OLDEST = (3, 9)
FUTURE_IMPORT = "from __future__ import annotations\n"

# HELPERS ---------------------------------------------------------------- #


def lines_of(code: str, oldest: Tuple[int, ...] = OLDEST) -> List[int]:
    """Write a Python file, and give the line of each finding on it."""
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        (folder / "oven.py").write_text(code + "\n", encoding="utf-8")
        return [finding.line for finding in newer_python.newer_python_findings([folder / "oven.py"], folder, oldest)]


# CORE - TESTS ---------------------------------------------------------------- #


class NewerPythonTest(unittest.TestCase):
    def test_a_newer_form_of_the_language_is_found(self) -> None:
        for code in (
            "match tray:\n    case 1:\n        pass",
            "try:\n    bake()\nexcept* ValueError:\n    pass",
            "type Tray = int",
            "def bake[T](tray: T): pass",
            "heat = trays[*places]",
            "def bake(*trays: *Trays): pass",
            "text = f\"{tray[\"name\"]}\"",
            "text = f\"{'\\n'.join(trays)}\"",
        ):
            with self.subTest(code=code):
                self.assertEqual(len(lines_of(code)), 1)

    def test_a_form_that_the_oldest_version_reads_is_no_finding(self) -> None:
        for code in ("heat = trays[(*places,)]", "text = f\"{tray['name']}\" f'{rack[\"name\"]}'", "text = f'''{tray['name']}\\n'''", "with (open(one) as a, open(two) as b):\n    pass", "both = one | two"):
            with self.subTest(code=code):
                self.assertEqual(lines_of(code), [])

    def test_a_union_is_found_where_the_code_evaluates_it(self) -> None:
        for code in ("def heat(tray: str | None): pass", "class Tray:\n    size: Size | Width = 1", "Size = int | float", "from typing import List\nSize = List[int] | None", "def check(tray):\n    return isinstance(tray, Rack | Shelf)"):
            with self.subTest(code=code):
                self.assertEqual(len(lines_of(code)), 1)
        for code in (f"{FUTURE_IMPORT}def heat(tray: str | None) -> int | None: pass", "def heat():\n    size: int | None = 1", 'def heat(tray: "str | None"): pass', "flags = READ | WRITE | 4"):
            with self.subTest(code=code):
                self.assertEqual(lines_of(code), [])

    def test_a_newer_part_of_the_library_is_found(self) -> None:
        for code, line in (
            ("from itertools import pairwise", 1),
            ("import importlib.resources.abc", 1),
            ("import datetime as dates\nnow = dates.datetime.now(dates.UTC)", 2),
            ("rows = zip(names, sizes, strict=True)", 1),
            ("from dataclasses import dataclass\n@dataclass(frozen=True, slots=True)\nclass Tray:\n    size: int", 2),
            ("for folder in place.walk():\n    pass", 1),
            ("import traceback\ntraceback.print_exception(error)", 2),
            ("raise ExceptionGroup('trays', errors)", 1),
        ):
            with self.subTest(code=code):
                self.assertEqual(lines_of(code), [line])

    def test_a_name_of_the_files_own_and_an_older_use_are_no_finding(self) -> None:
        for code in (
            "def anext(rows):\n    return rows[0]\nfirst = anext(rows)",
            "import os\nfor folder in os.walk(place):\n    pass",
            "rows = zip(names, sizes)\nrows = read(strict=True)",
            "import traceback\ntraceback.print_exception(kind, error, trace)",
            'import sys\nnames = getattr(sys, "stdlib_module_names", None)',
        ):
            with self.subTest(code=code):
                self.assertEqual(lines_of(code), [])

    def test_code_that_asks_for_the_version_or_handles_the_absence_is_no_finding(self) -> None:
        for code in (
            "import sys\nif sys.version_info >= (3, 11):\n    from datetime import UTC\nelse:\n    UTC = None",
            "try:\n    from itertools import pairwise\nexcept ImportError:\n    pairwise = None",
            'import sys\nif hasattr(sys, "exception"):\n    error = sys.exception()',
            "import sys\ndef called():\n    if sys.version_info < (3, 10):\n        return []\n    return sys.orig_argv",
            "from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    from typing import Self",
        ):
            with self.subTest(code=code):
                self.assertEqual(lines_of(code), [])

    def test_only_what_is_newer_than_the_version_given_is_found(self) -> None:
        code = "from itertools import batched, pairwise"
        self.assertEqual([len(lines_of(code, oldest)) for oldest in ((3, 9), (3, 10), (3, 12))], [2, 1, 0])


if __name__ == "__main__":
    unittest.main()

"""Tests of the audit `session_exits`: a line that ends the process is a finding in code that a session runs, and none in a script of its own."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import Sequence, Set

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

session_exits = import_module_file(RULES_FOLDER / "session_exits.py")

# CONSTANTS ---------------------------------------------------------------- #

ENDS = (
    "import sys\nsys.exit(1)",
    "import os\nos._exit(1)",
    "from sys import exit as leave\nleave()",
    "\nraise SystemExit",
    '\nraise SystemExit("no shop")',
    "\nquit()",
    '\nif __name__ == "__main__": raise SystemExit(main())',
)
GOES_ON = (
    "def exit():\n    return 1\n\n\nexit()",
    "def leave(exit):\n    exit()",
    "door.exit()",
    "try:\n    step()\nexcept SystemExit as error:\n    report(error)",
    'raise ValueError("no shop")',
)

SESSION_PLACES = ("lib/names/names.py", "baseline/features/wiring/wire.py", "baseline/features/entry_points/read.py", "house/features/oven/bake.py", "house/features/oven/wiring/shared/connectors.py", "house/wiring/brandx/connectors.py")
SCRIPT_PLACES = ("engine.py", f"{session_exits.ENTRY_FOLDER.as_posix()}/script.py", f"{session_exits.ENTRY_FOLDER.as_posix()}/scripts/run.py", "house/content/skills/oven/scripts/bake.py", "house/features/oven/wiring/brandx/answer.py", "house/__tests__/test_bake.py")

# HELPERS ---------------------------------------------------------------- #


def places_found(places: Sequence[str], text: str, scripts: Sequence[str] = ()) -> Set[str]:
    """Write a text to each place under an engine's root, and give the places with a finding in line 2."""
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        for place in places:
            (root / place).parent.mkdir(parents=True, exist_ok=True)
            (root / place).write_text(text + "\n", encoding="utf-8")
        return {finding.path for finding in session_exits.session_exit_findings([root / place for place in places], root, root, [root / script for script in scripts]) if finding.line == 2}


# CORE - TESTS ---------------------------------------------------------------- #


class SessionExitsTest(unittest.TestCase):
    def test_each_way_to_end_the_process_is_found(self) -> None:
        for text in ENDS:
            with self.subTest(text):
                self.assertEqual(places_found(["shop.py"], text), {"shop.py"})

    def test_a_function_of_the_same_name_and_another_error_end_nothing(self) -> None:
        for text in GOES_ON:
            with self.subTest(text), tempfile.TemporaryDirectory() as temporary:
                path = Path(temporary) / "shop.py"
                path.write_text(text, encoding="utf-8")
                self.assertEqual(session_exits.session_exit_findings([path], Path(temporary), Path(temporary)), [])

    def test_only_a_script_the_entry_and_the_wiring_of_a_brand_may_end_the_process(self) -> None:
        self.assertEqual(places_found([*SESSION_PLACES, *SCRIPT_PLACES], ENDS[0]), set(SESSION_PLACES))

    def test_a_file_that_the_module_names_as_a_script_may_end_the_process_wherever_it_sits(self) -> None:
        self.assertEqual(places_found(SESSION_PLACES, ENDS[0], SESSION_PLACES[-3:-2]), set(SESSION_PLACES) - set(SESSION_PLACES[-3:-2]))


if __name__ == "__main__":
    unittest.main()

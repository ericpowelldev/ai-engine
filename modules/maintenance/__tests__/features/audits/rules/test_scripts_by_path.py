"""Tests of the audit `scripts_by_path`: a text that starts a script by its path or file name is a finding, and one that names the placeholder, speaks of the script, or starts another program is none."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import List

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

scripts_by_path = import_module_file(RULES_FOLDER / "scripts_by_path.py")

# HELPERS ---------------------------------------------------------------- #


def lines_of(text: str) -> List[int]:
    """Write a text of a skill, and give the line of each finding on it, where the scripts are `weigh.py`, `bake.sh`, and the entry script."""
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        (folder / "README.md").write_text(text + "\n", encoding="utf-8")
        return [finding.line for finding in scripts_by_path.scripts_by_path_findings([folder / "README.md"], folder, {"weigh.py", "bake.sh", "engine.py"})]


def document_lines_of(text: str) -> List[int]:
    """Write a document, and give the line of each finding on it, where the scripts that the entry script can start are `weigh.py` and `bake.sh`."""
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        (folder / "shop.md").write_text(text + "\n", encoding="utf-8")
        return [finding.line for finding in scripts_by_path.scripts_by_path_findings([], folder, set(), [folder / "shop.md"], {"weigh.py", "bake.sh"})]


# CORE - TESTS ---------------------------------------------------------------- #


class ScriptsByPathTest(unittest.TestCase):
    def test_a_command_with_the_path_of_a_script_is_found(self) -> None:
        for text in (
            "Weigh it with `python3 scripts/weigh.py --all`.",
            'Weigh it with `python3 -B "$SKILL/scripts/weigh.py"`.',
            "1. `bash <module>/features/oven/bake.sh now`",
            "Weigh it with `python3 {{FILE:scripts/weigh.py}}`.",
            "To weigh all: `scripts/weigh.py --all`.",
        ):
            with self.subTest(text=text):
                self.assertEqual(lines_of(text), [1])

    def test_a_step_that_has_the_reader_run_a_script_by_its_name_is_found(self) -> None:
        for text in ("Then run `scripts/weigh.py`.", "Start the helper `./bake.sh`, and read it.", "Run {{FILE:scripts/weigh.py}} first."):
            with self.subTest(text=text):
                self.assertEqual(lines_of(text), [1])

    def test_a_line_of_a_fence_that_starts_with_a_script_is_found(self) -> None:
        self.assertEqual(lines_of("```sh\ncd shop && ./scripts/weigh.py | sort\nls scripts/weigh.py\n./bake.sh\n```"), [2, 4])

    def test_the_placeholder_a_mention_a_denial_and_another_program_are_no_finding(self) -> None:
        for text in (
            "Run {{SCRIPT:weigh}} first.",
            "The script `weigh.py` prints the weight.",
            "Read `scripts/weigh.py` before you change how it runs.",
            "Never run `scripts/weigh.py` by hand.",
            'Run `python3 "<engine>/engine.py" run shop weigh`.',
            "Run the tests of the project with `python3 manage.py test`.",
        ):
            with self.subTest(text=text):
                self.assertEqual(lines_of(text), [])

    def test_a_document_that_starts_a_script_by_a_path_is_found(self) -> None:
        for text in (
            "Start it with `python3 <module folder>/features/oven/scripts/<name>_weigh.py`.",
            'Start it with `bash "$MODULE/features/oven/scripts/{kind}.sh"`.',
            "Weigh with `python3 weigh.py`.",
            "After a change, run `features/oven/scripts/weigh.py`.",
            "After a change, run `features/oven/scripts/weigh.py --all`.",
        ):
            with self.subTest(text=text):
                self.assertEqual(document_lines_of(text), [1])

    def test_a_list_of_scripts_a_test_run_and_a_script_of_no_module_are_no_finding_in_a_document(self) -> None:
        for text in (
            "| `features/oven/scripts/weigh.py [--all]` | Prints the weight |",
            "Test it with `python3 -m unittest __tests__/features/oven/scripts/test_weigh.py`.",
            "Run a test of your own with `python3 __tests__/features/oven/scripts/test_<name>.py`.",
            "By hand, run `python3 tools/release.py`.",
            "An alarm starts `weigh.py` at each start: run `weigh.py` is what it does.",
            'Start it with `python3 "<engine>/engine.py" run shop features/oven/scripts/weigh.py`.',
        ):
            with self.subTest(text=text):
                self.assertEqual(document_lines_of(text), [])


if __name__ == "__main__":
    unittest.main()

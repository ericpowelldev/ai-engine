"""Tests of the audit `foreign_scripts`: a text or code that names a script of another module, or a path into one, is a finding, and the name of another module, the module's own scripts, and a word that a script also has are none."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import List

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

foreign_scripts = import_module_file(RULES_FOLDER / "foreign_scripts.py")

# CONSTANTS ---------------------------------------------------------------- #

OWN = {"tally", "weigh", "weigh.py"}
OTHERS = {"content": {"limits", "lookup", "print_loaves.py"}, "till": {"till-report", "weigh"}}

# HELPERS ---------------------------------------------------------------- #


def messages_of(text: str, name: str = "content/skills/bake/README.md") -> List[str]:
    """Write one file into a module's folder, and give the message of each finding on it."""
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        (folder / name).parent.mkdir(parents=True)
        (folder / name).write_text(text + "\n", encoding="utf-8")
        return [finding.message for finding in foreign_scripts.foreign_script_findings([folder / name], folder, OWN, OTHERS)]


# CORE - TESTS ---------------------------------------------------------------- #


class ForeignScriptsTest(unittest.TestCase):
    def test_a_text_that_names_a_script_of_another_module_is_found_with_that_module(self) -> None:
        for text, named in (
            ("Run `lookup <name>` first.", "the script lookup of the module content"),
            ("Print them with `till-report --day 7`.", "the script till-report of the module till"),
            ("The `limits` script prints them.", "the script limits of the module content"),
            ("Ask the lookup script for it.", "the script lookup of the module content"),
            ("Read what `print_loaves.py` prints.", "the script print_loaves.py of the module content"),
            ('python3 "<engine>/engine.py" run --project-profile <folder> <module path> lookup rye', "the script lookup of the module content"),
            ("It comes from the script of the module `till`.", "a script of the module till"),
        ):
            with self.subTest(text=text):
                messages = messages_of(text)
                self.assertEqual(len(messages), 1, messages)
                self.assertIn(named, messages[0])

    def test_a_path_into_another_module_is_found(self) -> None:
        for text in ("See `modules/till/docs/ledger.md`.", "See `../till/features/ledger/`.", "It is in till/features/ledger/report.py.", "`engine.py run engine:modules/till weigh`"):
            with self.subTest(text=text):
                messages = messages_of(text)
                self.assertEqual(len(messages), 1, messages)
                self.assertIn("the module till", messages[0])

    def test_naming_another_module_an_own_script_and_a_plain_word_are_no_finding(self) -> None:
        for text in (
            "The module `till` counts the loaves, at `engine:modules/till`.",
            "Run `tally`, then the script `weigh`.",
            "`engine.py run <module path> tally`",
            "The option `limits` holds them, and a baker works with `limits`.",
            "This text is `content/skills/bake/README.md`.",
            "Load the skill `till-reports`.",
        ):
            with self.subTest(text=text):
                self.assertEqual(messages_of(text), [])

    def test_a_placeholder_of_another_modules_script_is_found_in_an_amendment_only(self) -> None:
        text = "Print it with {{SCRIPT:lookup}} rye."
        self.assertEqual(len(messages_of(text, "content/amendments/bake.md")), 1)
        self.assertEqual(messages_of(text), [])
        self.assertEqual(messages_of("Print it with {{SCRIPT:tally}}.", "content/amendments/bake.md"), [])

    def test_code_that_builds_a_path_into_another_module_or_starts_a_script_of_one_is_found(self) -> None:
        for code in (
            'LEDGER = Path("modules") / "till" / "features"',
            'ledger = root.joinpath(MODULES_FOLDER_NAME, "till", "features", name)',
            'ledger = f"{root}/modules/till/docs/{name}"',
            'line = run_line(folder, "till-report", python)',
            'NAME = "lookup"\ncommand = [python, script, "run", folder, NAME]',
            "# The script `till-report` prints what this reads.",
        ):
            with self.subTest(code=code):
                self.assertEqual(len(messages_of(code, "features/bake.py")), 1)

    def test_code_with_a_plain_word_an_own_script_and_a_modules_folder_alone_is_no_finding(self) -> None:
        for code in ('limits = settings["limits"]', 'line = run_line(folder, "tally")', 'modules = root / "modules"', 'other = "engine:modules/till"', 'items = folder / "content" / "skills"'):
            with self.subTest(code=code):
                self.assertEqual(messages_of(code, "features/bake.py"), [])

    def test_the_scripts_of_a_module_are_the_declared_ones_and_each_file_with_a_name_of_its_own(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            bake, till = Path(temporary) / "bake", Path(temporary) / "till"
            for path in (bake / "features/oven/scripts/heat.py", bake / "content/checks/crust/scripts/check.py", till / "content/checks/coins/scripts/check.py", till / "content/skills/count/scripts/coins.py"):
                path.parent.mkdir(parents=True)
                path.write_text("", encoding="utf-8")
            found = foreign_scripts.scripts_of_modules({bake: {"warm": "features/oven/scripts/heat.py"}, till: {}})
        self.assertEqual(found, {bake: {"warm", "heat.py"}, till: {"coins.py"}})


if __name__ == "__main__":
    unittest.main()

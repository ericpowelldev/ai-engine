"""Tests of building the line that starts a module's script."""

# IMPORTS ---------------------------------------------------------------- #

import shlex
import unittest
from pathlib import Path

from lib.runs.runs import WIRED_OPTION, double_quoted_run_line, entry_script_path, run_line

# CORE - RUNS TESTS ---------------------------------------------------------------- #


class RunLineTest(unittest.TestCase):
    def test_the_line_names_the_entry_script_the_wired_folder_the_module_the_script_and_the_arguments(self) -> None:
        parts = shlex.split(run_line("/engine", "/wired", "module-a", "check", ["one", "two"]))
        self.assertEqual(parts, [entry_script_path("/engine"), "run", WIRED_OPTION, "/wired", "module-a", "check", "one", "two"])

    def test_the_double_quoted_line_reads_as_the_run_line_with_no_arguments(self) -> None:
        line = double_quoted_run_line("/my engine", "/my wired", "m", "s")
        self.assertTrue(line.startswith('"'))
        self.assertEqual(shlex.split(line), shlex.split(run_line("/my engine", "/my wired", "m", "s")))

    def test_the_entry_script_is_under_the_engine_root(self) -> None:
        path = Path(entry_script_path("/engine"))
        self.assertEqual(path.name, "run.sh")
        self.assertEqual(path.parents[2], Path("/engine"))

    def test_parts_with_spaces_and_shell_characters_stay_one_argument_each(self) -> None:
        arguments = ["a b", "it's", '"q"', "$HOME", "x;y", ""]
        parts = shlex.split(run_line("/my engine", "/my wired", "m", "s", arguments))
        self.assertEqual(parts[0], entry_script_path("/my engine"))
        self.assertEqual(parts[3], "/my wired")
        self.assertEqual(parts[6:], arguments)

    def test_no_arguments_ends_the_line_at_the_script(self) -> None:
        self.assertEqual(shlex.split(run_line("/e", "/w", "m", "s"))[-1], "s")

    def test_path_objects_as_the_folders_and_a_non_text_argument_are_taken(self) -> None:
        parts = shlex.split(run_line(Path("/e"), Path("/w x"), "m", "s", [3, Path("/p q")]))
        self.assertEqual(parts[3], "/w x")
        self.assertEqual(parts[6:], ["3", "/p q"])


if __name__ == "__main__":
    unittest.main()

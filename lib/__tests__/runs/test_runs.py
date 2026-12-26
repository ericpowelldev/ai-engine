"""Tests of building the line that starts a module's script."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import shlex
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from lib.runs.runs import ENTRY_SCRIPT_FILE_NAME, RUN_WORD, WIRED_OPTION, entry_script_path, event_run_line, run_line, run_line_start, run_words

# CORE - RUNS TESTS ---------------------------------------------------------------- #


class RunLineTest(unittest.TestCase):
    def test_the_line_starts_the_entry_script_with_this_python_and_names_the_wired_folder_the_module_folder_the_script_and_the_arguments(self) -> None:
        parts = shlex.split(run_line("/engine", "/wired", "/modules/a", "check", ["one", "two"]))
        self.assertEqual(parts, [sys.executable, entry_script_path("/engine"), RUN_WORD, WIRED_OPTION, "/wired", "/modules/a", "check", "one", "two"])

    def test_the_words_are_the_parts_of_the_line_unquoted(self) -> None:
        words = run_words("/my engine", "/my wired", "/my modules/m", "s", ["a b", 3])
        self.assertEqual(words, [sys.executable, entry_script_path("/my engine"), RUN_WORD, WIRED_OPTION, "/my wired", "/my modules/m", "s", "a b", "3"])
        self.assertEqual(shlex.split(run_line("/my engine", "/my wired", "/my modules/m", "s", ["a b", 3])), words)

    def test_every_run_line_of_a_wired_folder_opens_with_its_start(self) -> None:
        start = run_line_start("/my engine", "/my wired")
        self.assertEqual(shlex.split(start), [sys.executable, entry_script_path("/my engine"), RUN_WORD, WIRED_OPTION, "/my wired"])
        for module, script in (("/my modules/m", "s"), ("/a", "check")):
            self.assertTrue(run_line("/my engine", "/my wired", module, script).startswith(start + " "))

    def test_the_line_of_an_event_exits_zero_for_a_missing_engine_and_keeps_the_exit_code_of_one_that_is_there(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            engine = Path(temporary) / "my engine"
            line = event_run_line(engine, "/wired", "/modules/a", "check", ["one"]) + " two"
            self.assertEqual(subprocess.run(["bash", "-c", line], capture_output=True, timeout=30).returncode, 0)
            engine.mkdir()
            Path(entry_script_path(engine)).write_text("import sys\nprint(sys.argv[-2:])\nsys.exit(2)\n", encoding="utf-8")
            found = subprocess.run(["bash", "-c", line], capture_output=True, text=True, timeout=30)
        self.assertEqual((found.returncode, found.stdout.strip()), (2, "['one', 'two']"))

    def test_the_entry_script_is_at_the_engine_root(self) -> None:
        path = Path(entry_script_path("/engine"))
        self.assertEqual(path.name, ENTRY_SCRIPT_FILE_NAME)
        self.assertEqual(path.parent, Path("/engine"))

    def test_parts_with_spaces_and_shell_characters_stay_one_argument_each(self) -> None:
        arguments = ["a b", "it's", '"q"', "$HOME", "x;y", ""]
        parts = shlex.split(run_line("/my engine", "/my wired", "/my modules/m", "s", arguments))
        self.assertEqual(parts[1], entry_script_path("/my engine"))
        self.assertEqual(parts[4:6], ["/my wired", "/my modules/m"])
        self.assertEqual(parts[7:], arguments)

    def test_no_arguments_ends_the_line_at_the_script(self) -> None:
        self.assertEqual(shlex.split(run_line("/e", "/w", "/m", "s"))[-1], "s")

    def test_path_objects_as_the_folders_and_a_non_text_argument_are_taken(self) -> None:
        parts = shlex.split(run_line(Path("/e"), Path("/w x"), Path("/m y"), "s", [3, Path("/p q")]))
        self.assertEqual(parts[4:6], [str(Path("/w x")), str(Path("/m y"))])
        self.assertEqual(parts[7:], ["3", str(Path("/p q"))])


if __name__ == "__main__":
    unittest.main()

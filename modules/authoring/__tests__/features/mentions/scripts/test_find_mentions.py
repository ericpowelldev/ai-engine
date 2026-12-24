"""Tests of the script `find-mentions`: the mentions of invented names over a temporary engine root, a profile, and its modules, and its refusal."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, profile_parts, write_json, write_stock_profile, write_text
from baseline.file_names import ENGINE_VERSION_FILE_NAME, MODULE_FILE_NAME, MODULES_FOLDER_NAME, PROFILE_FILE_NAME
from baseline.features.entry.script_output import USAGE_EXIT_CODE
from baseline.features.launching.variables import PROFILE_FOLDER_VARIABLE
from baseline.features.modules.module_code import import_module_file

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT = Path(__file__).resolve().parents[4] / "features" / "mentions" / "scripts" / "find_mentions.py"

# VARIABLES ---------------------------------------------------------------- #

MENTIONS = import_module_file(SCRIPT)

# CORE - TESTS ---------------------------------------------------------------- #


class FindMentionsTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(os.path.realpath(temporary.name))
        home = root / "home"
        home.mkdir()
        self.engine = root / "engine"
        self.engine.mkdir()
        shutil.copy(ENGINE_SOURCE_ROOT / ENGINE_VERSION_FILE_NAME, self.engine / ENGINE_VERSION_FILE_NAME)
        # One module sits inside the engine's root, so the two folders overlap.
        inner = self.engine / MODULES_FOLDER_NAME / "shelf"
        self.bread = root / "modules" / "bread"
        for folder in (inner, self.bread):
            write_json(folder / MODULE_FILE_NAME, {"name": folder.name})
        write_stock_profile(self.engine, [str(inner)])
        self.profile = root / "profiles" / "bakery"
        write_json(self.profile / PROFILE_FILE_NAME, {"name": "bakery", **profile_parts([{"path": str(self.bread)}])})
        self.inner_note = inner / "note.md"
        self.bread_note = self.bread / "note.md"
        self.environ = {"HOME": str(home), PROFILE_FOLDER_VARIABLE: str(self.profile)}

    def run_script(self, *arguments: str, environ: Optional[Dict[str, str]] = None) -> Tuple[int, List[str], str]:
        """Run the script on the temporary engine root, giving its exit code, its output's lines, and its messages."""
        output, messages = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(messages):
            code = MENTIONS.main(list(arguments), self.environ if environ is None else environ, str(self.engine))
        return code, output.getvalue().splitlines(), messages.getvalue()

    def numbers(self, lines: List[str], path: Path) -> List[int]:
        """Give the line numbers that the output shows for one file."""
        return [int(line[len(str(path)) + 1 :].split(":")[0]) for line in lines if line.startswith(f"{path}:") and not line.startswith(f"{path}: ")]

    def test_a_name_matches_whole_and_ignoring_case(self) -> None:
        write_text(self.bread_note, "rye\nrye_loaf\nnew-rye\nrye-crust\nryed\nThe Rye.\ncontent/rye/README.md\n{{SKILL:rye}}\nrye.md\n")
        _, lines, _ = self.run_script("rye")
        self.assertEqual(self.numbers(lines, self.bread_note), [1, 6, 7, 8, 9])

    def test_names_with_spaces_hyphens_dots_and_slashes_are_each_found(self) -> None:
        write_text(self.bread_note, "a sour dough\nseed-loaf\nbake.py\nbakeXpy\novens/stone/\n")
        _, lines, _ = self.run_script("sour dough", "seed-loaf", "bake.py", "ovens/stone/")
        self.assertEqual(self.numbers(lines, self.bread_note), [1, 2, 3, 5])

    def test_overlapping_folders_are_read_once_and_the_profile_is_searched(self) -> None:
        write_text(self.inner_note, "rye\n")
        write_text(self.profile / "note.md", "rye\n")
        _, lines, _ = self.run_script("rye")
        self.assertEqual(self.numbers(lines, self.inner_note), [1])
        self.assertEqual(self.numbers(lines, self.profile / "note.md"), [1])

    def test_hidden_folders_caches_and_files_that_are_not_text_are_left_out(self) -> None:
        write_text(self.bread / ".local" / "env.json", "rye\n")
        write_text(self.bread / "__pycache__" / "note.txt", "rye\n")
        (self.bread / "image.bin").write_bytes(b"rye\0")
        (self.bread / "latin.txt").write_bytes(b"rye \xe9\n")
        self.assertEqual(self.run_script("rye")[1], ["# rye: nothing names it"])

    def test_the_limit_keeps_every_files_count_and_says_what_it_left_out(self) -> None:
        write_text(self.bread_note, "rye\n" * 3)
        write_text(self.profile / "note.md", "rye\n" * 2)
        _, lines, _ = self.run_script("--limit", "2", "rye")
        self.assertEqual(self.numbers(lines, self.bread_note), [1, 2])
        self.assertEqual(self.numbers(lines, self.profile / "note.md"), [])
        self.assertIn(f"{self.bread_note}: 3", lines)
        self.assertIn(f"{self.profile / 'note.md'}: 2", lines)
        self.assertTrue(lines[-1].startswith("Left out: 3 "))

    def set_limits(self, limits: Dict[str, int]) -> None:
        """State the script's limits in the session's profile."""
        parts = profile_parts([{"path": str(self.bread)}])
        write_json(self.profile / PROFILE_FILE_NAME, {"name": "bakery", **parts, "limits": {MENTIONS.LIMITS_GROUP: limits}})

    def test_the_profile_limits_the_lines_of_a_name_unless_the_argument_does(self) -> None:
        write_text(self.bread_note, "rye\n" * 3)
        self.set_limits({MENTIONS.LINES_LIMIT: 1})
        self.assertEqual(self.numbers(self.run_script("rye")[1], self.bread_note), [1])
        self.assertEqual(self.numbers(self.run_script("--limit", "2", "rye")[1], self.bread_note), [1, 2])
        self.assertEqual(self.numbers(self.run_script("--limit", "0", "rye")[1], self.bread_note), [])

    def test_a_long_line_is_cut_around_the_name_to_the_profile_width(self) -> None:
        width = 40
        self.set_limits({MENTIONS.LINE_CHARS_LIMIT: width})
        write_text(self.bread_note, f"{'flour ' * 100}rye {'water ' * 100}\n")
        prefix = f"{self.bread_note}:1: "
        shown = next(line for line in self.run_script("rye")[1] if line.startswith(prefix))
        self.assertIn(" rye ", shown)
        self.assertLessEqual(len(shown) - len(prefix), width + 2 * len(MENTIONS.CUT_MARK))

    def test_a_limit_of_zero_takes_the_engine_own_value_and_says_so(self) -> None:
        write_text(self.bread_note, "rye\n")
        self.set_limits({MENTIONS.LINES_LIMIT: 0, MENTIONS.LINE_CHARS_LIMIT: 0})
        code, lines, messages = self.run_script("rye")
        self.assertEqual((code, self.numbers(lines, self.bread_note)), (0, [1]))
        for name in (MENTIONS.LINES_LIMIT, MENTIONS.LINE_CHARS_LIMIT):
            self.assertIn(f"{MENTIONS.LIMITS_GROUP}.{name}", messages)

    def test_no_session_is_refused(self) -> None:
        code, lines, messages = self.run_script("rye", environ={"HOME": self.environ["HOME"]})
        self.assertEqual((code, lines), (USAGE_EXIT_CODE, []))
        self.assertTrue(messages.strip())


if __name__ == "__main__":
    unittest.main()

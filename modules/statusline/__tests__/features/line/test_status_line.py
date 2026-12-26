"""Tests of the status line's neutral renderer and its parts file: the built-in groups, the handed groups' commands, fitting the groups to the width, and reading the parts file."""

# IMPORTS ---------------------------------------------------------------- #

import os
import shlex
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from baseline.__tests__.engine_test_helpers import write_text
from baseline.features.modules.module_code import import_module_file

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
LINE_FOLDER = MODULE_FOLDER / "features" / "line"
GROUP_COMMAND = MODULE_FOLDER / "__fixtures__" / "features" / "line" / "group_command.py"
SESSION_ID = "session-1"
WIRED_FOLDER = os.path.abspath("/wired/bakery")
# VARIABLES ---------------------------------------------------------------- #

STATUS_LINE = import_module_file(LINE_FOLDER / "status_line.py")
PARTS_FILE = import_module_file(LINE_FOLDER / "status_parts_file.py")

# HELPERS ---------------------------------------------------------------- #


def command(mode: str) -> str:
    """Give the shell line that runs the fixture command in a mode."""
    return f"{shlex.quote(sys.executable)} {shlex.quote(str(GROUP_COMMAND))} {mode}"


def plain(text: str) -> str:
    """Give a text without color codes, with plain spaces."""
    return STATUS_LINE.COLOR_CODE.sub("", text).replace(STATUS_LINE.NON_BREAKING_SPACE, " ")

# CORE - TESTS ---------------------------------------------------------------- #


class BuiltInGroupsTest(unittest.TestCase):
    def test_the_folder_shows_its_last_name_or_the_home_mark(self) -> None:
        with tempfile.TemporaryDirectory() as home, mock.patch.dict(os.environ, {"HOME": home, "USERPROFILE": home}):
            self.assertEqual(plain(STATUS_LINE.folder_group(STATUS_LINE.StatusFacts(folder="/work/bakery/"))), "bakery")
            self.assertEqual(plain(STATUS_LINE.folder_group(STATUS_LINE.StatusFacts(folder=home))), STATUS_LINE.HOME_MARK)
        self.assertEqual(STATUS_LINE.folder_group(STATUS_LINE.StatusFacts()), "")

    def test_the_folder_shows_its_branch_and_a_mark_while_it_has_changes(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            shop = Path(root) / "shop"
            identity = ["-c", "user.name=Baker", "-c", "user.email=baker@example.com", "-c", "commit.gpgsign=false"]
            for words in (["init", "-q", str(shop)], ["-C", str(shop), "checkout", "-q", "-b", "rye"], ["-C", str(shop), *identity, "commit", "-q", "--allow-empty", "-m", "Open"]):
                subprocess.run(["git", *words], check=True, capture_output=True, timeout=20)
            facts = STATUS_LINE.StatusFacts(folder=str(shop))
            self.assertEqual(plain(STATUS_LINE.folder_group(facts)), "shop git:(rye)")
            write_text(shop / "loaf.txt", "loaf")
            self.assertEqual(plain(STATUS_LINE.folder_group(facts)), f"shop git:(rye) {STATUS_LINE.CHANGES_MARK}")

    def test_the_model_shows_its_effort_in_parentheses_only_when_there_is_one(self) -> None:
        self.assertEqual(plain(STATUS_LINE.model_group(STATUS_LINE.StatusFacts(model="Large", effort="high"))), "Large (High)")
        self.assertEqual(plain(STATUS_LINE.model_group(STATUS_LINE.StatusFacts(model="Large"))), "Large")
        self.assertEqual(STATUS_LINE.model_group(STATUS_LINE.StatusFacts(effort="high")), "")


class GroupTextsTest(unittest.TestCase):
    def test_each_group_shows_in_order_and_a_failing_empty_or_unknown_group_is_left_out(self) -> None:
        groups = [
            {"name": "model"},
            {"name": "gauge", "command": command("show")},
            {"name": "broken", "command": command("fail")},
            {"name": "quiet", "command": command("empty")},
            {"name": "nameless"},
            {"name": "folder"},
        ]
        parts = PARTS_FILE.StatusParts(groups, WIRED_FOLDER, "brandx")
        facts = STATUS_LINE.StatusFacts(folder="/work/bakery", model="Large", session_id=SESSION_ID)
        texts = [plain(text) for text in STATUS_LINE.group_texts(facts, "oven input", parts, {"PATH": os.environ.get("PATH", "")})]
        self.assertEqual(texts, ["Large", f"oven input for {SESSION_ID} in {WIRED_FOLDER}", "bakery"])

    def test_a_commands_input_and_output_keep_characters_outside_the_code_page(self) -> None:
        self.assertTrue(STATUS_LINE.command_group(command("show"), "caf\u00e9 \u4e2d", {"PATH": os.environ.get("PATH", "")}).startswith("caf\u00e9 \u4e2d for"))

    def test_a_byte_that_is_not_utf_8_is_replaced_and_the_group_still_shows(self) -> None:
        self.assertEqual(STATUS_LINE.command_group(command("stray"), "", {"PATH": os.environ.get("PATH", "")}), "caf\ufffd")

    def test_a_group_keeps_its_spaces_from_breaking(self) -> None:
        closed = STATUS_LINE.closed_group("  two words ")
        self.assertNotIn(" ", closed)
        self.assertEqual(STATUS_LINE.closed_group("   "), "")

    def test_an_identifier_that_is_not_valid_is_not_given_to_a_command(self) -> None:
        environment = STATUS_LINE.command_environment({"ENGINE_SESSION_ID": "old"}, PARTS_FILE.StatusParts(), "../escape")
        self.assertEqual(environment, {"ENGINE_SESSION_ID": "old"})


class FitLinesTest(unittest.TestCase):
    def test_a_group_that_does_not_fit_moves_to_the_next_line_whole(self) -> None:
        groups = ["aaaa", "bbbb", "cccc"]
        separator = len(STATUS_LINE.GROUP_SEPARATOR)
        self.assertEqual(STATUS_LINE.fit_lines(groups, 8 + separator), ["aaaa" + STATUS_LINE.GROUP_SEPARATOR + "bbbb", "cccc"])
        self.assertEqual(STATUS_LINE.fit_lines(groups, 1), groups)
        self.assertEqual(STATUS_LINE.fit_lines(groups, None), [STATUS_LINE.GROUP_SEPARATOR.join(groups)])

    def test_color_codes_take_no_width(self) -> None:
        colored = STATUS_LINE.CYAN + "aaaa" + STATUS_LINE.RESET
        self.assertEqual(len(STATUS_LINE.fit_lines([colored, colored], 8 + len(STATUS_LINE.GROUP_SEPARATOR))), 1)


class PartsFileTest(unittest.TestCase):
    def test_the_parts_file_reads_back_without_a_group_of_the_wrong_form(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "parts.json"
            groups = [{"name": "model"}, {"name": "gauge", "command": "gauge"}]
            write_text(path, PARTS_FILE.render_parts(PARTS_FILE.StatusParts(groups + [{"command": "nameless"}], WIRED_FOLDER, "brandx")))
            self.assertEqual(PARTS_FILE.read_parts(path), PARTS_FILE.StatusParts(groups, WIRED_FOLDER, "brandx"))
            write_text(path, "not json")
            self.assertEqual(PARTS_FILE.read_parts(path), PARTS_FILE.StatusParts())
            self.assertEqual(PARTS_FILE.read_parts(Path(folder) / "missing.json"), PARTS_FILE.StatusParts())


if __name__ == "__main__":
    unittest.main()

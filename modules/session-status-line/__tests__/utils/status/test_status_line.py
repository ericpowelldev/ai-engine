"""Tests of the status line's neutral renderer and its parts file: the built-in groups, the handed groups' commands, fitting the groups to the width, and reading the parts file."""

# IMPORTS ---------------------------------------------------------------- #

import importlib.util
import os
import shlex
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from baseline.__tests__.engine_test_helpers import write_text

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
STATUS_FOLDER = MODULE_FOLDER / "utils" / "status"
GROUP_COMMAND = MODULE_FOLDER / "__fixtures__" / "utils" / "status" / "group_command.py"
SESSION_ID = "session-1"
WIRED_FOLDER = "/wired/bakery"

# The sibling file that the renderer imports by name, taken out of the loaded modules again so that no other test finds it.
SIBLING_NAMES = ("status_parts_file",)

# HELPERS ---------------------------------------------------------------- #


def status_file(name: str):
    """Import a file of the script folder by its path, with its folder first on the import path and no bytecode written."""
    sys.path.insert(0, str(STATUS_FOLDER))
    writes_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location(f"session_status_line_{name}", STATUS_FOLDER / f"{name}.py")
        loaded = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(loaded)
        return loaded
    finally:
        sys.dont_write_bytecode = writes_bytecode
        sys.path.remove(str(STATUS_FOLDER))
        for sibling in SIBLING_NAMES:
            sys.modules.pop(sibling, None)


def command(mode: str) -> str:
    """Give the shell line that runs the fixture command in a mode."""
    return f"{shlex.quote(sys.executable)} {shlex.quote(str(GROUP_COMMAND))} {mode}"


def plain(text: str) -> str:
    """Give a text without color codes, with plain spaces."""
    return STATUS_LINE.COLOR_CODE.sub("", text).replace(STATUS_LINE.NON_BREAKING_SPACE, " ")


# VARIABLES ---------------------------------------------------------------- #

STATUS_LINE = status_file("status_line")
PARTS_FILE = status_file("status_parts_file")

# CORE - TESTS ---------------------------------------------------------------- #


class BuiltInGroupsTest(unittest.TestCase):
    def test_the_folder_shows_its_last_name_or_the_home_mark(self) -> None:
        with tempfile.TemporaryDirectory() as home, mock.patch.dict(os.environ, {"HOME": home}):
            self.assertEqual(plain(STATUS_LINE.folder_group(STATUS_LINE.StatusFacts(folder="/work/bakery/"))), "bakery")
            self.assertEqual(plain(STATUS_LINE.folder_group(STATUS_LINE.StatusFacts(folder=home))), STATUS_LINE.HOME_MARK)
        self.assertEqual(STATUS_LINE.folder_group(STATUS_LINE.StatusFacts()), "")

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

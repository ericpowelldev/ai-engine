"""Tests of the texts of a file before and after each of Claude's tools that write, and of the path of the written file."""

# IMPORTS ---------------------------------------------------------------- #

import os
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import wiring_file
from lib.files.python_file import load_python_file

kit = load_python_file(Path(__file__).resolve().parents[2] / "checks_test_case.py", once=True)

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
BRAND = Path(__file__).resolve().parent.name

# VARIABLES ---------------------------------------------------------------- #

WRITTEN_TEXT = wiring_file(MODULE_FOLDER, "checks", BRAND, "written_text")

# HELPERS ---------------------------------------------------------------- #


def edit(old: str, new: str, **given) -> dict:
    """Build the input of one edit."""
    return {"old_string": old, "new_string": new, **given}


# CORE - TESTS ---------------------------------------------------------------- #


class WrittenTextTest(kit.ChecksTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.label.write_bytes(b"red tomato\r\nred pepper\r\n")

    def new_text(self, tool_input: dict):
        """Give the text that the label will have after a call."""
        return WRITTEN_TEXT.new_text(tool_input, str(self.label))

    def test_a_whole_write_gives_its_content_with_lf_line_endings(self) -> None:
        self.assertEqual(self.new_text({"content": "a\r\nb\n"}), "a\nb\n")
        self.assertEqual(WRITTEN_TEXT.old_text({"content": "a"}, str(self.label)), "red tomato\nred pepper\n")

    def test_an_edit_matches_a_file_with_windows_line_endings(self) -> None:
        self.assertEqual(self.new_text(edit("tomato\nred", "plum\r\ngreen")), "red plum\ngreen pepper\n")

    def test_an_edit_changes_one_place_or_with_replace_all_each_and_is_not_known_where_claude_refuses_it(self) -> None:
        self.assertEqual(self.new_text(edit("red", "green", replace_all=True)), "green tomato\ngreen pepper\n")
        for refused in (edit("red", "green"), edit("plum", "pear"), edit("", "plum"), {"old_string": "red"}, {}):
            with self.subTest(refused=refused):
                self.assertIsNone(self.new_text(refused))

    def test_a_deletion_takes_the_newline_after_it_where_the_old_text_has_none(self) -> None:
        cases = (
            (edit("plum", ""), "fig\nplum\npear\n", "fig\npear\n"),
            (edit("pear", ""), "fig\nplum\npear\n", "fig\nplum\n"),
            (edit("plum\n", ""), "fig\nplum\n\npear\n", "fig\n\npear\n"),
            (edit("plum", "", replace_all=True), "plum\nfig\nplum\npear\n", "fig\npear\n"),
            ({"edits": [edit("fig", ""), edit("pear", "")]}, "fig\nplum\npear\n", "plum\n"),
        )
        for tool_input, before, after in cases:
            with self.subTest(tool_input=tool_input):
                self.label.write_bytes(before.encode("utf-8"))
                self.assertEqual(self.new_text(tool_input), after)

    def test_several_edits_apply_in_order_and_one_that_is_not_found_makes_the_text_unknown(self) -> None:
        self.assertEqual(self.new_text({"edits": [edit("tomato", "plum"), edit("red plum", "plum")]}), "plum\nred pepper\n")
        self.assertIsNone(self.new_text({"edits": [edit("plum", "pear"), edit("tomato", "plum")]}))
        self.assertIsNone(self.new_text({"edits": ["tomato"]}))

    def test_a_new_file_has_an_empty_old_text_and_takes_an_edit_of_nothing(self) -> None:
        file = str(self.label.with_name("new.txt"))
        self.assertEqual(WRITTEN_TEXT.old_text({}, file), "")
        self.assertEqual(WRITTEN_TEXT.new_text(edit("", "plum"), file), "plum")
        self.assertIsNone(WRITTEN_TEXT.new_text(edit("red", "plum"), file))

    def test_a_file_that_is_no_text_a_notebook_and_a_path_that_is_not_absolute_are_not_known(self) -> None:
        self.assertIsNone(WRITTEN_TEXT.old_text({"content": "a"}, "label.txt"))
        self.assertIsNone(WRITTEN_TEXT.new_text({"content": "a"}, "label.txt"))
        notebook = {"notebook_path": str(self.label), "new_source": "a"}
        self.assertIsNone(WRITTEN_TEXT.old_text(notebook, str(self.label)))
        self.assertIsNone(self.new_text(notebook))
        self.label.write_bytes(b"red \xff\xfe")
        self.assertIsNone(WRITTEN_TEXT.old_text({}, str(self.label)))
        self.assertIsNone(self.new_text(edit("red", "green")))

    def test_the_path_is_absolute_where_the_working_folder_is_known(self) -> None:
        folder = str(self.label.parent)
        self.assertEqual(WRITTEN_TEXT.written_file({"file_path": "./label.txt"}, folder), os.path.join(folder, "label.txt"))
        self.assertEqual(WRITTEN_TEXT.written_file({"file_path": "label.txt"}, ""), "label.txt")
        self.assertEqual(WRITTEN_TEXT.written_file({"notebook_path": str(self.label)}, "/elsewhere"), str(self.label))
        self.assertEqual(WRITTEN_TEXT.written_file({"command": "ls"}, folder), "")


if __name__ == "__main__":
    unittest.main()

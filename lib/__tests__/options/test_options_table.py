"""Tests of the table of a module's options and its place between the marker lines of a README."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest

from lib.options.options_table import (
    END_LINE,
    NO_OPTIONS_TEXT,
    START_LINE,
    OptionsTableError,
    option_rows,
    render_options_table,
    replace_options_table,
)

# CORE - OPTIONS TABLE TESTS ---------------------------------------------------------------- #


class OptionRowsTest(unittest.TestCase):
    def test_a_nested_object_is_walked_by_dotted_names(self) -> None:
        options = {"limits": {"guides": {"chars": 9}}, "on": True}
        self.assertEqual(option_rows(options), [("limits.guides.chars", 9), ("on", True)])

    def test_an_empty_object_and_a_list_are_one_option_each(self) -> None:
        self.assertEqual(option_rows({"a": {}, "b": [1, {"c": 2}]}), [("a", {}), ("b", [1, {"c": 2}])])


class RenderOptionsTableTest(unittest.TestCase):
    def test_the_block_is_the_marker_lines_around_one_row_per_option(self) -> None:
        lines = render_options_table({"a": 1, "b": "x|y"}).split("\n")
        self.assertEqual((lines[0], lines[-1]), (START_LINE, END_LINE))
        self.assertIn("| `a` | `1` |", lines)
        self.assertIn('| `b` | `"x\\|y"` |', lines)

    def test_no_options_gives_the_sentence_that_there_are_none(self) -> None:
        self.assertIn(NO_OPTIONS_TEXT, render_options_table({}))


class ReplaceOptionsTableTest(unittest.TestCase):
    def test_the_block_is_replaced_and_the_rest_kept(self) -> None:
        readme = f"# Title\n\n{START_LINE}\nold\n{END_LINE}\n\nAfter.\n"
        replaced = replace_options_table(readme, {"a": 1})
        self.assertTrue(replaced.startswith("# Title\n\n"))
        self.assertTrue(replaced.endswith("\n\nAfter.\n"))
        self.assertNotIn("old", replaced)
        self.assertIn(render_options_table({"a": 1}), replaced)

    def test_a_current_table_is_replaced_by_the_same_text(self) -> None:
        readme = f"Intro\n{render_options_table({'a': 1})}\n"
        self.assertEqual(replace_options_table(readme, {"a": 1}), readme)

    def test_missing_repeated_or_reversed_marker_lines_are_refused(self) -> None:
        for readme in ("no markers", f"{START_LINE}\n{START_LINE}\n{END_LINE}", f"{END_LINE}\n{START_LINE}", f"x {START_LINE}\n{END_LINE}"):
            with self.assertRaises(OptionsTableError, msg=readme):
                replace_options_table(readme, {})


if __name__ == "__main__":
    unittest.main()

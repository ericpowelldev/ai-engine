"""Tests of the lines of a stack: settings with their sources, hidden values, and titled sections."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import unittest

from lib.options.stack_lines import HIDDEN_TEXT, LINE_INDENT, NONE_TEXT, StackSection, is_hidden_path, render_stack, setting_lines

# CORE - STACK LINES TESTS ---------------------------------------------------------------- #


class SettingLinesTest(unittest.TestCase):
    values = {"modules": {"recipes": {"rounding": {"to": 10}, "tags": ["a"]}}, "envs": {"KEY": "secret"}}
    sources = {"modules.recipes.tags": "local", "modules.recipes.rounding.to": "shared", "envs.KEY": "local"}

    def test_each_sourced_value_prints_in_path_order_with_its_source(self) -> None:
        lines = setting_lines(self.values, self.sources)
        self.assertEqual([line.split(" = ")[0] for line in lines], sorted(self.sources))
        self.assertIn(f"modules.recipes.tags = {json.dumps(['a'])}  [local]", lines)

    def test_a_hidden_path_and_any_path_under_it_show_no_value(self) -> None:
        lines = setting_lines(self.values, self.sources, hidden_paths=("envs",))
        self.assertIn(f"envs.KEY = {HIDDEN_TEXT}  [local]", lines)
        self.assertFalse(any("secret" in line for line in lines))

    def test_a_source_with_a_label_prints_as_its_label(self) -> None:
        lines = setting_lines(self.values, {"modules.recipes.tags": "local"}, source_labels={"local": "the machine's file"})
        self.assertEqual(lines, [f"modules.recipes.tags = {json.dumps(['a'])}  [the machine's file]"])

    def test_a_source_whose_path_has_no_value_is_left_out(self) -> None:
        self.assertEqual(setting_lines(self.values, {"modules.gone.x": "shared", "envs.KEY.deeper": "shared"}), [])


class IsHiddenPathTest(unittest.TestCase):
    def test_a_path_is_hidden_only_at_or_under_a_hidden_path(self) -> None:
        self.assertTrue(is_hidden_path("envs", ["envs"]))
        self.assertTrue(is_hidden_path("envs.A", ["envs"]))
        self.assertFalse(is_hidden_path("envsx.A", ["envs"]))


class RenderStackTest(unittest.TestCase):
    def test_sections_print_their_title_and_indented_lines_apart(self) -> None:
        text = render_stack([StackSection("First:", ("a", "b")), StackSection("Second:", ("c",))])
        self.assertEqual(text, f"First:\n{LINE_INDENT}a\n{LINE_INDENT}b\n\nSecond:\n{LINE_INDENT}c\n")

    def test_a_section_without_lines_prints_the_none_mark(self) -> None:
        self.assertEqual(render_stack([StackSection("Empty:")]), f"Empty:\n{LINE_INDENT}{NONE_TEXT}\n")

    def test_no_sections_print_nothing(self) -> None:
        self.assertEqual(render_stack([]), "")


if __name__ == "__main__":
    unittest.main()

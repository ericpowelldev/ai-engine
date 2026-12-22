"""Tests of the lines of settings with their sources."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import unittest

from lib.options.setting_lines import setting_lines

# CORE - SETTING LINES TESTS ---------------------------------------------------------------- #


class SettingLinesTest(unittest.TestCase):
    values = {"recipes": {"rounding": {"to": 10}, "tags": ["a"]}}

    def test_each_sourced_value_prints_in_path_order_with_its_source(self) -> None:
        lines = setting_lines(self.values, {"recipes.tags": "local", "recipes.rounding.to": "shared"})
        self.assertEqual(lines, ["recipes.rounding.to = 10  [shared]", f"recipes.tags = {json.dumps(['a'])}  [local]"])

    def test_a_source_whose_path_has_no_value_is_left_out(self) -> None:
        self.assertEqual(setting_lines(self.values, {"gone.x": "shared", "recipes.tags.deeper": "shared"}), [])


if __name__ == "__main__":
    unittest.main()

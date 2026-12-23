"""Tests of the audit `older_forms`: a second key, option, command, or script name for one thing is a finding, and two keys that hold two things are none."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from textwrap import dedent
from typing import List

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

older_forms = import_module_file(RULES_FOLDER / "older_forms.py")

# HELPERS ---------------------------------------------------------------- #


def lines_of(code: str) -> List[int]:
    """Write a Python file, and give the line of each finding on it."""
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        (folder / "oven.py").write_text(dedent(code).lstrip("\n"), encoding="utf-8")
        return [finding.line for finding in older_forms.older_form_findings([folder / "oven.py"], folder, {})]


# CORE - TESTS ---------------------------------------------------------------- #


class OlderFormsTest(unittest.TestCase):
    def test_an_expression_that_falls_back_to_another_key_is_found(self) -> None:
        for code in (
            'heat = tray.get("heat") or tray.get("warmth") or 3',
            'heat = int(tray.get("heat", tray.get("warmth", 3)))',
            'heat = tray["heat"] if "heat" in tray else tray["warmth"]',
            'heat = str(tray.get("oven", {}).get("heat") or tray["oven"]["warmth"]).strip()',
            'home = os.environ.get("OVEN_HOME") or os.getenv("BAKERY_HOME")',
            'heat = field_of(tray, "heat") or field_of(tray, "warmth")',
            'names = [loaf["name"] if "name" in loaf else loaf["title"] for loaf in loaves]',
            'tray.setdefault("heat", tray.pop("warmth", 3))',
        ):
            with self.subTest(code=code):
                self.assertEqual(lines_of(code), [1])

    def test_a_key_named_by_a_constant_counts_as_its_text(self) -> None:
        self.assertEqual(lines_of('HEAT, WARMTH = "heat", "warmth"\nheat = tray.get(HEAT) or tray.get(WARMTH)'), [2])
        self.assertEqual(lines_of('HEAT = "heat"\nheat = tray.get(HEAT) or tray.get("heat")'), [])

    def test_statements_that_fall_back_to_another_key_are_found(self) -> None:
        for code, line in (
            ('heat = tray.get("heat")\nif heat is None:\n    heat = tray.get("warmth")', 2),
            ('self.heat = tray.get("heat")\nif not self.heat:\n    self.heat = tray.get("warmth")', 2),
            ('def heat(tray):\n    if "heat" in tray:\n        return tray["heat"]\n    return tray["warmth"]', 2),
            ('def heat(tray):\n    try:\n        return tray["heat"]\n    except KeyError:\n        return tray["warmth"]', 2),
            ('new, old = tray.get("heat"), tray.get("warmth")\nheat = new or old', 2),
        ):
            with self.subTest(code=code):
                self.assertEqual(lines_of(code), [line])

    def test_a_value_that_moves_to_another_key_is_found_once(self) -> None:
        for code, line in (
            ('if "warmth" in tray:\n    tray["heat"] = tray.pop("warmth")', 2),
            ('tray["heat"] = tray["warmth"]\ndel tray["warmth"]', 1),
            ('RENAMED = {"warmth": "heat"}\nfor old, new in RENAMED.items():\n    if old in tray:\n        tray[new] = tray.pop(old)', 4),
        ):
            with self.subTest(code=code):
                self.assertEqual(lines_of(code), [line])

    def test_an_option_and_a_command_with_a_second_name_are_found(self) -> None:
        self.assertEqual(lines_of('parser.add_argument("--heat", "--warmth", type=int)'), [1])
        self.assertEqual(lines_of('commands.add_parser("bake", aliases=["cook"])'), [1])
        self.assertEqual(lines_of('parser.add_argument("-t", "--heat", type=int)'), [])

    def test_two_keys_that_hold_two_things_are_no_finding(self) -> None:
        for code in (
            'if tray.get("hidden") or tray.get("empty"):\n    skip(tray)',
            'def is_left_out(tray) -> bool:\n    return tray.get("hidden") or tray.get("empty")',
            'text = texts["one"] if count == 1 else texts["many"]',
            'most = tray["hot"] if tray["hot"] > tray["warm"] else tray["warm"]',
            'heat = tray.get("heat") or oven.get("warmth")',
            'name = alias.asname or alias.name',
            'if "heat" in tray:\n    heat = tray["heat"]\nif "loaves" in tray:\n    loaves = tray["loaves"]',
            'if tray.get("rye"):\n    lines.append(tray["rye"])\nif tray.get("oat"):\n    lines.append(tray["oat"])',
            'match = PATTERN.search(line)\nname = match["quoted"] or match["plain"]',
            'problem = text_problem(tray, "name") or text_problem(tray, "title")',
            'name = tray.get("name") or f"tray {tray[\'number\']}"',
            'def move(trays, old, new):\n    trays[new] = trays.pop(old)',
            'totals["all"] = totals["rye"] + totals["oat"]',
        ):
            with self.subTest(code=code):
                self.assertEqual(lines_of(code), [])

    def test_a_script_that_is_declared_under_two_names_is_found_at_its_declaration(self) -> None:
        folder = Path("shop")
        scripts = {"bake": "features/oven/scripts/bake.py", "cook": "features/oven/scripts/bake.py", "tally": "features/till/scripts/tally.py"}
        findings = older_forms.older_form_findings([], folder, {folder / "module.json": scripts})
        self.assertEqual([(finding.path, finding.line) for finding in findings], [("module.json", 0)])
        self.assertIn("bake and cook", findings[0].message)


if __name__ == "__main__":
    unittest.main()

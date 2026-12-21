"""Tests of the choice of the status line's groups: the handed parts, a name handed twice or taken by a built-in group, and the option that names the groups."""

# IMPORTS ---------------------------------------------------------------- #

import importlib.util
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

from baseline.connectors.session_context import Handoffs, ModuleHandoffs
from baseline.issues.issues import Issues
from lib.forms.status_line_part import STATUS_LINE_PART, build_status_line_part

# CONSTANTS ---------------------------------------------------------------- #

WIRING_FOLDER = Path(__file__).resolve().parents[3] / "wiring" / "shared"
MODULE_NAME = "session-status-line"
BUILTIN = ["folder", "model"]

# HELPERS ---------------------------------------------------------------- #


def load_status_parts():
    """Import the connector's file by its path, writing no bytecode."""
    writes_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location("session_status_line_status_parts", WIRING_FOLDER / "status_parts.py")
        loaded = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(loaded)
        return loaded
    finally:
        sys.dont_write_bytecode = writes_bytecode


def context_with(options: dict, handed: list) -> SimpleNamespace:
    """Give the parts of a connector's context that the choice reads: the module, the options, the issues, and the values handed by a fixture module."""
    handoffs = Handoffs()
    for value in handed:
        handoffs.hand(STATUS_LINE_PART, value, "oven-gauge")
    return SimpleNamespace(module=MODULE_NAME, options=options, issues=Issues(), handoffs=ModuleHandoffs(handoffs, MODULE_NAME))


def messages(context: SimpleNamespace) -> list:
    """List the messages of the issues of a context."""
    return [issue["message"] for issue in context.issues.as_dicts()]


# VARIABLES ---------------------------------------------------------------- #

STATUS_PARTS = load_status_parts()

# CORE - TESTS ---------------------------------------------------------------- #


class StatusPartsTest(unittest.TestCase):
    def test_a_part_that_is_wrong_named_twice_or_named_as_a_built_in_group_is_an_issue_and_left_out(self) -> None:
        handed = [
            build_status_line_part("oven", "first"),
            build_status_line_part("oven", "second"),
            build_status_line_part("model", "taken"),
            {"name": "loose"},
        ]
        context = context_with({}, handed)
        self.assertEqual(STATUS_PARTS.handed_groups(context, BUILTIN), [{"name": "oven", "command": "first"}])
        self.assertEqual(len(messages(context)), 3)

    def test_the_option_keeps_the_groups_it_names_in_the_order_of_the_groups(self) -> None:
        context = context_with({"groups": ["oven", "folder", "nothing"]}, [])
        self.assertEqual(STATUS_PARTS.chosen_names(context, BUILTIN + ["oven"]), ["folder", "oven"])
        self.assertEqual(len(messages(context)), 1)
        self.assertIn("nothing", messages(context)[0])

    def test_an_empty_option_or_one_that_is_no_list_of_texts_shows_every_group(self) -> None:
        self.assertEqual(STATUS_PARTS.chosen_names(context_with({"groups": []}, []), BUILTIN), BUILTIN)
        wrong = context_with({"groups": "folder"}, [])
        self.assertEqual(STATUS_PARTS.chosen_names(wrong, BUILTIN), BUILTIN)
        self.assertEqual(len(messages(wrong)), 1)


if __name__ == "__main__":
    unittest.main()

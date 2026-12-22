"""Tests of the connectors of the feature `reminder`, run on a test context: the part they hand."""

# IMPORTS ---------------------------------------------------------------- #

import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any, List, Tuple

from lib.files.python_file import load_python_file
from lib.forms.orientation_report_part import ORIENTATION_REPORT_PART

# TYPES ---------------------------------------------------------------- #


class RecordingHandoffs:
    """The hand-off store of a test context: it keeps each value handed, with the form's name."""

    def __init__(self) -> None:
        self.handed: List[Tuple[str, Any]] = []

    def hand(self, form: str, value: Any) -> None:
        """Record a handed value."""
        self.handed.append((form, value))

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
CONNECTORS = load_python_file(MODULE_FOLDER / "features" / "reminder" / "wiring" / "shared" / "connectors.py", "example_swap_organizer_reminder_test")

# CORE - TESTS ---------------------------------------------------------------- #


class ConnectorsTest(unittest.TestCase):
    def test_the_hand_connectors_hand_the_orientation_part(self) -> None:
        context = SimpleNamespace(handoffs=RecordingHandoffs())
        for connector in CONNECTORS.HAND:
            connector(context)
        handed = dict(context.handoffs.handed)
        self.assertEqual(set(handed), {ORIENTATION_REPORT_PART})
        self.assertEqual(handed[ORIENTATION_REPORT_PART]["name"], CONNECTORS.PART_NAME)


if __name__ == "__main__":
    unittest.main()

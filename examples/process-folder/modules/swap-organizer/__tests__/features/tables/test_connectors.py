"""Tests of the connectors of the feature `tables`, run on a test context: the status line part they hand and the file they write."""

# IMPORTS ---------------------------------------------------------------- #

import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any, List, Tuple

from baseline.features.wired_folder.places import places_of
from lib.files.python_file import load_python_file
from lib.forms.status_line_part import STATUS_LINE_PART, status_line_part_problem

# TYPES ---------------------------------------------------------------- #


class RecordingHandoffs:
    """The hand-off store of a test context: it keeps each value handed, with the form's name."""

    def __init__(self) -> None:
        self.handed: List[Tuple[str, Any]] = []

    def hand(self, form: str, value: Any) -> None:
        """Record a handed value."""
        self.handed.append((form, value))


class RecordingWriter:
    """The writer of a test context: it keeps each file written, by its path."""

    def __init__(self, wired_folder: Path) -> None:
        self.wired_folder = wired_folder
        self.files = {}

    def write(self, path: str, content: str, loads=None) -> bool:
        """Record a written file."""
        self.files[path] = content
        return True


# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
CONNECTORS = load_python_file(MODULE_FOLDER / "features" / "tables" / "wiring" / "shared" / "connectors.py", "example_swap_organizer_tables_test")
MODULE_KEY = "swap-organizer-0123456789"

TABLES_PATH = places_of(Path('/profile'), Path('/engine'), {MODULE_KEY: MODULE_FOLDER}).wired_module_file(MODULE_KEY, CONNECTORS.TABLES_FILE_NAME)

# HELPERS ---------------------------------------------------------------- #


def test_context() -> SimpleNamespace:
    """Build a context with the fields that the connectors read."""
    return SimpleNamespace(
        module_key=MODULE_KEY,
        module_folder=str(MODULE_FOLDER),
        places=places_of(Path("/profile"), Path("/engine"), {MODULE_KEY: MODULE_FOLDER}),
        handoffs=RecordingHandoffs(),
        writer=RecordingWriter(Path("/wired")),
    )


# CORE - TESTS ---------------------------------------------------------------- #


class ConnectorsTest(unittest.TestCase):
    def test_the_hand_connectors_hand_a_status_line_part_in_its_form(self) -> None:
        context = test_context()
        for connector in CONNECTORS.HAND:
            connector(context)
        handed = dict(context.handoffs.handed)
        self.assertEqual(set(handed), {STATUS_LINE_PART})
        self.assertIsNone(status_line_part_problem(handed[STATUS_LINE_PART]))
        self.assertEqual(handed[STATUS_LINE_PART]["name"], CONNECTORS.STATUS_PART_NAME)

    def test_the_status_line_command_runs_the_script_tables_on_the_file_the_module_writes(self) -> None:
        context = test_context()
        CONNECTORS.hand_tables_status_part(context)
        command = context.handoffs.handed[0][1]["command"]
        self.assertIn(CONNECTORS.TABLES_SCRIPT, command)
        self.assertIn(str(context.writer.wired_folder / TABLES_PATH), command)

    def test_the_write_connector_writes_the_tables_file_in_the_modules_folder(self) -> None:
        context = test_context()
        for connector in CONNECTORS.WRITE:
            connector(context)
        self.assertEqual(list(context.writer.files), [TABLES_PATH])
        written = json.loads(context.writer.files[TABLES_PATH])
        self.assertEqual(written, {"tables": CONNECTORS.TABLES})


if __name__ == "__main__":
    unittest.main()

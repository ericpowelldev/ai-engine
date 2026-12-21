"""Tests of the measured loads of Claude's written files: a procedure's and a piece's description and body apart, a pointer file's line, and each piece of the always-on text apart, each counted to the module that brought its text."""

# IMPORTS ---------------------------------------------------------------- #

import os
import tempfile
import unittest
from pathlib import Path
from types import MappingProxyType

from baseline.__tests__.engine_test_helpers import wiring_file
from baseline.connectors.wire_profile import Contributions
from baseline.connectors.wiring_load import PHASE_WRITE
from baseline.contributions.collect import ALWAYS_ON_TEXT_TYPE, PROCEDURES_TEXT_TYPE, AlwaysOnPiece, OnDemandPiece, join_always_on
from baseline.contributions.procedures import Procedure
from baseline.issues.issues import Issues
from baseline.wired_folder.writer import PART_ALWAYS_ON, PART_BODY, PART_DESCRIPTION, Writer
from lib.forms.procedure import STARTED_BY_ARCHITECT

from .wiring_test_kit import BRAND, MODULE_FOLDER, PROFILE_NAME, connector_context

# CONSTANTS ---------------------------------------------------------------- #

DESCRIPTION = "Close the till at the end of the day."
BODY = "Count the till.\n\nWrite the total in the book."

# CORE - MEASURED LOADS TESTS ---------------------------------------------------------------- #


class MeasuredLoadsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.procedure_files = wiring_file(MODULE_FOLDER, BRAND, "procedure_files")
        cls.on_demand_files = wiring_file(MODULE_FOLDER, BRAND, "on_demand_files")
        cls.always_on_file = wiring_file(MODULE_FOLDER, BRAND, "always_on_file")

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(os.path.abspath(temp.name))
        self.issues = Issues()
        self.writer = Writer(self.root / "wired", brand=BRAND, profile=PROFILE_NAME)

    def run_connector(self, function, contributions: Contributions) -> list:
        """Run one write connector in a write-phase context, and give the measured loads as (path, module, content-type, part, size)."""
        function(connector_context(self.root, function.__name__, PHASE_WRITE, self.writer, self.issues, contributions=contributions))
        self.assertEqual(self.issues.as_dicts(), [])
        return [(load.path, load.module, load.content_type, load.part, load.size) for load in self.writer.measured_loads()]

    def test_a_procedure_is_measured_as_its_description_and_its_body_counted_to_the_module_that_brought_it(self) -> None:
        procedures = {
            "close-till": Procedure("close-till", "kitchen", DESCRIPTION, None, f"\n{BODY}\n"),
            "open-till": Procedure("open-till", "counter", "Open the till.", STARTED_BY_ARCHITECT, "Count the float."),
        }
        contributions = Contributions(MappingProxyType(procedures), "", (), MappingProxyType({}))
        loads = self.run_connector(self.procedure_files.write_procedures, contributions)
        skill = self.procedure_files.SKILL_PATH.format(name="close-till")
        command = self.procedure_files.COMMAND_PATH.format(name="open-till")
        self.assertEqual(
            sorted(loads),
            sorted(
                [
                    (skill, "kitchen", PROCEDURES_TEXT_TYPE, PART_DESCRIPTION, len(DESCRIPTION)),
                    (skill, "kitchen", PROCEDURES_TEXT_TYPE, PART_BODY, len(BODY)),
                    (command, "counter", PROCEDURES_TEXT_TYPE, PART_DESCRIPTION, len("Open the till.")),
                    (command, "counter", PROCEDURES_TEXT_TYPE, PART_BODY, len("Count the float.")),
                ]
            ),
        )

    def test_a_piece_on_demand_is_measured_as_its_description_its_body_and_its_pointer_line(self) -> None:
        piece = OnDemandPiece("bread", "notes", "kitchen", DESCRIPTION, f"{BODY}\n", ("**/*.dough",))
        contributions = Contributions(MappingProxyType({}), "", (piece,), MappingProxyType({}))
        loads = self.run_connector(self.on_demand_files.write_on_demand, contributions)
        skill = self.on_demand_files.SKILL_PATH.format(name="bread")
        rule = self.on_demand_files.RULE_PATH.format(name="bread")
        pointer = self.on_demand_files.DEFAULT_POINTER_LINE.replace(self.on_demand_files.POINTER_NAME_MARKER, "bread")
        self.assertEqual(
            sorted(loads),
            sorted(
                [
                    (skill, "kitchen", "notes", PART_DESCRIPTION, len(DESCRIPTION)),
                    (skill, "kitchen", "notes", PART_BODY, len(BODY)),
                    (rule, "kitchen", "notes", PART_DESCRIPTION, len(pointer)),
                ]
            ),
        )

    def test_each_piece_of_the_always_on_text_is_one_load_with_its_module_and_its_content_type(self) -> None:
        pieces = (
            AlwaysOnPiece("kitchen", "Greet each customer.", 0, "instructions"),
            AlwaysOnPiece("counter", "Count the till at the end of the day.", 1),
        )
        contributions = Contributions(MappingProxyType({}), join_always_on(pieces), (), MappingProxyType({}), pieces)
        loads = self.run_connector(self.always_on_file.write_always_on, contributions)
        path = self.always_on_file.INSTRUCTION_FILE
        self.assertEqual(
            loads,
            [
                (path, "kitchen", "instructions", PART_ALWAYS_ON, len(pieces[0].text)),
                (path, "counter", ALWAYS_ON_TEXT_TYPE, PART_ALWAYS_ON, len(pieces[1].text)),
            ],
        )


if __name__ == "__main__":
    unittest.main()

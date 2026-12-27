"""Tests of the shared connectors of the usage ledger: the part of the orientation report that the hand phase hands."""

# IMPORTS ---------------------------------------------------------------- #

import unittest
from pathlib import Path
from types import SimpleNamespace

from baseline.__tests__.engine_test_helpers import wiring_file
from lib.forms.orientation_report_part import ORIENTATION_REPORT_PART, orientation_report_part_problem

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]

# VARIABLES ---------------------------------------------------------------- #

connectors = wiring_file(MODULE_FOLDER, "ledger", "shared", "connectors")

# CORE - TESTS ---------------------------------------------------------------- #


class ConnectorsTest(unittest.TestCase):
    def test_the_hand_phase_hands_one_part_that_names_the_script_of_this_module(self) -> None:
        handed = []
        context = SimpleNamespace(module_folder=str(MODULE_FOLDER), handoffs=SimpleNamespace(hand=lambda form, item: handed.append((form, item))))
        for connector in connectors.HAND:
            connector(context)
        [(form, part)] = handed
        self.assertEqual(form, ORIENTATION_REPORT_PART)
        self.assertIsNone(orientation_report_part_problem(part))
        self.assertEqual((part["name"], part["module_folder"], part["script"]), (connectors.PART_NAME, str(MODULE_FOLDER), connectors.SCRIPT_NAME))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()

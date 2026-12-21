"""Tests of the on-demand piece form."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from pathlib import Path

from lib.forms.on_demand_piece import build_on_demand_piece, on_demand_piece_problem

# CORE - ON-DEMAND PIECE TESTS ---------------------------------------------------------------- #


class OnDemandPieceTest(unittest.TestCase):
    def test_a_module_folder_must_be_an_absolute_path(self) -> None:
        self.assertIsNotNone(on_demand_piece_problem(build_on_demand_piece("tidy", "notes", "Steps.", module_folder="relative/folder")))
        self.assertIsNone(on_demand_piece_problem(build_on_demand_piece("tidy", "notes", "Steps.", module_folder=str(Path(__file__).resolve().parent))))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()

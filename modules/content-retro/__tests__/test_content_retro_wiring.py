"""Test of wiring this module: a temporary profile that loads it and the agent module of a brand wires on a temporary engine root and a temporary home with no issue, and the procedure `retro` reaches the wired folder."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, files_under, stock_brand, wire_temporary_profile

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[1]
BRAND = stock_brand()
PROCEDURE_NAME = "retro"

# CORE - TESTS ---------------------------------------------------------------- #


class ContentRetroWiringTest(unittest.TestCase):
    def test_a_profile_that_loads_the_module_wires_with_no_issue_and_writes_the_procedure(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        result = wire_temporary_profile(Path(os.path.realpath(temporary.name)), BRAND, [LoadedModule(MODULE_FOLDER), LoadedModule(agent_module_folder(BRAND))]).result
        self.assertEqual(result.issues.as_dicts(), [])
        self.assertTrue(any(PROCEDURE_NAME in Path(path).parts or Path(path).stem == PROCEDURE_NAME for path in files_under(result.wired_folder)))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()

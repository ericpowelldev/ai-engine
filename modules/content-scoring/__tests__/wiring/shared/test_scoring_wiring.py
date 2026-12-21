"""Test of wiring a temporary profile that loads content-scoring, a fixture module that hands the metadata of entries, and the agent module of a brand, on a temporary engine root and a temporary home: the flags and the value not in the form are the listed issues."""

# IMPORTS ---------------------------------------------------------------- #

import os
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, stock_brand, wire_temporary_profile

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "wiring" / "shared" / "recipe-notes"
BRAND = stock_brand()
SOURCE = f"module {MODULE_FOLDER.name}"
SETTINGS = {"probation_days": 10, "admit_from_impact": 5}

# The value not in the form, then the two flags of the fixture's low entry, whose date is 2000-01-01.
LISTED_ISSUES = [
    {"source": SOURCE, "message": "the handoff entry_metadata: the value has no text kind, so it is skipped"},
    {"source": SOURCE, "message": f"recipes rule proof-twice: impact 1 is below {SETTINGS['admit_from_impact']}, so it is a candidate for removal"},
    {"source": SOURCE, "message": "recipes rule proof-twice: its probation ended on 2000-01-11: confirm it by setting its confirmed date in the metadata, or remove it"},
]

# CORE - TESTS ---------------------------------------------------------------- #


class ScoringWiringTest(unittest.TestCase):
    def test_a_profile_that_loads_the_module_wires_with_the_flags_as_the_listed_issues(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        modules = [LoadedModule(MODULE_FOLDER, settings=SETTINGS), LoadedModule(FIXTURE_MODULE), LoadedModule(agent_module_folder(BRAND), settings={"install_plugins": False})]
        result = wire_temporary_profile(Path(os.path.realpath(temporary.name)), BRAND, modules, profile_name="recipes").result
        self.assertEqual(result.issues.as_dicts(), LISTED_ISSUES)


if __name__ == "__main__":
    unittest.main()

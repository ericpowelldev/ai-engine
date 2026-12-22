"""Tests of wiring the checks for a brand that they have no wiring for."""

# IMPORTS ---------------------------------------------------------------- #

import os
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import LoadedModule, stock_brand, wire_temporary_profile

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
# The fixture holds its checks by the brand that it was written for, and the checks themselves name none.
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "features" / "checks" / "wiring" / stock_brand() / "label-shop"
# A brand that no module has wiring for.
UNWIRED_BRAND = "brandx"

# CORE - TESTS ---------------------------------------------------------------- #


class UnwiredBrandTest(unittest.TestCase):
    def test_one_issue_says_that_the_checks_do_not_run_for_the_brand(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            modules = [LoadedModule(MODULE_FOLDER), LoadedModule(FIXTURE_MODULE)]
            wiring = wire_temporary_profile(Path(os.path.realpath(temporary)), UNWIRED_BRAND, modules)
            messages = [issue["message"] for issue in wiring.result.issues.as_dicts() if UNWIRED_BRAND in issue["message"] and "do not run" in issue["message"]]
            self.assertEqual(len(messages), 1, wiring.result.issues.as_dicts())


if __name__ == "__main__":
    unittest.main()

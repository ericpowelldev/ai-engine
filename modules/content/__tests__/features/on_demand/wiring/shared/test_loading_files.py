"""Tests of loading on demand for a brand that the feature has no wiring for."""

# IMPORTS ---------------------------------------------------------------- #

import os
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import LoadedModule, wire_temporary_profile, write_json, write_text

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
# A brand that no module has wiring for.
UNWIRED_BRAND = "brandx"
# A module whose one content-type is loaded on demand, so that its entry is a skill with file patterns.
CONTENT_TYPE = {"name": "varieties", "path": "content/varieties", "on_demand": True, "validator": "validate.py"}
VALIDATOR = "def validate(path, limits):\n    return [{'name': path.stem, 'fields': {'description': 'How to sow beans.', 'body': 'Soak them.', 'filetypes': ['*.sow']}}], []\n"

# CORE - TESTS ---------------------------------------------------------------- #


class UnwiredBrandTest(unittest.TestCase):
    def test_one_issue_says_that_the_write_guard_blocks_nothing_for_the_brand(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(os.path.realpath(temporary))
            module = root / "seed-library"
            write_json(module / "module.json", {"name": "seed-library", "content_types": {CONTENT_TYPE["name"]: {key: value for key, value in CONTENT_TYPE.items() if key != "name"}}})
            write_text(module / "validate.py", VALIDATOR)
            write_text(module / "content" / "varieties" / "beans.md", "beans\n")
            modules = [LoadedModule(module), LoadedModule(MODULE_FOLDER, options={"on_demand": {"guard": True, "loaded_log": True}})]
            wiring = wire_temporary_profile(root, UNWIRED_BRAND, modules)
            messages = [issue["message"] for issue in wiring.result.issues.as_dicts() if UNWIRED_BRAND in issue["message"] and "write guard" in issue["message"]]
            self.assertEqual(len(messages), 1, wiring.result.issues.as_dicts())


if __name__ == "__main__":
    unittest.main()

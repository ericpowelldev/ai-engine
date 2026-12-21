"""Test of wiring this module: a temporary profile that loads it, the module that fills placeholders, and the agent module of a brand wires on a temporary engine root and a temporary home with no issue, and the procedure `study` reaches the wired folder with its script call filled."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, LoadedModule, agent_module_folder, stock_brand, wire_temporary_profile
from baseline.file_names import MODULES_FOLDER_NAME
from lib.runs.runs import run_line

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[1]
BRAND = stock_brand()
PLACEHOLDERS_MODULE_FOLDER = ENGINE_SOURCE_ROOT / MODULES_FOLDER_NAME / "content-placeholders"
SCRIPT_NAME = "places"
PROCEDURE_NAME = "study"

# CORE - TESTS ---------------------------------------------------------------- #


class EngineStudyWiringTest(unittest.TestCase):
    def test_a_profile_that_loads_the_module_wires_with_no_issue_and_writes_the_procedure_with_its_script_filled(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        modules = [LoadedModule(PLACEHOLDERS_MODULE_FOLDER), LoadedModule(MODULE_FOLDER), LoadedModule(agent_module_folder(BRAND))]
        wiring = wire_temporary_profile(Path(os.path.realpath(temporary.name)), BRAND, modules)
        engine, result = wiring.engine, wiring.result
        self.assertEqual(result.issues.as_dicts(), [])
        texts = {path: path.read_text(encoding="utf-8") for path in result.wired_folder.rglob("*.md")}
        filled = [path for path, text in texts.items() if run_line(str(engine), result.wired_folder, MODULE_FOLDER, SCRIPT_NAME) in text]
        self.assertEqual(len(filled), 1)
        self.assertTrue(PROCEDURE_NAME in filled[0].relative_to(result.wired_folder).parts or filled[0].stem == PROCEDURE_NAME, filled)
        self.assertFalse(any("{{SCRIPT:" in text for text in texts.values()))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()

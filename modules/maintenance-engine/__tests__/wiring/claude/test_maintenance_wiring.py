"""Tests of this module in a session of Claude: a wiring run of a temporary profile that loads this module and the brand's agent module, on a temporary engine root and a temporary home, and the scripted audits run through the entry script on that engine root as the agent runs them."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, files_under, wire_temporary_profile
from baseline.file_names import MODULES_FOLDER_NAME
from baseline.launching.variables import ENGINE_ROOT_VARIABLE, WIRED_FOLDER_VARIABLE
from lib.names.names import path_key
from lib.runs.runs import run_line

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
WIRING_FOLDER = MODULE_FOLDER / "wiring" / "claude"
MODULE_NAME = path_key(MODULE_FOLDER)
BRAND = WIRING_FOLDER.name
TIMEOUT_SECONDS = 60
SCRIPT_PLACEHOLDER = re.compile(r"\{\{SCRIPT:([^}]+)\}\}")

# CORE - TESTS ---------------------------------------------------------------- #


class MaintenanceWiringTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))
        programs = self.root / "programs"
        programs.mkdir()
        modules = [LoadedModule(MODULE_FOLDER), LoadedModule(agent_module_folder(BRAND), settings={"install_plugins": False})]
        with mock.patch.dict(os.environ, {"PATH": str(programs)}):
            wiring = wire_temporary_profile(self.root, BRAND, modules, profile_name="workshop")
        self.home, self.engine, self.result = wiring.home, wiring.engine, wiring.result

    def run_audits(self, *arguments: str) -> subprocess.CompletedProcess:
        """Run the scripted audits through the entry script of the temporary engine root, as the agent runs a command in the session."""
        environment = {
            "HOME": str(self.home),
            "PATH": os.environ.get("PATH", ""),
            "PYTHONDONTWRITEBYTECODE": "1",
            WIRED_FOLDER_VARIABLE: str(self.result.wired_folder),
            ENGINE_ROOT_VARIABLE: str(self.engine),
        }
        command = run_line(str(self.engine), str(self.result.wired_folder), MODULE_NAME, "audits", arguments)
        return subprocess.run(["bash", "-c", command], capture_output=True, text=True, env=environment, cwd=str(self.root), timeout=TIMEOUT_SECONDS)

    def test_the_wiring_has_no_issues_and_writes_the_procedures(self) -> None:
        self.assertEqual(self.result.issues.as_dicts(), [])
        written = files_under(self.result.wired_folder)
        for procedure in sorted((MODULE_FOLDER / "procedures").glob("*.md")):
            self.assertTrue(any(f"/{procedure.stem}" in f"/{path}" for path in written), procedure.stem)

    def test_every_script_that_a_procedure_names_is_a_script_of_the_module(self) -> None:
        scripts = json.loads((MODULE_FOLDER / "module.json").read_text(encoding="utf-8"))["scripts"]
        named = {name for procedure in (MODULE_FOLDER / "procedures").glob("*.md") for name in SCRIPT_PLACEHOLDER.findall(procedure.read_text(encoding="utf-8"))}
        self.assertTrue(named)
        self.assertEqual(named - set(scripts), {"<name>"})

    def test_an_audit_through_the_entry_script_finds_nothing_on_a_clean_engine_root_and_then_the_planted_fault(self) -> None:
        clean = self.run_audits("--audit", "writing")
        self.assertEqual((clean.returncode, clean.stdout), (0, ""), clean.stderr)
        planted = self.engine / MODULES_FOLDER_NAME / "planted" / "notes.md"
        planted.parent.mkdir(parents=True)
        planted.write_text(f"# Notes\n\nOne clause {chr(0x2014)} and another.\n", encoding="utf-8")
        found = self.run_audits("--audit", "writing")
        self.assertEqual(found.returncode, 0, found.stderr)
        self.assertEqual(found.stdout.strip(), "writing: modules/planted/notes.md:3: an em-dash")


if __name__ == "__main__":
    unittest.main()

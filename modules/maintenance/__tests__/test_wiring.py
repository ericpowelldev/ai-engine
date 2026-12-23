"""Tests of this module in a session: a wiring run of a temporary profile that loads this module, a fixture module that handles skills, and a brand's agent module, and an audit started through the engine's entry script."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, stock_brand, wire_temporary_profile
from baseline.features.launching.variables import WIRED_FOLDER_VARIABLE
from lib.runs.runs import run_line

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[1]
FIXTURES = MODULE_FOLDER / "__fixtures__" / "features" / "audits"
SCRIPT_PLACEHOLDER = re.compile(r"\{\{SCRIPT:([^}]+)\}\}")
TIMEOUT_SECONDS = 60

# CORE - TESTS ---------------------------------------------------------------- #


class MaintenanceWiringTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        cls.root = Path(os.path.realpath(temporary.name))
        brand = stock_brand()
        modules = [LoadedModule(FIXTURES / "notes-handler"), LoadedModule(MODULE_FOLDER), LoadedModule(agent_module_folder(brand))]
        cls.wiring = wire_temporary_profile(cls.root, brand, modules)

    def test_the_module_wires_without_an_issue(self) -> None:
        self.assertEqual(self.wiring.result.issues.as_dicts(), [])
        self.assertIn("audit-module", {path.parent.name for path in self.wiring.wired_folder.rglob("*.md")})

    def test_the_engine_audit_is_wired_only_when_its_feature_is_on(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        brand = stock_brand()
        modules = [LoadedModule(FIXTURES / "notes-handler"), LoadedModule(MODULE_FOLDER, {"features": {"engine_audit": True}}), LoadedModule(agent_module_folder(brand))]
        wiring = wire_temporary_profile(Path(os.path.realpath(temporary.name)), brand, modules)
        engine_skills = {"audit-engine", "engine-standards"}
        self.assertEqual(wiring.result.issues.as_dicts(), [])
        self.assertLessEqual(engine_skills, {path.parent.name for path in wiring.wired_folder.rglob("*.md")})
        self.assertFalse(engine_skills & {path.parent.name for path in self.wiring.wired_folder.rglob("*.md")})

    def test_the_engine_audit_alone_wires_without_an_issue(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        brand = stock_brand()
        only = LoadedModule(MODULE_FOLDER, {"features": {"engine_audit": True, "module_audit": False}})
        wiring = wire_temporary_profile(Path(os.path.realpath(temporary.name)), brand, [LoadedModule(FIXTURES / "notes-handler"), only, LoadedModule(agent_module_folder(brand))])
        self.assertEqual(wiring.result.issues.as_dicts(), [])

    def test_every_script_that_a_text_names_is_a_script_of_the_module(self) -> None:
        scripts = json.loads((MODULE_FOLDER / "module.json").read_text(encoding="utf-8"))["scripts"]
        texts = [path.read_text(encoding="utf-8") for folder in ("content", "docs") for path in (MODULE_FOLDER / folder).rglob("*.md")]
        named = {name for text in texts for name in SCRIPT_PLACEHOLDER.findall(text)}
        self.assertTrue(named)
        self.assertLessEqual(named, set(scripts))

    def test_a_brief_that_a_reader_opens_as_a_file_holds_no_placeholder(self) -> None:
        text = (MODULE_FOLDER / "docs" / "audit-run.md").read_text(encoding="utf-8")
        self.assertNotIn("{{", text[text.index("## The reader's brief") :])

    def test_an_audit_runs_through_the_entry_script_in_the_session(self) -> None:
        command = run_line(str(self.wiring.engine), str(self.wiring.wired_folder), MODULE_FOLDER, "audits", [str(FIXTURES / "faulty-module"), "--audit", "work_markers"])
        environment = {"HOME": str(self.wiring.home), "PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1", WIRED_FOLDER_VARIABLE: str(self.wiring.wired_folder)}
        done = subprocess.run(["bash", "-c", command], capture_output=True, text=True, env=environment, cwd=str(self.root), timeout=TIMEOUT_SECONDS)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue(done.stdout.startswith("work_markers: README.md:3: "), done.stdout)


if __name__ == "__main__":
    unittest.main()

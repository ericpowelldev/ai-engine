"""Tests of the shared connectors of the atlas: the part `atlas` of the orientation report that the hand phase hands, and that part run as the start of a session runs it, in an atlas and in another folder, on a wired temporary profile with a temporary engine root and a temporary home."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from baseline.features.modules.module_code import import_module_file
from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, stock_brand, wire_temporary_profile, wiring_file
from baseline.features.launching.variables import BRAND_VARIABLE, ENGINE_ROOT_VARIABLE, MODULE_FOLDER_VARIABLE, PROFILE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from lib.__tests__.environments import system_variables
from lib.forms.orientation_report_part import ORIENTATION_REPORT_PART, build_script_part, script_part_words

MODULE_FOLDER = Path(__file__).resolve().parents[5]
connectors = wiring_file(MODULE_FOLDER, "atlas", "shared", "connectors")
atlas = import_module_file(MODULE_FOLDER / "features" / "atlas" / "scripts" / "atlas.py")

# CONSTANTS ---------------------------------------------------------------- #

BRAND = stock_brand()
DEFAULTS = json.loads((MODULE_FOLDER / "module.json").read_text(encoding="utf-8"))["options"]
TIMEOUT_SECONDS = 60
ATLAS_NAME = "shop-atlas"
PROJECT = "The shop"

# HELPERS ---------------------------------------------------------------- #


class RecordedHandoffs:
    """Stands in for the handoffs of a wiring run: records each form handed with its item."""

    def __init__(self) -> None:
        self.handed = []

    def hand(self, form: str, item: dict) -> None:
        """Record one handed item under its form."""
        self.handed.append((form, item))


# CORE - TESTS ---------------------------------------------------------------- #


class ConnectorsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        cls.root = Path(os.path.realpath(temporary.name))
        modules = [LoadedModule(MODULE_FOLDER), LoadedModule(agent_module_folder(BRAND))]
        wiring = wire_temporary_profile(cls.root, BRAND, modules)
        cls.home, cls.engine, cls.profile, cls.wired_folder = wiring.home, wiring.engine, wiring.profile, wiring.wired_folder

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.projects = Path(os.path.realpath(temporary.name))
        self.atlas = self.projects / ATLAS_NAME

    def environment(self) -> dict:
        """Give the environment of the atlas script in a session of the wired profile, with the temporary home and engine root, started for this module's folder."""
        return {
            **system_variables(),
            MODULE_FOLDER_VARIABLE: str(MODULE_FOLDER),
            "HOME": str(self.home),
            "PATH": os.environ.get("PATH", ""),
            "PYTHONDONTWRITEBYTECODE": "1",
            PROFILE_FOLDER_VARIABLE: str(self.profile),
            WIRED_FOLDER_VARIABLE: str(self.wired_folder),
            ENGINE_ROOT_VARIABLE: str(self.engine),
            BRAND_VARIABLE: BRAND,
        }

    def run_words(self, words: list, folder: Path) -> subprocess.CompletedProcess:
        """Run an argument list as the orientation report runs a script part, in the folder the session started in."""
        return subprocess.run(words, capture_output=True, text=True, env=self.environment(), cwd=str(folder), timeout=TIMEOUT_SECONDS)

    def handed_part(self) -> dict:
        """Run the hand phase's connector on a stand-in context of this module, and give the one item it hands."""
        handoffs = RecordedHandoffs()
        connectors.hand_atlas_part(SimpleNamespace(handoffs=handoffs, module_folder=str(MODULE_FOLDER)))
        self.assertEqual(len(handoffs.handed), 1)
        return handoffs.handed[0]

    # The Hand Phase //

    def test_the_hand_phase_hands_the_atlas_part_that_runs_the_orientation_action(self) -> None:
        form, part = self.handed_part()
        self.assertEqual(form, ORIENTATION_REPORT_PART)
        self.assertEqual(part, build_script_part(connectors.PART_NAME, str(MODULE_FOLDER), connectors.SCRIPT_NAME, connectors.SCRIPT_ARGUMENTS))

    # The Part At The Start Of A Session //

    def test_the_atlas_part_prints_the_status_and_an_existing_handoff_in_an_atlas_and_nothing_elsewhere(self) -> None:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = atlas.main(["create", "--folder", str(self.atlas), "--name", ATLAS_NAME, "--project", PROJECT], self.environment())
        self.assertEqual(code, 0, err.getvalue())
        _form, part = self.handed_part()
        words = script_part_words(self.engine, self.wired_folder, part)
        in_atlas = self.run_words(words, self.atlas)
        self.assertEqual(in_atlas.returncode, 0, in_atlas.stderr)
        self.assertIn(f"Project: {PROJECT}", in_atlas.stdout)
        handoff = self.atlas / DEFAULTS["records"]["handoff"]["path"]
        self.assertIn(f"Handoff: {handoff.name}.", in_atlas.stdout)
        handoff.unlink()
        without = self.run_words(words, self.atlas)
        self.assertEqual(without.returncode, 0, without.stderr)
        self.assertNotIn("Handoff:", without.stdout)
        elsewhere = self.run_words(words, self.projects)
        self.assertEqual((elsewhere.returncode, elsewhere.stdout), (0, ""), elsewhere.stderr)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()

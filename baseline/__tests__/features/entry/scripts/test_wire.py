"""Tests of the script `wire`, in a temporary engine root and a temporary home: one wiring run per profile and brand, a dry run, a project's profile, the known profiles, and the launchers."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import os
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import List

from baseline.__tests__.engine_test_helpers import AGENT_FEATURE, write_agent_module, write_json, write_text
from baseline.__tests__.features.entry.scripts.temporary_engine_case import BRAND, FIXTURE_MODULE, TemporaryEngineTestCase
from baseline.file_names import LOAD_ORDER_FILE_NAME, LOCAL_FOLDER_NAME, PROJECT_PROFILE_FOLDER_NAME, WIRING_LOG_FILE_NAME
from baseline.features.launching.machine import bin_folder_of
from baseline.features.profiles.known import list_known_profiles
from baseline.features.entry.scripts import wire
from baseline.features.wiring.wiring_load import connectors_file_of
from lib.names.names import launcher_name

# CONSTANTS ---------------------------------------------------------------- #

SECOND_BRAND = "brandz"

# A module's connectors file for the second brand: it hands the launch facts of a fake program.
SECOND_BRAND_CONNECTORS = (
    "from baseline.features.launching.launch_facts import LAUNCH_FACTS_HANDOFF\n\n\n"
    "def hand_launch_facts(context):\n"
    "    context.handoffs.hand(LAUNCH_FACTS_HANDOFF, {\"program\": \"brandz-agent\", \"config_folder_variable\": \"BRANDZ_HOME\"})\n\n\n"
    "HAND = [hand_launch_facts]\n"
)

# CORE - WIRE SCRIPT TESTS ---------------------------------------------------------------- #


class ResultLinesTest(unittest.TestCase):
    def test_an_amendment_that_changed_no_text_is_printed_only_in_a_dry_run(self) -> None:
        result = SimpleNamespace(wired_folder="wired", changes=[], issues=[], unapplied_amendments=["a-file: a-part"])
        for dry_run in (True, False):
            with self.subTest(dry_run=dry_run):
                self.assertEqual(any("a-file: a-part" in line for line in wire.result_lines(result, dry_run)), dry_run)

class WireScriptTest(TemporaryEngineTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.profile = self.make_profile(self.base / "profiles" / "bakery", {"name": "bakery"})

    def wire(self, *words: str) -> tuple:
        """Run the script on the temporary machine, and give its exit code, its output lines, and its stderr."""
        output, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(stderr):
            code = wire.main(list(words), environ=dict(os.environ), engine_root=str(self.engine), machine=self.machine())
        return code, output.getvalue().splitlines(), stderr.getvalue()

    def known(self) -> List[str]:
        """List the paths of the known profiles."""
        return [entry.path for entry in list_known_profiles(self.engine)[0]]

    def launcher(self, brand: str = BRAND) -> Path:
        """Give the launcher file of the profile for a brand."""
        return bin_folder_of(self.engine) / launcher_name(brand, "bakery")

    def test_a_run_wires_the_profile_prints_its_changes_and_makes_it_ready_to_launch(self) -> None:
        code, lines, stderr = self.wire("--profile", str(self.profile), "--brand", BRAND)
        wired = self.wired_folder(self.profile)
        self.assertEqual((code, stderr), (0, ""))
        self.assertTrue((wired / WIRING_LOG_FILE_NAME).is_file())
        self.assertIn(f"wired folder: {wired}", lines)
        self.assertTrue(any(line.startswith("create ") for line in lines))
        self.assertEqual(self.known(), [str(self.profile)])
        self.assertTrue(self.launcher().is_file())
        self.assertIn(f"launcher for {BRAND}: {launcher_name(BRAND, 'bakery')}", lines)
        self.assertFalse((self.home / ".zshrc").exists())

    def test_a_dry_run_lists_the_changes_and_writes_nothing(self) -> None:
        code, lines, stderr = self.wire("--profile", str(self.profile), "--brand", BRAND, "--dry-run")
        self.assertEqual(code, 0)
        self.assertTrue(any(line.startswith("create ") for line in lines))
        self.assertIn("dry run", stderr)
        self.assertFalse((self.profile / LOCAL_FOLDER_NAME).exists())
        self.assertFalse((self.engine / LOCAL_FOLDER_NAME).exists())
        self.assertEqual(os.listdir(self.home), [])

    def test_a_project_profile_gets_its_own_wired_folder_and_nothing_is_written_into_the_project(self) -> None:
        project = self.make_profile(self.base / "projects" / "shop" / PROJECT_PROFILE_FOLDER_NAME, {"name": "shop"})
        code, lines, _stderr = self.wire("--profile", str(self.profile), "--brand", BRAND, "--project-profile", str(project))
        self.assertEqual(code, 0)
        self.assertTrue((self.wired_folder(self.profile, project_profile=project) / WIRING_LOG_FILE_NAME).is_file())
        self.assertFalse(self.wired_folder(self.profile).exists())
        self.assertEqual(sorted(os.listdir(project)), ["profile.json"])
        self.assertEqual(self.known(), [str(self.profile)])

    def test_wiring_one_brand_keeps_the_launcher_of_another_brand_of_the_profile(self) -> None:
        module = write_agent_module(self.base / "modules", SECOND_BRAND)
        write_text(connectors_file_of(str(module), AGENT_FEATURE, SECOND_BRAND), SECOND_BRAND_CONNECTORS)
        write_json(self.profile / LOAD_ORDER_FILE_NAME, {"modules": [{"path": str(module)}]})
        self.assertEqual(self.wire("--profile", str(self.profile), "--brand", SECOND_BRAND)[0], 0)
        self.assertTrue(self.launcher(SECOND_BRAND).is_file())
        self.assertFalse(self.launcher().exists())
        code, _lines, _stderr = self.wire("--profile", str(self.profile), "--brand", BRAND)
        self.assertEqual(code, 0)
        self.assertTrue(self.launcher().is_file())
        self.assertTrue(self.launcher(SECOND_BRAND).is_file())

    def test_turning_an_agent_module_off_removes_its_launcher(self) -> None:
        self.assertEqual(self.wire("--profile", str(self.profile), "--brand", BRAND)[0], 0)
        self.assertTrue(self.launcher().is_file())
        write_json(self.profile / LOAD_ORDER_FILE_NAME, {"modules": [{"path": str(self.engine / "modules" / FIXTURE_MODULE.name), "enabled": False}]})
        self.assertEqual(self.wire("--profile", str(self.profile), "--brand", BRAND)[0], 0)
        self.assertFalse(self.launcher().exists())

    def test_a_folder_without_a_profile_or_a_brand_that_cannot_be_one_fails_and_writes_nothing(self) -> None:
        cases = (("no profile", self.base / "missing", BRAND), ("shared", self.profile, "shared"))
        for label, folder, brand in cases:
            with self.subTest(label):
                code, lines, stderr = self.wire("--profile", str(folder), "--brand", brand)
                self.assertEqual((code, lines), (1, []))
                self.assertTrue(stderr)
        self.assertFalse((self.engine / LOCAL_FOLDER_NAME).exists())


if __name__ == "__main__":
    unittest.main()

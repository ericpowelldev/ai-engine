"""Tests of wiring this module and running its script as a session would: a temporary profile that loads it and the agent module of a brand wires on a temporary engine root and a temporary home with only the issues listed here, and the doctor, started through the engine's entry script, finds no failing point for a sound profile and the failing points of a broken one, and its repair wires a removed wired folder again, writing only in the profile's and the engine's .local/ folders."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List, Tuple
from unittest import mock

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, link_engine_parts, stock_brand, write_json, write_stock_profile
from baseline.features.wiring.wire_profile import WireProfileResult, wire_profile
from baseline.file_names import (
    BASELINE_FOLDER_NAME,
    ENGINE_VERSION_FILE_NAME,
    LIB_FOLDER_NAME,
    LOAD_ORDER_FILE_NAME,
    LOCAL_FOLDER_NAME,
    MODULES_FOLDER_NAME,
    PROFILE_FILE_NAME,
    WIRING_LOG_FILE_NAME,
)
from baseline.features.launching.launch_facts import LaunchFacts
from baseline.features.launching.machine import MAC, Machine, bin_folder_of
from baseline.features.launching.ready import ReadyProfile, write_ready_launchers
from baseline.features.launching.variables import session_variables
from baseline.features.modules.module_code import import_module_file
from baseline.features.profiles.known import add_known_profile
from baseline.features.entry.script_output import FAILURE_EXIT_CODE
from lib.runs.runs import ENTRY_SCRIPT_FILE_NAME

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[1]
DOCTOR_FOLDER = MODULE_FOLDER / "content" / "skills" / "doctor" / "scripts"
BRAND = stock_brand()
AGENT_MODULE_FOLDER = ENGINE_SOURCE_ROOT / MODULES_FOLDER_NAME / f"agent-{BRAND}"
PROFILE_NAME = "bakery"
SCRIPT_TIMEOUT_SECONDS = 60

doctor = import_module_file(DOCTOR_FOLDER / "doctor.py")
doctor_points = import_module_file(DOCTOR_FOLDER / "doctor_points.py")

# HELPERS ---------------------------------------------------------------- #


def files_with_bytes(folder: Path) -> Dict[str, bytes]:
    """Map every file under a folder to its bytes, by its path relative to the folder."""
    return {path.relative_to(folder).as_posix(): path.read_bytes() for path in folder.rglob("*") if path.is_file()}


def files_outside(root: Path, skipped: Tuple[Path, ...]) -> Dict[str, bytes]:
    """Map every folder (to empty bytes) and file (to its bytes) under a folder by its path relative to the folder, leaving out the folders skipped and never entering a linked folder."""
    found: Dict[str, bytes] = {}
    for folder, folders, files in os.walk(root):
        folders[:] = [name for name in folders if Path(folder, name) not in skipped]
        for name in folders:
            found[Path(folder, name).relative_to(root).as_posix() + "/"] = b""
        for name in files:
            path = Path(folder, name)
            found[path.relative_to(root).as_posix()] = path.read_bytes()
    return found


def failing_points(output: str) -> List[str]:
    """List the name of each failing point that the doctor printed."""
    return [line.split(": ")[1] for line in output.splitlines() if line.startswith("fail: ")]


# CORE - TESTS ---------------------------------------------------------------- #


class ProfileDoctorWiringTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))
        self.home = self.root / "home"
        self.programs = self.root / "programs"
        for folder in (self.home, self.programs):
            folder.mkdir()
        patcher = mock.patch.dict(os.environ, {"HOME": str(self.home), "USERPROFILE": str(self.home), "PATH": str(self.programs)})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.engine = link_engine_parts(self.root / "engine", (BASELINE_FOLDER_NAME, LIB_FOLDER_NAME, ENGINE_VERSION_FILE_NAME, ENTRY_SCRIPT_FILE_NAME))
        self.stock = write_stock_profile(self.engine)
        self.profile = self.root / "profiles" / PROFILE_NAME
        write_json(self.profile / PROFILE_FILE_NAME, {"name": PROFILE_NAME})
        self.machine = Machine(MAC, self.home)

    def write_load_order(self, folders: List[Path]) -> None:
        """Write the profile's local load order with each module by its folder's name and its path."""
        modules = [{"path": str(folder)} for folder in folders]
        write_json(self.profile / LOCAL_FOLDER_NAME / LOAD_ORDER_FILE_NAME, {"modules": modules})

    def wire(self) -> WireProfileResult:
        """Wire the profile for the brand on the temporary engine root and home."""
        return wire_profile(
            str(self.profile),
            BRAND,
            engine_root=str(self.engine),
            stock_profile_folder=str(self.stock),
            home_folder=str(self.home),
            platform=self.machine.platform,
            environ={},
        )

    def make_ready(self, facts: LaunchFacts) -> None:
        """Add the profile to the known profiles and write its launcher, as wiring it with the engine's entry script does."""
        self.assertEqual(add_known_profile(self.engine, self.profile), [])
        ready = ReadyProfile(str(self.profile), PROFILE_NAME)
        write_ready_launchers(ready, self.engine, [BRAND], {BRAND: facts}, self.machine)
        self.assertEqual(list(ready.launchers), [BRAND])

    def run_doctor(self, wired_folder: Path, *arguments: str) -> Tuple[int, str]:
        """Run the doctor with the arguments given through the entry script of the temporary engine root with a session's variables, and give its exit code and its output."""
        environment = session_variables(str(self.profile), None, str(wired_folder), str(self.engine), BRAND)
        environment.update({"HOME": str(self.home), "PATH": str(self.programs), "PYTHONDONTWRITEBYTECODE": "1"})
        done = subprocess.run(
            [sys.executable, str(self.engine / ENTRY_SCRIPT_FILE_NAME), "run", str(MODULE_FOLDER), "content/skills/doctor/scripts/doctor.py", *arguments],
            capture_output=True,
            text=True,
            env=environment,
            timeout=SCRIPT_TIMEOUT_SECONDS,
        )
        return done.returncode, done.stdout + done.stderr

    def test_a_profile_that_loads_the_module_wires_with_no_issues(self) -> None:
        self.write_load_order([MODULE_FOLDER, AGENT_MODULE_FOLDER])
        self.assertEqual(self.wire().issues.as_dicts(), [])

    def test_the_doctor_passes_a_sound_profile_and_names_what_breaks(self) -> None:
        modules = [MODULE_FOLDER, AGENT_MODULE_FOLDER]
        self.write_load_order(modules)
        result = self.wire()
        self.assertEqual(result.issues.as_dicts(), [])
        self.make_ready(result.launch_facts)
        wired = result.wired_folder

        # Sound Profile //

        before = files_with_bytes(self.profile)
        code, output = self.run_doctor(wired)
        self.assertEqual((code, failing_points(output)), (0, []), output)
        self.assertEqual(files_with_bytes(self.profile), before)

        # Missing Launcher //

        launcher = bin_folder_of(self.engine) / f"{BRAND}-{PROFILE_NAME}"
        launcher.unlink()
        code, output = self.run_doctor(wired)
        self.assertEqual((code, failing_points(output)), (FAILURE_EXIT_CODE, [doctor_points.LAUNCHERS_POINT]), output)

        # Entry Whose Path Does Not Exist //

        self.write_load_order(modules + [self.root / "modules" / "gone"])
        code, output = self.run_doctor(wired)
        self.assertEqual((code, failing_points(output)), (FAILURE_EXIT_CODE, [doctor_points.PROFILE_POINT, doctor_points.LAUNCHERS_POINT, doctor_points.wired_point_name(BRAND, None)]), output)

    def test_the_repair_wires_a_removed_wired_folder_again_and_writes_only_in_the_local_folders(self) -> None:
        self.write_load_order([MODULE_FOLDER, AGENT_MODULE_FOLDER])
        result = self.wire()
        self.assertEqual(result.issues.as_dicts(), [])
        self.make_ready(result.launch_facts)
        wired = result.wired_folder
        own_wired_point = doctor_points.wired_point_name(BRAND, None)
        shutil.rmtree(wired)
        code, output = self.run_doctor(wired)
        self.assertEqual((code, failing_points(output)), (FAILURE_EXIT_CODE, [own_wired_point]), output)

        # Repair //

        local_folders = (self.profile / LOCAL_FOLDER_NAME, self.engine / LOCAL_FOLDER_NAME)
        before = files_outside(self.root, local_folders)
        code, output = self.run_doctor(wired, doctor.REPAIR_OPTION)
        self.assertEqual((code, failing_points(output)), (0, []), output)
        self.assertIn(doctor.repairing_line(own_wired_point), output.splitlines())
        self.assertIn(doctor_points.closing_line([]), output.splitlines())
        self.assertTrue((wired / WIRING_LOG_FILE_NAME).is_file())
        self.assertEqual(files_outside(self.root, local_folders), before)

        # Check Again //

        code, output = self.run_doctor(wired)
        self.assertEqual((code, failing_points(output)), (0, []), output)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()

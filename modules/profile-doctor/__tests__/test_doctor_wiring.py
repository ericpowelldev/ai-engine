"""Tests of wiring this module and running its script as a session would: a temporary profile that loads it and the agent module of a brand wires on a temporary engine root and a temporary home with only the issues listed here, and the doctor, started through the engine's entry script, finds no failing point for a sound profile and the failing points of a broken one."""

# IMPORTS ---------------------------------------------------------------- #

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List, Tuple
from unittest import mock

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, link_engine_parts, refuse_windows_shell, stock_brand, write_json, write_stock_profile
from baseline.connectors.wire_profile import WireProfileResult, wire_profile
from baseline.file_names import (
    BASELINE_FOLDER_NAME,
    ENGINE_VERSION_FILE_NAME,
    LIB_FOLDER_NAME,
    LOAD_ORDER_FILE_NAME,
    LOCAL_FOLDER_NAME,
    MODULES_FOLDER_NAME,
    PROFILE_FILE_NAME,
)
from baseline.launching.launch_facts import LaunchFacts
from baseline.launching.path_entry import MAC, Machine, bin_folder_of
from baseline.launching.ready import ReadyProfile, write_ready_launchers
from baseline.launching.variables import session_variables
from baseline.profiles.known import add_known_profile
from lib.names.names import path_key

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[1]
BRAND = stock_brand()
AGENT_MODULE_FOLDER = ENGINE_SOURCE_ROOT / MODULES_FOLDER_NAME / f"agent-{BRAND}"
PROFILE_NAME = "bakery"
SCRIPT_TIMEOUT_SECONDS = 60

# The programs that the engine's entry script needs, and only those, linked into the temporary path, found before any test changes the environment.
ENTRY_SCRIPT_PROGRAMS = {"python3": sys.executable, "dirname": shutil.which("dirname"), "tr": shutil.which("tr")}

# HELPERS ---------------------------------------------------------------- #


def files_with_bytes(folder: Path) -> Dict[str, bytes]:
    """Map every file under a folder to its bytes, by its path relative to the folder."""
    return {path.relative_to(folder).as_posix(): path.read_bytes() for path in folder.rglob("*") if path.is_file()}


def failing_points(output: str) -> List[str]:
    """List the name of each failing point that the doctor printed."""
    return [line.split(": ")[1] for line in output.splitlines() if line.startswith("fail: ")]


# CORE - TESTS ---------------------------------------------------------------- #


class DoctorWiringTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))
        self.home = self.root / "home"
        self.programs = self.root / "programs"
        for folder in (self.home, self.programs):
            folder.mkdir()
        for name, target in ENTRY_SCRIPT_PROGRAMS.items():
            (self.programs / name).symlink_to(target)
        patcher = mock.patch.dict(os.environ, {"HOME": str(self.home), "USERPROFILE": str(self.home), "PATH": str(self.programs)})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.engine = link_engine_parts(self.root / "engine", (BASELINE_FOLDER_NAME, LIB_FOLDER_NAME, ENGINE_VERSION_FILE_NAME))
        self.stock = write_stock_profile(self.engine)
        self.profile = self.root / "profiles" / PROFILE_NAME
        write_json(self.profile / PROFILE_FILE_NAME, {"name": PROFILE_NAME, "brands": [BRAND]})
        self.machine = Machine(MAC, self.home, "/bin/zsh", refuse_windows_shell)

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
        )

    def make_ready(self, facts: LaunchFacts) -> None:
        """Add the profile to the known profiles and write its launcher, as wiring it with the engine's entry script does."""
        self.assertEqual(add_known_profile(self.engine, PROFILE_NAME, self.profile), [])
        ready = ReadyProfile(str(self.profile), PROFILE_NAME)
        write_ready_launchers(ready, self.engine, [BRAND], {BRAND: facts}, self.machine)
        self.assertEqual(list(ready.launchers), [BRAND])

    def run_doctor(self, wired_folder: Path) -> Tuple[int, str]:
        """Run the doctor through the entry script of the temporary engine root with a session's variables, and give its exit code and its output."""
        environment = session_variables(str(self.profile), None, str(wired_folder), str(self.engine), BRAND)
        environment.update({"HOME": str(self.home), "PATH": str(self.programs), "PYTHONDONTWRITEBYTECODE": "1"})
        done = subprocess.run(
            ["/bin/bash", str(self.engine / BASELINE_FOLDER_NAME / "scripts" / "run.sh"), "run", path_key(MODULE_FOLDER), "doctor"],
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
        self.assertEqual((code, failing_points(output)), (1, ["launchers"]), output)

        # Entry Whose Path Does Not Exist //

        self.write_load_order(modules + [self.root / "modules" / "gone"])
        code, output = self.run_doctor(wired)
        self.assertEqual((code, failing_points(output)), (1, ["profile", "launchers", f"wired {BRAND}/{PROFILE_NAME}"]), output)


if __name__ == "__main__":
    unittest.main()

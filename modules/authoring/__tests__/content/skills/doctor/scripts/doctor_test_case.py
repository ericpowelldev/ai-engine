"""The test case of the doctor's tests: a temporary profile, engine root, and home, with the helpers that the tests of the points and of the script share."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, write_agent_module, write_json, write_stock_profile, write_text
from baseline.features.wiring.wire_profile import wire_profile
from baseline.file_names import ENGINE_VERSION_FILE_NAME, LOAD_ORDER_FILE_NAME, LOCAL_FOLDER_NAME, MODULE_FILE_NAME, PROFILE_FILE_NAME
from baseline.features.issues.issues import Issues
from baseline.features.launching.launchers import BRAND_KEY, LAUNCHERS_KEY, PROFILE_KEY, write_record
from baseline.features.launching.machine import bin_folder_of
from baseline.features.modules.module_code import import_module_file
from baseline.features.profiles.resolve import resolve_profile_folder

DOCTOR_FOLDER = Path(__file__).resolve().parents[5] / "content" / "skills" / "doctor" / "scripts"

doctor = import_module_file(DOCTOR_FOLDER / "doctor.py")
doctor_points = import_module_file(DOCTOR_FOLDER / "doctor_points.py")

# CONSTANTS ---------------------------------------------------------------- #

BRAND = "brandx"
PLATFORM = "linux"
PROFILE_NAME = "bakery"

# HELPERS ---------------------------------------------------------------- #


def files_with_bytes(folder: Path) -> Dict[str, bytes]:
    """Map every file under a folder to its bytes, by its path relative to the folder."""
    return {path.relative_to(folder).as_posix(): path.read_bytes() for path in folder.rglob("*") if path.is_file()}


# CORE - TEST CASE ---------------------------------------------------------------- #


class DoctorTestCase(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))
        self.home = self.root / "home"
        self.home.mkdir()
        self.engine = self.root / "engine"
        self.engine.mkdir()
        shutil.copy(ENGINE_SOURCE_ROOT / ENGINE_VERSION_FILE_NAME, self.engine / ENGINE_VERSION_FILE_NAME)
        self.stock = write_stock_profile(self.engine)
        self.module = self.root / "modules" / "bread"
        write_json(self.module / MODULE_FILE_NAME, {"name": "bread"})
        self.profile = self.root / "profiles" / PROFILE_NAME
        write_json(self.profile / PROFILE_FILE_NAME, {"name": PROFILE_NAME})
        self.write_load_order([{"path": str(self.module)}])
        self.machine = doctor_points.DoctorMachine(str(self.engine), str(self.home), PLATFORM)

    def write_load_order(self, modules: List[dict]) -> None:
        """Write the profile's local load order."""
        write_json(self.profile / LOCAL_FOLDER_NAME / LOAD_ORDER_FILE_NAME, {"modules": modules})

    def load_agent(self) -> None:
        """Make the profile load an agent module of the brand, which hands no launch facts."""
        self.write_load_order([{"path": str(self.module)}, {"path": str(write_agent_module(self.root / "modules", BRAND))}])

    def wire(self, project_folder: str = None) -> Path:
        """Wire the profile for the brand, with a project's profile when given, and give its wired folder."""
        result = wire_profile(
            str(self.profile),
            BRAND,
            engine_root=str(self.engine),
            stock_profile_folder=str(self.stock),
            home_folder=str(self.home),
            platform=PLATFORM,
            environ={},
            project_profile_folder=project_folder,
        )
        self.assertEqual(result.issues.as_dicts(), [])
        return result.wired_folder

    def resolve(self):
        """Resolve the profile and give it with the issues of resolving."""
        issues = Issues()
        return resolve_profile_folder(str(self.profile), None, str(self.engine), str(self.home), issues, environ={}), issues

    def record_launcher(self, file_name: str, write_file: bool) -> None:
        """Record a launcher of the profile for the brand, writing its file when asked."""
        write_record(self.engine, {LAUNCHERS_KEY: {file_name: {PROFILE_KEY: str(self.profile), BRAND_KEY: BRAND}}})
        if write_file:
            write_text(bin_folder_of(self.engine) / file_name, "launcher")

    def run_doctor(self, argv: List[str], environ: Dict[str, str]):
        """Run the script in-process on the temporary engine root and give its exit code, its output, and its messages."""
        output, messages = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(messages):
            code = doctor.main(argv, environ, str(self.engine))
        return code, output.getvalue(), messages.getvalue()

    def repair(self):
        """Run the script with the repair on the profile, and give its exit code and its output's lines."""
        code, output, _messages = self.run_doctor(["--profile", str(self.profile), doctor.REPAIR_OPTION], {"HOME": str(self.home)})
        return code, output.splitlines()

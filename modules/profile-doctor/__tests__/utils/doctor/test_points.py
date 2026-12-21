"""Tests of the doctor's points on a temporary profile, engine root, and home: each point holds for a sound profile and fails, naming the repair, for a broken one, and no point writes."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, write_json, write_stock_profile, write_text
from baseline.connectors.wire_profile import wire_profile
from baseline.file_names import (
    ENGINE_VERSION_FILE_NAME,
    KNOWN_PROFILES_FILE_NAME,
    LOAD_ORDER_FILE_NAME,
    LOCAL_FOLDER_NAME,
    MODULE_FILE_NAME,
    PROFILE_FILE_NAME,
    WIRED_FOLDER_NAME,
    WIRING_LOG_FILE_NAME,
)
from baseline.issues.issues import Issues
from baseline.launching.launchers import BRAND_KEY, LAUNCHERS_KEY, PROFILE_KEY
from baseline.launching.path_entry import bin_folder_of
from baseline.launching.variables import PROFILE_FOLDER_VARIABLE
from baseline.profiles.known import add_known_profile, write_record
from baseline.profiles.resolve import resolve_profile_folder
from baseline.scripts.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE
from baseline.wired_folder.log import read_log

DOCTOR_FOLDER = Path(__file__).resolve().parents[3] / "utils" / "doctor"
sys.dont_write_bytecode = True
sys.path.insert(0, str(DOCTOR_FOLDER))

import doctor  # noqa: E402
import doctor_points  # noqa: E402

# CONSTANTS ---------------------------------------------------------------- #

BRAND = "brandx"
PLATFORM = "linux"
PROFILE_NAME = "bakery"

# HELPERS ---------------------------------------------------------------- #


def files_with_bytes(folder: Path) -> Dict[str, bytes]:
    """Map every file under a folder to its bytes, by its path relative to the folder."""
    return {path.relative_to(folder).as_posix(): path.read_bytes() for path in folder.rglob("*") if path.is_file()}


# CORE - TESTS ---------------------------------------------------------------- #


class DoctorPointsTest(unittest.TestCase):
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
        self.write_load_order([{"name": "bread", "path": str(self.module)}])
        self.machine = doctor_points.DoctorMachine(str(self.engine), str(self.home), PLATFORM)

    def write_load_order(self, modules: List[dict]) -> None:
        """Write the profile's local load order."""
        write_json(self.profile / LOCAL_FOLDER_NAME / LOAD_ORDER_FILE_NAME, {"modules": modules})

    def list_brands(self) -> None:
        """Make the profile list the brand."""
        write_json(self.profile / PROFILE_FILE_NAME, {"name": PROFILE_NAME, "brands": [BRAND]})

    def wire(self, project_folder: str = None) -> Path:
        """Wire the profile for the brand, with a project's profile when given, and give its wired folder."""
        result = wire_profile(
            str(self.profile),
            BRAND,
            engine_root=str(self.engine),
            stock_profile_folder=str(self.stock),
            home_folder=str(self.home),
            platform=PLATFORM,
            project_profile_folder=project_folder,
        )
        self.assertEqual(result.issues.as_dicts(), [])
        return result.wired_folder

    def resolve(self):
        """Resolve the profile and give it with the issues of resolving."""
        issues = Issues()
        return resolve_profile_folder(str(self.profile), None, str(self.engine), str(self.home), issues), issues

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

    # Python //

    def test_the_python_point_holds_from_the_minimum_and_fails_below_it(self) -> None:
        minimum = doctor_points.MINIMUM_PYTHON_VERSION
        self.assertTrue(doctor_points.python_point(minimum + (0,)).holds)
        self.assertFalse(doctor_points.python_point((minimum[0], minimum[1] - 1, 0)).holds)

    # Profile //

    def test_the_profile_point_fails_for_an_entry_whose_path_holds_no_module(self) -> None:
        self.assertTrue(doctor_points.profile_point(*self.resolve()).holds)
        missing = self.root / "modules" / "gone"
        self.write_load_order([{"name": "bread", "path": str(self.module)}, {"name": "gone", "path": str(missing)}])
        point = doctor_points.profile_point(*self.resolve())
        self.assertFalse(point.holds)
        self.assertIn(str(missing), point.sentence)
        self.assertIn("load-order --profile", point.sentence)

    # Known Profiles //

    def test_the_known_point_holds_only_for_a_known_profile_and_never_writes_the_list(self) -> None:
        point = doctor_points.known_point(str(self.engine), str(self.profile))
        self.assertFalse(point.holds)
        self.assertIn(f"register {self.profile}", point.sentence)
        write_json(self.engine / LOCAL_FOLDER_NAME / KNOWN_PROFILES_FILE_NAME, {"profiles": [{"name": "gone", "path": str(self.root / "gone")}, {"name": PROFILE_NAME, "path": str(self.profile)}]})
        before = files_with_bytes(self.engine / LOCAL_FOLDER_NAME)
        self.assertTrue(doctor_points.known_point(str(self.engine), str(self.profile)).holds)
        self.assertEqual(files_with_bytes(self.engine / LOCAL_FOLDER_NAME), before)

    def test_the_known_point_fails_for_an_unusable_list(self) -> None:
        write_text(self.engine / LOCAL_FOLDER_NAME / KNOWN_PROFILES_FILE_NAME, "not json")
        self.assertFalse(doctor_points.known_point(str(self.engine), str(self.profile)).holds)

    # Launchers //

    def test_the_launchers_point_needs_a_recorded_launcher_file_for_each_listed_brand(self) -> None:
        self.assertTrue(doctor_points.launchers_point(str(self.engine), str(self.profile), []).holds)
        cases = (("none recorded", None, False), ("file missing", False, False), ("file present", True, True))
        for label, write_file, holds in cases:
            with self.subTest(label):
                if write_file is not None:
                    self.record_launcher(f"{BRAND}-{PROFILE_NAME}", write_file)
                point = doctor_points.launchers_point(str(self.engine), str(self.profile), [BRAND])
                self.assertEqual(point.holds, holds)
                if not holds:
                    self.assertIn(f"wire --profile {self.profile} --brand {BRAND}", point.sentence)

    # Wired Folders //

    def test_a_wired_point_holds_after_a_wiring_fails_once_the_profile_breaks_and_writes_nothing(self) -> None:
        wired = self.wire()
        self.assertTrue(doctor_points.wired_point(wired, str(self.profile), self.machine).holds)
        self.write_load_order([{"name": "gone", "path": str(self.root / "modules" / "gone")}])
        before = files_with_bytes(self.profile)
        point = doctor_points.wired_point(wired, str(self.profile), self.machine)
        self.assertFalse(point.holds)
        self.assertEqual(point.name, f"wired {BRAND}/{PROFILE_NAME}")
        self.assertIn(f"wire --profile {self.profile} --brand {BRAND}", point.sentence)
        self.assertEqual(files_with_bytes(self.profile), before)

    def test_a_wired_folder_of_a_project_whose_profile_is_gone_fails(self) -> None:
        project = self.root / "project" / ".profile"
        write_json(project / PROFILE_FILE_NAME, {"name": "wedding"})
        wired = self.wire(str(project))
        self.assertEqual(read_log(wired / WIRING_LOG_FILE_NAME).project_profile_folder, str(project))
        self.assertTrue(doctor_points.wired_point(wired, str(self.profile), self.machine).holds)
        shutil.rmtree(project)
        point = doctor_points.wired_point(wired, str(self.profile), self.machine)
        self.assertFalse(point.holds)
        self.assertIn(str(project), point.sentence)

    def test_a_listed_brand_without_its_own_wired_folder_fails(self) -> None:
        self.list_brands()
        resolved, _issues = self.resolve()
        self.assertEqual([point.name for point in doctor_points.unwired_brand_points(resolved)], [f"wired {BRAND}/{PROFILE_NAME}"])
        self.wire()
        self.assertEqual(doctor_points.unwired_brand_points(resolved), [])
        self.assertEqual(
            doctor_points.wired_folders_of(str(self.profile)),
            [self.profile / LOCAL_FOLDER_NAME / WIRED_FOLDER_NAME / BRAND / PROFILE_NAME],
        )

    # The Script //

    def test_the_script_exits_by_whether_every_point_holds(self) -> None:
        self.list_brands()
        self.wire()
        add_known_profile(self.engine, PROFILE_NAME, self.profile)
        self.record_launcher(f"{BRAND}-{PROFILE_NAME}", True)
        environ = {"HOME": str(self.home), PROFILE_FOLDER_VARIABLE: str(self.profile)}
        code, output, _ = self.run_doctor([], environ)
        self.assertEqual(code, 0, output)
        self.assertTrue(all(line.startswith("pass: ") for line in output.splitlines()[:-1]))
        self.assertEqual(output.splitlines()[-1], doctor_points.closing_line([]))
        (bin_folder_of(self.engine) / f"{BRAND}-{PROFILE_NAME}").unlink()
        code, output, _ = self.run_doctor(["--profile", str(self.profile)], {"HOME": str(self.home)})
        self.assertEqual(code, FAILURE_EXIT_CODE)
        self.assertEqual([line.split(": ")[1] for line in output.splitlines() if line.startswith("fail: ")], ["launchers"])

    def test_no_profile_and_a_folder_that_is_no_profile_are_refused(self) -> None:
        for argv in ([], ["--profile", str(self.home)]):
            with self.subTest(argv=argv):
                code, output, messages = self.run_doctor(argv, {"HOME": str(self.home)})
                self.assertEqual((code, output), (USAGE_EXIT_CODE, ""))
                self.assertTrue(messages.strip())


if __name__ == "__main__":
    unittest.main()

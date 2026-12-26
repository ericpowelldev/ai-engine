"""Tests of the doctor's points on a temporary profile, engine root, and home: each point holds for a sound profile and fails, naming the repair, for a broken one, and no point writes."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import shlex
import shutil
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import write_json, write_text
from baseline.file_names import ENV_FILE_NAME, KNOWN_PROFILES_FILE_NAME, LOCAL_FOLDER_NAME, MODULE_FILE_NAME, PROFILE_FILE_NAME, PROJECT_PROFILE_FOLDER_NAME, WIRING_LOG_PATH
from baseline.features.modules.module_code import import_module_file
from baseline.features.wired_folder.log import read_log

test_case = import_module_file(Path(__file__).resolve().parent / "doctor_test_case.py")

BRAND = test_case.BRAND
PROFILE_NAME = test_case.PROFILE_NAME
doctor_points = test_case.doctor_points
files_with_bytes = test_case.files_with_bytes

# CORE - TESTS ---------------------------------------------------------------- #


class DoctorPointsTest(test_case.DoctorTestCase):
    # Python //

    def test_the_python_point_holds_from_the_minimum_and_fails_below_it(self) -> None:
        minimum = doctor_points.MINIMUM_PYTHON_VERSION
        self.assertTrue(doctor_points.python_point(minimum + (0,)).holds)
        self.assertFalse(doctor_points.python_point((minimum[0], minimum[1] - 1, 0)).holds)

    # Profile //

    def test_the_profile_point_fails_for_an_entry_whose_path_holds_no_module(self) -> None:
        self.assertTrue(doctor_points.profile_point(*self.resolve()).holds)
        missing = self.root / "modules" / "gone"
        self.write_load_order([{"path": str(self.module)}, {"path": str(missing)}])
        point = doctor_points.profile_point(*self.resolve())
        self.assertFalse(point.holds)
        self.assertIn(str(missing), point.sentence)
        self.assertIn("load-order --profile", point.sentence)

    def test_the_envs_point_fails_for_an_env_that_is_not_set_and_holds_for_an_empty_one(self) -> None:
        write_json(self.module / MODULE_FILE_NAME, {"name": "bread", "envs": {"BREAD_OVEN": {"description": "The oven"}}})
        point = doctor_points.envs_point(self.resolve()[0])
        self.assertFalse(point.holds)
        self.assertIn("BREAD_OVEN (The oven)", point.sentence)
        write_json(self.profile / LOCAL_FOLDER_NAME / ENV_FILE_NAME, {"envs": {"BREAD_OVEN": ""}})
        self.assertTrue(doctor_points.envs_point(self.resolve()[0]).holds)

    # Known Profiles //

    def test_the_known_point_holds_only_for_a_known_profile_and_never_writes_the_list(self) -> None:
        point = doctor_points.known_point(str(self.engine), str(self.profile))
        self.assertFalse(point.holds)
        self.assertIn(f"register {shlex.quote(str(self.profile))}", point.sentence)
        write_json(self.engine / LOCAL_FOLDER_NAME / KNOWN_PROFILES_FILE_NAME, {"profiles": [{"path": str(self.root / "gone")}, {"path": str(self.profile)}]})
        before = files_with_bytes(self.engine / LOCAL_FOLDER_NAME)
        self.assertTrue(doctor_points.known_point(str(self.engine), str(self.profile)).holds)
        self.assertEqual(files_with_bytes(self.engine / LOCAL_FOLDER_NAME), before)

    def test_the_known_point_fails_for_an_unusable_list(self) -> None:
        write_text(self.engine / LOCAL_FOLDER_NAME / KNOWN_PROFILES_FILE_NAME, "not json")
        self.assertFalse(doctor_points.known_point(str(self.engine), str(self.profile)).holds)

    # Launchers //

    def test_the_launchers_point_needs_a_recorded_launcher_file_for_each_of_its_brands(self) -> None:
        self.assertTrue(doctor_points.launchers_point(str(self.engine), str(self.profile), []).holds)
        cases = (("none recorded", None, False), ("file missing", False, False), ("file present", True, True))
        for label, write_file, holds in cases:
            with self.subTest(label):
                if write_file is not None:
                    self.record_launcher(f"{BRAND}-{PROFILE_NAME}", write_file)
                point = doctor_points.launchers_point(str(self.engine), str(self.profile), [BRAND])
                self.assertEqual(point.holds, holds)
                if not holds:
                    self.assertIn(f"wire --profile {shlex.quote(str(self.profile))} --brand {BRAND}", point.sentence)

    # Wired Folders //

    def test_a_wired_point_holds_after_a_wiring_fails_once_the_profile_breaks_and_writes_nothing(self) -> None:
        wired = self.wire()
        self.assertTrue(doctor_points.wired_point(wired, str(self.profile), self.machine).holds)
        self.write_load_order([{"path": str(self.root / "modules" / "gone")}])
        before = files_with_bytes(self.profile)
        point = doctor_points.wired_point(wired, str(self.profile), self.machine)
        self.assertFalse(point.holds)
        self.assertEqual(point.name, doctor_points.wired_point_name(BRAND, None))
        self.assertIn(f"wire --profile {shlex.quote(str(self.profile))} --brand {BRAND}", point.sentence)
        self.assertEqual(files_with_bytes(self.profile), before)

    def test_a_wired_folder_of_a_project_whose_profile_is_gone_fails(self) -> None:
        project = self.root / "project" / ".profile"
        write_json(project / PROFILE_FILE_NAME, {"name": "wedding"})
        wired = self.wire(str(project))
        self.assertEqual(read_log(wired / WIRING_LOG_PATH).project_profile_folder, str(project))
        self.assertTrue(doctor_points.wired_point(wired, str(self.profile), self.machine).holds)
        shutil.rmtree(project)
        point = doctor_points.wired_point(wired, str(self.profile), self.machine)
        self.assertFalse(point.holds)
        self.assertIn(str(project), point.sentence)

    def test_a_brand_without_its_own_wired_folder_fails(self) -> None:
        self.assertEqual([point.name for point in doctor_points.unwired_brand_points(str(self.profile), [BRAND])], [doctor_points.wired_point_name(BRAND, None)])
        self.wire()
        self.assertEqual(doctor_points.unwired_brand_points(str(self.profile), [BRAND]), [])

    def test_the_points_check_the_profiles_own_wired_folder_and_each_projects(self) -> None:
        project = self.root / "project" / PROJECT_PROFILE_FOLDER_NAME
        write_json(project / PROFILE_FILE_NAME, {"name": "wedding"})
        self.wire()
        self.wire(str(project))
        resolved, issues = self.resolve()
        names = [point.name for point in doctor_points.check_points(resolved, issues, self.machine)]
        self.assertIn(doctor_points.wired_point_name(BRAND, None), names)
        self.assertIn(doctor_points.wired_point_name(BRAND, str(project)), names)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()

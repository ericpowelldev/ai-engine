"""Tests of the doctor script on a temporary profile, engine root, and home: its exit code follows its points, and the repair mends what making the profile ready again mends and writes nothing otherwise."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import shutil
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import write_json
from baseline.file_names import PROFILE_FILE_NAME, PROJECT_PROFILE_FOLDER_NAME, WIRING_LOG_FILE_NAME
from baseline.features.modules.module_code import import_module_file
from baseline.features.launching.machine import bin_folder_of
from baseline.features.launching.variables import PROFILE_FOLDER_VARIABLE
from baseline.features.profiles.known import add_known_profile
from baseline.features.entry.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE
from baseline.features.wired_folder.location import wired_folder_of

test_case = import_module_file(Path(__file__).resolve().parent / "doctor_test_case.py")

BRAND = test_case.BRAND
PROFILE_NAME = test_case.PROFILE_NAME
doctor = test_case.doctor
doctor_points = test_case.doctor_points
files_with_bytes = test_case.files_with_bytes

# CORE - TESTS ---------------------------------------------------------------- #


class DoctorTest(test_case.DoctorTestCase):
    # The Script //

    def test_the_script_exits_by_whether_every_point_holds(self) -> None:
        self.load_agent()
        self.wire()
        add_known_profile(self.engine, self.profile)
        self.record_launcher(f"{BRAND}-{PROFILE_NAME}", True)
        environ = {"HOME": str(self.home), PROFILE_FOLDER_VARIABLE: str(self.profile)}
        code, output, _ = self.run_doctor([], environ)
        self.assertEqual(code, 0, output)
        self.assertTrue(all(line.startswith("pass: ") for line in output.splitlines()[:-1]))
        self.assertEqual(output.splitlines()[-1], doctor_points.closing_line([]))
        (bin_folder_of(self.engine) / f"{BRAND}-{PROFILE_NAME}").unlink()
        code, output, _ = self.run_doctor(["--profile", str(self.profile)], {"HOME": str(self.home)})
        self.assertEqual(code, FAILURE_EXIT_CODE)
        self.assertEqual([line.split(": ")[1] for line in output.splitlines() if line.startswith("fail: ")], [doctor_points.LAUNCHERS_POINT])

    def test_no_profile_and_a_folder_that_is_no_profile_are_refused(self) -> None:
        for argv in ([], ["--profile", str(self.home)]):
            with self.subTest(argv=argv):
                code, output, messages = self.run_doctor(argv, {"HOME": str(self.home)})
                self.assertEqual((code, output), (USAGE_EXIT_CODE, ""))
                self.assertTrue(messages.strip())

    # Repair //

    def test_the_repair_adds_the_profile_to_the_known_profiles_and_wires_each_of_its_brands(self) -> None:
        self.load_agent()
        own_wired_point = doctor_points.wired_point_name(BRAND, None)
        code, lines = self.repair()
        mended = [doctor_points.KNOWN_POINT, doctor_points.LAUNCHERS_POINT, own_wired_point]
        self.assertEqual(lines[: len(mended)], [doctor.repairing_line(name) for name in mended])
        self.assertTrue(doctor_points.known_point(str(self.engine), str(self.profile)).holds)
        self.assertTrue((wired_folder_of(self.profile, BRAND) / WIRING_LOG_FILE_NAME).is_file())
        self.assertEqual([line.split(": ")[1] for line in lines if line.startswith("fail: ")], [doctor_points.LAUNCHERS_POINT])
        self.assertEqual(code, FAILURE_EXIT_CODE)

    def test_the_repair_writes_nothing_while_the_profile_point_fails(self) -> None:
        self.load_agent()
        self.write_load_order([{"path": str(self.root / "modules" / "gone")}])
        before = files_with_bytes(self.root)
        code, lines = self.repair()
        self.assertEqual(lines[-1], doctor.REPAIR_BLOCKED_LINE)
        self.assertFalse(any(line.startswith(doctor.repairing_line("")) for line in lines))
        self.assertEqual(files_with_bytes(self.root), before)
        self.assertEqual(code, FAILURE_EXIT_CODE)

    def test_the_repair_writes_nothing_when_no_failing_point_is_one_it_mends(self) -> None:
        project = self.root / "project" / PROJECT_PROFILE_FOLDER_NAME
        write_json(project / PROFILE_FILE_NAME, {"name": "wedding"})
        self.wire(str(project))
        add_known_profile(self.engine, self.profile)
        shutil.rmtree(project)
        before = files_with_bytes(self.root)
        code, lines = self.repair()
        self.assertEqual([line.split(": ")[1] for line in lines if line.startswith("fail: ")], [doctor_points.wired_point_name(BRAND, str(project))])
        self.assertEqual(lines[-1], doctor.NOTHING_TO_REPAIR_LINE)
        self.assertEqual(files_with_bytes(self.root), before)
        self.assertEqual(code, FAILURE_EXIT_CODE)

    def test_the_repair_of_a_profile_whose_points_all_hold_prints_the_check_alone(self) -> None:
        add_known_profile(self.engine, self.profile)
        argv, environ = ["--profile", str(self.profile)], {"HOME": str(self.home)}
        checked = self.run_doctor(argv, environ)
        before = files_with_bytes(self.root)
        self.assertEqual(self.run_doctor(argv + [doctor.REPAIR_OPTION], environ), checked)
        self.assertEqual(checked[0], 0)
        self.assertEqual(files_with_bytes(self.root), before)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()

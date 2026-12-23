"""Tests of the audit `machine_paths`: the paths of home folders and the values of the machine are findings, the made-up folder of the tests is not."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

machine_paths = import_module_file(RULES_FOLDER / "machine_paths.py")

# CONSTANTS ---------------------------------------------------------------- #

HOST = "fixture-host.local"
HOME_FOLDER = "/".join(("", "Users", "someone", "notes"))
WINDOWS_FOLDER = "\\".join(("C:", "Users", "someone2", "notes"))

# CORE - TESTS ---------------------------------------------------------------- #


class MachinePathsTest(unittest.TestCase):
    def test_the_made_up_folder_of_the_tests_is_allowed(self) -> None:
        self.assertEqual(machine_paths.path_messages("C:/Users/someone"), [])

    def test_a_host_name_is_a_value_only_when_it_is_specific_to_a_machine(self) -> None:
        self.assertEqual([value.text for value in machine_paths.host_values(HOST)], [HOST, "fixture-host"])
        self.assertEqual(machine_paths.host_values("localhost"), [])
        self.assertEqual(machine_paths.host_values("box"), [])
        self.assertEqual(machine_paths.host_values(None), [])

    def test_both_home_folders_and_the_host_are_found_in_one_file(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            path = folder / "paths.md"
            path.write_text(f"On {HOME_FOLDER} and {WINDOWS_FOLDER}.\nRuns on {HOST.upper()}.\n", encoding="utf-8")
            findings = machine_paths.machine_path_findings([path], folder, machine_paths.host_values(HOST))
        self.assertEqual([(finding.path, finding.line) for finding in findings], [("paths.md", 1), ("paths.md", 1), ("paths.md", 2)])


if __name__ == "__main__":
    unittest.main()

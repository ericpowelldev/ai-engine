"""Tests of what a machine runs on, from what each operating system says of itself."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import platform
import unittest

from baseline.features.launching.machine import machine_platform
from baseline.features.machines.machine_files import SYSTEM_FIELDS, SYSTEM_OS_FIELD
from baseline.features.machines.system import ARM64, FIRST_WINDOWS_11_BUILD, X64, linux_version, processor_type, system_of_machine, windows_version

# CORE - SYSTEM TESTS ---------------------------------------------------------------- #


class SystemTest(unittest.TestCase):
    def test_windows_11_is_told_by_its_build(self) -> None:
        for release, build, expected in (("10", FIRST_WINDOWS_11_BUILD - 1, "10"), ("10", FIRST_WINDOWS_11_BUILD, "11"), ("11", FIRST_WINDOWS_11_BUILD, "11")):
            self.assertEqual(windows_version(release, f"10.0.{build}"), expected, (release, build))

    def test_linux_is_its_distribution_and_major_version(self) -> None:
        for text, expected in (('NAME="Oven"\nID=oven\nVERSION_ID="12.4"\n', "oven 12"), ("VERSION_ID=3\nID='oven'\n", "oven 3"), ("ID=oven\n", "oven"), ("", "")):
            self.assertEqual(linux_version(text), expected, text)

    def test_a_processor_has_one_name_on_every_system_and_a_translated_program_does_not_hide_it(self) -> None:
        for machine, kernel, expected in (("AMD64", "10.0.1", X64), ("x86_64", "#1 SMP", X64), ("aarch64", "#1 SMP", ARM64), ("x86_64", "Darwin: root/RELEASE_ARM64_T1", ARM64), ("x86_64", "Darwin: root/RELEASE_X86_64", X64), ("RISCV64", "#1", "riscv64")):
            self.assertEqual(processor_type(machine, kernel), expected, (machine, kernel))

    def test_this_machine_says_what_it_runs_on(self) -> None:
        name = machine_platform(platform.system())
        facts = system_of_machine(name)
        self.assertEqual(facts[SYSTEM_OS_FIELD], name)
        self.assertLessEqual(set(facts), set(SYSTEM_FIELDS))
        self.assertTrue(all(facts.values()))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()

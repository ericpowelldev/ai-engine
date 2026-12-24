"""Tests of finding the profile scripts of PowerShell, with stand-in programs that answer the query."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import write_program
from baseline.features.launching.powershell_profiles import POWERSHELL_PROGRAMS, REFUSING_POLICIES, PowerShellProfile, find_powershell_profiles, read_answer

# CORE - POWERSHELL PROFILE TESTS ---------------------------------------------------------------- #


class PowerShellProfilesTest(unittest.TestCase):
    def test_an_answer_is_a_file_and_a_policy(self) -> None:
        file = "D:\\Bäcker\\profile.ps1"
        self.assertEqual(read_answer("pwsh", b"\xef\xbb\xbf" + f"{file}\r\nRemoteSigned\r\n".encode()), PowerShellProfile("pwsh", file, True))
        for policy in REFUSING_POLICIES:
            self.assertEqual(read_answer("pwsh", f"{file}\n{policy}\n".encode()), PowerShellProfile("pwsh", file, False))
        self.assertIsNone(read_answer("pwsh", b"an error"))

    @unittest.skipIf(os.name == "nt", "the stand-in is a shell script")
    def test_each_version_is_found_without_the_modules_of_another_or_named_when_it_fails(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            for program, text in zip(POWERSHELL_PROGRAMS, ('echo "/profile.ps1${PSModulePath:-}"; echo Bypass', "echo an; echo error; exit 1")):
                write_program(Path(folder) / program, f"#!/bin/sh\n{text}\n")
            found = find_powershell_profiles({"PATH": folder, "PSModulePath": "/modules"})
        self.assertEqual(found, ([PowerShellProfile(POWERSHELL_PROGRAMS[0], "/profile.ps1", True)], [POWERSHELL_PROGRAMS[1]]))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()

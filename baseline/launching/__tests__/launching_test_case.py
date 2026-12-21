"""The test case of launching: a temporary engine root, a temporary home, and a fake of the Windows shell that keeps a user Path value and user variables."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import re
import tempfile
import unittest
from pathlib import Path
from typing import List, Optional
from unittest import mock

from baseline.launching import windows_path
from baseline.launching.path_entry import MAC, Machine
from baseline.profiles.known import read_record

# CONSTANTS ---------------------------------------------------------------- #

SET_PATTERN = re.compile(r"SetValue\('Path', '((?:[^']|'')*)', \[Microsoft\.Win32\.RegistryValueKind\]::(\w+)\)")
SET_VARIABLE_PATTERN = re.compile(r"SetEnvironmentVariable\('([^']+)', ('(?:[^']|'')*'|\$null), 'User'\)")
GET_VARIABLE_PATTERN = re.compile(r"GetEnvironmentVariable\('([^']+)', 'User'\)")

# CORE - FAKE WINDOWS SHELL ---------------------------------------------------------------- #


class FakeWindowsShell:
    """Stands in for the Windows shell: keeps a user Path value and user variables, and answers the commands that launching sends."""

    def __init__(self, kind: Optional[str] = None, value: str = "", variables: Optional[dict] = None) -> None:
        self.kind = kind
        self.value = value
        self.variables = dict(variables or {})
        self.commands: List[str] = []

    def __call__(self, script: str) -> str:
        self.commands.append(script)
        if script == windows_path.READ_USER_PATH:
            return "Missing\n\n" if self.kind is None else f"{self.kind}\n{self.value}\n{self.value}"
        found = SET_PATTERN.search(script)
        if found:
            self.value, self.kind = found.group(1).replace("''", "'"), found.group(2)
        elif "DeleteValue('Path'" in script:
            self.kind, self.value = None, ""
        read = GET_VARIABLE_PATTERN.search(script)
        if read:
            name = read.group(1)
            return f"Set\n{self.variables[name]}" if name in self.variables else "Unset"
        for name, value in SET_VARIABLE_PATTERN.findall(script):
            if name == windows_path.BROADCAST_VARIABLE:
                continue
            if value == "$null":
                self.variables.pop(name, None)
            else:
                self.variables[name] = value[1:-1].replace("''", "'")
        return ""


# CORE - TEST CASE ---------------------------------------------------------------- #


class LaunchingTestCase(unittest.TestCase):
    """Each test has a temporary engine root and a temporary home folder, which `HOME` names too."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        self.root = self.base / "engine root"
        self.home = self.base / "home"
        self.root.mkdir()
        self.home.mkdir()
        patcher = mock.patch.dict(os.environ, {"HOME": str(self.home), "USERPROFILE": str(self.home)})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.windows = FakeWindowsShell()

    def machine(self, platform: str = MAC, shell: str = "/bin/zsh") -> Machine:
        """Describe the temporary machine."""
        return Machine(platform, self.home, shell, self.windows)

    def record(self) -> dict:
        """Read the record of the temporary engine root."""
        return read_record(self.root)

"""The test case of launching: a temporary engine root, and a temporary home."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from baseline.features.launching.launchers import read_record
from baseline.features.launching.machine import MAC, Machine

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

    def machine(self, platform: str = MAC) -> Machine:
        """Describe the temporary machine."""
        return Machine(platform, self.home)

    def record(self) -> dict:
        """Read the record of the temporary engine root."""
        return read_record(self.root)

"""The test case of launching: a temporary engine root, and a temporary home."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT
from baseline.features.launching.launchers import read_record
from baseline.features.launching.machine import MAC, Machine
from baseline.file_names import ENGINE_VERSION_FILE_NAME

# CORE - TEST CASE ---------------------------------------------------------------- #


class LaunchingTestCase(unittest.TestCase):
    """Each test has a temporary engine root with the real engine's version file, and a temporary home folder, which `HOME` names too."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        self.root = self.base / "engine root"
        self.home = self.base / "home"
        self.root.mkdir()
        self.home.mkdir()
        shutil.copy(ENGINE_SOURCE_ROOT / ENGINE_VERSION_FILE_NAME, self.root)
        patcher = mock.patch.dict(os.environ, {"HOME": str(self.home), "USERPROFILE": str(self.home)})
        patcher.start()
        self.addCleanup(patcher.stop)

    def machine(self, platform: str = MAC) -> Machine:
        """Describe the temporary machine."""
        return Machine(platform, self.home)

    def record(self) -> dict:
        """Read the record of the temporary engine root."""
        return read_record(self.root)

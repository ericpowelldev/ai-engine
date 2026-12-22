"""The test case of the tests that create a profile in a temporary engine, with the helpers they share."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from pathlib import Path
from typing import List

from baseline.__tests__.features.entry.scripts.temporary_engine_case import TemporaryEngineTestCase
from baseline.file_names import PROFILE_FILE_NAME
from baseline.features.profiles.known import list_known_profiles

# CORE - CREATING TEST CASE ---------------------------------------------------------------- #


class CreatingTestCase(TemporaryEngineTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.profiles = self.base / "profiles"
        self.profiles.mkdir()

    def read_profile(self, folder: Path) -> dict:
        """Read the profile file of a folder."""
        return json.loads((folder / PROFILE_FILE_NAME).read_text(encoding="utf-8"))

    def known_paths(self) -> List[str]:
        """List the paths of the known profiles."""
        return [entry.path for entry in list_known_profiles(self.engine)[0]]

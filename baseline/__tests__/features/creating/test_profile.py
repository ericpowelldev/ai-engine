"""Tests of creating a project profile, in a temporary engine root and a temporary home."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import unittest

from baseline.__tests__.features.creating.creating_test_case import CreatingTestCase
from baseline.features.creating.profile import create_project_profile
from baseline.file_names import ENVS_FILE_NAME, LOAD_ORDER_FILE_NAME, PROJECT_PROFILE_FOLDER_NAME
from baseline.features.launching.machine import bin_folder_of

# CORE - CREATE PROFILE TESTS ---------------------------------------------------------------- #


class CreateProjectProfileTest(CreatingTestCase):
    def test_a_project_profile_has_no_brand_its_entries_only_when_given_and_is_neither_known_nor_launched(self) -> None:
        entries = [{"path": "../bakery-module", "options": {"project": "cakes"}}]
        cases = {"with entries": (self.base / "cakes", entries), "without entries": (self.base / "pies", None)}
        known_before = self.known_paths()
        for label, (project, given) in cases.items():
            with self.subTest(label):
                folder = create_project_profile(project, project.name, "A project.", given)
                self.assertEqual(folder, project / PROJECT_PROFILE_FOLDER_NAME)
                self.assertEqual(self.read_profile(folder), {"name": project.name, "description": "A project."})
                order = folder / LOAD_ORDER_FILE_NAME
                self.assertEqual(json.loads(order.read_text(encoding="utf-8")) if order.exists() else None, {"modules": given} if given else None)
                self.assertFalse((folder / ENVS_FILE_NAME).exists())
        self.assertEqual(self.known_paths(), known_before)
        self.assertFalse(bin_folder_of(self.engine).exists())


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()

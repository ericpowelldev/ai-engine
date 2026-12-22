"""Tests of creating a project profile, in a temporary engine root and a temporary home."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest

from baseline.__tests__.features.creating.creating_test_case import CreatingTestCase
from baseline.features.creating.profile import create_project_profile
from baseline.file_names import PROJECT_PROFILE_FOLDER_NAME
from baseline.features.launching.machine import bin_folder_of

# CORE - CREATE PROFILE TESTS ---------------------------------------------------------------- #


class CreateProjectProfileTest(CreatingTestCase):
    def test_a_project_profile_holds_each_other_part_only_when_given_and_is_neither_known_nor_launched(self) -> None:
        parts = {"modules": {"bakery": "../bakery-module"}, "load_order": ["...", "bakery"], "configuration": {"bakery": {"options": {"project": "cakes"}}}}
        cases = {"with parts": (self.base / "cakes", parts), "without parts": (self.base / "pies", {})}
        known_before = self.known_paths()
        for label, (project, given) in cases.items():
            with self.subTest(label):
                folder = create_project_profile(project, project.name, "A project.", **given)
                self.assertEqual(folder, project / PROJECT_PROFILE_FOLDER_NAME)
                self.assertEqual(self.read_profile(folder), {"name": project.name, "description": "A project.", **given})
        self.assertEqual(self.known_paths(), known_before)
        self.assertFalse(bin_folder_of(self.engine).exists())


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()

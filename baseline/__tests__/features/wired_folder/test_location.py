"""Tests of the place of a wired folder: the profile's own by brand, a project's by the key of its folder, and the list of a profile's wired folders."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from baseline.file_names import LOCAL_FOLDER_NAME, PROJECTS_FOLDER_NAME, PROJECT_PROFILE_FOLDER_NAME, WIRED_FOLDER_NAME, WIRING_LOG_PATH
from baseline.features.wired_folder.location import project_key, wired_folder_of, wired_folders_in
from lib.names.names import path_key

# CORE - LOCATION TESTS ---------------------------------------------------------------- #


class LocationTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.profile = self.root / "profiles" / "bakery"

    def project_profile(self, *parts: str) -> Path:
        """Give the `.profile/` folder of a project folder under the temporary root."""
        return self.root.joinpath(*parts, PROJECT_PROFILE_FOLDER_NAME)

    def test_the_profiles_own_wired_folder_is_its_brand_folder_under_wired(self) -> None:
        self.assertEqual(wired_folder_of(self.profile, "brandx"), self.profile / LOCAL_FOLDER_NAME / WIRED_FOLDER_NAME / "brandx")

    def test_a_projects_wired_folder_is_under_the_key_of_the_folder_that_holds_its_profile(self) -> None:
        project_profile = self.project_profile("projects", "shop")
        key = path_key(project_profile.parent)
        self.assertEqual(project_key(str(project_profile)), key)
        expected = self.profile / LOCAL_FOLDER_NAME / PROJECTS_FOLDER_NAME / key / WIRED_FOLDER_NAME / "brandx"
        self.assertEqual(wired_folder_of(self.profile, "brandx", str(project_profile)), expected)

    def test_two_projects_whose_folders_share_a_final_name_get_two_wired_folders(self) -> None:
        first = wired_folder_of(self.profile, "brandx", str(self.project_profile("a", "shop")))
        second = wired_folder_of(self.profile, "brandx", str(self.project_profile("b", "shop")))
        self.assertNotEqual(first, second)

    def test_a_project_profile_folder_of_another_name_is_keyed_by_itself(self) -> None:
        folder = self.root / "plans"
        self.assertEqual(project_key(str(folder)), path_key(folder))
        self.assertNotEqual(project_key(str(folder)), project_key(str(self.root / "notes")))

    def test_no_wired_folder_sits_inside_another(self) -> None:
        own = wired_folder_of(self.profile, "brandx")
        project = wired_folder_of(self.profile, "brandx", str(self.project_profile("shop")))
        self.assertNotIn(own, project.parents)
        self.assertNotIn(project, own.parents)

    def test_the_wired_folders_of_a_profile_are_its_own_then_each_projects_that_hold_a_log(self) -> None:
        shop = str(self.project_profile("shop"))
        own_x, own_y = wired_folder_of(self.profile, "brandx"), wired_folder_of(self.profile, "brandy")
        project_x = wired_folder_of(self.profile, "brandx", shop)
        for folder in (own_x, own_y, project_x):
            (folder / WIRING_LOG_PATH).parent.mkdir(parents=True)
            (folder / WIRING_LOG_PATH).write_text("{}", encoding="utf-8")
        wired_folder_of(self.profile, "brandz").mkdir(parents=True)
        self.assertEqual(wired_folders_in(self.profile), [own_x, own_y, project_x])
        self.assertEqual(wired_folders_in(self.profile, "brandx"), [own_x, project_x])
        self.assertEqual(wired_folders_in(self.root / "elsewhere"), [])


if __name__ == "__main__":
    unittest.main()

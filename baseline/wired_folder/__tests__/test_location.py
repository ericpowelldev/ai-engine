"""Tests of the place of a wired folder."""

# IMPORTS ---------------------------------------------------------------- #

import unittest
from pathlib import Path

from baseline.file_names import LOCAL_FOLDER_NAME, WIRED_FOLDER_NAME
from baseline.wired_folder.location import wired_folder_name, wired_folder_of

# CORE - LOCATION TESTS ---------------------------------------------------------------- #


class LocationTest(unittest.TestCase):
    def test_the_folder_is_named_for_the_launched_profile_when_no_project_profile_is_laid_over(self) -> None:
        self.assertEqual(wired_folder_name("bakery"), "bakery")
        self.assertEqual(wired_folder_name("bakery", None), "bakery")

    def test_the_folder_is_named_for_the_project_profile_when_one_is_laid_over(self) -> None:
        self.assertEqual(wired_folder_name("bakery", "wedding-cakes"), "wedding-cakes")

    def test_the_wired_folder_is_in_the_launched_profile_under_the_brand(self) -> None:
        profile = Path("profiles") / "bakery"
        expected = profile / LOCAL_FOLDER_NAME / WIRED_FOLDER_NAME / "brandx" / "bakery"
        self.assertEqual(wired_folder_of(profile, "brandx", "bakery"), expected)
        self.assertEqual(wired_folder_of(profile, "brandx", "bakery", "wedding-cakes"), expected.parent / "wedding-cakes")


if __name__ == "__main__":
    unittest.main()

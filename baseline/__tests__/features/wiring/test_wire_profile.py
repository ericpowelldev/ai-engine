"""Tests of one wiring run per profile and brand, in temporary folders: the wired folder with the texts of the session, the places file, the log, the launch facts, the measured loads, a project's profile, a second run, and a removed module."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Optional
from unittest import mock

from baseline.__tests__.engine_test_helpers import files_under, write_json, write_stock_profile
from baseline.features.wiring.wire_profile import IGNORE_ALL_TEXT, WireProfileResult, wire_profile
from baseline.file_names import (
    ENGINE_VERSION_FILE_NAME,
    IGNORE_FILE_NAME,
    LAUNCH_FACTS_FILE_NAME,
    LOAD_ORDER_FILE_NAME,
    LOCAL_FOLDER_NAME,
    PROFILE_FILE_NAME,
    WIRING_LOG_FILE_NAME,
)
from baseline.features.issues.issues import Issues
from baseline.features.launching.launch_facts import read_launch_facts
from baseline.features.wired_folder.location import wired_folder_of
from baseline.features.wired_folder.log import read_log
from baseline.features.wired_folder.places import read_places
from baseline.features.wired_folder.unwire import unwire_folder
from baseline.features.wired_folder.writer import ACTION_REMOVE, PART_ALWAYS_ON, PART_BODY
from lib.names.names import path_key

# CONSTANTS ---------------------------------------------------------------- #

BRAND = "brandx"
PLATFORM = "linux"
FIXTURES = Path(__file__).resolve().parents[3] / "__fixtures__" / "features" / "wiring" / "wire_profile"
SHOP_NAME = "the corner shop"

# CORE - WIRE PROFILE TESTS ---------------------------------------------------------------- #


class WireProfileTest(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(os.path.abspath(temp.name))
        self.home = self.root / "home"
        self.home.mkdir()
        self.engine = self.root / "engine"
        shutil.copytree(FIXTURES, self.engine / "modules", ignore=shutil.ignore_patterns("__pycache__"))
        write_json(self.engine / ENGINE_VERSION_FILE_NAME, {"version": "1.0.0"})
        self.stock = write_stock_profile(self.engine, ["../../modules/brand-writer"])
        self.profile = self.root / "profiles" / "bakery"
        write_json(self.profile / PROFILE_FILE_NAME, {"name": "bakery"})
        write_json(self.profile / LOAD_ORDER_FILE_NAME, {"modules": [{"path": "../../engine/modules/kitchen"}]})
        self.project = self.root / "projects" / "shop"
        shutil.copytree(self.engine / "modules" / "shop-extra", self.project / ".module")
        write_json(self.project / ".profile" / PROFILE_FILE_NAME, {"name": "shop"})
        write_json(self.project / ".profile" / LOAD_ORDER_FILE_NAME, {"modules": [{"path": "../.module"}]})
        self.baseline_key = path_key(self.engine / "baseline")
        self.brand_writer_key = path_key(self.engine / "modules" / "brand-writer")
        self.kitchen_key = path_key(self.engine / "modules" / "kitchen")

    def wire(self, brand: str = BRAND, project: Optional[Path] = None, dry_run: bool = False) -> WireProfileResult:
        """Wire the temporary profile in the temporary engine and home."""
        return wire_profile(
            str(self.profile),
            brand,
            engine_root=str(self.engine),
            stock_profile_folder=str(self.stock),
            home_folder=str(self.home),
            platform=PLATFORM,
            environ={},
            project_profile_folder=str(project) if project is not None else None,
            dry_run=dry_run,
        )

    def wired_folder(self, project: Optional[Path] = None) -> Path:
        """Give the profile's wired folder for the brand, or the one of a project's profile laid over it."""
        return wired_folder_of(self.profile, BRAND, str(project) if project is not None else None)

    def assert_no_issue(self, result: WireProfileResult) -> None:
        """Fail with the issues when the run has any."""
        self.assertEqual([(issue.source, issue.message) for issue in result.issues], [])

    def test_the_wired_folder_holds_the_texts_in_the_brands_form_with_the_places_and_the_log(self) -> None:
        result = self.wire()
        self.assert_no_issue(result)
        folder = self.wired_folder()
        self.assertEqual(result.wired_folder, folder)
        self.assertEqual(
            files_under(folder),
            sorted([IGNORE_FILE_NAME, "ALWAYS.txt", "skills/close-till.txt", "skills/bread.txt", "pointers.txt", "loads.json", "places.json", LAUNCH_FACTS_FILE_NAME, WIRING_LOG_FILE_NAME]),
        )
        always_on = (folder / "ALWAYS.txt").read_text(encoding="utf-8")
        self.assertIn(SHOP_NAME, always_on)
        self.assertIn("/close-till", always_on)
        self.assertIn(SHOP_NAME, (folder / "skills" / "close-till.txt").read_text(encoding="utf-8"))
        self.assertIn("/close-till", (folder / "skills" / "bread.txt").read_text(encoding="utf-8"))
        self.assertIn("*.dough", (folder / "pointers.txt").read_text(encoding="utf-8"))
        places = read_places(folder)
        self.assertEqual((places.profile_folder, places.project_profile_folder), (str(self.profile), None))
        self.assertEqual(list(places.module_folders), [self.baseline_key, self.brand_writer_key, self.kitchen_key])
        log = read_log(folder / WIRING_LOG_FILE_NAME)
        self.assertEqual((log.brand, log.profile, log.project_profile), (BRAND, "bakery", None))
        self.assertIn("skills/close-till.txt", log.file_paths())

    def test_the_launch_facts_are_returned_and_written_for_the_brand(self) -> None:
        result = self.wire()
        facts, problem = read_launch_facts(json.loads((self.wired_folder() / LAUNCH_FACTS_FILE_NAME).read_text(encoding="utf-8")))
        self.assertIsNone(problem)
        self.assertEqual(facts, result.launch_facts)
        self.assertTrue(result.launch_facts.program)

    def test_the_last_phase_sees_the_load_of_each_text_written_with_one(self) -> None:
        self.wire()
        loads = json.loads((self.wired_folder() / "loads.json").read_text(encoding="utf-8"))
        self.assertEqual(
            sorted(map(tuple, loads)),
            [
                ("ALWAYS.txt", self.brand_writer_key, "always_on", PART_ALWAYS_ON),
                ("skills/bread.txt", self.kitchen_key, "notes", PART_BODY),
                ("skills/close-till.txt", self.kitchen_key, "skills", PART_BODY),
            ],
        )

    def test_a_second_run_changes_nothing(self) -> None:
        self.assertTrue(self.wire().changes)
        again = self.wire()
        self.assert_no_issue(again)
        self.assertEqual(again.changes, [])

    def test_a_projects_profile_gets_its_own_wired_folder_and_nothing_is_written_into_the_project(self) -> None:
        before = files_under(self.project)
        with mock.patch.object(sys, "dont_write_bytecode", False):
            result = self.wire(project=self.project / ".profile")
        self.assert_no_issue(result)
        folder = self.wired_folder(self.project / ".profile")
        self.assertEqual(result.wired_folder, folder)
        self.assertIn("triggered by: architect", (folder / "skills" / "open-shop.txt").read_text(encoding="utf-8"))
        self.assertEqual(read_places(folder).project_profile_folder, str(self.project / ".profile"))
        self.assertEqual(read_log(folder / WIRING_LOG_FILE_NAME).project_profile, "shop")
        self.assertFalse(self.wired_folder().exists())
        self.assertEqual(files_under(self.project), before)

    def test_the_files_of_a_removed_module_are_removed(self) -> None:
        self.wire()
        write_json(self.profile / LOAD_ORDER_FILE_NAME, {"modules": []})
        result = self.wire()
        self.assert_no_issue(result)
        removed = sorted(change.path for change in result.changes if change.action == ACTION_REMOVE)
        self.assertEqual(removed, ["pointers.txt", "skills/bread.txt", "skills/close-till.txt"])
        self.assertFalse((self.wired_folder() / "skills").exists())

    def test_a_feature_turned_off_by_the_profile_brings_no_wiring_no_content_type_and_no_item(self) -> None:
        kitchen = {"path": "../../engine/modules/kitchen"}
        write_json(self.engine / "modules" / "kitchen" / "content" / "notes" / "sour.json", {"name": "sour", "feature": "greeting", "body": "Feed it.", "filetypes": ["*.sour"]})
        # The bread names the skill of the greeting, so it gives one issue while that feature is off.
        cases = (
            ({}, True, 0, ["skills/bread.txt", "skills/close-till.txt", "skills/sour.txt"]),
            ({"greeting": False}, False, 1, ["skills/bread.txt"]),
            ({"notes": False}, True, 0, ["skills/close-till.txt"]),
        )
        for switches, greets, issue_count, skills in cases:
            with self.subTest(switches=switches):
                write_json(self.profile / LOAD_ORDER_FILE_NAME, {"modules": [{**kitchen, "options": {"features": switches}}]})
                result = self.wire()
                self.assertEqual(len(result.issues), issue_count)
                self.assertEqual("Greet each guest" in (self.wired_folder() / "ALWAYS.txt").read_text(encoding="utf-8"), greets)
                self.assertEqual([path for path in files_under(self.wired_folder()) if path.startswith("skills/")], skills)

    def test_a_dry_run_writes_nothing(self) -> None:
        result = self.wire(dry_run=True)
        self.assertTrue(result.changes)
        self.assertFalse(self.wired_folder().exists())

    def test_a_brand_that_no_module_wires_gets_no_launch_facts(self) -> None:
        result = self.wire(brand="brandy")
        self.assertIsNone(result.launch_facts)
        self.assertFalse((result.wired_folder / LAUNCH_FACTS_FILE_NAME).exists())
        self.assertTrue((result.wired_folder / "places.json").is_file())

    def test_a_name_that_is_no_brand_is_refused(self) -> None:
        for brand in ("shared", "../x"):
            with self.subTest(brand=brand), self.assertRaises(ValueError):
                self.wire(brand=brand)

    def test_texts_that_no_module_reads_give_no_issue(self) -> None:
        self.assert_no_issue(self.wire(brand="brandy"))

    def test_a_profile_name_of_any_form_wires_and_names_no_folder(self) -> None:
        write_json(self.profile / PROFILE_FILE_NAME, {"name": "../outside"})
        write_json(self.project / ".profile" / PROFILE_FILE_NAME, {"name": "Two Words"})
        result = self.wire(project=self.project / ".profile")
        self.assertEqual(result.wired_folder, self.wired_folder(self.project / ".profile"))
        self.assertTrue((result.wired_folder / WIRING_LOG_FILE_NAME).is_file())
        self.assertFalse((self.root / "profiles" / "outside").exists())

    def test_two_projects_whose_profiles_share_a_name_get_two_wired_folders_with_no_issue(self) -> None:
        other = self.root / "elsewhere" / "shop" / ".profile"
        write_json(other / PROFILE_FILE_NAME, {"name": "shop"})
        first = self.wire(project=self.project / ".profile")
        second = self.wire(project=other)
        self.assert_no_issue(first)
        self.assert_no_issue(second)
        self.assertNotEqual(first.wired_folder, second.wired_folder)
        self.assertEqual(read_log(first.wired_folder / WIRING_LOG_FILE_NAME).project_profile_folder, str(self.project / ".profile"))
        self.assertEqual(read_log(second.wired_folder / WIRING_LOG_FILE_NAME).project_profile_folder, str(other))

    def test_each_wired_folder_holds_an_ignore_file_of_everything_that_unwiring_removes(self) -> None:
        own = self.wire().wired_folder
        project = self.wire(project=self.project / ".profile").wired_folder
        for folder in (own, project):
            text = (folder / IGNORE_FILE_NAME).read_text(encoding="utf-8")
            self.assertIn(IGNORE_ALL_TEXT.strip(), text.splitlines())
            self.assertIn(IGNORE_FILE_NAME, read_log(folder / WIRING_LOG_FILE_NAME).file_paths())
        unwire_folder(own / WIRING_LOG_FILE_NAME, self.profile / LOCAL_FOLDER_NAME, Issues(), [])
        self.assertFalse((own / IGNORE_FILE_NAME).exists())


if __name__ == "__main__":
    unittest.main()

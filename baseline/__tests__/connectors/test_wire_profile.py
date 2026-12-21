"""Tests of one wiring run per profile and brand, in temporary folders: the wired folder with the contributions, the places file, the log, the launch facts, the measured loads, a project's profile, a second run, and a removed module."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from types import MappingProxyType
from typing import Optional

from baseline.__tests__.engine_test_helpers import files_under, write_json, write_stock_profile
from baseline.connectors.session_context import NotedContent
from baseline.connectors.wire_profile import Contributions, ReadContributions, WireProfileResult, report_unread_contributions, wire_profile
from baseline.content.entry import Entry
from baseline.content.gather import ContentType
from baseline.file_names import (
    ENGINE_VERSION_FILE_NAME,
    LAUNCH_FACTS_FILE_NAME,
    LOAD_ORDER_FILE_NAME,
    LOCAL_FOLDER_NAME,
    PROFILE_FILE_NAME,
    WIRED_FOLDER_NAME,
    WIRING_LOG_FILE_NAME,
)
from baseline.issues.issues import Issues
from baseline.launching.launch_facts import read_launch_facts
from baseline.wired_folder.log import read_log
from baseline.wired_folder.places import read_places
from baseline.wired_folder.writer import ACTION_REMOVE, PART_ALWAYS_ON, PART_BODY
from lib.names.names import path_key

# CONSTANTS ---------------------------------------------------------------- #

BRAND = "brandx"
PLATFORM = "linux"
FIXTURES = Path(__file__).resolve().parents[2] / "__fixtures__" / "connectors" / "wire_profile"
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
        write_json(self.profile / PROFILE_FILE_NAME, {"name": "bakery", "brands": [BRAND]})
        write_json(self.profile / LOAD_ORDER_FILE_NAME, {"modules": [{"path": "../../engine/modules/kitchen"}]})
        self.project = self.root / "projects" / "shop"
        shutil.copytree(self.engine / "modules" / "shop-extra", self.project / ".module")
        write_json(self.project / ".profile" / PROFILE_FILE_NAME, {"name": "shop"})
        write_json(self.project / ".profile" / LOAD_ORDER_FILE_NAME, {"modules": [{"path": "../.module"}]})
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
            project_profile_folder=str(project) if project is not None else None,
            dry_run=dry_run,
        )

    def wired_folder(self, name: str = "bakery") -> Path:
        """Give a wired folder of the profile for the brand."""
        return self.profile / LOCAL_FOLDER_NAME / WIRED_FOLDER_NAME / BRAND / name

    def assert_no_issue(self, result: WireProfileResult) -> None:
        """Fail with the issues when the run has any."""
        self.assertEqual([(issue.source, issue.message) for issue in result.issues], [])

    def test_the_wired_folder_holds_the_contributions_in_the_brands_form_with_the_places_and_the_log(self) -> None:
        result = self.wire()
        self.assert_no_issue(result)
        folder = self.wired_folder()
        self.assertEqual(result.wired_folder, folder)
        self.assertEqual(
            files_under(folder),
            sorted(["ALWAYS.txt", "commands/close-till.txt", "on-demand/notes/bread.txt", "pointers.txt", "loads.json", "places.json", LAUNCH_FACTS_FILE_NAME, WIRING_LOG_FILE_NAME]),
        )
        always_on = (folder / "ALWAYS.txt").read_text(encoding="utf-8")
        self.assertIn(SHOP_NAME, always_on)
        self.assertIn("/close-till", always_on)
        self.assertIn(SHOP_NAME, (folder / "commands" / "close-till.txt").read_text(encoding="utf-8"))
        self.assertIn("/close-till", (folder / "on-demand" / "notes" / "bread.txt").read_text(encoding="utf-8"))
        self.assertIn("*.dough", (folder / "pointers.txt").read_text(encoding="utf-8"))
        places = read_places(folder)
        self.assertEqual((places.profile_folder, places.project_profile_folder), (str(self.profile), None))
        self.assertEqual(list(places.module_folders), [self.brand_writer_key, self.kitchen_key])
        log = read_log(folder / WIRING_LOG_FILE_NAME)
        self.assertEqual((log.brand, log.profile, log.project_profile), (BRAND, "bakery", None))
        self.assertIn("commands/close-till.txt", log.file_paths())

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
                ("commands/close-till.txt", self.brand_writer_key, "procedures", PART_BODY),
                ("on-demand/notes/bread.txt", self.brand_writer_key, "notes", PART_BODY),
            ],
        )

    def test_a_second_run_changes_nothing(self) -> None:
        self.assertTrue(self.wire().changes)
        again = self.wire()
        self.assert_no_issue(again)
        self.assertEqual(again.changes, [])

    def test_a_projects_profile_gets_its_own_wired_folder_and_nothing_is_written_into_the_project(self) -> None:
        before = files_under(self.project)
        result = self.wire(project=self.project / ".profile")
        self.assert_no_issue(result)
        folder = self.wired_folder("shop")
        self.assertEqual(result.wired_folder, folder)
        self.assertTrue((folder / "commands" / "open-shop.txt").is_file())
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
        self.assertEqual(removed, ["commands/close-till.txt", "on-demand/notes/bread.txt", "pointers.txt"])
        self.assertFalse((self.wired_folder() / "commands").exists())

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

    def test_contributions_that_no_module_reads_are_one_warning_each(self) -> None:
        result = self.wire(brand="brandy")
        sources = [issue.source for issue in result.issues if issue.source.startswith("contribution")]
        self.assertEqual(sorted(sources), ["contribution always_on", "contribution on_demand", "contribution procedures"])

    def test_a_profile_name_that_cannot_name_a_wired_folder_is_refused(self) -> None:
        cases = ((self.profile, "../outside"), (self.project / ".profile", "Two Words"))
        for folder, name in cases:
            with self.subTest(name=name):
                write_json(folder / PROFILE_FILE_NAME, {"name": name})
                with self.assertRaises(ValueError):
                    self.wire(project=self.project / ".profile")
                write_json(folder / PROFILE_FILE_NAME, {"name": "bakery" if folder == self.profile else "shop"})
        self.assertFalse((self.profile / LOCAL_FOLDER_NAME).exists())
        self.assertFalse((self.root / "profiles" / "outside").exists())

    def test_two_project_profiles_with_one_name_are_one_warning_that_names_both_folders(self) -> None:
        other = self.root / "elsewhere" / "shop" / ".profile"
        write_json(other / PROFILE_FILE_NAME, {"name": "shop"})
        first = self.wire(project=self.project / ".profile")
        self.assert_no_issue(first)
        self.assertEqual(read_log(first.wired_folder / WIRING_LOG_FILE_NAME).project_profile_folder, str(self.project / ".profile"))
        second = self.wire(project=other)
        messages = [issue.message for issue in second.issues]
        self.assertEqual(len(messages), 1)
        self.assertIn(str(self.project / ".profile"), messages[0])
        self.assertIn(str(other), messages[0])
        self.assert_no_issue(self.wire(project=other))


class UnreadContentTest(unittest.TestCase):
    def test_the_warning_names_only_the_content_types_that_nothing_read_in_any_phase(self) -> None:
        routed = {name: (Entry("bread", "kitchen", {}),) for name in ("read-in-hand", "read-in-write", "unread", "on-demand")}
        content = NotedContent(routed)
        content["read-in-hand"]
        contributions = Contributions(MappingProxyType({}), "", (), content.sharing_reads(routed))
        read = ReadContributions(contributions)
        read.content["read-in-write"]
        content_types = {name: ContentType(name, "kitchen", Path("kitchen"), f"content/{name}", "validate.py", name == "on-demand") for name in routed}
        issues = Issues()
        report_unread_contributions(read, content, content_types, issues)
        self.assertEqual([(issue.source, issue.message) for issue in issues], [("contribution content", "no loaded module reads the content of unread, so it is ignored")])


if __name__ == "__main__":
    unittest.main()

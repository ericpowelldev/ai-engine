"""Tests of creating a profile, in a temporary engine root and a temporary home: the profile's files, the known profiles, the wiring of each brand, the launchers with the entry on the machine's path, a brand without launch facts, and the problems that refuse it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import json
import os
import unittest
from pathlib import Path
from typing import List

from baseline.__tests__.scripts.temporary_engine_case import BRAND, BRAND_WITHOUT_FACTS, TemporaryEngineTestCase
from baseline.creating.profile import create_project_profile
from baseline.file_names import LOAD_ORDER_FILE_NAME, MODULE_CONFIG_FILE_NAME, PROFILE_FILE_NAME, PROJECT_PROFILE_FOLDER_NAME, TEMPLATES_FOLDER_NAME
from baseline.launching.path_entry import bin_folder_of, path_block
from baseline.profiles.known import add_known_profile, list_known_profiles
from baseline.scripts import create_profile as script
from lib.names.names import launcher_name

# CORE - CREATE PROFILE TESTS ---------------------------------------------------------------- #


class CreateProfileTest(TemporaryEngineTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.profiles = self.base / "profiles"
        self.profiles.mkdir()

    def create(self, *arguments: str) -> tuple:
        """Run the script on the temporary machine, and give its exit code, its output, and its stderr."""
        output, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(stderr):
            code = script.main(list(arguments), environ=dict(os.environ), engine_root=str(self.engine), machine=self.machine())
        return code, output.getvalue(), stderr.getvalue()

    def read_profile(self, folder: Path) -> dict:
        """Read the profile file of a folder."""
        return json.loads((folder / PROFILE_FILE_NAME).read_text(encoding="utf-8"))

    def known_paths(self) -> List[str]:
        """List the paths of the known profiles."""
        return [entry.path for entry in list_known_profiles(self.engine)[0]]

    def test_one_call_creates_the_profile_makes_it_known_wires_it_and_writes_its_launcher(self) -> None:
        folder = self.profiles / "bakery"
        code, output, stderr = self.create("--folder", str(folder), "--brand", BRAND)
        self.assertEqual((code, stderr), (0, ""))
        self.assertTrue((folder / LOAD_ORDER_FILE_NAME).is_file() and (folder / MODULE_CONFIG_FILE_NAME).is_file())
        profile = self.read_profile(folder)
        self.assertEqual((profile["name"], profile["brands"]), ("bakery", [BRAND]))
        self.assertNotIn("extends", profile)
        self.assertEqual(self.known_paths(), [str(folder)])
        self.assertTrue(self.wired_folder(folder, "bakery").is_dir())
        name = launcher_name(BRAND, "bakery")
        self.assertTrue(os.access(bin_folder_of(self.engine) / name, os.X_OK))
        self.assertIn(path_block(str(bin_folder_of(self.engine))), (self.home / ".zshrc").read_text(encoding="utf-8"))
        self.assertIn(f"`{name}`", output)
        self.assertIn("new terminal", output)

    def test_a_brand_without_launch_facts_gets_its_warning_and_the_rest_still_happens(self) -> None:
        folder = self.profiles / "catering"
        code, output, stderr = self.create("--folder", str(folder), "--name", "feasts", "--brand", BRAND_WITHOUT_FACTS, BRAND)
        self.assertEqual(code, 0)
        self.assertEqual(self.read_profile(folder)["brands"], [BRAND_WITHOUT_FACTS, BRAND])
        self.assertIn(BRAND_WITHOUT_FACTS, stderr)
        self.assertTrue((bin_folder_of(self.engine) / launcher_name(BRAND, "feasts")).is_file())
        self.assertFalse((bin_folder_of(self.engine) / launcher_name(BRAND_WITHOUT_FACTS, "feasts")).exists())
        self.assertNotIn(launcher_name(BRAND_WITHOUT_FACTS, "feasts"), output)

    def test_a_given_description_is_written_and_without_one_the_templates_stays(self) -> None:
        template = json.loads((self.engine / TEMPLATES_FOLDER_NAME / "profile" / PROFILE_FILE_NAME).read_text(encoding="utf-8"))
        cases = {"given": (self.profiles / "bakery", ("--description", "Daily work in the bakery."), "Daily work in the bakery."), "not given": (self.profiles / "pantry", (), template["description"])}
        for label, (folder, arguments, expected) in cases.items():
            with self.subTest(label):
                code, _output, _stderr = self.create("--folder", str(folder), "--brand", BRAND, *arguments)
                self.assertEqual(code, 0)
                self.assertEqual(self.read_profile(folder)["description"], expected)

    def test_the_extended_profile_is_written_relative_to_the_new_profile_file(self) -> None:
        base = self.make_profile(self.profiles / "shared-base", {"name": "shared-base"})
        folder = self.profiles / "bakery"
        folder.mkdir()
        code, _output, _stderr = self.create("--folder", str(folder), "--brand", BRAND, "--extends", str(base))
        self.assertEqual(code, 0)
        self.assertEqual(self.read_profile(folder)["extends"], "../shared-base")

    def test_problems_before_anything_is_written_refuse_it(self) -> None:
        full = self.profiles / "full"
        full.mkdir()
        (full / "notes.txt").write_text("kept", encoding="utf-8")
        add_known_profile(self.engine, "taken", self.make_profile(self.base / "elsewhere" / "taken", {"name": "taken"}))
        cases = {
            "a folder that is not empty": ("--folder", str(full), "--brand", BRAND),
            "a missing parent": ("--folder", str(self.profiles / "missing" / "bakery"), "--brand", BRAND),
            "a name of the wrong form": ("--folder", str(self.profiles / "bakery"), "--name", "Bakery Shop", "--brand", BRAND),
            "a name another known profile has": ("--folder", str(self.profiles / "taken"), "--brand", BRAND),
            "a brand that is no brand": ("--folder", str(self.profiles / "bakery"), "--brand", "shared"),
            "an extended folder with no profile": ("--folder", str(self.profiles / "bakery"), "--brand", BRAND, "--extends", str(self.base / "nothing")),
        }
        known_before = self.known_paths()
        for label, arguments in cases.items():
            with self.subTest(label):
                code, output, stderr = self.create(*arguments)
                self.assertEqual((code, output), (1, ""))
                self.assertTrue(stderr)
                self.assertEqual(sorted(path.name for path in self.profiles.iterdir()), ["full"])
                self.assertEqual(self.known_paths(), known_before)
        self.assertFalse(bin_folder_of(self.engine).exists())
        self.assertFalse((self.home / ".zshrc").exists())

    def test_a_call_without_the_folder_flag_or_without_the_brand_flag_fails_and_names_it(self) -> None:
        cases = {"--folder": ("--brand", BRAND), "--brand": ("--folder", str(self.profiles / "bakery"))}
        for flag, arguments in cases.items():
            with self.subTest(flag):
                stderr = io.StringIO()
                with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as raised:
                    script.parse_arguments(list(arguments))
                self.assertNotEqual(raised.exception.code, 0)
                self.assertRegex(stderr.getvalue(), rf"required:.*{flag}")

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
                self.assertFalse((folder / MODULE_CONFIG_FILE_NAME).exists())
        self.assertEqual(self.known_paths(), known_before)
        self.assertFalse(bin_folder_of(self.engine).exists())


if __name__ == "__main__":
    unittest.main()

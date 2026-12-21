"""Tests of the script that creates a profile, in a temporary engine root and a temporary home: the profile's files, the known profiles, the wiring of each brand, the launchers with the line for the machine's path, a brand without launch facts, and the problems that refuse it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import json
import os
import unittest

from baseline.__tests__.creating.creating_test_case import CreatingTestCase
from baseline.__tests__.scripts.temporary_engine_case import BRAND, BRAND_WITHOUT_FACTS
from baseline.file_names import ENVS_FILE_NAME, LOAD_ORDER_FILE_NAME, PROFILE_FILE_NAME, TEMPLATES_FOLDER_NAME
from baseline.launching.launchers import LAUNCHERS_KEY, PROFILE_KEY, launcher_clash_line, load_record
from baseline.launching.machine import bin_folder_of
from baseline.profiles.profile_file import path_text
from baseline.scripts import create_profile as script
from baseline.scripts.script_output import USAGE_EXIT_CODE
from lib.names.names import launcher_name

# CORE - CREATE PROFILE TESTS ---------------------------------------------------------------- #


class CreateProfileScriptTest(CreatingTestCase):
    def create(self, *arguments: str) -> tuple:
        """Run the script on the temporary machine, and give its exit code, its output, and its stderr."""
        output, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(stderr):
            code = script.main(list(arguments), environ=dict(os.environ), engine_root=str(self.engine), machine=self.machine())
        return code, output.getvalue(), stderr.getvalue()

    def test_an_abbreviated_option_is_refused_and_the_usage_names_the_entry_script(self) -> None:
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as refused:
            script.parse_arguments(["--fol", "x", "--brand", "b", "--name", "n"])
        self.assertEqual(refused.exception.code, USAGE_EXIT_CODE)
        self.assertTrue(stderr.getvalue().startswith(f"usage: engine.py {script.SCRIPT_NAME}"))

    def test_one_call_creates_the_profile_makes_it_known_wires_it_and_writes_its_launcher(self) -> None:
        folder = self.profiles / "bakery"
        code, output, stderr = self.create("--folder", str(folder), "--brand", BRAND, "--name", "bakery")
        self.assertEqual((code, stderr), (0, ""))
        self.assertTrue((folder / LOAD_ORDER_FILE_NAME).is_file() and (folder / ENVS_FILE_NAME).is_file())
        profile = self.read_profile(folder)
        self.assertEqual((profile["name"], profile["brands"]), ("bakery", [BRAND]))
        self.assertNotIn("extends", profile)
        self.assertEqual(self.known_paths(), [str(folder)])
        self.assertTrue(self.wired_folder(folder).is_dir())
        name = launcher_name(BRAND, "bakery")
        self.assertTrue(os.access(bin_folder_of(self.engine) / name, os.X_OK))
        self.assertFalse((self.home / ".zshrc").exists())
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
                code, _output, _stderr = self.create("--folder", str(folder), "--brand", BRAND, "--name", folder.name, *arguments)
                self.assertEqual(code, 0)
                self.assertEqual(self.read_profile(folder)["description"], expected)

    def test_the_extended_profile_is_written_relative_to_the_new_profile_file(self) -> None:
        base = self.make_profile(self.profiles / "shared-base", {"name": "shared-base"})
        folder = self.profiles / "bakery"
        folder.mkdir()
        code, _output, _stderr = self.create("--folder", str(folder), "--brand", BRAND, "--name", "bakery", "--extends", str(base))
        self.assertEqual(code, 0)
        self.assertEqual(self.read_profile(folder)["extends"], path_text(str(base), str(folder), str(self.engine)))

    def test_problems_before_anything_is_written_refuse_it(self) -> None:
        full = self.profiles / "full"
        full.mkdir()
        (full / "notes.txt").write_text("kept", encoding="utf-8")
        cases = {
            "a folder that is not empty": ("--folder", str(full), "--name", "full", "--brand", BRAND),
            "a missing parent": ("--folder", str(self.profiles / "missing" / "bakery"), "--name", "bakery", "--brand", BRAND),
            "a name of the wrong form": ("--folder", str(self.profiles / "bakery"), "--name", "Bakery Shop", "--brand", BRAND),
            "a brand that is no brand": ("--folder", str(self.profiles / "bakery"), "--name", "bakery", "--brand", "shared"),
            "an extended folder with no profile": ("--folder", str(self.profiles / "bakery"), "--name", "bakery", "--brand", BRAND, "--extends", str(self.base / "nothing")),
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

    def test_a_call_without_the_folder_the_brand_or_the_name_flag_fails_and_names_it(self) -> None:
        cases = {
            "--folder": ("--brand", BRAND, "--name", "bakery"),
            "--brand": ("--folder", str(self.profiles / "bakery"), "--name", "bakery"),
            "--name": ("--folder", str(self.profiles / "bakery"), "--brand", BRAND),
        }
        for flag, arguments in cases.items():
            with self.subTest(flag):
                stderr = io.StringIO()
                with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as raised:
                    script.parse_arguments(list(arguments))
                self.assertNotEqual(raised.exception.code, 0)
                self.assertRegex(stderr.getvalue(), rf"required:.*{flag}")

    def test_two_profiles_with_one_name_are_both_created_and_the_second_gets_no_launcher_with_one_line_naming_both_folders(self) -> None:
        first, second = self.profiles / "bakery", self.profiles / "bakery-two"
        code, _output, _stderr = self.create("--folder", str(first), "--name", "bakery", "--brand", BRAND)
        self.assertEqual(code, 0)
        code, output, stderr = self.create("--folder", str(second), "--name", "bakery", "--brand", BRAND)
        name = launcher_name(BRAND, "bakery")
        self.assertEqual(code, 0)
        self.assertEqual(self.known_paths(), [str(first), str(second)])
        self.assertTrue(self.wired_folder(second).is_dir())
        self.assertIn(launcher_clash_line(str(first), str(second), name, BRAND), stderr)
        self.assertEqual(load_record(self.engine)[0][LAUNCHERS_KEY][name][PROFILE_KEY], str(first))
        self.assertNotIn(f"`{name}`", output)


if __name__ == "__main__":
    unittest.main()

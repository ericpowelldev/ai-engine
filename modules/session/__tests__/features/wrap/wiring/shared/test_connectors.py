"""Tests of the connectors of the feature `wrap`: the piece of the always-on text and the part for a worker, which name the profile's folder for temporary files, and the settings file that a wiring run writes."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Optional, Tuple

from baseline.__tests__.engine_test_helpers import LoadedModule, wire_temporary_profile, write_json, write_text
from baseline.features.modules.module_code import import_module_file
from baseline.file_names import MODULE_FILE_NAME
from lib.forms.always_on_text import ALWAYS_ON_TEXT
from lib.forms.worker_part import WORKER_PART, worker_part_problem

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
SHARED_FOLDER = MODULE_FOLDER / "features" / "wrap" / "wiring" / "shared"
BRAND = "brandx"
# A module that hands a transcript reader for the brand: its connectors file, with the reader's path to fill in.
READER_CONNECTORS = """
from lib.forms.transcript_reader import TRANSCRIPT_READER, build_transcript_reader

HAND = [lambda context: context.handoffs.hand(TRANSCRIPT_READER, build_transcript_reader({brand!r}, {path!r}))]
"""
CONNECTORS = import_module_file(SHARED_FOLDER / "connectors.py")
TEMPORARY_FILES = import_module_file(SHARED_FOLDER / "temporary_files.py")
WRAP_SETTINGS = import_module_file(MODULE_FOLDER / "features" / "wrap" / "wrap_settings.py")
DEFAULTS = json.loads((MODULE_FOLDER / MODULE_FILE_NAME).read_text(encoding="utf-8"))["options"][WRAP_SETTINGS.OPTION_GROUP]

# CORE - TEMPORARY FILES TEXT ---------------------------------------------------------------- #


class TemporaryFilesTextTest(unittest.TestCase):
    def test_the_hand_connectors_hand_the_session_and_its_workers_one_text_each_that_names_the_profiles_temporary_folder(self) -> None:
        handed = []
        context = SimpleNamespace(places=SimpleNamespace(profile_folder="/srv/bakery-profile"), handoffs=SimpleNamespace(hand=lambda name, value: handed.append((name, value))))
        for connector in CONNECTORS.HAND:
            connector(context)
        self.assertEqual([name for name, _value in handed], [ALWAYS_ON_TEXT, WORKER_PART])
        folder = TEMPORARY_FILES.temporary_folder(context.places.profile_folder)
        self.assertTrue(folder.is_relative_to(context.places.profile_folder))
        main, worker = (value for _name, value in handed)
        self.assertIsNone(worker_part_problem(worker))
        self.assertEqual(worker["content_type"], TEMPORARY_FILES.WORKER_CONTENT_TYPE)
        for text, kept_file_line in ((main["text"], TEMPORARY_FILES.MAIN_KEPT_FILE_LINE), (worker["text"], TEMPORARY_FILES.WORKER_KEPT_FILE_LINE)):
            self.assertIn(folder.as_posix(), text)
            self.assertTrue(text.endswith(kept_file_line))
        self.assertEqual(main["text"].splitlines()[:-1], worker["text"].splitlines()[:-1])

# CORE - SETTINGS FILE ---------------------------------------------------------------- #


class WrapSettingsFileTest(unittest.TestCase):
    def wired_settings(self, options: Optional[dict], with_reader: bool = True) -> Tuple[object, list]:
        """Wire the module with the options of the wrap given, and give the settings read from the written file and the issues' messages."""
        with tempfile.TemporaryDirectory() as temporary:
            modules = [LoadedModule(MODULE_FOLDER, options=None if options is None else {WRAP_SETTINGS.OPTION_GROUP: options})]
            root = Path(os.path.realpath(temporary))
            if with_reader:
                stub = root / "stub"
                write_json(stub / MODULE_FILE_NAME, {"name": "stub", "features": {"reading": True}})
                write_text(stub / "features" / "reading" / "wiring" / "shared" / "connectors.py", READER_CONNECTORS.format(brand=BRAND, path=str(root / "reader.py")))
                modules.append(LoadedModule(stub))
            wiring = wire_temporary_profile(root, BRAND, modules)
            (settings_file,) = wiring.result.wired_folder.rglob(WRAP_SETTINGS.SETTINGS_FILE_NAME)
            settings = WRAP_SETTINGS.read_wrap_settings(settings_file)
        return settings, [issue["message"] for issue in wiring.result.issues.as_dicts()]

    def test_a_wiring_run_writes_the_options_and_the_transcript_reader(self) -> None:
        settings, issues = self.wired_settings({WRAP_SETTINGS.LEFTOVER_PATTERNS: ["oven-*"], WRAP_SETTINGS.IN_USE_HOURS: 2})
        self.assertEqual(issues, [])
        self.assertEqual((settings.leftover_patterns, settings.in_use_hours), (("oven-*",), 2))
        self.assertEqual(Path(settings.transcript_reader).name, "reader.py")

    def test_without_a_reader_the_file_has_none_and_no_issue_is_raised(self) -> None:
        settings, issues = self.wired_settings(None, with_reader=False)
        self.assertEqual((settings.transcript_reader, issues), (None, []))
        self.assertEqual(list(settings.leftover_patterns), DEFAULTS[WRAP_SETTINGS.LEFTOVER_PATTERNS])

    def test_an_option_of_the_wrong_form_takes_its_default_with_one_issue(self) -> None:
        for name, value in ((WRAP_SETTINGS.LEFTOVER_PATTERNS, ["../oven"]), (WRAP_SETTINGS.IN_USE_HOURS, 0)):
            with self.subTest(option=name):
                settings, issues = self.wired_settings({name: value})
                self.assertEqual(len(issues), 1)
                self.assertEqual(list(getattr(settings, name)) if name == WRAP_SETTINGS.LEFTOVER_PATTERNS else settings.in_use_hours, DEFAULTS[name])


if __name__ == "__main__":
    unittest.main()

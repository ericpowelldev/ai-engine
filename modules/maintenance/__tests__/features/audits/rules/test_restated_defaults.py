"""Tests of the audit `restated_defaults`: a value that code types for a declared option is a finding, in each way that code writes a fallback, and an empty fallback or another key is none."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import List

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

restated_defaults = import_module_file(RULES_FOLDER / "restated_defaults.py")

# CONSTANTS ---------------------------------------------------------------- #

# The options of a made-up module, one of them in a group.
OPTIONS = {"wait_seconds": 45, "greeting": "good day", "guard": True, "colors": ["red"], "oven": {"heat": 210}, "place": 3, "empty": 0}

FALLBACKS = (
    'wait = options.get("wait_seconds", 60)',
    'guard = options.get("guard", True)',
    'heat = settings["oven"].get("heat", -1)',
    'heat = options.pop("heat", default=200)',
    'wait = getattr(options, "wait_seconds", 60)',
    'wait = options.get("wait_seconds") or 60',
    'wait = options["wait_seconds"] or 60',
    'colors = options.get("colors") or ["blue"]',
    'wait = options.get("wait_seconds", 2 * 30)',
    'WAIT = "wait_seconds"\nwait = options.get(WAIT, 60)',
    'LONGEST = 60\nwait = options.get("wait_seconds", LONGEST)',
    'wait = options.get("wait_seconds")\nwait = wait or 60',
    'wait = options.get("wait_seconds")\nshown = 60 if wait is None else wait',
    'wait = options["wait_seconds"] if "wait_seconds" in options else 60',
    'wait = options.get("wait_seconds")\nif not is_count(wait):\n    wait = 60',
    'try:\n    wait = options["wait_seconds"]\nexcept KeyError:\n    wait = 60',
    'def read(options):\n    try:\n        return options["wait_seconds"]\n    except KeyError:\n        return 60',
)

REPEATS = (
    "WAIT_SECONDS = 45",
    "DEFAULT_WAIT_SECONDS = 45",
    "_DEFAULT_HEAT = 210",
    'KNOWN = {"greeting": "good day"}',
    "def bake(tray, heat=210):\n    return tray",
    "def bake(tray, *, heat: int = 210):\n    return tray",
    "class Settings:\n    wait_seconds: int = 45",
    "settings = Settings(wait_seconds=45)",
)

FINE = (
    'wait = options.get("wait_seconds")',
    'wait = options.get("wait_seconds", None)',
    'greeting = options.get("greeting", "") or ""',
    'colors = options.get("colors", []) or list()',
    'guard = options.get("guard", False)',
    'wait = options.get("wait_seconds", defaults["wait_seconds"])',
    'wait = options.get("wait_seconds", other)',
    'wait = options.get("other_seconds", 45)',
    'name = "none" if options["wait_seconds"] is None else label',
    'wait = options["wait_seconds"]\nif late:\n    wait = 60',
    "WAIT_SECONDS = 46",
    "place = True",
    "guard = True",
    'EMPTY = {"empty": 0}',
    'def one(options):\n    wait = options["wait_seconds"]\n    return wait\n\n\ndef two(wait):\n    return wait or 60',
)

# HELPERS ---------------------------------------------------------------- #


def messages_of(text: str, library_text: str = "") -> List[str]:
    """Give the messages of the audit on a file of a text, beside a file of the library."""
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        code, library = folder / "code.py", folder / "library.py"
        code.write_text(text + "\n", encoding="utf-8")
        library.write_text(library_text, encoding="utf-8")
        return [finding.message for finding in restated_defaults.restated_default_findings([code], folder, OPTIONS, [library])]


# CORE - TESTS ---------------------------------------------------------------- #


class RestatedDefaultsTest(unittest.TestCase):
    def test_each_way_to_type_a_fallback_is_found_once(self) -> None:
        for text in FALLBACKS:
            with self.subTest(text):
                self.assertEqual(len(messages_of(text)), 1)

    def test_a_default_that_is_typed_again_under_the_name_of_its_option_is_found(self) -> None:
        for text in REPEATS:
            with self.subTest(text):
                self.assertEqual(len(messages_of(text)), 1)

    def test_an_empty_fallback_a_default_that_is_read_and_another_key_are_no_finding(self) -> None:
        for text in FINE:
            with self.subTest(text):
                self.assertEqual(messages_of(text), [])

    def test_a_key_and_a_value_are_read_through_constants_of_the_library_that_have_one_value(self) -> None:
        text = "from library import WAIT_KEY, LONGEST\n\nwait = options.get(WAIT_KEY, LONGEST)"
        self.assertEqual(len(messages_of(text, 'WAIT_KEY = "wait_seconds"\nLONGEST = 60\n')), 1)
        self.assertEqual(messages_of(text), [])

    def test_a_module_without_options_restates_none(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "code.py"
            path.write_text(FALLBACKS[0], encoding="utf-8")
            self.assertEqual(restated_defaults.restated_default_findings([path], Path(temporary), {}), [])


if __name__ == "__main__":
    unittest.main()

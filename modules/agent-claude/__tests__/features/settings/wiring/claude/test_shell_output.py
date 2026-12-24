"""Tests of the limit on shell output: a temporary profile wired with a limit inside and outside of the range that Claude Code takes, with none, and with a settings document that states its own."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import LoadedModule, stock_limits, wire_temporary_profile, wiring_file, write_json
from lib.forms.settings_document import DOCUMENT_PATH
from lib.options.limits import GENERAL_LIMITS

from .....wiring_test_kit import BRAND, MODULE_FOLDER

# VARIABLES ---------------------------------------------------------------- #

SHELL_OUTPUT = wiring_file(MODULE_FOLDER, "settings", BRAND, "shell_output")
LOWEST, HIGHEST = SHELL_OUTPUT.SHELL_OUTPUT_RANGE

# CORE - SHELL OUTPUT TESTS ---------------------------------------------------------------- #


class ShellOutputTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))

    def wire(self, limit: int, *modules: Path):
        """Wire a profile that states the limit, and give the setting of the written file, None when it has none, and the messages of the issues."""
        limits = {GENERAL_LIMITS: {SHELL_OUTPUT.SHELL_OUTPUT_LIMIT: limit}}
        wiring = wire_temporary_profile(self.root, BRAND, [*map(LoadedModule, modules), LoadedModule(MODULE_FOLDER)], limits=limits)
        settings = json.loads((wiring.wired_folder / "settings.json").read_text(encoding="utf-8"))
        return settings.get(SHELL_OUTPUT.SHELL_OUTPUT_KEY), [issue["message"] for issue in wiring.result.issues.as_dicts()]

    def test_a_limit_in_the_range_is_written_its_ends_included(self) -> None:
        for limit in (LOWEST, LOWEST + 1, HIGHEST):
            with self.subTest(limit=limit):
                self.assertEqual(self.wire(limit), (limit, []))

    def test_at_zero_nothing_is_written_and_nothing_is_reported(self) -> None:
        self.assertEqual(self.wire(0), (None, []))

    def test_a_limit_outside_of_the_range_is_one_issue_that_names_it_and_takes_the_engines_own_value(self) -> None:
        for limit in (LOWEST - 1, HIGHEST + 1):
            with self.subTest(limit=limit):
                written, messages = self.wire(limit)
                self.assertEqual(written, stock_limits()[GENERAL_LIMITS][SHELL_OUTPUT.SHELL_OUTPUT_LIMIT])
                self.assertEqual(len(messages), 1)
                self.assertIn(f"{GENERAL_LIMITS}.{SHELL_OUTPUT.SHELL_OUTPUT_LIMIT}", messages[0])

    def test_a_settings_document_wins_over_the_limit(self) -> None:
        own = self.root / "modules" / "own-tools"
        write_json(own / "module.json", {"name": "own-tools"})
        write_json(own / DOCUMENT_PATH.format(brand=BRAND), {"enforce": [{"why": "Own choice.", "settings": {SHELL_OUTPUT.SHELL_OUTPUT_KEY: HIGHEST}}]})
        self.assertEqual(self.wire(LOWEST, own), (HIGHEST, []))


if __name__ == "__main__":
    unittest.main()

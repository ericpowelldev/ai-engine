"""Tests of the connector that writes the usage settings file: the starting flow it takes from the handed values."""

# IMPORTS ---------------------------------------------------------------- #

import json
import unittest
from pathlib import Path
from types import SimpleNamespace

from baseline.__tests__.engine_test_helpers import wiring_file
from lib.__tests__.forms.handed_values import Handed
from lib.forms.starting_flow import STARTING_FLOW, build_starting_flow
from lib.forms.transcript_reader import TRANSCRIPT_READER, build_transcript_reader

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
BRAND = "zed"

# VARIABLES ---------------------------------------------------------------- #

SETTINGS_FILE = wiring_file(MODULE_FOLDER, "ledger", "shared", "usage_settings_file")

# CORE - TESTS ---------------------------------------------------------------- #


class UsageSettingsFileTest(unittest.TestCase):
    def write(self, starting_flows: list) -> tuple:
        """Run the connector with the starting flows handed, and give the settings it writes and its issues."""
        written, issues = [], []
        context = SimpleNamespace(
            brand=BRAND,
            module_key="usage",
            profile=SimpleNamespace(name="orchard"),
            project_profile=None,
            handoffs=Handed({TRANSCRIPT_READER: [build_transcript_reader(BRAND, Path(__file__).resolve())], STARTING_FLOW: starting_flows}),
            places=SimpleNamespace(sessions_folder="sessions", data_folder=lambda key: Path("ledger"), wired_module_file=lambda key, name: name),
            writer=SimpleNamespace(write=lambda path, text: written.append(json.loads(text))),
            issues=SimpleNamespace(module_source=lambda key: key, add=lambda source, message: issues.append(message)),
        )
        SETTINGS_FILE.write_usage_settings(context)
        [settings] = written
        return settings, issues

    def test_the_starting_flow_handed_is_written_and_none_is_an_empty_text(self) -> None:
        for handed, expected in (([build_starting_flow("bake")], "bake"), ([], "")):
            with self.subTest(handed=handed):
                settings, issues = self.write(handed)
                self.assertEqual((settings["starting_flow"], issues), (expected, []))

    def test_a_value_out_of_its_form_is_an_issue_and_is_left_out(self) -> None:
        settings, issues = self.write([build_starting_flow("")])
        self.assertEqual((settings["starting_flow"], len(issues)), ("", 1))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()

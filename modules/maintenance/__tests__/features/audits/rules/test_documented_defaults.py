"""Tests of the part of the audit `restated_defaults` that judges texts: a sentence, a row, or a comment that states the default of an option is a finding, in digits or in words, and an example, a range, and a text that only says what an option is are none."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import List

from baseline.features.modules.module_code import import_module_file
from lib.options.options_table import END_LINE, START_LINE

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

documented_defaults = import_module_file(RULES_FOLDER / "documented_defaults.py")

# CONSTANTS ---------------------------------------------------------------- #

OPTIONS = {
    "bake": {"rest_seconds": 21600, "wait_seconds": 300},
    "crumb_percent": 10,
    "features": {"tasting": False},
    "guard": True,
    "keep_days": 7,
    "label_style": "plain",
    "limits": {"body_chars": 12000},
    "trays": ["rye", "spelt"],
}

# HELPERS ---------------------------------------------------------------- #


def messages_of(text: str, name: str = "docs/bake.md") -> List[str]:
    """Write one file into a folder, and give the message of each finding on it."""
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text + "\n", encoding="utf-8")
        return [finding.message for finding in documented_defaults.documented_default_findings([folder / name], folder, [OPTIONS])]


# CORE - TESTS ---------------------------------------------------------------- #


class DocumentedDefaultsTest(unittest.TestCase):
    def test_a_statement_of_a_default_is_found_with_its_option(self) -> None:
        for text, option in (
            ("The option `wait_seconds` is 300 unless set.", "bake.wait_seconds"),
            ("The oven waits for `bake.wait_seconds` (300) in all.", "bake.wait_seconds"),
            ("`wait_seconds` says how long, five minutes by default.", "bake.wait_seconds"),
            ("`wait_seconds` counts the wait,\nwhich is 300 seconds.", "bake.wait_seconds"),
            ("After six hours the dough has rested, by `rest_seconds`.", "bake.rest_seconds"),
            ("The rest of the dough is 6 hours by default.", "bake.rest_seconds"),
            ("The option `keep_days` counts them. It is a week unless a profile says otherwise.", "keep_days"),
            ("A body has at most 12k chars, by `limits.body_chars`.", "limits.body_chars"),
            ("`guard` is on by default.", "guard"),
            ("The feature `tasting` is off until a profile turns it on.", "features.tasting"),
            ("`label_style`: `plain`, the default, or `dated`.", "label_style"),
            ("`trays` holds `rye` and `spelt` by default.", "trays"),
        ):
            with self.subTest(text=text):
                messages = messages_of(text)
                self.assertEqual(len(messages), 1, messages)
                self.assertIn(f"the option {option},", messages[0])

    def test_another_number_that_a_text_calls_the_default_is_found_too(self) -> None:
        self.assertEqual(len(messages_of("`crumb_percent` defaults to 25.")), 1)

    def test_a_row_is_judged_by_its_text_and_by_the_heading_of_its_column(self) -> None:
        self.assertEqual(len(messages_of("| Option | Default |\n|---|---|\n| `keep_days` | 7 |")), 1)
        self.assertEqual(len(messages_of("| Option | What it does |\n|---|---|\n| `body_chars` | Cuts a body over 12,000 characters |")), 1)
        self.assertEqual(messages_of("| Option | What it does |\n|---|---|\n| `keep_days` | How many days a loaf is kept |"), [])

    def test_the_generated_table_and_a_code_fence_are_left_out(self) -> None:
        table = "| Option | Default |\n|---|---|\n| `keep_days` | `7` |"
        self.assertEqual(messages_of(f"{START_LINE}\n\n{table}\n\n{END_LINE}"), [])
        self.assertEqual(messages_of('```json\n{ "wait_seconds": 300 }\n```'), [])

    def test_what_an_option_is_its_other_values_a_range_and_an_example_are_no_finding(self) -> None:
        for text in (
            "`wait_seconds` is a whole number above zero.",
            "For a slow oven, set `wait_seconds` to a larger number, such as 300.",
            "The default of `wait_seconds` is in `module.json`.",
            "A `wait_seconds` of the wrong form takes its default, with one wiring issue.",
            "`crumb_percent` is a whole number from 10 to 99.",
            "The option `label_style` is `plain` or `dated`.",
            "`guard` is `true` or `false`.",
            "No tray is held while `guard` is false, and one of the wrong form takes its default.",
            "`keep_days` of 0 keeps none.",
            "The oven holds 300 loaves.",
        ):
            with self.subTest(text=text):
                self.assertEqual(messages_of(text), [])

    def test_a_comment_of_code_is_judged_and_its_values_are_not(self) -> None:
        self.assertEqual(len(messages_of("# `wait_seconds` is five minutes by default.\nwait = 1", "bake.py")), 1)
        self.assertEqual(messages_of('wait_seconds = "300 by default"', "bake.py"), [])

    def test_no_option_gives_no_finding(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            document = Path(temporary) / "bake.md"
            document.write_text("`wait_seconds` is 300 by default.\n", encoding="utf-8")
            self.assertEqual(documented_defaults.documented_default_findings([document], Path(temporary), [{}]), [])


if __name__ == "__main__":
    unittest.main()

"""Tests of the audit `repeated_lines`: a long line in two places is a finding at its first place, also across the others given, and a short line, a comment, a table rule, and a line of one place are not."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path
from typing import Dict

from lib.audits.repeated_lines import counts_as_repeatable, repeated_line_findings

# CONSTANTS ---------------------------------------------------------------- #

LONG_LINE = "Every loaf rests for an hour on the rack before it is sliced."

# HELPERS ---------------------------------------------------------------- #


def write_files(folder: Path, texts: Dict[str, str]) -> None:
    """Write each text under its relative name."""
    for name, text in texts.items():
        (folder / name).write_text(text, encoding="utf-8")


# CORE - TESTS ---------------------------------------------------------------- #


class CountsAsRepeatableTest(unittest.TestCase):
    def test_a_short_line_a_comment_and_a_table_rule_do_not_count(self) -> None:
        self.assertTrue(counts_as_repeatable(LONG_LINE))
        self.assertFalse(counts_as_repeatable("Short."))
        self.assertFalse(counts_as_repeatable("# " + LONG_LINE))
        self.assertFalse(counts_as_repeatable("|---|" + "-" * len(LONG_LINE)))

    def test_the_metadata_of_an_entry_does_not_count(self) -> None:
        for key in ("background", "enforced_by", "metadata"):
            self.assertFalse(counts_as_repeatable(f'"{key}": "{LONG_LINE}",'))
            self.assertFalse(counts_as_repeatable(f"{key}: {LONG_LINE}"))
        self.assertTrue(counts_as_repeatable(f'"statement": "{LONG_LINE}",'))


class RepeatedLineFindingsTest(unittest.TestCase):
    def test_a_line_in_two_files_is_found_once_at_its_first_place_with_both_places_named(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            write_files(folder, {"a.md": f"x\n  {LONG_LINE}\n", "b.md": f"{LONG_LINE}\n", "c.md": "A line that appears only here and is long enough to count.\n"})
            findings = repeated_line_findings([folder / "a.md", folder / "b.md", folder / "c.md"], folder)
        self.assertEqual([(finding.path, finding.line) for finding in findings], [("a.md", 2)])
        self.assertIn("b.md:1", findings[0].message)

    def test_a_line_that_a_file_of_the_others_repeats_is_found_in_the_files_with_the_prefix(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary) / "module"
            others_folder = Path(temporary) / "engine"
            folder.mkdir()
            others_folder.mkdir()
            write_files(folder, {"a.md": f"{LONG_LINE}\n"})
            write_files(others_folder, {"b.md": f"{LONG_LINE}\n"})
            findings = repeated_line_findings([folder / "a.md"], folder, [folder / "a.md", others_folder / "b.md"], others_folder, "engine:")
        self.assertEqual([(finding.path, finding.line) for finding in findings], [("a.md", 1)])
        self.assertIn("engine:b.md:1", findings[0].message)
        self.assertEqual(findings[0].message.count("a.md:1"), 1)

    def test_a_line_of_the_others_alone_is_not_a_finding(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            write_files(folder, {"a.md": "Nothing that repeats appears in this one, for sure.\n", "b.md": f"{LONG_LINE}\n", "c.md": f"{LONG_LINE}\n"})
            findings = repeated_line_findings([folder / "a.md"], folder, [folder / "b.md", folder / "c.md"], folder)
        self.assertEqual(findings, [])

    def test_a_line_that_a_template_asks_for_is_not_found_and_another_repeated_line_is(self) -> None:
        other = "A second line that two documents share and that no template gives."
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            write_files(folder, {"a.md": f"- {LONG_LINE}\n{other}\n", "b.md": f"- {LONG_LINE}\n{other}\n", "template.md": f"Write the line: {LONG_LINE}\n"})
            findings = repeated_line_findings([folder / "a.md", folder / "b.md"], folder, templates=[folder / "template.md"])
        self.assertEqual([(finding.path, finding.line) for finding in findings], [("a.md", 2)])


if __name__ == "__main__":
    unittest.main()

"""Tests of the audit `repeated_lines`: a long line in two places is a finding at its first place, also across the others given, and so are a constant of one value and a stretch of a shell script, and a short line, a comment, a table rule, other code, a line of a code fence, or of an example, and a line of one place are not."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path
from typing import Dict, List

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

repeated_lines = import_module_file(RULES_FOLDER / "repeated_lines.py")

# CONSTANTS ---------------------------------------------------------------- #

LONG_LINE = "Every loaf rests for an hour on the rack before it is sliced."

# HELPERS ---------------------------------------------------------------- #


def write_files(folder: Path, texts: Dict[str, str]) -> None:
    """Write each text under its relative name."""
    for name, text in texts.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text, encoding="utf-8")


# CORE - TESTS ---------------------------------------------------------------- #


class CountsAsRepeatableTest(unittest.TestCase):
    def test_a_short_line_a_comment_and_a_table_rule_do_not_count(self) -> None:
        self.assertTrue(repeated_lines.counts_as_repeatable(LONG_LINE))
        self.assertFalse(repeated_lines.counts_as_repeatable("Short."))
        self.assertFalse(repeated_lines.counts_as_repeatable("# " + LONG_LINE))
        self.assertFalse(repeated_lines.counts_as_repeatable("|---|" + "-" * len(LONG_LINE)))

    def test_the_metadata_of_an_entry_does_not_count(self) -> None:
        for key in ("background", "enforced_by", "metadata"):
            self.assertFalse(repeated_lines.counts_as_repeatable(f'"{key}": "{LONG_LINE}",'))
            self.assertFalse(repeated_lines.counts_as_repeatable(f"{key}: {LONG_LINE}"))
        self.assertTrue(repeated_lines.counts_as_repeatable(f'"statement": "{LONG_LINE}",'))

    def test_a_pointer_and_the_short_cells_of_a_table_do_not_count(self) -> None:
        pointer = "{{INCLUDE:" + "docs/how-the-loaves-of-the-bakery-rest.md#The rack}}"
        self.assertFalse(repeated_lines.counts_as_repeatable(pointer))
        self.assertFalse(repeated_lines.counts_as_repeatable(f"Rest each loaf by {pointer}."))
        self.assertFalse(repeated_lines.counts_as_repeatable("| `loaves` | The loaves on the rack | A whole number |"))
        self.assertTrue(repeated_lines.counts_as_repeatable(f"| `loaves` | {LONG_LINE} |"))


class RepeatedLineFindingsTest(unittest.TestCase):
    def test_a_line_in_two_files_is_found_once_at_its_first_place_with_both_places_named(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            write_files(folder, {"a.md": f"x\n  {LONG_LINE}\n", "b.md": f"{LONG_LINE}\n", "c.md": "A line that appears only here and is long enough to count.\n"})
            findings = repeated_lines.repeated_line_findings([folder / "a.md", folder / "b.md", folder / "c.md"], folder)
        self.assertEqual([(finding.path, finding.line) for finding in findings], [("a.md", 2)])
        self.assertIn("a.md, b.md", findings[0].message)

    def test_a_line_that_a_file_of_the_others_repeats_is_found_in_the_files_with_the_prefix(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary) / "module"
            others_folder = Path(temporary) / "engine"
            folder.mkdir()
            others_folder.mkdir()
            write_files(folder, {"a.md": f"{LONG_LINE}\n"})
            write_files(others_folder, {"b.md": f"{LONG_LINE}\n"})
            findings = repeated_lines.repeated_line_findings([folder / "a.md"], folder, [folder / "a.md", others_folder / "b.md"], others_folder, "engine:")
        self.assertEqual([(finding.path, finding.line) for finding in findings], [("a.md", 1)])
        self.assertIn("engine:b.md", findings[0].message)
        self.assertEqual(findings[0].message.count("a.md"), 1)

    def test_a_line_of_the_others_alone_is_not_a_finding(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            write_files(folder, {"a.md": "Nothing that repeats appears in this one, for sure.\n", "b.md": f"{LONG_LINE}\n", "c.md": f"{LONG_LINE}\n"})
            findings = repeated_lines.repeated_line_findings([folder / "a.md"], folder, [folder / "b.md", folder / "c.md"], folder)
        self.assertEqual(findings, [])

    def test_a_line_that_a_template_asks_for_is_not_found_and_another_repeated_line_is(self) -> None:
        other = "A second line that two documents share and that no template gives."
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            write_files(folder, {"a.md": f"- {LONG_LINE}\n{other}\n", "b.md": f"- {LONG_LINE}\n{other}\n", "template.md": f"Write the line: {LONG_LINE}\n"})
            findings = repeated_lines.repeated_line_findings([folder / "a.md", folder / "b.md"], folder, templates=[folder / "template.md"])
        self.assertEqual([(finding.path, finding.line) for finding in findings], [("a.md", 2)])

    def places_found(self, texts: Dict[str, str]) -> List[str]:
        """Give the files of the findings among some files."""
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            write_files(folder, texts)
            return [finding.path for finding in repeated_lines.repeated_line_findings([folder / name for name in texts], folder)]

    def test_a_constant_whose_value_another_one_has_is_found_whatever_its_name(self) -> None:
        for one, other in (
            ('SHELVES = ("first shelf", "second shelf")', 'PLACES: Tuple[str, ...] = ("first shelf",\n    "second shelf")'),
            ('LINE = re.compile(r"^(\\w+): (.*)$")', 'PATTERN = re.compile(r"^(\\w+): (.*)$")'),
            ('GRAINS = {"rye", "wheat"}', 'KINDS = frozenset(("wheat", "rye"))'),
            ('TEXT = "The shelf is ready to use."', 'READY = "The shelf is " "ready to use."'),
            ('words = ["crust", "crumb"]', 'class Loaf:\n    PARTS = ["crust", "crumb"]'),
            ("WAIT_SECONDS = 45", "WAIT_SECONDS: float = 45"),
        ):
            with self.subTest(one):
                self.assertEqual(self.places_found({"a.py": f"{one}\n", "b.py": f"{other}\n"}), ["a.py"])

    def test_a_constant_that_says_little_or_that_is_of_its_own_place_is_not_found(self) -> None:
        for one, other in (
            ('NAME = "shelf"', 'WORD = "shelf"'),
            ('FILES = ("README.md",)', 'DOCUMENTS = ("README.md",)'),
            ("WAIT_SECONDS = 45", "STEP_SECONDS = 45"),
            ("FIRST = 0", "FIRST = 0"),
            ("HERE = Path(__file__).resolve().parents[2]", "HERE = Path(__file__).resolve().parents[2]"),
            ('SHELVES = (*OWN, "second shelf")', 'SHELVES = (*OWN, "second shelf")'),
            ('def bake():\n    parts = ("crust", "crumb")', 'def slice():\n    parts = ("crust", "crumb")'),
        ):
            with self.subTest(one):
                self.assertEqual(self.places_found({"a.py": f"{one}\n", "b.py": f"{other}\n"}), [])

    def test_a_number_of_one_name_is_found_only_within_one_module(self) -> None:
        number = "WAIT_SECONDS = 45\n"
        self.assertEqual(self.places_found({"modules/oven/a.py": number, "modules/shelf/b.py": number}), [])
        self.assertEqual(self.places_found({"modules/oven/a.py": number, "modules/oven/b.py": number}), ["modules/oven/a.py"])

    def test_a_repeated_stretch_of_a_shell_script_is_found_once_and_an_idiom_is_not(self) -> None:
        stretch = 'clean() {\n  local place="$1"\n  rm -f "$place/lock"\n  touch "$place/mark"\n  echo "the place is clean and can be used again"\n}\n'
        idioms = '#!/bin/sh\n# A comment that is long enough to count in a document.\nHERE="$(cd "$(dirname "$0")" && pwd -P)"\nwhile IFS= read -r line || [ -n "$line" ]; do\n'
        self.assertEqual(self.places_found({"a.sh": f"echo a\n{stretch}", "b.sh": f"echo b\necho c\n{stretch}"}), ["a.sh"])
        self.assertEqual(self.places_found({"a.sh": f"{idioms}echo a\ndone\n", "b.sh": f"{idioms}echo b\ndone\n"}), [])

    def test_a_code_fence_an_example_and_code_that_is_no_constant_are_not_judged(self) -> None:
        fence = f"{'`' * 3}\n{LONG_LINE}\n{'`' * 3}\n"
        self.assertEqual(self.places_found({"a.py": f"# x\n{LONG_LINE}\n", "b.py": f"{LONG_LINE}\n"}), [])
        self.assertEqual(self.places_found({"a.md": fence, "b.md": fence, "c.md": f"{LONG_LINE}\n"}), [])
        self.assertEqual(self.places_found({"template/a.md": f"{LONG_LINE}\n", "examples/a.md": f"{LONG_LINE}\n", "examples/b.md": f"{LONG_LINE}\n"}), [])


if __name__ == "__main__":
    unittest.main()

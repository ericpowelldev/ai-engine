"""Tests of the audit `typed_caps`: a typed number where a cap on content is asked for is a finding, and a cap that an option or the hard cap gives is none."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import List

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

content_cuts = import_module_file(RULES_FOLDER / "content_cuts.py")
size_caps = import_module_file(RULES_FOLDER / "size_caps.py")
typed_caps = import_module_file(RULES_FOLDER / "typed_caps.py")

# CONSTANTS ---------------------------------------------------------------- #

# A made-up library file with a function that asks for a cap, and one that hands its limit on to it.
CAPS = """def warn(what, size, cap):
    return size if size > cap else None


def warn_of_note(text, note_limit):
    return warn("note", len(text), note_limit)
"""

SIZE = size_caps.SMALLEST_SIZE * 7

# HELPERS ---------------------------------------------------------------- #


def lines_of(code: str) -> List[int]:
    """Write a file of code beside the made-up library file, and give the line of each finding on it."""
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        (folder / "limits.py").write_text(CAPS, encoding="utf-8")
        (folder / "recipe.py").write_text(code + "\n", encoding="utf-8")
        return [finding.line for finding in typed_caps.typed_cap_findings([folder / "recipe.py"], [folder / "limits.py"], folder)]


# CORE - TESTS ---------------------------------------------------------------- #


class TypedCapsTest(unittest.TestCase):
    def test_a_typed_number_given_as_a_cap_is_found(self) -> None:
        for code, line in (
            (f'warn("body", 9, {SIZE})', 1),
            (f'warn("body", size=9, cap={SIZE})', 1),
            (f'warn("body", 9, limits.get("body") or {SIZE})', 1),
            (f'warn("body", 9, limits.get("body", {SIZE}))', 1),
            (f'BODY_LIMIT = {SIZE}\nwarn("body", 9, BODY_LIMIT)', 2),
            (f'def check(text, limits):\n    limit = limits["body"] if limits else {SIZE}\n    return warn("body", len(text), limit)', 3),
            (f'warn("body", 9, {size_caps.SMALLEST_SIZE} * 7)', 1),
            (f"warn_of_note(text, {SIZE})", 1),
        ):
            with self.subTest(code=code):
                self.assertEqual(lines_of(code), [line])

    def test_a_typed_default_of_a_cap_and_a_size_held_to_a_typed_number_are_found(self) -> None:
        for code in (
            f"def check(text, soft_cap={SIZE}):\n    return text",
            f"def check(text, *, cap={SIZE}):\n    return text",
            f"if len(text) > {SIZE}:\n    warnings.append(text)",
            f"is_long = {SIZE} < len(text)",
        ):
            with self.subTest(code=code):
                self.assertEqual(lines_of(code), [1])

    def test_a_cap_that_an_option_or_the_hard_cap_gives_is_no_finding(self) -> None:
        for code in (
            'warn("body", 9, limits.get("body"))',
            'warn("body", 9, None)',
            f"from caps import {typed_caps.HARD_CAP_NAME}\n\nwarn('body', 9, {typed_caps.HARD_CAP_NAME})",
            "def check(text, cap):\n    return warn('body', len(text), cap)",
            "def check(text, cap=None):\n    return text",
        ):
            with self.subTest(code=code):
                self.assertEqual(lines_of(code), [])

    def test_a_number_that_is_no_cap_on_content_is_no_finding(self) -> None:
        for code in (
            f'warn("body", {SIZE}, cap)',
            "if len(parts) > 3:\n    print(parts)",
            f"def wait(seconds, time_limit):\n    return seconds < time_limit\n\n\nwait(3, {SIZE})",
            f"is_code = len(code) == {SIZE}",
            f"for line in lines:\n    if len(parts[-1]) >= {SIZE}:\n        parts.append('')\n    parts[-1] += line",
        ):
            with self.subTest(code=code):
                self.assertEqual(lines_of(code), [])


if __name__ == "__main__":
    unittest.main()

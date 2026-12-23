"""Tests of the audit `content_cuts`: code that cuts content to a cap, or leaves it out for its size, is a finding, and code that measures, warns, or shortens a text to show it is none."""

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

# HELPERS ---------------------------------------------------------------- #


def lines_of(code: str, name: str = "recipe.py") -> List[int]:
    """Write a file of code, and give the line of each finding on it."""
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        (folder / name).write_text(code + "\n", encoding="utf-8")
        return [finding.line for finding in content_cuts.content_cut_findings([folder / name], folder)]


def function_of(body: str) -> str:
    """Give a function of a recipe that has the statements of a text as its body."""
    return "def keep(text, parts, cap, limits):\n" + "\n".join(f"    {line}" for line in body.split("\n"))


# CORE - TESTS ---------------------------------------------------------------- #


class ContentCutsTest(unittest.TestCase):
    def test_a_cut_to_a_cap_is_found(self) -> None:
        for body in (
            "return text[:cap]",
            'return text[0 : limits["body_chars"]]',
            'return text[: limits.get("most", 0)] + "..."',
            "return parts[: max(0, cap - 1)]",
            f"return text[:{size_caps.SMALLEST_SIZE}]",
            "return textwrap.shorten(text, width=cap)",
            "return list(islice(parts, cap))",
            "del parts[cap:]",
        ):
            with self.subTest(body=body):
                self.assertEqual(lines_of(function_of(body)), [2])

    def test_a_cut_at_a_place_worked_out_from_a_cap_is_found_where_it_cuts(self) -> None:
        self.assertEqual(lines_of(function_of('end = text.rfind(" ", 0, cap)\nreturn text[:end]')), [3])

    def test_content_that_is_left_out_over_a_cap_is_found_at_its_condition(self) -> None:
        for body, line in (
            ("for part in parts:\n    if len(part) > cap:\n        continue\n    save(part)", 3),
            ("size = len(text)\nif size > cap:\n    issues.add(size)\n    return None\nreturn text", 3),
            ('if len(text) > cap:\n    text = ""\nreturn text', 2),
            ("if cap < len(text):\n    raise ValueError(text)\nreturn text", 2),
            ("for part in parts:\n    if len(part) <= cap:\n        save(part)", 3),
            ("total = 0\nfor part in parts:\n    total += len(part)\n    if total > cap:\n        break\n    save(part)", 5),
            ("while len(parts) > cap:\n    parts.pop()", 2),
            ("return [part for part in parts if len(part) <= cap]", 2),
            ('return text if len(text) <= cap else ""', 2),
            ("if is_over(text):\n    return None\nreturn text", 2),
        ):
            with self.subTest(body=body):
                self.assertEqual(lines_of(function_of(body)), [line])

    def test_code_that_measures_or_warns_is_no_finding(self) -> None:
        for body in (
            "if len(text) > cap:\n    return f'{len(text)} is over {cap}'\nreturn None",
            "if len(text) > cap:\n    issues.add(cap)\nreturn text",
            "size = len(text)\nif size <= cap:\n    return None\nreturn size - cap",
            "for part in parts:\n    if len(part) <= cap:\n        continue\n    warnings.append(part)",
            "if cap > len(parts):\n    cap = len(parts)\nreturn cap",
            "if cap <= 0:\n    raise ValueError(text)\nreturn text",
        ):
            with self.subTest(body=body):
                self.assertEqual(lines_of(function_of(body)), [])

    def test_a_text_that_is_shortened_to_show_it_and_a_split_that_keeps_the_rest_are_no_finding(self) -> None:
        for body in (
            "return text[:SHOWN_CHARS]",
            "return text[:MAX_PREVIEW]",
            'raise ValueError(f"no such recipe: {text[:cap]}")',
            'issues.add("recipe", text[:cap])',
            "return parts[:cap], parts[cap:]",
            "return text[:8]",
        ):
            with self.subTest(body=body):
                self.assertEqual(lines_of(function_of(body)), [])
        self.assertEqual(lines_of("def excerpt(text, limit):\n    return text[:limit]"), [])

    def test_a_cut_in_a_shell_script_is_found(self) -> None:
        self.assertEqual(lines_of('head -c "$MAX_CHARS" notes.md\n# head -c "$MAX_CHARS"\nhead -n 1 notes.md\ntext="${text:0:$LIMIT}"', "recipe.sh"), [1, 4])


if __name__ == "__main__":
    unittest.main()

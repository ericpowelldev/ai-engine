"""Tests of the expression of a file pattern."""

# IMPORTS ---------------------------------------------------------------- #

import unittest

from lib.patterns.file_patterns import pattern_expression

# CORE - FILE PATTERNS TESTS ---------------------------------------------------------------- #


class PatternExpressionTest(unittest.TestCase):
    def test_each_wildcard_matches_what_it_stands_for(self) -> None:
        cases = (
            ("**/*.csv", "a.csv", True),
            ("**/*.csv", "a/b/c.csv", True),
            ("catalogue/*.csv", "catalogue/old/a.csv", False),
            ("catalogue/**", "catalogue/old/a.csv", True),
            ("a?.md", "ab.md", True),
            ("a?.md", "a/.md", False),
            ("notes.md", "notesxmd", False),
            ("notes.md", "notes.md.bak", False),
        )
        for pattern, path, matches in cases:
            with self.subTest(pattern=pattern, path=path):
                self.assertEqual(bool(pattern_expression(pattern).match(path)), matches)

    def test_other_characters_of_an_expression_match_only_themselves(self) -> None:
        for pattern in ("a+b(1)[x]{2}.md", "c$|^d.md"):
            with self.subTest(pattern=pattern):
                self.assertTrue(pattern_expression(pattern).match(pattern))
                self.assertFalse(pattern_expression(pattern).match(pattern.replace(".", "x")))

    def test_case_matters_unless_it_is_ignored(self) -> None:
        self.assertFalse(pattern_expression("docs/*.md").match("Docs/A.MD"))
        self.assertTrue(pattern_expression("docs/*.md", ignore_case=True).match("Docs/A.MD"))


if __name__ == "__main__":
    unittest.main()

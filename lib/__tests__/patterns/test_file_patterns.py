"""Tests of the expression of a file pattern."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest

from lib.patterns.file_patterns import pattern_expression, relative_path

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


class RelativePathTest(unittest.TestCase):
    def test_the_path_is_taken_relative_to_the_folder_with_both_names_of_a_private_folder_alike(self) -> None:
        self.assertEqual(relative_path("/private/tmp/work/a/b.csv", "/tmp/work/", False), "a/b.csv")
        self.assertEqual(relative_path("/tmp/work/a/b.csv", "/private/tmp/work", False), "a/b.csv")
        self.assertEqual(relative_path("/elsewhere/a.csv", "/tmp/work", False), "elsewhere/a.csv")

    def test_a_bare_private_folder_is_dropped_too(self) -> None:
        self.assertEqual(relative_path("/private/a.csv", "/private", False), "a.csv")
        self.assertEqual(relative_path("/a.csv", "/private", False), "a.csv")

    def test_case_matters_unless_it_is_ignored(self) -> None:
        self.assertEqual(relative_path("/TMP/Work/a.csv", "/tmp/work", True), "a.csv")
        self.assertEqual(relative_path("/TMP/Work/a.csv", "/tmp/work", False), "TMP/Work/a.csv")

    def test_a_path_with_the_separator_of_windows_gets_forward_slashes(self) -> None:
        self.assertEqual(relative_path("D:\\Work\\a\\b.csv", "d:/work", True, "\\"), "a/b.csv")
        self.assertEqual(relative_path("C:\\else\\b.csv", "D:\\work", True, "\\"), "C:/else/b.csv")

    def test_a_backslash_in_a_name_stays_where_it_is_no_separator(self) -> None:
        self.assertEqual(relative_path("/work/a\\b.csv", "/work", False, "/"), "a\\b.csv")


if __name__ == "__main__":
    unittest.main()

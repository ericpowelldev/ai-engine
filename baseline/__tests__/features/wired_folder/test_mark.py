"""Tests of the mark on a wired file."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest

from baseline.features.wired_folder.mark import add_mark, has_mark, mark_text

# CORE - MARK TESTS ---------------------------------------------------------------- #


class MarkTest(unittest.TestCase):
    def test_hash_formats_get_a_hash_comment_on_the_first_line(self) -> None:
        for name in ("a.py", "a.sh", "a.toml", "a.yaml", "a.yml"):
            text = add_mark(name, "body\n", "m", "c")
            self.assertTrue(text.startswith("# "), name)
            self.assertTrue(text.endswith("body\n"), name)

    def test_markdown_with_frontmatter_gets_a_hash_comment_right_after_it_opens(self) -> None:
        for content in ("---\nk: v\n---\n# Title\n", "---\n---\n# Title\n"):
            with self.subTest(content=content):
                lines = add_mark("a.md", content, "m", "c").splitlines()
                self.assertEqual(lines[1], mark_text("a.md", "m", "c", in_frontmatter=True))
                self.assertTrue(lines[1].startswith("# "))
                self.assertEqual([lines[0], *lines[2:]], content.splitlines())

    def test_markdown_without_a_closed_frontmatter_gets_an_html_comment_first(self) -> None:
        for content in ("# Title\n", "---\nk: v\n"):
            with self.subTest(content=content):
                lines = add_mark("a.md", content, "m", "c").splitlines()
                self.assertTrue(lines[0].startswith("<!--") and lines[0].endswith("-->"))
                self.assertEqual(lines[1:], content.splitlines())

    def test_a_shebang_stays_first(self) -> None:
        lines = add_mark("start.sh", "#!/bin/bash\necho\n", "m", "c").splitlines()
        self.assertEqual(lines[0], "#!/bin/bash")
        self.assertTrue(lines[1].startswith("# "))

    def test_the_mark_names_its_source(self) -> None:
        text = mark_text("a.py", "my-module", "my_connector")
        self.assertIn("my-module", text)
        self.assertIn("my_connector", text)

    def test_a_text_carries_the_mark_only_when_a_line_holds_it(self) -> None:
        for name, content in (("a.py", "body\n"), ("a.md", "body\n"), ("a.md", "---\nk: v\n---\n")):
            self.assertTrue(has_mark(add_mark(name, content, "m", "c")), name)
        self.assertFalse(has_mark("body\n# my own comment\n"))

    def test_a_format_without_comments_is_unchanged(self) -> None:
        self.assertEqual(add_mark("a.json", "{}", "m", "c"), "{}")

    def test_a_missing_final_newline_is_handled(self) -> None:
        self.assertEqual(add_mark("a.md", "", "m", "c").count("\n"), 1)
        self.assertEqual(add_mark("a.sh", "#!/bin/sh", "m", "c").splitlines()[0], "#!/bin/sh")


if __name__ == "__main__":
    unittest.main()

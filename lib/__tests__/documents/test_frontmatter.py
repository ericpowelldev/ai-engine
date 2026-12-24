"""Tests of reading the frontmatter of a document, with its `- item` lists."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest

from lib.documents.frontmatter import split_document

# CORE - FRONTMATTER TESTS ---------------------------------------------------------------- #


class SplitDocumentTest(unittest.TestCase):
    def test_a_document_without_frontmatter_has_no_group_and_keeps_its_text(self) -> None:
        self.assertEqual(split_document("just text\n"), (None, "just text\n", None))
        self.assertEqual(split_document(""), (None, "", None))

    def test_keys_and_the_body_are_split(self) -> None:
        group, body, problem = split_document("---\na: one\nb: two words\n---\n\nBody here\n")
        self.assertEqual(group, {"a": "one", "b": "two words"})
        self.assertEqual(body, "Body here")
        self.assertIsNone(problem)

    def test_a_leading_byte_order_mark_is_ignored(self) -> None:
        group, _, problem = split_document("\ufeff---\na: 1\n---\n")
        self.assertEqual(group, {"a": "1"})
        self.assertIsNone(problem)

    def test_quoted_texts_lists_and_empty_values(self) -> None:
        text = "---\nq: \"a: \\\"b\\\"\"\ns: 'single'\nl: [\"x\", \"y\"]\nempty:\n---\n"
        group, _, problem = split_document(text)
        self.assertIsNone(problem)
        self.assertEqual(group, {"q": 'a: "b"', "s": "single", "l": ["x", "y"], "empty": ""})

    def test_an_unquoted_true_or_false_is_a_boolean_and_a_quoted_one_stays_text(self) -> None:
        group, _, problem = split_document("---\na: true\nb: false\nc: \"true\"\nd: 'false'\nl:\n  - true\n---\n")
        self.assertIsNone(problem)
        self.assertEqual(group, {"a": True, "b": False, "c": "true", "d": "false", "l": [True]})

    def test_a_nested_group_is_read_by_indent(self) -> None:
        group, _, problem = split_document("---\nouter:\n  inner: 1\n  deeper:\n    leaf: 2\nafter: 3\n---\n")
        self.assertIsNone(problem)
        self.assertEqual(group, {"outer": {"inner": "1", "deeper": {"leaf": "2"}}, "after": "3"})

    def test_blank_lines_inside_the_frontmatter_are_skipped(self) -> None:
        group, _, problem = split_document("---\na: 1\n\nb: 2\n---\n")
        self.assertIsNone(problem)
        self.assertEqual(group, {"a": "1", "b": "2"})

    def test_a_comment_line_is_skipped_at_any_depth_and_a_hash_in_a_value_stays(self) -> None:
        group, _, problem = split_document("---\n# first\na: one # two\nouter:\n# under a key\n  l:\n    # before an item\n    - '#x'\n # between\n    - y\n  inner: #3\n---\n")
        self.assertIsNone(problem)
        self.assertEqual(group, {"a": "one # two", "outer": {"l": ["#x", "y"], "inner": "#3"}})

    def test_a_comment_line_still_counts_in_the_line_number_of_a_problem(self) -> None:
        _, _, problem = split_document("---\n# comment\nno colon here\n---\n")
        self.assertIn("line 3", problem)

    def test_an_unclosed_frontmatter_is_a_problem(self) -> None:
        group, body, problem = split_document("---\na: 1\n")
        self.assertIsNone(group)
        self.assertEqual(body, "---\na: 1\n")
        self.assertIn("not closed", problem)

    def test_wrong_lines_are_problems_with_their_line_number(self) -> None:
        cases = {
            "---\nno colon here\n---\n": "line 2",
            "---\na: 1\na: 2\n---\n": "repeated",
            "---\n\ta: 1\n---\n": "spaces",
            "---\na: 1\n    b: 2\n---\n": "indent",
            "---\na:\n   b: 2\n---\n": "indent",
            '---\na: "open\n---\n': "quoted",
            "---\na: [1, 2\n---\n": "list",
            "---\na: [1]\n b: 2\n---\n": "indent",
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                group, _, problem = split_document(text)
                self.assertIsNone(group)
                self.assertIn(expected, problem)

    def test_a_quoted_text_that_is_not_a_text_is_a_problem(self) -> None:
        group, _, problem = split_document('---\na: "x" y\n---\n')
        self.assertIsNone(group)
        self.assertIsNotNone(problem)


class FrontmatterListTest(unittest.TestCase):
    def test_a_list_one_level_deeper_than_its_key_is_read(self) -> None:
        group, _, problem = split_document("---\nfiletypes:\n  - tests/**/*.md\n  - \"a: b\"\nafter: 1\n---\nBody\n")
        self.assertIsNone(problem)
        self.assertEqual(group, {"filetypes": ["tests/**/*.md", "a: b"], "after": "1"})

    def test_a_list_at_its_key_s_own_indent_is_read(self) -> None:
        group, _, problem = split_document("---\nnames:\n- one\n- two\nafter: 1\n---\n")
        self.assertIsNone(problem)
        self.assertEqual(group, {"names": ["one", "two"], "after": "1"})

    def test_a_list_inside_a_nested_group_is_read(self) -> None:
        group, _, problem = split_document("---\nwiring:\n  zed:\n    tools:\n      - read\n  roles:\n  - main\n---\n")
        self.assertIsNone(problem)
        self.assertEqual(group, {"wiring": {"zed": {"tools": ["read"]}, "roles": ["main"]}})

    def test_an_item_is_read_as_a_value_and_its_colon_stays_text(self) -> None:
        group, _, problem = split_document("---\nl:\n  - 'quoted'\n  - [1, 2]\n  - key: value\n---\n")
        self.assertIsNone(problem)
        self.assertEqual(group, {"l": ["quoted", [1, 2], "key: value"]})

    def test_wrong_list_lines_are_problems_with_their_line_number(self) -> None:
        cases = {
            "---\n- stray\n---\n": "line 2: a list item must follow a key",
            "---\na: 1\n- stray\n---\n": "line 3: a list item must follow a key",
            "---\nl:\n  -\n---\n": "line 3: a list item has no value",
            "---\nl:\n  - one\n    two\n---\n": "line 4: a list item holds one value",
            "---\nl:\n  - \"open\n---\n": "line 3: a quoted text",
            "---\nl:\n    - too deep\n---\n": "indent",
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                group, _, problem = split_document(text)
                self.assertIsNone(group)
                self.assertIn(expected, problem)


if __name__ == "__main__":
    unittest.main()

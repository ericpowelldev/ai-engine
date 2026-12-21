"""Tests of reading the frontmatter of a document."""

# IMPORTS ---------------------------------------------------------------- #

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

    def test_a_nested_group_is_read_by_indent(self) -> None:
        group, _, problem = split_document("---\nouter:\n  inner: 1\n  deeper:\n    leaf: 2\nafter: 3\n---\n")
        self.assertIsNone(problem)
        self.assertEqual(group, {"outer": {"inner": "1", "deeper": {"leaf": "2"}}, "after": "3"})

    def test_blank_lines_inside_the_frontmatter_are_skipped(self) -> None:
        group, _, problem = split_document("---\na: 1\n\nb: 2\n---\n")
        self.assertIsNone(problem)
        self.assertEqual(group, {"a": "1", "b": "2"})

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


if __name__ == "__main__":
    unittest.main()

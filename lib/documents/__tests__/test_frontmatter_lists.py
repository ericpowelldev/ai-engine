"""Tests of reading `- item` lists in the frontmatter of a document."""

# IMPORTS ---------------------------------------------------------------- #

import unittest

from lib.documents.frontmatter import split_document

# CORE - FRONTMATTER LISTS TESTS ---------------------------------------------------------------- #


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

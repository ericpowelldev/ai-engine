"""Tests of the product words form: the reading of a file and the pattern of each word."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from lib.forms.product_words import PRODUCT_WORDS_FILE, WORDS_KEY, product_word_patterns, read_product_words

# HELPERS ---------------------------------------------------------------- #


def read_text_of(text: str) -> list:
    """Write a text as the product words file of a temporary folder and read it."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / PRODUCT_WORDS_FILE
        path.write_text(text, encoding="utf-8")
        return read_product_words(path)


# CORE - PRODUCT WORDS TESTS ---------------------------------------------------------------- #


class ProductWordsTest(unittest.TestCase):
    def test_a_file_in_its_form_gives_its_words(self) -> None:
        self.assertEqual(read_text_of(json.dumps({WORDS_KEY: ["gadget", "side car"]})), ["gadget", "side car"])

    def test_a_missing_file_or_one_out_of_its_form_gives_no_words(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(read_product_words(Path(folder) / PRODUCT_WORDS_FILE), [])
        for text in ("not json", "[]", json.dumps({WORDS_KEY: "gadget"}), json.dumps({WORDS_KEY: ["gadget", 3]}), json.dumps({WORDS_KEY: ["gadget", " "]}), json.dumps({"other": []})):
            self.assertEqual(read_text_of(text), [])

    def test_a_pattern_matches_a_whole_word_in_any_case_with_an_optional_plural(self) -> None:
        pattern = product_word_patterns(["gadget"])["gadget"]
        for line in ("A gadget.", "Each GADGETS works", "(Gadget)"):
            self.assertTrue(pattern.search(line), line)
        for line in ("gadgetry", "widgadget", "gadget_files"):
            self.assertFalse(pattern.search(line), line)

    def test_a_space_or_a_hyphen_inside_a_word_matches_either(self) -> None:
        pattern = product_word_patterns(["side car"])["side car"]
        for line in ("the side car", "the side-car", "Side-Cars"):
            self.assertTrue(pattern.search(line), line)
        self.assertFalse(pattern.search("sidecar"))

    def test_a_word_with_a_dot_matches_the_dot_only(self) -> None:
        pattern = product_word_patterns(["a.json"])["a.json"]
        self.assertTrue(pattern.search("the a.json file"))
        self.assertFalse(pattern.search("the aXjson file"))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()

"""Tests of the product words form: the reading of a file and the pattern of each word and each name."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from lib.forms.product_words import NAMES_KEY, PRODUCT_WORDS_FILE, WORDS_KEY, product_name_patterns, product_word_patterns, product_words_problem, read_product_names, read_product_words

# HELPERS ---------------------------------------------------------------- #


def read_text_of(text: str, read=read_product_words) -> list:
    """Write a text as the product words file of a temporary folder and read one of its lists."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / PRODUCT_WORDS_FILE
        path.write_text(text, encoding="utf-8")
        return read(path)


# CORE - PRODUCT WORDS TESTS ---------------------------------------------------------------- #


class ProductWordsTest(unittest.TestCase):
    def test_a_file_in_its_form_gives_its_words(self) -> None:
        self.assertEqual(read_text_of(json.dumps({WORDS_KEY: ["gadget", "side car"]})), ["gadget", "side car"])

    def test_a_missing_file_or_one_out_of_its_form_gives_no_words(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(read_product_words(Path(folder) / PRODUCT_WORDS_FILE), [])
        for text in ("not json", "[]", json.dumps({WORDS_KEY: "gadget"}), json.dumps({WORDS_KEY: ["gadget", 3]}), json.dumps({WORDS_KEY: ["gadget", " "]}), json.dumps({"other": []})):
            self.assertEqual(read_text_of(text), [])

    def test_the_names_are_read_apart_from_the_words(self) -> None:
        text = json.dumps({WORDS_KEY: ["gadget"], NAMES_KEY: ["TurnGadget"]})
        self.assertEqual(read_text_of(text), ["gadget"])
        self.assertEqual(read_text_of(text, read_product_names), ["TurnGadget"])
        for wrong in ({WORDS_KEY: ["gadget"]}, {WORDS_KEY: ["gadget"], NAMES_KEY: ["TurnGadget", 3]}):
            self.assertEqual(read_text_of(json.dumps(wrong), read_product_names), [])
            self.assertEqual(read_text_of(json.dumps(wrong)), ["gadget"])

    def test_a_file_out_of_its_form_has_a_problem_and_a_missing_or_usable_one_has_none(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            self.assertIsNone(product_words_problem(Path(folder) / PRODUCT_WORDS_FILE))
        for text in (json.dumps({WORDS_KEY: ["gadget"]}), json.dumps({WORDS_KEY: [], NAMES_KEY: ["TurnGadget"]})):
            self.assertIsNone(read_text_of(text, product_words_problem), text)
        for text in ("not json", "[]", json.dumps({WORDS_KEY: "gadget"}), json.dumps({NAMES_KEY: ["TurnGadget", 3]}), json.dumps({"word": []})):
            self.assertTrue(read_text_of(text, product_words_problem), text)

    def test_a_name_matches_whole_and_in_its_own_case_only(self) -> None:
        pattern = product_name_patterns(["TurnGadget"])["TurnGadget"]
        for line in ("the TurnGadget tool", "`TurnGadget`s", "TurnGadget(left)"):
            self.assertTrue(pattern.search(line), line)
        for line in ("turngadget", "TurnGadgets", "PreTurnGadget", "TurnGadget_now", "turn gadget"):
            self.assertFalse(pattern.search(line), line)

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

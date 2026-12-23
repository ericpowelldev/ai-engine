"""Tests of the product words of Claude: the file is in the form that the audits read, and lists each word and each name once."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import unittest

from lib.forms.product_words import NAMES_KEY, PRODUCT_WORDS_FILE, WORDS_KEY, read_product_names, read_product_words

from .....wiring_test_kit import BRAND, MODULE_FOLDER

# CONSTANTS ---------------------------------------------------------------- #

WORDS_FILE = MODULE_FOLDER / "features" / "launching" / "wiring" / BRAND / PRODUCT_WORDS_FILE

# CORE - PRODUCT WORDS TESTS ---------------------------------------------------------------- #


class ProductWordsTest(unittest.TestCase):
    def test_each_list_of_the_file_is_read_whole_and_holds_no_repeat(self) -> None:
        document = json.loads(WORDS_FILE.read_text(encoding="utf-8"))
        for key, read in ((WORDS_KEY, read_product_words), (NAMES_KEY, read_product_names)):
            with self.subTest(list=key):
                listed = read(WORDS_FILE)
                self.assertTrue(listed)
                self.assertEqual(listed, document[key])
                self.assertEqual(len(listed), len({text.lower() for text in listed}))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()

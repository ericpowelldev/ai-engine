"""Tests of the check of an item's `metadata`."""

# IMPORTS ---------------------------------------------------------------- #

import unittest

from lib.documents.metadata import METADATA_FIELD, METADATA_TEXTS, metadata_problem

# CONSTANTS ---------------------------------------------------------------- #

DATES = {"date_created": "2026-01-02", "date_modified": "2026-01-02"}

# CORE - TESTS ---------------------------------------------------------------- #


class MetadataTest(unittest.TestCase):
    def test_no_metadata_and_valid_metadata_are_no_problem(self) -> None:
        for holder in ({}, {METADATA_FIELD: DATES}, {METADATA_FIELD: {**DATES, **dict.fromkeys(METADATA_TEXTS, "Text.")}}):
            with self.subTest(holder=holder):
                self.assertIsNone(metadata_problem(holder))

    def test_each_wrong_form_is_a_problem(self) -> None:
        cases = ([], "text", {}, {"date_created": "2026-01-02"}, {**DATES, "date_modified": "2026-01-01"}, {**DATES, "date_created": "20260102"}, {**DATES, "background": ""}, {**DATES, "enforced_by": 3}, {**DATES, "origin": "x"})
        for metadata in cases:
            with self.subTest(metadata=metadata):
                self.assertIn("metadata", metadata_problem({METADATA_FIELD: metadata}))


if __name__ == "__main__":
    unittest.main()

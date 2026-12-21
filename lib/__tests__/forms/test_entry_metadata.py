"""Tests of the entry metadata form."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest

from lib.forms.entry_metadata import build_entry_metadata, entry_metadata_problem

# CORE - ENTRY METADATA TESTS ---------------------------------------------------------------- #


class EntryMetadataTest(unittest.TestCase):
    def test_metadata_must_be_an_object_beside_three_texts(self) -> None:
        self.assertIsNone(entry_metadata_problem(build_entry_metadata("activities", "short", "rule", {"impact": 3})))
        self.assertIsNotNone(entry_metadata_problem({"content_type": "a", "name": "n", "kind": "rule", "metadata": []}))
        self.assertIsNotNone(entry_metadata_problem({"content_type": "a", "name": "n", "metadata": {}}))

    def test_the_built_metadata_is_a_copy(self) -> None:
        metadata = {"impact": 3}
        built = build_entry_metadata("activities", "short", "rule", metadata)
        metadata["impact"] = 9
        self.assertEqual(built["metadata"], {"impact": 3})


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()

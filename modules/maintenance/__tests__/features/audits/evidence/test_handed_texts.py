"""Tests of the search for the texts that code hands to an agent."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file

TESTS_FOLDER = Path(__file__).resolve().parent
EVIDENCE_FOLDER = TESTS_FOLDER.parents[3] / "features" / "audits" / "evidence"

index_case = import_module_file(TESTS_FOLDER / "index_case.py")
handed_texts = import_module_file(EVIDENCE_FOLDER / "handed_texts.py")

# CONSTANTS ---------------------------------------------------------------- #

TEXTS_CODE = """
class Texts:
    @property
    def label(self):
        try:
            return " ".join([*self.parts, "Label every jar."])
        except ValueError:
            return "the label is broken"

    @property
    def unused(self):
        return "Nobody hands this."
"""
WIRING_CODE = """
def write_label(context):
    context.writer.write("label.md", context.texts.label.strip())
"""

# CORE - TESTS ---------------------------------------------------------------- #


class HandedTextsTest(unittest.TestCase):
    def test_a_text_of_a_property_that_the_wiring_writes_is_found_without_the_text_of_its_error(self) -> None:
        index = index_case.index_of(self, {"texts.py": TEXTS_CODE, "wiring.py": WIRING_CODE})
        found = handed_texts.handed_text_units(index, lambda unit: False, lambda unit: unit.file.label == "wiring.py")
        self.assertEqual({unit.name: [node.value for node in nodes] for unit, nodes in found.items()}, {"Texts.label": ["Label every jar."]})


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()

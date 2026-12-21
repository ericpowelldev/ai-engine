"""Tests of measured parts: a write that states several loads, each with its content-type, its part, its module, and its text or size."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path

from baseline.wired_folder.writer import PART_ALWAYS_ON, PART_BODY, PART_DESCRIPTION, Load, Writer

# CORE - TESTS ---------------------------------------------------------------- #


class MeasuredPartsTest(unittest.TestCase):
    def setUp(self) -> None:
        self._temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary.cleanup)
        self.folder = Path(self._temporary.name) / "wired"
        self.folder.mkdir()
        self.writer = Writer(self.folder)
        self.bound = self.writer.for_connector("writing-module", "conn")

    def test_a_description_and_a_body_are_measured_apart_by_their_texts(self) -> None:
        description, body = "Close the till.", "Count the till and report the difference."
        self.bound.write("close-till.md", f"{description}\n\n{body}\n", [Load("procedures", PART_DESCRIPTION, "shop", description), Load("procedures", PART_BODY, "shop", body)])
        loads = self.writer.measured_loads()
        self.assertEqual([(load.part, load.size) for load in loads], [(PART_DESCRIPTION, len(description)), (PART_BODY, len(body))])
        self.assertEqual({(load.path, load.module, load.content_type) for load in loads}, {("close-till.md", "shop", "procedures")})

    def test_each_always_on_piece_counts_to_the_module_that_handed_it(self) -> None:
        pieces = [Load("rules", PART_ALWAYS_ON, "first", "one rule"), Load("glossary", PART_ALWAYS_ON, "second", size=7)]
        self.bound.write("ALWAYS.txt", "one rule\nseven c\n", pieces)
        loads = self.writer.measured_loads()
        self.assertEqual([(load.module, load.content_type, load.size) for load in loads], [("first", "rules", len("one rule")), ("second", "glossary", 7)])

    def test_a_load_carries_the_name_of_the_item_it_measures_or_none(self) -> None:
        self.bound.write("a.md", "ab", [Load("procedures", PART_BODY, text="a", name="close-till"), Load("procedures", PART_DESCRIPTION, size=1)])
        self.assertEqual([load.name for load in self.writer.measured_loads()], ["close-till", ""])

    def test_a_load_without_a_module_counts_to_the_writing_module(self) -> None:
        self.bound.write("a.md", "ab", [Load("notes", PART_BODY, text="a"), Load("notes", PART_DESCRIPTION, size=1)])
        self.assertEqual({load.module for load in self.writer.measured_loads()}, {"writing-module"})

    def test_a_single_load_without_text_or_size_measures_the_whole_written_text(self) -> None:
        self.bound.write("a.md", "hello\n", Load("notes", PART_BODY, "shop"))
        self.bound.write("b.md", "hello\n", [Load("notes", PART_BODY)])
        texts = self.writer.kept_texts()
        self.assertEqual([load.size for load in self.writer.measured_loads()], [len(texts["a.md"]), len(texts["b.md"])])
        self.assertEqual(self.writer.measured_loads()[0].module, "shop")

    def test_the_entries_follow_the_path_order_then_the_stated_order(self) -> None:
        self.bound.write("b.md", "x", [Load("notes", PART_BODY, size=1), Load("notes", PART_DESCRIPTION, size=2)])
        self.bound.write("a.md", "y", [Load("notes", PART_DESCRIPTION, size=3), Load("notes", PART_BODY, size=4)])
        self.assertEqual([(load.path, load.size) for load in self.writer.measured_loads()], [("a.md", 3), ("a.md", 4), ("b.md", 1), ("b.md", 2)])

    def test_an_empty_list_of_loads_is_no_load(self) -> None:
        self.bound.write("a.md", "x", [])
        self.assertEqual(self.writer.measured_loads(), [])

    def test_a_later_write_replaces_every_load_of_its_path(self) -> None:
        self.bound.write("a.md", "x", [Load("notes", PART_BODY, size=1), Load("notes", PART_DESCRIPTION, size=1)])
        self.bound.write("a.md", "y", Load("notes", PART_BODY, size=5))
        self.assertEqual([load.size for load in self.writer.measured_loads()], [5])

    def test_a_wrong_load_is_refused_and_nothing_is_kept(self) -> None:
        cases = {
            "a part that is no part": [Load("notes", "other", size=1)],
            "both a text and a size": Load("notes", PART_BODY, text="a", size=1),
            "a negative size": Load("notes", PART_BODY, size=-1),
            "a size that is no number": Load("notes", PART_BODY, size="3"),
            "a size that is true or false": Load("notes", PART_BODY, size=True),
            "an item that is no load": [Load("notes", PART_BODY, size=1), ("notes", PART_BODY)],
            "several loads where one measures the whole text": [Load("notes", PART_BODY, size=1), Load("notes", PART_DESCRIPTION)],
        }
        for label, loads in cases.items():
            with self.subTest(label):
                with self.assertRaises(ValueError):
                    self.bound.write("a.md", "x", loads)
                self.assertEqual(self.writer.kept_texts(), {})


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()

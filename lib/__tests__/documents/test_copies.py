"""Tests of the written copies of background documents and of the pointers to them."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from types import SimpleNamespace

from lib.documents.copies import copies_of, point_to_copies

# CONSTANTS ---------------------------------------------------------------- #

FOLDER = "/shop/content/flows/order"
SKILL = {"documents": {"notes": "Notes of the skill."}}
ENTRY = SimpleNamespace(name="order", module="shop-1", folder=FOLDER, fields={"documents": {"notes": "Notes.", "start": "Start."}, "skills": {"take": SKILL}})
COPIES = "/wired/documents/shop-1/flows/order"

# HELPERS ---------------------------------------------------------------- #


def pointed(text: str, folder) -> str:
    """Point a text of an item's folder to the copies."""
    return point_to_copies(text, folder, [ENTRY], "flows", "/wired")


# CORE - TESTS ---------------------------------------------------------------- #


class CopiesTest(unittest.TestCase):
    def test_each_document_of_an_item_and_of_its_skills_has_its_own_copy(self) -> None:
        self.assertEqual(
            [(copy.source, copy.path, copy.text) for copy in copies_of(ENTRY, "flows")],
            [
                (f"{FOLDER}/notes.md", "documents/shop-1/flows/order/notes.md", "Notes."),
                (f"{FOLDER}/start.md", "documents/shop-1/flows/order/start.md", "Start."),
                (f"{FOLDER}/skills/take/notes.md", "documents/shop-1/flows/order/skills/take/notes.md", "Notes of the skill."),
            ],
        )

    def test_a_name_leads_to_the_document_of_the_text_s_own_skill_before_the_one_of_the_item(self) -> None:
        self.assertEqual(pointed("`notes.md` `start.md`", FOLDER), f"`{COPIES}/notes.md` `{COPIES}/start.md`")
        self.assertEqual(pointed("`notes.md` `start.md`", f"{FOLDER}/skills/take"), f"`{COPIES}/skills/take/notes.md` `{COPIES}/start.md`")
        self.assertEqual(pointed("[slip](skills/take/notes.md#top)", FOLDER), f"[slip]({COPIES}/skills/take/notes.md#top)")

    def test_a_text_of_no_item_or_of_another_keeps_a_name_but_never_the_path_of_a_source(self) -> None:
        for folder in (None, "/shop/content/flows/order-two"):
            self.assertEqual(pointed(f"`notes.md` {FOLDER}/notes.md", folder), f"`notes.md` {COPIES}/notes.md")


if __name__ == "__main__":
    unittest.main()

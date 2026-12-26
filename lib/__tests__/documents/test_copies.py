"""Tests of the written copies of background documents and of the pointers to them."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import unittest
from types import SimpleNamespace

from lib.documents.copies import copies_of, point_to_copies, shared_copies_of, write_copies

# CONSTANTS ---------------------------------------------------------------- #

FOLDER = "/shop/content/flows/order"
SKILL = {"documents": {"notes": "Notes of the skill."}}
ENTRY = SimpleNamespace(name="order", module="shop-1", folder=FOLDER, fields={"documents": {"notes": "Notes.", "start": "Start."}, "skills": {"take": SKILL}})
PLACES = SimpleNamespace(wired_documents_folder=lambda module_key: f"engine/documents/{module_key.removesuffix('-1')}")
COPIES = os.path.join("/wired", "engine/documents/shop/flows/order")

# HELPERS ---------------------------------------------------------------- #


def pointed(text: str, folder) -> str:
    """Point a text of an item's folder to the copies."""
    context = SimpleNamespace(content={"flows": (ENTRY,)}, places=PLACES, wired_folder="/wired")
    return point_to_copies(text, folder, context, "flows")


# CORE - TESTS ---------------------------------------------------------------- #


class CopiesTest(unittest.TestCase):
    def test_each_document_of_an_item_and_of_its_skills_has_its_own_copy(self) -> None:
        self.assertEqual(
            [(copy.source, copy.path, copy.text) for copy in copies_of(ENTRY, "flows", PLACES)],
            [
                (os.path.join(FOLDER, "notes.md"), "engine/documents/shop/flows/order/notes.md", "Notes."),
                (os.path.join(FOLDER, "start.md"), "engine/documents/shop/flows/order/start.md", "Start."),
                (os.path.join(FOLDER, "skills", "take", "notes.md"), "engine/documents/shop/flows/order/skills/take/notes.md", "Notes of the skill."),
            ],
        )

    def test_each_copy_has_what_was_added_to_its_text_by_the_name_of_the_text(self) -> None:
        added = {"order--start": 5, "order--take--notes": 7, "~shared--till": 9}
        self.assertEqual([copy.added_chars for copy in copies_of(ENTRY, "flows", PLACES, added)], [0, 5, 7])
        shared = SimpleNamespace(name="order", module="shop-1", folder=FOLDER, fields={"documents": {}, "shared_documents": {"till": "Till.", "unused": "Unused."}})
        self.assertEqual([copy.added_chars for copy in shared_copies_of(shared, "flows", PLACES, added)], [9, 0])
        self.assertEqual([copy.added_chars for copy in copies_of(ENTRY, "flows", PLACES)], [0, 0, 0])

    def test_a_name_leads_to_the_document_of_the_text_s_own_skill_before_the_one_of_the_item(self) -> None:
        self.assertEqual(pointed("`notes.md` `start.md`", FOLDER), f"`{COPIES}/notes.md` `{COPIES}/start.md`")
        self.assertEqual(pointed("`notes.md` `start.md`", os.path.join(FOLDER, "skills", "take")), f"`{COPIES}/skills/take/notes.md` `{COPIES}/start.md`")
        self.assertEqual(pointed("[slip](skills/take/notes.md#top)", FOLDER), f"[slip]({COPIES}/skills/take/notes.md#top)")

    def test_a_text_of_no_item_or_of_another_keeps_a_name_but_never_the_path_of_a_source(self) -> None:
        for folder in (None, "/shop/content/flows/order-two"):
            self.assertEqual(pointed(f"`notes.md` {FOLDER}/notes.md", folder), f"`notes.md` {COPIES}/notes.md")


class WriteCopiesTest(unittest.TestCase):
    def test_each_written_copy_is_one_load_and_a_shared_document_in_use_is_written_once(self) -> None:
        written = []
        entries = [
            SimpleNamespace(name=name, module="shop-1", folder=f"/shop/content/flows/{name}", fields={"documents": {"notes": f"Notes of {name}."}, "shared_documents": {"till": "Till.", "unused": "Unused."}})
            for name in ("order", "refund")
        ]
        till = os.path.join("/wired", "engine/documents/shop/flows/~shared/till.md")
        texts = SimpleNamespace(always_on=f"Read {till}.", skills={}, content={"flows": entries}, added_chars={"refund--notes": 5, "~shared--till": 9})
        context = SimpleNamespace(texts=texts, places=PLACES, writer=SimpleNamespace(wired_folder="/wired", write=lambda *stated: written.append(stated)))
        write_copies(context, "flows", lambda entry, copy: (entry.module, copy.text, copy.added_chars))
        folder = "engine/documents/shop/flows"
        expected = [
            (f"{folder}/order/notes.md", "Notes of order.\n", ("shop-1", "Notes of order.", 0)),
            (f"{folder}/refund/notes.md", "Notes of refund.\n", ("shop-1", "Notes of refund.", 5)),
            (f"{folder}/~shared/till.md", "Till.\n", ("shop-1", "Till.", 9)),
        ]
        self.assertEqual(sorted(written), expected)


if __name__ == "__main__":
    unittest.main()

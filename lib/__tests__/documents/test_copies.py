"""Tests of the written copies of background documents and of the pointers to them."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from baseline.features.wired_folder.places import places_of
from baseline.features.wired_folder.writer import PART_BODY, Load, Writer
from lib.documents.copies import copies_of, point_to_copies, write_copies

# CONSTANTS ---------------------------------------------------------------- #

FOLDER = "/shop/content/flows/order"
SKILL = {"documents": {"notes": "Notes of the skill."}}
ENTRY = SimpleNamespace(name="order", module="shop-1", folder=FOLDER, fields={"documents": {"notes": "Notes.", "start": "Start."}, "skills": {"take": SKILL}})
PLACES = places_of("/profile", "/engine", {"shop-1": "/shop"})
COPIES = "/wired/engine/documents/shop/flows/order"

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
                (f"{FOLDER}/notes.md", "engine/documents/shop/flows/order/notes.md", "Notes."),
                (f"{FOLDER}/start.md", "engine/documents/shop/flows/order/start.md", "Start."),
                (f"{FOLDER}/skills/take/notes.md", "engine/documents/shop/flows/order/skills/take/notes.md", "Notes of the skill."),
            ],
        )

    def test_a_name_leads_to_the_document_of_the_text_s_own_skill_before_the_one_of_the_item(self) -> None:
        self.assertEqual(pointed("`notes.md` `start.md`", FOLDER), f"`{COPIES}/notes.md` `{COPIES}/start.md`")
        self.assertEqual(pointed("`notes.md` `start.md`", f"{FOLDER}/skills/take"), f"`{COPIES}/skills/take/notes.md` `{COPIES}/start.md`")
        self.assertEqual(pointed("[slip](skills/take/notes.md#top)", FOLDER), f"[slip]({COPIES}/skills/take/notes.md#top)")

    def test_a_text_of_no_item_or_of_another_keeps_a_name_but_never_the_path_of_a_source(self) -> None:
        for folder in (None, "/shop/content/flows/order-two"):
            self.assertEqual(pointed(f"`notes.md` {FOLDER}/notes.md", folder), f"`notes.md` {COPIES}/notes.md")


class WriteCopiesTest(unittest.TestCase):
    def test_each_written_copy_is_one_load_and_a_shared_document_in_use_is_written_once(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        writer = Writer(Path(temporary.name))
        entries = [
            SimpleNamespace(name=name, module="shop-1", folder=f"/shop/content/flows/{name}", fields={"documents": {"notes": f"Notes of {name}."}, "shared_documents": {"till": "Till.", "unused": "Unused."}})
            for name in ("order", "refund")
        ]
        till = os.path.join(str(writer.wired_folder), "engine/documents/shop/flows/~shared/till.md")
        texts = SimpleNamespace(always_on=f"Read {till}.", skills={}, content={"flows": entries})
        context = SimpleNamespace(texts=texts, places=PLACES, writer=writer.for_connector("shop-1", "copies"))
        write_copies(context, "flows", lambda entry, copy: Load("flows", PART_BODY, entry.module, text=copy.text))
        measured = [(load.path.rsplit("flows/", 1)[1], load.size) for load in writer.measured_loads()]
        self.assertEqual(sorted(measured), [("order/notes.md", len("Notes of order.")), ("refund/notes.md", len("Notes of refund.")), ("~shared/till.md", len("Till."))])


if __name__ == "__main__":
    unittest.main()

"""Tests of the evidence that comes from documents and from the places of files: the groups by folder, the sections with the code they name, and the outlines."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file

EVIDENCE_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "evidence"

code_units = import_module_file(EVIDENCE_FOLDER / "code_units.py")
document_searches = import_module_file(EVIDENCE_FOLDER / "document_searches.py")

# CONSTANTS ---------------------------------------------------------------- #

BOIL_CODE = '"""Boil jam."""\n\nMOST_MINUTES = 5\n\n\ndef boil_jam(pot, minutes):\n    """Boil the jam in a copper pot."""\n    return pot\n\n\ndef unrelated(pot):\n    return pot\n'
STIR_CODE = '"""Stir."""\n\nfrom kitchen.boil import boil_jam\n\n\ndef boil_the_jam(pot):\n    """Boil the jam in a copper pot."""\n    return boil_jam(pot, 1)\n'
GUIDE = "# Guide\n\nHow to cook.\n\n## Boiling\n\n`boil_jam` of `kitchen/boil.py` boils at most `MOST_MINUTES`.\n\n## Serving\n\nPut it on bread, with a `spoon`.\n\n## Commands\n\nRun `{{SCRIPT:stir}}` first.\n"
README = "# Kitchen\n\nRead the guide in `docs/guide.md` first.\n"
# Enough characters that each made-up function is shown whole.
WHOLE_CHARS = len(BOIL_CODE) + len(STIR_CODE)

# CORE - TESTS ---------------------------------------------------------------- #


class DocumentSearchesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.temporary = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temporary.name).resolve()
        files = {"kitchen/boil.py": BOIL_CODE, "kitchen/stir.py": STIR_CODE, "docs/guide.md": GUIDE, "README.md": README}
        for name, text in files.items():
            (cls.root / name).parent.mkdir(exist_ok=True)
            (cls.root / name).write_text(text, encoding="utf-8")
        cls.index = code_units.CodeIndex({cls.root / name: name for name in files if name.endswith(".py")}, [cls.root])
        cls.guide, cls.readme = (document_searches.Document(cls.root / name, name, files[name]) for name in ("docs/guide.md", "README.md"))

    @classmethod
    def tearDownClass(cls) -> None:
        cls.temporary.cleanup()

    def test_documents_stay_one_group_until_they_are_over_the_limit(self) -> None:
        documents = [document_searches.Document(self.root / name, name, "# Jam\n\nIt is red. It is sweet.\n") for name in ("a.md", "docs/b.md", "lib/c.md", "shelf/d.md")]
        size = sum(len(document.text) for document in documents)
        self.assertEqual([len(group) for group in document_searches.document_groups(documents, size)], [4])
        main, others = document_searches.document_groups(documents, size - 1)
        self.assertEqual([place.path for place in main], ["a.md", "docs/b.md"])
        self.assertEqual([place.path for place in others], ["lib/c.md", "shelf/d.md", "a.md", "docs/b.md"])
        self.assertEqual([("It is red" in place.text, "It is sweet" in place.text) for place in others], [(True, True), (True, True), (True, False), (True, False)])
        self.assertEqual(document_searches.document_groups([], size), [])

    def test_the_sections_hold_every_line_once(self) -> None:
        sections = document_searches.sections_of(self.guide)
        self.assertEqual("".join(section.text for section in sections), GUIDE)
        self.assertEqual([section.text.splitlines()[0] for section in sections], ["# Guide", "## Boiling", "## Serving", "## Commands"])

    def test_a_section_comes_with_the_code_it_names_and_one_that_names_none_does_not_come(self) -> None:
        code = document_searches.NamedCode(self.index, [self.root], {"stir": [self.root / "kitchen/stir.py"]}, WHOLE_CHARS)
        groups = document_searches.claim_groups([self.guide], code)
        self.assertEqual([[place.path for place in group] for group in groups], [["docs/guide.md", *["kitchen/boil.py"] * 3], ["docs/guide.md", "kitchen/stir.py"]])
        self.assertEqual([place.text.splitlines()[0] for place in groups[0][1:]], ["Description: Boil jam.", "def boil_jam(pot, minutes):", "MOST_MINUTES = 5"])

    def test_a_name_without_its_file_brings_only_its_own_lines(self) -> None:
        document = document_searches.Document(self.root / "note.md", "note.md", "`boil_jam` is quick.\n")
        (group,) = document_searches.claim_groups([document], document_searches.NamedCode(self.index, [self.root], {}, WHOLE_CHARS))
        self.assertIn("def boil_jam", group[1].text)
        self.assertNotIn("def unrelated", group[1].text)

    def test_an_outline_names_the_users_of_a_file_and_a_function_that_does_the_same_job(self) -> None:
        users = document_searches.code_users(self.index)
        self.assertEqual(list(users.values()), [["kitchen/stir.py"]])
        file = self.index.files[self.root / "kitchen/boil.py"]
        text = document_searches.code_outline(file, users[file.path], document_searches.Likeness(unit for unit in self.index.units if unit.is_function)).text
        self.assertIn("Used by: kitchen/ (stir.py)", text)
        self.assertIn("[resembles boil_the_jam of kitchen/stir.py]", text)
        self.assertEqual(text.count("resembles"), 1)

    def test_a_document_is_used_by_what_names_its_path(self) -> None:
        users = document_searches.document_users([self.guide, self.readme], [self.guide, self.readme], [self.root])
        self.assertEqual(users, {"docs/guide.md": ["README.md"]})
        self.assertIn("(README.md)", document_searches.document_outline(self.guide, users["docs/guide.md"]).text)


if __name__ == "__main__":
    unittest.main()

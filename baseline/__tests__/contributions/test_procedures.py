"""Tests of gathering procedures and of the procedure names that a text states."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from baseline.contributions.procedures import (
    check_procedure_names,
    gather_procedures,
    procedure_names_in,
    read_handed_procedure,
)
from baseline.issues.issues import Issues
from baseline.modules.declaration import ModuleDeclaration
from baseline.profiles.load_order import LoadOrderEntry
from baseline.profiles.resolve import LoadedModule
from lib.forms.procedure import STARTED_BY_ARCHITECT, build_procedure

# HELPERS ---------------------------------------------------------------- #


def loaded(name: str, folder: Path) -> LoadedModule:
    """Build a loaded module with only what gathering procedures reads."""
    return LoadedModule(name, str(folder), ModuleDeclaration(folder=folder, name=name), LoadOrderEntry(str(folder)))


def module_with(root: Path, name: str, documents: dict) -> LoadedModule:
    """Create a module folder whose `procedures/` holds the given documents, and give it as a loaded module."""
    folder = root / name
    (folder / "procedures").mkdir(parents=True)
    for file_name, text in documents.items():
        (folder / "procedures" / file_name).write_text(text, encoding="utf-8")
    return loaded(name, folder)


def document(description: str, body: str, extra: str = "") -> str:
    """Build a procedure document."""
    return f"---\ndescription: {description}\n{extra}---\n\n{body}\n"


# CORE - PROCEDURES TESTS ---------------------------------------------------------------- #


class GatherProceduresTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def test_a_later_module_wins_by_name_and_takes_its_place(self) -> None:
        first = module_with(
            self.root,
            "first",
            {"close-till.md": document("Close it.", "First body."), "open-till.md": document("Open it.", "Open body.")},
        )
        second = module_with(self.root, "second", {"close-till.md": document("Close it again.", "Second body.", "started_by: architect\n")})
        issues = Issues()
        procedures = gather_procedures([first, second], issues)
        self.assertEqual(list(procedures), ["open-till", "close-till"])
        close = procedures["close-till"]
        self.assertEqual((close.module, close.description, close.started_by, close.body), ("second", "Close it again.", STARTED_BY_ARCHITECT, "Second body."))
        self.assertIsNone(procedures["open-till"].started_by)
        self.assertEqual(len(issues), 0)

    def test_a_replaced_procedure_is_kept_in_replaced(self) -> None:
        first = module_with(
            self.root,
            "first",
            {"close-till.md": document("Close it.", "First body."), "open-till.md": document("Open it.", "Open body.")},
        )
        second = module_with(self.root, "second", {"close-till.md": document("Close it again.", "Second body.", "started_by: architect\n")})
        replaced = []
        gather_procedures([first, second], Issues(), replaced)
        self.assertEqual([(procedure.name, procedure.module) for procedure in replaced], [("close-till", first.key)])
        self.assertEqual(replaced[0].body, "First body.")

    def test_each_wrong_document_is_an_issue_and_is_left_out(self) -> None:
        documents = {
            "bare.md": "No frontmatter.\n",
            "empty.md": document("", "Body."),
            "starter.md": document("Start.", "Body.", "started_by: nobody\n"),
            "notes.txt": "Not a document.\n",
            ".hidden.md": "Never read.\n",
        }
        issues = Issues()
        procedures = gather_procedures([module_with(self.root, "one", documents)], issues)
        self.assertEqual(procedures, {})
        self.assertEqual(
            sorted(issue.source for issue in issues),
            ["module one procedures/bare.md", "module one procedures/empty.md", "module one procedures/notes.txt", "module one procedures/starter.md"],
        )

    def test_a_stated_name_that_differs_is_a_warning_and_the_file_name_holds(self) -> None:
        issues = Issues()
        procedures = gather_procedures([module_with(self.root, "one", {"wrap.md": document("Wrap.", "Body.", "name: other\n")})], issues)
        self.assertEqual(list(procedures), ["wrap"])
        self.assertEqual(len(issues), 1)

    def test_a_document_may_state_an_input_and_groups_of_keys_per_brand(self) -> None:
        extra = "input: the day to close\nbrand_keys:\n  brandx:\n    model: small\n"
        issues = Issues()
        documents = {"close-till.md": document("Close it.", "Body.", extra), "wrong.md": document("Close it.", "Body.", "brand_keys:\n  brandx: small\n")}
        procedures = gather_procedures([module_with(self.root, "one", documents)], issues)
        close = procedures["close-till"]
        self.assertEqual((close.input, close.brand_keys), ("the day to close", {"brandx": {"model": "small"}}))
        self.assertEqual(list(procedures), ["close-till"])
        self.assertEqual([issue.source for issue in issues], ["module one procedures/wrong.md"])

    def test_a_module_without_procedures_brings_none(self) -> None:
        folder = self.root / "plain"
        folder.mkdir()
        self.assertEqual(gather_procedures([loaded("plain", folder)], Issues()), {})


class HandedProcedureTest(unittest.TestCase):
    def test_a_handed_procedure_keeps_the_name_of_its_texts(self) -> None:
        issues = Issues()
        named = read_handed_procedure("one", build_procedure("wrap", "Bake to order.", None, "Steps.", text_name="order--README"), issues)
        plain = read_handed_procedure("one", build_procedure("wrap", "Bake to order.", None, "Steps."), issues)
        self.assertEqual(named.text_name, "order--README")
        self.assertIsNone(plain.text_name)
        self.assertEqual(len(issues), 0)


class ProcedureNamesTest(unittest.TestCase):
    def test_the_names_a_text_states_each_once_in_order(self) -> None:
        text = "Run {{PROCEDURE:wrap}}, then {{PROCEDURE:close-till}} and {{PROCEDURE:wrap}}. Not {{PROCEDURE:}} or {{PROCEDURE:a b}}."
        self.assertEqual(procedure_names_in(text), ["wrap", "close-till"])

    def test_a_name_that_no_loaded_module_brings_is_one_warning(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        procedures = gather_procedures([module_with(Path(temporary.name), "one", {"wrap.md": document("Wrap.", "Body.")})], Issues())
        issues = Issues()
        check_procedure_names("{{PROCEDURE:wrap}} {{PROCEDURE:gone}} {{PROCEDURE:gone}}", procedures, "always-on text", issues)
        self.assertEqual([(issue.source, "gone" in issue.message) for issue in issues], [("always-on text", True)])


if __name__ == "__main__":
    unittest.main()

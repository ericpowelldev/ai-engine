"""Tests of the audit `layout`: a module in the shape gives nothing, and each break of the shape is found where it is."""

# IMPORTS ---------------------------------------------------------------- #

import json
import tempfile
import unittest
from pathlib import Path
from typing import List

from baseline.features.creating.module import create_module
from baseline.features.modules.module_code import import_module_file
from baseline.file_names import ENGINE_ROOT
from lib.audits.inventory import read_lines

AUDIT_FOLDER = Path(__file__).resolve().parents[3] / "features" / "audits"

audit_context = import_module_file(AUDIT_FOLDER / "audit_context.py")
layout = import_module_file(AUDIT_FOLDER / "layout.py")
target = import_module_file(AUDIT_FOLDER / "target.py")

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT = '"""A script."""\n\nif __name__ == "__main__":\n    pass\n'
MAINTENANCE_TEMPLATE = Path(ENGINE_ROOT).joinpath(*layout.TEMPLATE_PARTS, layout.MAINTENANCE_FILE)
README_TEMPLATE = Path(ENGINE_ROOT).joinpath(*layout.TEMPLATE_PARTS, layout.README_FILE)
DOCS_SENTENCE = layout.DOCS_LINE.search(README_TEMPLATE.read_text(encoding="utf-8")).group(1)

# A module in the shape, by the text of each file.
SHAPE = {
    "module.json": json.dumps({"name": "shop", "description": "A shop.", "envs": {"TILL": {"description": "The till."}}, "features": {"till": True}, "scripts": {"count": "features/till/scripts/count.py", "ring": "features/till/wiring/{brand}/ring.py"}}),
    "README.md": f"# shop\n\n{DOCS_SENTENCE}\n",
    "MAINTENANCE.md": "\n".join(read_lines(MAINTENANCE_TEMPLATE)) + "\n",
    "docs/till.md": "# Till\n",
    "features/shared.py": '"""A helper that the features share."""\n',
    "features/till/drawer.py": '"""A helper."""\n',
    "features/till/scripts/count.py": SCRIPT,
    "features/till/wiring/brandx/ring.py": SCRIPT,
    "content/skills/sell/README.md": "---\ndescription: Sell.\n---\n",
    "content/skills/sell/scripts/price.sh": "echo 1\n",
    "content/flows/day/README.md": "---\ndescription: A day.\n---\n",
    "content/flows/day/skills/open/README.md": "---\ndescription: Open.\n---\n",
    "content/amendments/skills/wrap.md": "# Adds\n",
    "content/glossary/words.json": "[]\n",
    "content/settings/brandx.json": "{}\n",
    "__tests__/features/till/test_drawer.py": SCRIPT,
    "__fixtures__/planted/features/till/__tests__/test_planted.py": SCRIPT,
}

# HELPERS ---------------------------------------------------------------- #


def write(folder: Path, relative: str, text: str = "x\n") -> None:
    """Write a file under a folder, making the folders above it."""
    path = folder / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


# CORE - TESTS ---------------------------------------------------------------- #


class LayoutTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.module = Path(temporary.name).resolve() / "shop"
        self.fill(self.module)

    def fill(self, folder: Path) -> None:
        """Write the module in the shape into a folder."""
        for relative, text in SHAPE.items():
            write(folder, relative, text)

    def found(self, folder: Path = None) -> List[str]:
        """Give the place of each finding of the audit on a module."""
        audited, problem = target.resolve_target(folder or self.module)
        self.assertEqual(problem, "")
        return [finding.path for finding in layout.find_layout(audit_context.AuditContext(audited, Path(ENGINE_ROOT), None, 1))]

    def test_a_module_in_the_shape_gives_nothing(self) -> None:
        self.assertEqual(self.found(), [])

    def test_a_missing_document_and_each_unknown_entry_at_the_root_are_found(self) -> None:
        (self.module / "README.md").unlink()
        for relative in ("utils/topic/tool.txt", "procedures/open.md", "wiring/shared/connectors.py", "file_names.py"):
            write(self.module, relative)
        self.assertEqual(self.found(), ["README.md", "file_names.py", "procedures", "utils", "wiring"])

    def test_the_names_file_belongs_at_the_root_of_the_baseline_alone(self) -> None:
        baseline = self.module.parent / "baseline"
        self.fill(baseline)
        write(baseline, "file_names.py", '"""Names."""\n')
        self.assertEqual(self.found(baseline), [])

    def test_an_unknown_field_and_a_script_that_names_no_file_are_found(self) -> None:
        declared = json.loads(SHAPE["module.json"])
        write(self.module, "module.json", json.dumps({**declared, "type": "shop", "scripts": {"gone": "features/till/scripts/gone.py"}}))
        self.assertEqual(self.found(), ["module.json", "module.json"])

    def test_a_feature_with_no_files_an_unlisted_one_and_loose_files_are_found(self) -> None:
        declared = json.loads(SHAPE["module.json"])
        write(self.module, "module.json", json.dumps({**declared, "features": {"till": True, "empty": True}}))
        write(self.module, "features/unlisted/code.py", '"""Code."""\n')
        write(self.module, "features/second.py", '"""A second helper."""\n')
        write(self.module, "features/till/wiring/stray.md")
        self.assertEqual(self.found(), ["features/empty", "features/second.py", "features/shared.py", "features/till/wiring/stray.md", "features/unlisted", "features/unlisted"])

    def test_a_feature_that_only_items_state_is_in_use(self) -> None:
        declared = json.loads(SHAPE["module.json"])
        features = {"till": True, "folder_item": True, "file_item": True, "amending": True, "unused": True}
        write(self.module, "module.json", json.dumps({**declared, "features": features}))
        write(self.module, "content/skills/sell/README.md", "---\ndescription: Sell.\nfeature: folder_item\n---\n")
        write(self.module, "content/rules/till.md", "---\nfeature: file_item\n---\n")
        write(self.module, "content/amendments/skills/wrap.md", "---\nfeature: amending\n---\n# Adds\n")
        self.assertEqual(self.found(), ["features/unused"])

    def test_a_problem_that_the_engine_finds_in_the_declaration_is_found(self) -> None:
        declared = json.loads(SHAPE["module.json"])
        write(self.module, "module.json", json.dumps({**declared, "engine_version": "new"}))
        self.assertEqual(self.found(), ["module.json"])

    def test_a_content_type_loaded_on_demand_is_in_the_shape(self) -> None:
        declared = json.loads(SHAPE["module.json"])
        write(self.module, "module.json", json.dumps({**declared, "content_types": {"notes": {"path": "content/notes", "validator": "features/till/drawer.py", "on_demand": True}}}))
        self.assertEqual(self.found(), [])

    def test_a_feature_with_code_and_no_test_is_found(self) -> None:
        (self.module / "__tests__/features/till/test_drawer.py").unlink()
        self.assertEqual(self.found(), ["features/till"])

    def test_a_readme_without_the_templates_line_about_docs_and_a_template_that_cannot_be_read_are_found(self) -> None:
        engine = self.module.parent / "engine"
        self.assertEqual([place for place, _message in layout.document_problems(self.module, engine)], [""])
        for name, text in ((layout.MAINTENANCE_FILE, ""), (layout.README_FILE, 'Write "`docs/` holds the papers." when it does.\n')):
            write(engine.joinpath(*layout.TEMPLATE_PARTS), name, text)
        self.assertEqual([place for place, _message in layout.document_problems(self.module, engine)], ["README.md"])
        write(self.module, "README.md", "# shop\n\n`docs/` holds the papers.\n")
        self.assertEqual(list(layout.document_problems(self.module, engine)), [])

    def test_a_created_module_passes_until_its_readme_lacks_the_sentence_on_a_docs_folder_it_has(self) -> None:
        created = self.module.parent / "recipes"
        self.assertEqual(create_module(str(created), "recipes", home_folder=str(self.module.parent)).problems, [])
        self.assertEqual(self.found(created), [])
        write(created, "docs/oven.md", "# Oven\n")
        write(created, "README.md", "# recipes\n\nThe recipes of the shop.\n")
        self.assertEqual(self.found(created), ["README.md"])
        write(created, "README.md", f"# recipes\n\n{DOCS_SENTENCE}\n")
        self.assertEqual(self.found(created), [])

    def test_an_item_and_a_skill_inside_a_flow_need_their_readme(self) -> None:
        write(self.module, "content/skills/bare/notes.md")
        write(self.module, "content/flows/day/skills/close/notes.md")
        self.assertEqual(self.found(), ["content/flows/day/skills/close", "content/skills/bare"])

    def test_a_script_outside_scripts_and_wiring_and_test_folders_below_the_root_are_found(self) -> None:
        write(self.module, "features/till/loose.py", SCRIPT)
        write(self.module, "content/skills/sell/loose.sh", "echo 1\n")
        write(self.module, "features/till/__tests__/test_loose.py", SCRIPT)
        write(self.module, "__tests__/features/__fixtures__/planted.txt")
        self.assertEqual(self.found(), ["content/skills/sell/loose.sh", "features/till/loose.py", "__tests__/features/__fixtures__", "features/till/__tests__"])

    def test_each_heading_that_the_maintenance_document_lacks_and_a_bad_audit_item_are_found(self) -> None:
        headings = [line for line in read_lines(MAINTENANCE_TEMPLATE) if line.startswith("## ")]
        write(self.module, "MAINTENANCE.md", f"# Maintaining\n\n{headings[0]}\n")
        write(self.module, "audit/items.json", '[{"name": "no-question"}]')
        self.assertEqual(self.found(), ["MAINTENANCE.md"] * (len(headings) - 1) + ["audit/items.json"])


if __name__ == "__main__":
    unittest.main()

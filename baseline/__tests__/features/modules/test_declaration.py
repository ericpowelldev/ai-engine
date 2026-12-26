"""Tests of reading a module's `module.json` into a declaration."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from typing import Optional

from baseline.file_names import MODULE_FILE_NAME
from baseline.features.issues.issues import Issues
from baseline.features.modules.declaration import BRAND_PLACEHOLDER, FILLED_WITH_PROCESS_FOLDER, DeclaredEnv, ModuleDeclaration, is_startable_path, read_declaration
from baseline.features.modules.engine_version import Version, parse_version, same_breaking
from lib.__tests__.links import make_link

# CONSTANTS ---------------------------------------------------------------- #

ENGINE = Version(2, 3, 4)

# CORE - DECLARATION TESTS ---------------------------------------------------------------- #


class DeclarationTestCase(unittest.TestCase):
    """Each test reads a module folder made in a temporary place."""

    def setUp(self) -> None:
        self._temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary.cleanup)
        self.folder = Path(self._temporary.name) / "recipes"
        self.folder.mkdir()
        self.issues = Issues()

    def read(self, content: object) -> Optional[ModuleDeclaration]:
        """Write the declaration (text as is, anything else as JSON) and read it."""
        text = content if isinstance(content, str) else json.dumps(content)
        (self.folder / MODULE_FILE_NAME).write_text(text, encoding="utf-8")
        return read_declaration(self.folder, ENGINE, self.issues)

    def messages(self) -> str:
        """Join every issue's text."""
        return "\n".join(f"{item.source}: {item.message}" for item in self.issues)


class TestVersion(unittest.TestCase):
    """Parsing versions and comparing breaking numbers."""

    def test_parse_round_trips(self) -> None:
        self.assertEqual(str(parse_version("1.20.3")), "1.20.3")

    def test_unusable_text_raises(self) -> None:
        for text in ("1.0", "01.0.0", "a.b.c", "", None, 1):
            with self.assertRaises(ValueError):
                parse_version(text)

    def test_same_breaking_ignores_the_other_numbers(self) -> None:
        self.assertTrue(same_breaking(Version(1, 0, 0), Version(1, 9, 9)))
        self.assertFalse(same_breaking(Version(1, 0, 0), Version(2, 0, 0)))


class TestReadDeclaration(DeclarationTestCase):
    """Reading the parts of `module.json`."""

    def test_a_full_declaration_is_read(self) -> None:
        declaration = self.read(
            {
                "name": "recipes",
                "description": "The recipes of a bakery.",
                "engine_version": str(ENGINE),
                "options": {"rounding": {"to": 5}},
                "envs": {"OVEN": {"description": "Where the oven is"}, "KEY": {"description": "The key", "secret": True}},
                "content_types": {"recipes": {"path": "content/cakes", "validator": "tools/v.py"}},
                "scripts": {"price": "tools/price.py"},
            }
        )
        self.assertEqual(declaration.name, "recipes")
        self.assertEqual(declaration.engine_version, ENGINE)
        self.assertEqual(declaration.options, {"rounding": {"to": 5}})
        self.assertEqual(declaration.description, "The recipes of a bakery.")
        self.assertEqual(declaration.envs, {"OVEN": DeclaredEnv("Where the oven is"), "KEY": DeclaredEnv("The key", True)})
        self.assertEqual(declaration.content_types, [{"name": "recipes", "path": "content/cakes", "validator": "tools/v.py"}])
        self.assertEqual(declaration.scripts, {"price": "tools/price.py"})
        self.assertEqual(declaration.folder, self.folder)
        self.assertEqual(len(self.issues), 0)

    def test_an_empty_object_gives_empty_parts(self) -> None:
        declaration = self.read({})
        self.assertEqual((declaration.name, declaration.engine_version), ("", None))
        self.assertEqual((declaration.options, declaration.content_types, declaration.scripts), ({}, [], {}))
        self.assertEqual(len(self.issues), 0)

    def test_another_breaking_version_is_a_warning_and_the_module_is_read(self) -> None:
        declaration = self.read({"name": "recipes", "engine_version": "1.0.0"})
        self.assertIsNotNone(declaration)
        self.assertEqual(len(self.issues), 1)
        self.assertIn("1.0.0", self.messages())

    def test_the_same_breaking_version_gives_no_issue(self) -> None:
        self.assertIsNotNone(self.read({"engine_version": f"{ENGINE.breaking}.0.0"}))
        self.assertEqual(len(self.issues), 0)

    def test_a_field_that_the_engine_does_not_know_is_ignored(self) -> None:
        declaration = self.read({"name": "x", "version": "1.0.0", "enabled": False, "dependencies": ["a"], "library": True})
        self.assertIsNotNone(declaration)
        self.assertFalse(hasattr(declaration, "enabled"))
        self.assertEqual(len(self.issues), 0)


class TestProblems(DeclarationTestCase):
    """Every problem is an issue, never an exception."""

    def test_a_missing_file_is_an_issue(self) -> None:
        self.assertIsNone(read_declaration(self.folder, ENGINE, self.issues))
        self.assertEqual(len(self.issues), 1)

    def test_text_that_is_not_json_is_an_issue(self) -> None:
        self.assertIsNone(self.read("{nope"))
        self.assertEqual(len(self.issues), 1)

    def test_a_json_list_is_an_issue(self) -> None:
        self.assertIsNone(self.read("[]"))
        self.assertIn("object", self.messages())

    def test_wrong_forms_of_the_top_fields_are_issues(self) -> None:
        for content in ({"name": 3}, {"engine_version": "x"}, {"engine_version": 1}, {"options": []}, {"options": {"features": {}}}):
            with self.subTest(content=content):
                self.issues = Issues()
                self.assertIsNone(self.read(content))
                self.assertGreaterEqual(len(self.issues), 1)

    def test_every_top_problem_is_reported_together(self) -> None:
        self.assertIsNone(self.read({"name": 3, "engine_version": "x", "options": []}))
        self.assertEqual(len(self.issues), 3)

    def test_a_bad_content_type_is_skipped_and_the_others_kept(self) -> None:
        declared = {
            "bare": 5,
            "unchecked": {},
            "number": {"path": 3, "validator": "v.py"},
            "out": {"path": "../x", "validator": "v.py"},
            "abs": {"path": "/x", "validator": "v.py"},
            "good": {"validator": "v.py"},
        }
        self.assertEqual(self.read({"content_types": declared}).content_types, [{"name": "good", "path": "content/good", "validator": "v.py"}])
        self.assertEqual(len(self.issues), 5)

    def test_a_content_type_takes_its_path_from_its_name_and_its_validator_from_its_feature(self) -> None:
        declaration = self.read({"features": {"till": True}, "content_types": {"notes": {"feature": "till"}}})
        self.assertEqual(declaration.content_types, [{"name": "notes", "path": "content/notes", "validator": "features/till/validate.py", "feature": "till"}])

    def test_a_bad_description_or_env_is_an_issue_and_a_doubtful_secret_stays_one(self) -> None:
        declaration = self.read({"description": 3, "envs": {"A-B": {}, "BARE": "x", "KEY": {"description": 4, "secret": "yes"}}})
        self.assertEqual((declaration.description, declaration.envs), ("", {"KEY": DeclaredEnv("", True)}))
        self.assertEqual(len(self.issues), 5)
        self.assertEqual(self.read({"envs": ["KEY"]}).envs, {})

    def test_an_env_may_be_filled_with_the_process_folder(self) -> None:
        declaration = self.read({"envs": {"BAKERY": {"filled_with": FILLED_WITH_PROCESS_FOLDER}}})
        self.assertEqual(declaration.envs, {"BAKERY": DeclaredEnv(filled_with=FILLED_WITH_PROCESS_FOLDER)})
        self.assertEqual(len(self.issues), 0)

    def test_an_unknown_filled_with_or_one_of_a_secret_is_an_issue_and_ignored(self) -> None:
        declared = {"OVEN": {"filled_with": "till"}, "TILL": {"filled_with": None}, "KEY": {"secret": True, "filled_with": FILLED_WITH_PROCESS_FOLDER}}
        declaration = self.read({"envs": declared})
        self.assertEqual(declaration.envs, {"OVEN": DeclaredEnv(), "TILL": DeclaredEnv(), "KEY": DeclaredEnv(secret=True)})
        self.assertEqual(len(self.issues), 3)

    def test_the_features_keep_their_order_and_each_bad_one_is_skipped(self) -> None:
        declaration = self.read({"options": {"size": 1}, "features": {"till": True, "oven": False, "hang-check": True, "Bread": True, "open": "yes"}})
        self.assertEqual(list(declaration.features.items()), [("till", True), ("oven", False)])
        self.assertEqual(declaration.default_settings, {"size": 1, "features": {"till": True, "oven": False}})
        self.assertEqual(len(self.issues), 3)

    def test_features_that_is_not_an_object_is_an_issue_and_empty(self) -> None:
        self.assertEqual(self.read({"features": ["till"]}).features, {})
        self.assertEqual(len(self.issues), 1)

    def test_a_content_type_names_a_feature_that_the_module_lists(self) -> None:
        declared = {"a": {"feature": "till"}, "b": {"feature": "oven"}, "c": {"feature": ["till"]}}
        self.assertEqual([kept["name"] for kept in self.read({"features": {"till": False}, "content_types": declared}).content_types], ["a"])
        self.assertEqual(len(self.issues), 2)

    def test_on_demand_of_a_content_type_is_true_or_false(self) -> None:
        declared = {"a": {"validator": "v.py", "on_demand": True}, "b": {"validator": "v.py", "on_demand": "yes"}}
        self.assertEqual([kept["name"] for kept in self.read({"content_types": declared}).content_types], ["a"])
        self.assertEqual(len(self.issues), 1)

    def test_content_types_that_is_not_an_object_is_an_issue_and_empty(self) -> None:
        self.assertEqual(self.read({"content_types": []}).content_types, [])
        self.assertEqual(len(self.issues), 1)

    def test_a_bad_script_is_skipped_and_the_others_kept(self) -> None:
        declaration = self.read({"scripts": {"ok": "tools/a.py", "up": "../a.py", "empty": "", "num": 4}})
        self.assertEqual(declaration.scripts, {"ok": "tools/a.py"})
        self.assertEqual(len(self.issues), 3)

    def test_a_script_path_may_hold_the_brand_placeholder_and_no_other(self) -> None:
        brand_path = f"wiring/{BRAND_PLACEHOLDER}/check.py"
        declaration = self.read({"scripts": {"check": brand_path, "other": "wiring/{name}/check.py", "open": "tools/{brand.py", "close": "tools/brand}.py"}})
        self.assertEqual(declaration.scripts, {"check": brand_path})
        self.assertEqual(len(self.issues), 3)

    def test_scripts_that_is_not_an_object_is_an_issue_and_empty(self) -> None:
        declaration = self.read({"scripts": []})
        self.assertEqual(declaration.scripts, {})
        self.assertEqual(len(self.issues), 1)


# CORE - STARTABLE PATH TESTS ---------------------------------------------------------------- #


class StartablePathTest(unittest.TestCase):
    def test_only_a_python_file_that_stays_in_a_scripts_folder_of_the_module_starts_by_its_path(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            module = Path(folder) / "module"
            (module / "scripts").mkdir(parents=True)
            (module / "tools").mkdir()
            (module / "tools" / "a.py").write_text("", encoding="utf-8")
            make_link(module / "tools" / "a.py", module / "scripts" / "linked.py")
            self.assertTrue(is_startable_path(str(module), "scripts/a.py"))
            for relative in ("tools/a.py", "scripts/a.sh", "../module/scripts/a.py", "scripts/linked.py"):
                self.assertFalse(is_startable_path(str(module), relative), relative)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()

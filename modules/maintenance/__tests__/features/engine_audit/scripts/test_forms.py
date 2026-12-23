"""Tests of the engine's version forms: the form of each module's options and content-types, the code forms read from the engine's code, the forms recorded with the version, and which changes of form the version allows, on a temporary engine root, and the engine's own record."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import write_json, write_text
from baseline.file_names import ENGINE_VERSION_FILE_NAME, PROFILE_FILE_NAME, PROFILE_LIMITS_KEY, stock_profile_folder_of
from baseline.features.entry.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE
from baseline.features.launching.variables import ENGINE_ROOT_VARIABLE
from baseline.features.modules.engine_version import read_engine_version
from baseline.features.modules.module_code import import_module_file

MODULE_FOLDER = Path(__file__).resolve().parents[4]
SCRIPTS_FOLDER = MODULE_FOLDER / "features" / "engine_audit" / "scripts"

forms = import_module_file(SCRIPTS_FOLDER / "forms.py")

# CONSTANTS ---------------------------------------------------------------- #

CONTENT_TYPES = {"recipes": {"path": "content/recipes", "validator": "utils/recipes/validate.py", "on_demand": True}}
ENGINE_ROOT = MODULE_FOLDER.parents[1]
CODE_FORM_PATHS = {name: relative_path for name, relative_path, _kind, _symbol in forms.CODE_FORMS}
# A constant of texts, one of its own file and one imported from another file of the engine.
FIELDS_TEXT = 'from baseline.names import FIELD_PATH\nFIELD_ENABLED = "enabled"\nCONFIGURATION_FIELDS = (FIELD_PATH, FIELD_ENABLED)\n'
NAMES_TEXT = 'FIELD_PATH = "path"\n'
CONTEXT_TEXT = "from dataclasses import dataclass\nfrom typing import Any\n\n\n@dataclass(frozen=True)\nclass SessionContext:\n    phase: str\n    module_key: str\n    contributions: Any = None\n"

# HELPERS ---------------------------------------------------------------- #


def make_engine(root: Path) -> None:
    """Write a made-up engine at version 1.2.3 with a baseline of one feature, one module of options and content-types, and one module with neither."""
    write_json(root / ENGINE_VERSION_FILE_NAME, {"version": "1.2.3"})
    write_json(root / "baseline" / "module.json", {"name": "baseline", "features": {"wiring": True}})
    write_json(root / "modules" / "bakery" / "module.json", {"name": "bakery", "options": {"limit": 3, "rounding": {"up": True, "names": []}}, "content_types": CONTENT_TYPES})
    write_json(root / "modules" / "plain" / "module.json", {"name": "plain"})


def run_forms(argv, environ=None):
    """Run the script's main in this process, giving its exit code, standard output, and standard error."""
    out, error = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(error):
        code = forms.main(argv, {} if environ is None else environ)
    return code, out.getvalue(), error.getvalue()


# CORE - TESTS ---------------------------------------------------------------- #


class FormsTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))
        make_engine(self.root)
        self.bakery = self.root / "modules" / "bakery" / "module.json"

    def change_bakery_options(self, options: dict) -> None:
        """Write the made-up module again with other options."""
        write_json(self.bakery, {"name": "bakery", "options": options, "content_types": CONTENT_TYPES})

    def write_code_form(self, name: str, text: str) -> None:
        """Write the file of one code form under the temporary engine root."""
        path = self.root / CODE_FORM_PATHS[name]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def write_names(self) -> None:
        """Write the file that the constant of texts imports from."""
        write_text(self.root / "baseline" / "names.py", NAMES_TEXT)

    def test_the_forms_give_the_type_of_each_value_and_leave_out_a_module_with_none(self) -> None:
        computed = forms.compute_forms(self.root)
        self.assertEqual(computed["options"], {"bakery": {"limit": "int", "rounding": {"names": "list", "up": "bool"}}})
        self.assertEqual(computed["content_types"], {"bakery": {"recipes": {"on_demand": "bool", "path": "str", "validator": "str"}}})

    def test_the_forms_give_the_features_of_the_baseline_and_of_each_module_that_has_some(self) -> None:
        self.assertEqual(forms.compute_forms(self.root)["features"], {"baseline": {"wiring": "bool"}})

    def test_a_value_that_changes_without_its_type_changing_is_the_same_form(self) -> None:
        before = forms.compute_forms(self.root)
        self.change_bakery_options({"limit": 99, "rounding": {"up": False, "names": ["a"]}})
        self.assertEqual(forms.compute_forms(self.root), before)

    def write_limits(self, limits: dict) -> None:
        """Write the own profile of the made-up engine with some limits."""
        write_json(Path(stock_profile_folder_of(str(self.root))) / PROFILE_FILE_NAME, {PROFILE_LIMITS_KEY: limits})

    def test_a_removed_and_a_renamed_limit_are_changes_of_form_and_a_changed_value_is_none(self) -> None:
        self.assertNotIn("limits", forms.compute_forms(self.root))
        self.write_limits({"ovens": {"loaves": 4, "trays": 2, "heat": 1}})
        forms.record_forms(self.root)
        self.write_limits({"ovens": {"loaves": 9, "trays": 2, "heat": 1}})
        self.assertEqual(run_forms(["--root", str(self.root)]), (0, "", ""))
        self.write_limits({"ovens": {"loaves": 4, "racks": 2}})
        code, out, _error = run_forms(["--root", str(self.root)])
        self.assertEqual(code, FAILURE_EXIT_CODE)
        self.assertEqual(out.splitlines(), ["removed limits.ovens.heat", "added limits.ovens.racks: int", "removed limits.ovens.trays"])

    def test_nothing_recorded_allows_every_form_and_writes_nothing(self) -> None:
        self.assertEqual(run_forms(["--root", str(self.root)]), (0, "", ""))
        self.assertFalse((self.root / forms.FORMS_FILE_NAME).exists())

    def test_the_recorded_forms_are_the_computed_ones_with_the_version(self) -> None:
        self.assertEqual(run_forms(["--write"], {ENGINE_ROOT_VARIABLE: str(self.root)})[0], 0)
        recorded = json.loads((self.root / forms.FORMS_FILE_NAME).read_text(encoding="utf-8"))
        self.assertEqual(recorded, {"version": "1.2.3", "forms": forms.compute_forms(self.root)})
        self.assertEqual(run_forms(["--root", str(self.root)]), (0, "", ""))

    def test_a_changed_form_under_the_recorded_version_is_listed_and_fails(self) -> None:
        forms.record_forms(self.root)
        self.change_bakery_options({"limit": "text", "extra": 1})
        code, out, _error = run_forms(["--root", str(self.root)])
        self.assertEqual(code, FAILURE_EXIT_CODE)
        self.assertEqual(
            out.splitlines(),
            ["added options.bakery.extra: int", "changed options.bakery.limit: int to str", "removed options.bakery.rounding.names", "removed options.bakery.rounding.up"],
        )

    def test_a_new_breaking_or_added_number_allows_a_changed_form_and_a_new_fixed_number_does_not(self) -> None:
        forms.record_forms(self.root)
        self.change_bakery_options({"limit": "text"})
        for version, code in (("1.3.0", 0), ("2.2.3", 0), ("1.2.4", FAILURE_EXIT_CODE)):
            with self.subTest(version=version):
                write_json(self.root / ENGINE_VERSION_FILE_NAME, {"version": version})
                self.assertEqual(run_forms(["--root", str(self.root)])[0], code)

    def test_an_unreadable_recorded_file_or_version_exits_2(self) -> None:
        for name in (forms.FORMS_FILE_NAME, ENGINE_VERSION_FILE_NAME):
            with self.subTest(name=name):
                make_engine(self.root)
                forms.record_forms(self.root)
                (self.root / name).write_text("{", encoding="utf-8")
                code, out, error = run_forms(["--root", str(self.root)])
                self.assertEqual((code, out), (USAGE_EXIT_CODE, ""))
                self.assertTrue(error.startswith(f"{forms.SCRIPT_NAME}: "))

    def test_the_code_forms_give_the_texts_of_a_constant_and_the_fields_of_a_class(self) -> None:
        self.write_names()
        self.write_code_form("configuration", FIELDS_TEXT)
        self.write_code_form("context", CONTEXT_TEXT)
        computed = forms.compute_forms(self.root)
        self.assertEqual(computed["configuration"], {"enabled": forms.TEXT_FORM, "path": forms.TEXT_FORM})
        self.assertEqual(computed["context"], {"contributions": "Any", "module_key": "str", "phase": "str"})
        self.assertNotIn("profile", computed)

    def test_a_configuration_field_changed_under_the_recorded_version_fails(self) -> None:
        self.write_names()
        self.write_code_form("configuration", FIELDS_TEXT)
        forms.record_forms(self.root)
        self.write_code_form("configuration", 'CONFIGURATION_FIELDS = ("path", "enabled", "name")\n')
        code, out, _error = run_forms(["--root", str(self.root)])
        self.assertEqual(code, FAILURE_EXIT_CODE)
        self.assertEqual(out.splitlines(), [f"added configuration.name: {forms.TEXT_FORM}"])

    def test_a_code_form_that_is_not_in_its_named_form_exits_2(self) -> None:
        for name, text in (("configuration", 'CONFIGURATION_FIELDS = frozenset(("path",))\n'), ("configuration", 'OTHER = ("path",)\n'), ("configuration", "from baseline.names import GONE\nCONFIGURATION_FIELDS = (GONE,)\n"), ("context", "class OtherContext:\n    phase: str\n")):
            with self.subTest(name=name, text=text):
                make_engine(self.root)
                self.write_names()
                for form_name in ("configuration", "context"):
                    path = self.root / CODE_FORM_PATHS[form_name]
                    if path.exists():
                        path.unlink()
                forms.record_forms(self.root)
                self.write_code_form(name, text)
                code, out, error = run_forms(["--root", str(self.root)])
                self.assertEqual((code, out), (USAGE_EXIT_CODE, ""))
                self.assertTrue(error.startswith(f"{forms.SCRIPT_NAME}: "))
                self.assertIn(CODE_FORM_PATHS[name], error)

    def test_the_engine_has_every_code_form(self) -> None:
        computed = forms.compute_forms(ENGINE_ROOT)
        for name in CODE_FORM_PATHS:
            with self.subTest(name=name):
                self.assertIn(name, computed)
                self.assertIsInstance(computed[name], dict)
                self.assertTrue(computed[name])

    def test_the_engines_record_holds_its_computed_forms_and_version(self) -> None:
        recorded = forms.read_recorded(ENGINE_ROOT)
        self.assertEqual(recorded, {"version": str(read_engine_version(str(ENGINE_ROOT))), "forms": forms.compute_forms(ENGINE_ROOT)})


if __name__ == "__main__":
    unittest.main()

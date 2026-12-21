"""Tests of the engine's version forms: the form of each module's options and content-types, the forms recorded with the version, and which changes of form the version allows, on a temporary engine root."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import write_json
from baseline.file_names import ENGINE_VERSION_FILE_NAME
from baseline.launching.variables import ENGINE_ROOT_VARIABLE
from baseline.scripts.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE

MODULE_FOLDER = Path(__file__).resolve().parents[3]
VERSION_FOLDER = MODULE_FOLDER / "utils" / "version"
if str(VERSION_FOLDER) not in sys.path:
    sys.path.insert(0, str(VERSION_FOLDER))

import forms  # noqa: E402

# CONSTANTS ---------------------------------------------------------------- #

CONTENT_TYPE = {"name": "recipes", "path": "content/recipes", "validator": "utils/recipes/validate.py", "on_demand": True}

# HELPERS ---------------------------------------------------------------- #


def make_engine(root: Path) -> None:
    """Write a made-up engine at version 1.2.3 with one module of options and content-types, and one module with neither."""
    write_json(root / ENGINE_VERSION_FILE_NAME, {"version": "1.2.3"})
    write_json(root / "modules" / "bakery" / "module.json", {"name": "bakery", "options": {"limit": 3, "rounding": {"up": True, "names": []}}, "content_types": [CONTENT_TYPE]})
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
        write_json(self.bakery, {"name": "bakery", "options": options, "content_types": [CONTENT_TYPE]})

    def test_the_forms_give_the_type_of_each_value_and_leave_out_a_module_with_none(self) -> None:
        computed = forms.compute_forms(self.root)
        self.assertEqual(computed["options"], {"bakery": {"limit": "int", "rounding": {"names": "list", "up": "bool"}}})
        self.assertEqual(computed["content_types"], {"bakery": {"recipes": {"name": "str", "on_demand": "bool", "path": "str", "validator": "str"}}})

    def test_a_value_that_changes_without_its_type_changing_is_the_same_form(self) -> None:
        before = forms.compute_forms(self.root)
        self.change_bakery_options({"limit": 99, "rounding": {"up": False, "names": ["a"]}})
        self.assertEqual(forms.compute_forms(self.root), before)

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


if __name__ == "__main__":
    unittest.main()

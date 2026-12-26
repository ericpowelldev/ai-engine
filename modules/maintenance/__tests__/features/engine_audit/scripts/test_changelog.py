"""Tests of the changelog script on a temporary engine root: the first entry, a second run for the same version, a new version with and without changed forms, and an unreadable version."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import write_json
from baseline.file_names import ENGINE_VERSION_FILE_NAME
from baseline.features.entry.script_output import USAGE_EXIT_CODE
from baseline.features.launching.variables import ENGINE_ROOT_VARIABLE
from baseline.features.modules.module_code import import_module_file

MODULE_FOLDER = Path(__file__).resolve().parents[4]
SCRIPTS_FOLDER = MODULE_FOLDER / "features" / "engine_audit" / "scripts"

changelog = import_module_file(SCRIPTS_FOLDER / "changelog.py")
forms = import_module_file(SCRIPTS_FOLDER / "forms.py")

# CONSTANTS ---------------------------------------------------------------- #

DATE = "2030-01-02"
OLDER_ENTRY = "## 1.0.0 (2029-01-01)\n\nThe first version.\n"

# HELPERS ---------------------------------------------------------------- #


def write_module(root: Path, options: dict) -> None:
    """Write the made-up module of the engine with its options."""
    write_json(root / "modules" / "bakery" / "module.json", {"name": "bakery", "options": options})


# CORE - TESTS ---------------------------------------------------------------- #


class ChangelogTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))
        write_json(self.root / ENGINE_VERSION_FILE_NAME, {"version": "1.2.3"})
        write_module(self.root, {"limit": 3, "flag": True})
        self.path = self.root / changelog.CHANGELOG_FILE_NAME
        self.path.write_text(f"{changelog.CHANGELOG_TITLE}\n\n{OLDER_ENTRY}", encoding="utf-8")

    def run_changelog(self):
        """Run the script on the engine that the session's variable names, with the fixed date, giving its exit code, output, and errors."""
        out, error = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(error):
            code = changelog.main(["--date", DATE], {ENGINE_ROOT_VARIABLE: str(self.root)})
        return code, out.getvalue(), error.getvalue()

    def entry_of(self, version: str) -> str:
        """Give the text of one version's entry, up to the next entry."""
        text = self.path.read_text(encoding="utf-8")
        start = text.index(f"## {version} ")
        end = text.find("\n## ", start + 1)
        return text[start:] if end < 0 else text[start:end]

    def test_the_first_entry_goes_above_the_older_ones_and_the_forms_are_recorded(self) -> None:
        self.assertEqual(self.run_changelog(), (0, f"wrote {self.path.as_posix()}\n", ""))
        text = self.path.read_text(encoding="utf-8")
        self.assertTrue(text.startswith(f"{changelog.CHANGELOG_TITLE}\n\n## 1.2.3 ({DATE})\n"))
        self.assertLess(text.index("## 1.2.3"), text.index("## 1.0.0"))
        self.assertIn(changelog.DESCRIPTION_PLACEHOLDER, self.entry_of("1.2.3"))
        self.assertIn(f"- {changelog.NO_CHANGE_TEXT}", self.entry_of("1.2.3"))
        self.assertEqual(forms.read_recorded(self.root), {"version": "1.2.3", "forms": forms.compute_forms(self.root)})

    def test_a_second_run_for_the_same_version_changes_nothing(self) -> None:
        self.run_changelog()
        before = (self.path.read_text(encoding="utf-8"), (self.root / forms.FORMS_FILE_NAME).read_text(encoding="utf-8"))
        write_module(self.root, {"limit": "text"})
        code, out, _error = self.run_changelog()
        self.assertEqual(code, 0)
        self.assertIn("nothing changed", out)
        self.assertEqual(before, (self.path.read_text(encoding="utf-8"), (self.root / forms.FORMS_FILE_NAME).read_text(encoding="utf-8")))

    def test_a_new_version_lists_what_changed_in_form(self) -> None:
        self.run_changelog()
        write_module(self.root, {"limit": "text", "extra": 1})
        write_json(self.root / ENGINE_VERSION_FILE_NAME, {"version": "1.3.0"})
        self.assertEqual(self.run_changelog()[0], 0)
        entry = self.entry_of("1.3.0")
        for line in ("- added options.bakery.extra: int", "- changed options.bakery.limit: int to str", "- removed options.bakery.flag"):
            self.assertIn(line, entry)
        self.assertNotIn(f"- {changelog.NO_CHANGE_TEXT}", entry)
        self.assertEqual(forms.read_recorded(self.root)["version"], "1.3.0")

    def test_an_unreadable_version_exits_2_and_writes_nothing(self) -> None:
        (self.root / ENGINE_VERSION_FILE_NAME).write_text("{", encoding="utf-8")
        before = self.path.read_text(encoding="utf-8")
        code, out, error = self.run_changelog()
        self.assertEqual((code, out), (USAGE_EXIT_CODE, ""))
        self.assertTrue(error.startswith(f"{changelog.SCRIPT_NAME}: "))
        self.assertEqual(self.path.read_text(encoding="utf-8"), before)
        self.assertFalse((self.root / forms.FORMS_FILE_NAME).exists())


if __name__ == "__main__":
    unittest.main()

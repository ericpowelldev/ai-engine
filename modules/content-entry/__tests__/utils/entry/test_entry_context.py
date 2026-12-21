"""Tests of the script `context`, run in-process on a temporary engine root, a temporary home, and a profile that loads fixture modules, with the places file written for the test."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import importlib.util
import io
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, files_under, write_json, write_stock_profile, write_text
from baseline.file_names import ENGINE_VERSION_FILE_NAME, LOAD_ORDER_FILE_NAME, MODULES_FOLDER_NAME, PLACES_FILE_NAME, PROFILE_FILE_NAME
from baseline.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.scripts.script_output import USAGE_EXIT_CODE
from baseline.wired_folder.places import places_of
from lib.files.files import render_json_object
from lib.names.names import path_key

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
UTILS_FOLDER = MODULE_FOLDER / "utils" / "entry"
SCRIPT = UTILS_FOLDER / "entry_context.py"
FIXTURES = MODULE_FOLDER / "__fixtures__" / "utils" / "entry"
HANDLER = "recipes"
BRINGER = "bakery-notes"
ENGINE_MODULE = "shelf"
CONTENT_TYPE = "notes"
CLASHING_NAME = "Packet"

# HELPERS ---------------------------------------------------------------- #


def load_script():
    """Import the script by its path, writing no bytecode into the module's folder."""
    writes_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location("content_entry_context", SCRIPT)
        loaded = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(loaded)
        return loaded
    finally:
        sys.dont_write_bytecode = writes_bytecode


# VARIABLES ---------------------------------------------------------------- #

CONTEXT = load_script()

# CORE - TESTS ---------------------------------------------------------------- #


class EntryContextTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))
        home = self.root / "home"
        home.mkdir()
        self.engine = self.root / "engine"
        self.engine.mkdir()
        shutil.copy(ENGINE_SOURCE_ROOT / ENGINE_VERSION_FILE_NAME, self.engine / ENGINE_VERSION_FILE_NAME)
        write_stock_profile(self.engine)
        self.modules = self.root / "modules"
        self.folders = folders = {
            HANDLER: self.modules / HANDLER,
            BRINGER: self.modules / BRINGER,
            ENGINE_MODULE: self.engine / MODULES_FOLDER_NAME / ENGINE_MODULE,
        }
        for name, folder in folders.items():
            shutil.copytree(FIXTURES / name, folder)
        self.profile = self.root / "profiles" / "bakery"
        write_json(self.profile / PROFILE_FILE_NAME, {"name": "bakery"})
        write_json(self.profile / LOAD_ORDER_FILE_NAME, {"modules": [{"path": str(folder)} for folder in folders.values()]})
        self.wired = self.root / "wired"
        write_text(self.wired / PLACES_FILE_NAME, render_json_object(places_of(self.profile, self.engine, {path_key(folder): folder for folder in folders.values()}).to_dict()))
        self.handler_key = path_key(folders[HANDLER])
        self.bringer_key = path_key(folders[BRINGER])
        self.environ = {"HOME": str(home), WIRED_FOLDER_VARIABLE: str(self.wired)}

    def run_script(self, *arguments: str, environ: Optional[Dict[str, str]] = None) -> Tuple[int, str, str]:
        """Run the script with the session's variables of the test, giving its exit code, its output, and its errors."""
        output, errors = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            code = CONTEXT.main(list(arguments), self.environ if environ is None else environ)
        return code, output.getvalue(), errors.getvalue()

    def written_files(self) -> List[str]:
        """List the files under the test's root, leaving out the bytecode that loading a validator caches."""
        return [path for path in files_under(self.root) if "__pycache__" not in path]

    def section(self, output: str, title: str) -> List[str]:
        """Give the lines of the section whose title starts with the given text."""
        lines = output.splitlines()
        start = next(position for position, line in enumerate(lines) if line.startswith(f"# {title}")) + 1
        end = next((position for position in range(start, len(lines)) if lines[position].startswith("# ")), len(lines))
        return [line for line in lines[start:end] if line]

    def test_the_places_are_the_loaded_modules_outside_the_engine_and_the_script_writes_nothing(self) -> None:
        before = self.written_files()
        code, output, errors = self.run_script(CONTENT_TYPE)
        self.assertEqual(code, 0, errors)
        self.assertIn(f"handled by {self.handler_key}", self.section(output, "Content-type")[0])
        places = self.section(output, "Places")
        self.assertEqual(places, [
            f"- {self.handler_key}: {self.modules / HANDLER / 'content' / CONTENT_TYPE} (exists)",
            f"- {self.bringer_key}: {self.modules / BRINGER / 'content' / CONTENT_TYPE} (exists)",
        ])
        self.assertEqual(self.written_files(), before)

    def test_the_limits_in_effect_are_the_option_of_the_module_that_handles_the_content_type(self) -> None:
        self.assertEqual(self.section(self.run_script(CONTENT_TYPE)[1], "Limits"), ["(none)"])
        entries = [{"path": str(folder), **({"options": {"limits": {"text_chars": 77}}} if name == HANDLER else {})} for name, folder in self.folders.items()]
        write_json(self.profile / LOAD_ORDER_FILE_NAME, {"modules": entries})
        self.assertEqual(self.section(self.run_script(CONTENT_TYPE)[1], "Limits"), ["- text_chars: 77"])

    def test_the_entries_that_hold_every_word_of_the_keyword_show_whether_each_is_in_effect(self) -> None:
        self.assertEqual(self.section(self.run_script(CONTENT_TYPE, "dough")[1], "Entries that hold"), [f"- Proofing: module {self.handler_key}, in effect"])
        self.assertEqual(
            self.section(self.run_script(CONTENT_TYPE, "paper", "bag")[1], "Entries that hold"),
            [f"- {CLASHING_NAME}: module {self.handler_key}, not in effect", f"- {CLASHING_NAME}: module {self.bringer_key}, in effect"],
        )
        for keyword in (("doug",), ("dough", "oven")):
            with self.subTest(keyword=keyword):
                self.assertEqual(self.section(self.run_script(CONTENT_TYPE, *keyword)[1], "Entries that hold"), ["(none)"])

    def test_a_name_that_two_modules_define_is_listed_with_the_later_module_in_effect(self) -> None:
        clashes = self.section(self.run_script(CONTENT_TYPE)[1], "Names that two modules define")
        self.assertEqual(clashes, [f"- {CLASHING_NAME}: modules {self.handler_key}, {self.bringer_key}; in effect: {self.bringer_key}"])

    def test_a_missing_or_unknown_content_type_lists_the_content_types_and_exits_with_a_usage_error(self) -> None:
        for arguments in ((), ("no-such-type",)):
            with self.subTest(arguments=arguments):
                code, output, errors = self.run_script(*arguments)
                self.assertEqual(code, USAGE_EXIT_CODE)
                self.assertIn(f"- {CONTENT_TYPE}", errors)
                self.assertEqual(output, "")

    def test_no_wired_folder_or_no_places_file_is_a_usage_error(self) -> None:
        cases: Sequence[Tuple[List[str], Dict[str, str]]] = (
            ([CONTENT_TYPE], {"HOME": self.environ["HOME"]}),
            ([CONTENT_TYPE, "--wired", str(self.root / "elsewhere")], self.environ),
        )
        for arguments, environ in cases:
            with self.subTest(arguments=arguments):
                code, output, errors = self.run_script(*arguments, environ=environ)
                self.assertEqual(code, USAGE_EXIT_CODE)
                self.assertEqual(output, "")
                self.assertTrue(errors)


if __name__ == "__main__":
    unittest.main()

"""Tests of the script `examples`, run in-process on copies of the fixture content in temporary module folders, named with `--module` or by a places file written for the test."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Dict, Optional, Tuple

from baseline.__tests__.engine_test_helpers import files_under, write_json, write_text
from baseline.file_names import MODULE_FILE_NAME, PLACES_FILE_NAME
from baseline.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.scripts.script_output import USAGE_EXIT_CODE
from baseline.wired_folder.places import places_of
from lib.files.files import render_json_object
from lib.names.names import path_key

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
UTILS_FOLDER = MODULE_FOLDER / "utils" / "examples"
SCRIPT = UTILS_FOLDER / "examples.py"
FIXTURE_CONTENT = MODULE_FOLDER / "__fixtures__" / "utils" / "examples" / "content"
MODULE_NAME = "field-notes"
ENGINE_MODULE_NAME = "shelf"
MARKDOWN_EXAMPLE = Path("guides") / "sample-example.md"
MARKDOWN_KEPT = Path("guides") / "real-guide.md"
TERMS_FILE = Path("glossary") / "terms.json"
EXAMPLE_TERM = "Sample term"

# HELPERS ---------------------------------------------------------------- #


def load_script():
    """Import the script by its path, writing no bytecode into the module's folder."""
    writes_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location("profile_creation_examples", SCRIPT)
        loaded = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(loaded)
        return loaded
    finally:
        sys.dont_write_bytecode = writes_bytecode


def write_module(folder: Path) -> Path:
    """Write a module folder that holds a copy of the fixture content, and give its `content/` folder."""
    shutil.copytree(FIXTURE_CONTENT, folder / "content")
    write_json(folder / MODULE_FILE_NAME, {"name": folder.name})
    return folder / "content"


# VARIABLES ---------------------------------------------------------------- #

EXAMPLES = load_script()

# CORE - TESTS ---------------------------------------------------------------- #


class ExamplesScriptTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))
        self.module = self.root / "modules" / MODULE_NAME
        self.content = write_module(self.module)

    def run_script(self, *arguments: str, environ: Optional[Dict[str, str]] = None) -> Tuple[int, str, str]:
        """Run the script, giving its exit code, its output, and its errors."""
        output, errors = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            code = EXAMPLES.main(list(arguments), environ or {})
        return code, output.getvalue(), errors.getvalue()

    def snapshot(self) -> Dict[str, str]:
        """Give the text of each file of the module's content, by its path."""
        return {path: (self.content / path).read_text(encoding="utf-8") for path in files_under(self.content)}

    def test_list_names_each_markdown_example_and_each_json_example_entry_and_changes_nothing(self) -> None:
        before = self.snapshot()
        code, output, errors = self.run_script("list", "--module", str(self.module))
        self.assertEqual(code, 0, errors)
        self.assertEqual(output.splitlines(), [
            f"Example: {path_key(self.module)}: content/{MARKDOWN_EXAMPLE.as_posix()}",
            f"Example: {path_key(self.module)}: content/{TERMS_FILE.as_posix()}: {EXAMPLE_TERM}",
        ])
        self.assertEqual(self.snapshot(), before)

    def test_remove_deletes_the_examples_and_keeps_every_other_entry_whole(self) -> None:
        original = json.loads((self.content / TERMS_FILE).read_text(encoding="utf-8"))["terms"]
        code, output, errors = self.run_script("remove", "--module", str(self.module))
        self.assertEqual(code, 0, errors)
        self.assertTrue(output.startswith("Removed: "))
        self.assertFalse((self.content / MARKDOWN_EXAMPLE).exists())
        self.assertTrue((self.content / MARKDOWN_KEPT).is_file())
        terms = json.loads((self.content / TERMS_FILE).read_text(encoding="utf-8"))["terms"]
        self.assertEqual(terms, [term for term in original if term["term"] != EXAMPLE_TERM])

    def test_a_second_remove_finds_no_examples_and_changes_nothing(self) -> None:
        self.run_script("remove", "--module", str(self.module))
        after_first = self.snapshot()
        code, output, errors = self.run_script("remove", "--module", str(self.module))
        self.assertEqual(code, 0, errors)
        self.assertEqual(output.strip(), "No examples.")
        self.assertEqual(self.snapshot(), after_first)

    def test_a_json_document_that_does_not_parse_is_left_alone(self) -> None:
        broken = self.content / "broken.json"
        broken.write_text("{ not json", encoding="utf-8")
        code, _output, errors = self.run_script("remove", "--module", str(self.module))
        self.assertEqual(code, 0, errors)
        self.assertEqual(broken.read_text(encoding="utf-8"), "{ not json")

    def test_without_modules_given_the_places_file_names_them_and_a_module_inside_the_engine_is_left_out(self) -> None:
        engine = self.root / "engine"
        engine_module = engine / "modules" / ENGINE_MODULE_NAME
        write_module(engine_module)
        wired = self.root / "wired"
        places = places_of(self.root / "profile", engine, {path_key(self.module): self.module, path_key(engine_module): engine_module})
        write_text(wired / PLACES_FILE_NAME, render_json_object(places.to_dict()))
        code, output, errors = self.run_script("list", environ={WIRED_FOLDER_VARIABLE: str(wired)})
        self.assertEqual(code, 0, errors)
        self.assertEqual(len(output.splitlines()), 2)
        self.assertNotIn(ENGINE_MODULE_NAME, output)

    def test_no_module_and_no_wired_folder_is_a_usage_error(self) -> None:
        code, output, errors = self.run_script("list")
        self.assertEqual(code, USAGE_EXIT_CODE)
        self.assertEqual(output, "")
        self.assertTrue(errors)


if __name__ == "__main__":
    unittest.main()

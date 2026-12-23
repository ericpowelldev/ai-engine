"""Tests of the script `context`, run in-process on a temporary engine root, a temporary home, and a profile that loads fixture modules, with the places file written for the test."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, files_under, module_text_of, profile_parts, stock_limits, write_json, write_stock_profile, write_text
from baseline.file_names import ENGINE_VERSION_FILE_NAME, MODULES_FOLDER_NAME, PLACES_PATH, PROFILE_FILE_NAME
from baseline.features.modules.module_code import import_module_file
from baseline.features.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.features.entry.script_output import USAGE_EXIT_CODE
from baseline.features.wired_folder.places import places_of
from lib.files.files import render_json_object
from lib.names.names import path_key

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
SCRIPT = MODULE_FOLDER / "content" / "skills" / "entry" / "scripts" / "entry_context.py"
FIXTURES = MODULE_FOLDER / "__fixtures__" / "content" / "skills" / "entry" / "scripts"
HANDLER = "recipes"
BRINGER = "bakery-notes"
ENGINE_MODULE = "shelf"
CONTENT_TYPE = "notes"
CLASHING_NAME = "Packet"

# VARIABLES ---------------------------------------------------------------- #

CONTEXT = import_module_file(SCRIPT)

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
        write_json(self.profile / PROFILE_FILE_NAME, {"name": "bakery", **profile_parts([{"path": str(folder)} for folder in folders.values()])})
        self.wired = self.root / "wired"
        write_text(self.wired / PLACES_PATH, render_json_object(places_of(self.profile, self.engine, {path_key(folder): folder for folder in folders.values()}).to_dict()))
        self.handler_text = module_text_of(folders[HANDLER])
        self.bringer_text = module_text_of(folders[BRINGER])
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
        self.assertIn(f"handled by {self.handler_text}", self.section(output, "Content-type")[0])
        places = self.section(output, "Places")
        self.assertEqual(places, [
            f"- {self.handler_text}: {self.modules / HANDLER / 'content' / CONTENT_TYPE} (exists)",
            f"- {self.bringer_text}: {self.modules / BRINGER / 'content' / CONTENT_TYPE} (exists)",
        ])
        self.assertEqual(self.written_files(), before)

    def test_the_limits_in_effect_are_those_of_the_content_type_and_the_general_ones_that_apply(self) -> None:
        general = stock_limits()["general"]
        shown = {name: f"- general.{name}: {general[name] or CONTEXT.NO_LIMIT} ({holds})" for name, holds in CONTEXT.GENERAL_HOLDS.items()}
        self.assertEqual(self.section(self.run_script(CONTENT_TYPE)[1], "Limits"), list(shown.values()))
        entries = [{"path": str(folder)} for folder in self.folders.values()]
        limits = {CONTENT_TYPE: {"body": 88}, "general": {"description": 0}}
        write_json(self.profile / PROFILE_FILE_NAME, {"name": "bakery", **profile_parts(entries), "limits": limits})
        self.assertEqual(
            self.section(self.run_script(CONTENT_TYPE)[1], "Limits"),
            [
                f"- {CONTENT_TYPE}.body: 88",
                f"- general.description: {CONTEXT.NO_LIMIT} ({CONTEXT.GENERAL_HOLDS['description']})",
                shown["always_on_total"],
                shown["hard_cap"],
                shown["cut_percent"],
            ],
        )

    def test_a_nested_limit_is_named_in_full_and_a_stated_body_replaces_the_general_one(self) -> None:
        limits = {"activities": {"rule": {"entry": 5}}, "general": {"body": 6, "hard_cap": 7}}
        self.assertEqual([row[:2] for row in CONTEXT.limit_rows(limits, "activities")], [("activities.rule.entry", 5), ("general.body", 6), ("general.hard_cap", 7)])
        limits = {"notes": {"body": 3}, "general": {"body": 6, "body_amended": 8, "hard_cap": 7}}
        self.assertEqual([row[:2] for row in CONTEXT.limit_rows(limits, "notes")], [("notes.body", 3), ("general.hard_cap", 7)])
        limits["notes"] = {"body_amended": 9}
        self.assertEqual([row[:2] for row in CONTEXT.limit_rows(limits, "notes")], [("notes.body_amended", 9), ("general.body", 6), ("general.hard_cap", 7)])

    def test_the_entries_that_hold_every_word_of_the_keyword_show_whether_each_is_in_effect(self) -> None:
        self.assertEqual(self.section(self.run_script(CONTENT_TYPE, "dough")[1], "Entries that hold"), [f"- Proofing: module {self.handler_text}, in effect"])
        self.assertEqual(
            self.section(self.run_script(CONTENT_TYPE, "paper", "bag")[1], "Entries that hold"),
            [f"- {CLASHING_NAME}: module {self.handler_text}, not in effect", f"- {CLASHING_NAME}: module {self.bringer_text}, in effect"],
        )
        for keyword in (("doug",), ("dough", "oven")):
            with self.subTest(keyword=keyword):
                self.assertEqual(self.section(self.run_script(CONTENT_TYPE, *keyword)[1], "Entries that hold"), ["(none)"])

    def test_a_validator_that_cannot_load_has_its_problem_printed_under_the_entries(self) -> None:
        write_text(self.folders[HANDLER] / "features" / "notes" / "validate.py", "raise RuntimeError('broken validator')\n")
        code, output, errors = self.run_script(CONTENT_TYPE)
        self.assertEqual(code, 0, errors)
        shown = self.section(output, "Entries that hold")
        self.assertEqual(len(shown), 1)
        self.assertIn("validator failed to load", shown[0])
        self.assertIn("broken validator", shown[0])

    def test_a_name_that_two_modules_define_is_listed_with_the_later_module_in_effect(self) -> None:
        clashes = self.section(self.run_script(CONTENT_TYPE)[1], "Names that two modules define")
        self.assertEqual(clashes, [f"- {CLASHING_NAME}: modules {self.handler_text}, {self.bringer_text}; in effect: {self.bringer_text}"])

    def test_a_shared_document_matches_once_as_itself_and_is_no_clash(self) -> None:
        sharing = {CONTEXT.SHARED_FIELD: {"voice": "Speak plainly."}}
        early = [CONTEXT.ListedEntry(name, "early", sharing) for name in ("Fold", "Proof")]
        late = [CONTEXT.ListedEntry("Fold", "late", sharing)]
        listed = [*early, *CONTEXT.shared_entries(early), *late, *CONTEXT.shared_entries(late)]
        in_effect = CONTEXT.module_in_effect(listed)
        name = CONTEXT.part_name(CONTEXT.SHARED_FOLDER, "voice")
        self.assertEqual(CONTEXT.match_lines(listed, in_effect, "plainly")[2:], [f"- {name}: module early, in effect", f"- {name}: module late, in effect"])
        self.assertEqual(CONTEXT.clash_lines(listed, in_effect)[2:], ["- Fold: modules early, late; in effect: late"])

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
            ([CONTENT_TYPE], {**self.environ, WIRED_FOLDER_VARIABLE: str(self.root / "elsewhere")}),
        )
        for arguments, environ in cases:
            with self.subTest(arguments=arguments):
                code, output, errors = self.run_script(*arguments, environ=environ)
                self.assertEqual(code, USAGE_EXIT_CODE)
                self.assertEqual(output, "")
                self.assertTrue(errors)


if __name__ == "__main__":
    unittest.main()

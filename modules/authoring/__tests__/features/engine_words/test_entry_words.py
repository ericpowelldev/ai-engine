"""Tests of running a word of the engine's entry script from a module's script."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from baseline.features.entry.script_output import USAGE_EXIT_CODE
from baseline.features.launching.variables import BRAND_VARIABLE, PROFILE_FOLDER_VARIABLE, PROJECT_PROFILE_FOLDER_VARIABLE
from baseline.features.modules.module_code import import_module_file
from lib.runs.runs import BRAND_OPTION, PROFILE_OPTION, PROJECT_PROFILE_OPTION

MODULE_FOLDER = Path(__file__).resolve().parents[3]

entry_words = import_module_file(MODULE_FOLDER / "features" / "engine_words" / "entry_words.py")
run_entry_word, with_session_options = entry_words.run_entry_word, entry_words.with_session_options

# CONSTANTS ---------------------------------------------------------------- #

SESSION = {PROFILE_FOLDER_VARIABLE: "/profile", BRAND_VARIABLE: "brand-a", PROJECT_PROFILE_FOLDER_VARIABLE: "/project"}

# HELPERS ---------------------------------------------------------------- #


def run_with_stub(allowed, argv, environ):
    """Run the word with the entry script's module swapped for one that records its arguments, and give the exit code, the module names asked for, and the arguments."""
    seen = []
    stub = SimpleNamespace(main=lambda arguments: seen.append(arguments) or 7)
    with mock.patch.object(entry_words.importlib, "import_module", return_value=stub) as imported:
        code = run_entry_word(allowed, argv, environ)
    return code, [call.args[0] for call in imported.call_args_list], seen


# CORE - ENTRY WORDS TESTS ---------------------------------------------------------------- #


class EntryWordsTest(unittest.TestCase):
    def test_a_word_that_the_module_does_not_allow_or_no_word_is_refused_with_the_usage_code(self) -> None:
        for argv in (["launch", "--profile", "/p"], []):
            with self.subTest(argv=argv), contextlib.redirect_stderr(io.StringIO()) as error:
                code, imported, _seen = run_with_stub(("wire",), argv, {})
            self.assertEqual(USAGE_EXIT_CODE, code)
            self.assertEqual([], imported)
            self.assertIn("wire", error.getvalue())

    def test_an_allowed_word_runs_the_script_of_that_word_with_the_rest_of_the_arguments_and_gives_its_exit_code(self) -> None:
        code, imported, seen = run_with_stub(("create-module",), ["create-module", "--folder", "/m"], {})
        self.assertEqual(7, code)
        self.assertEqual(["baseline.features.entry.scripts.create_module"], imported)
        self.assertEqual([["--folder", "/m"]], seen)

    def test_wire_takes_each_option_that_the_arguments_leave_out_from_the_session(self) -> None:
        _code, _imported, seen = run_with_stub(("wire",), ["wire", "--dry-run"], SESSION)
        self.assertEqual([["--dry-run", PROFILE_OPTION, "/profile", BRAND_OPTION, "brand-a", PROJECT_PROFILE_OPTION, "/project"]], seen)

    def test_an_option_that_the_arguments_give_is_kept_and_an_unset_variable_adds_nothing(self) -> None:
        completed = with_session_options([PROFILE_OPTION, "/mine"], {PROFILE_FOLDER_VARIABLE: "/profile", BRAND_VARIABLE: "brand-a"})
        self.assertEqual([PROFILE_OPTION, "/mine", BRAND_OPTION, "brand-a"], completed)

    def test_a_word_other_than_wire_gets_its_arguments_as_given(self) -> None:
        _code, _imported, seen = run_with_stub(("register",), ["register", "/folder"], SESSION)
        self.assertEqual([["/folder"]], seen)


if __name__ == "__main__":
    unittest.main()

"""Tests of the engine's entry script: its words, the refusal of an old Python, the syntax an old Python reads, and the engine root it runs from."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, link_engine_parts, profile_parts, write_json, write_stock_profile
from baseline.file_names import BASELINE_FOLDER_NAME, ENGINE_VERSION_FILE_NAME, LIB_FOLDER_NAME, LOCAL_FOLDER_NAME, MODULE_FILE_NAME, MODULES_FOLDER_NAME, PROFILE_FILE_NAME
from baseline.features.profiles.profile_file import ENGINE_PATH_PREFIX
from baseline.features.entry.python_version import MINIMUM_PYTHON_VERSION
from baseline.features.entry.script_output import START_FAILURE_EXIT_CODE
from lib.__tests__.environments import system_variables
from lib.files.python_file import load_python_file
from lib.runs.runs import ENTRY_SCRIPT_FILE_NAME

# CONSTANTS ---------------------------------------------------------------- #

ENTRY_SCRIPT = ENGINE_SOURCE_ROOT / ENTRY_SCRIPT_FILE_NAME
TIMEOUT_SECONDS = 60

# VARIABLES ---------------------------------------------------------------- #

ENGINE = load_python_file(ENTRY_SCRIPT, "engine_entry_script")

# CORE - ENTRY SCRIPT TESTS ---------------------------------------------------------------- #


class EntryScriptTest(unittest.TestCase):
    def test_the_engines_ignore_file_keeps_the_engines_local_folder_out_of_version_control(self) -> None:
        lines = [line.strip() for line in (ENGINE_SOURCE_ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()]
        self.assertIn(f"{LOCAL_FOLDER_NAME}/", lines)

    def test_each_word_names_a_script_of_the_baseline(self) -> None:
        for word in ENGINE.SCRIPT_WORDS:
            with self.subTest(word=word):
                self.assertTrue((ENGINE_SOURCE_ROOT / BASELINE_FOLDER_NAME / "features" / "entry" / "scripts" / f"{word.replace('-', '_')}.py").is_file())

    def test_each_word_reaches_its_script(self) -> None:
        for word in ENGINE.SCRIPT_WORDS:
            with self.subTest(word=word):
                with contextlib.redirect_stdout(io.StringIO()) as out, self.assertRaises(SystemExit) as raised:
                    ENGINE.main([word, "--help"])
                self.assertEqual(raised.exception.code, 0)
                self.assertIn("usage:", out.getvalue())
                self.assertIn(word, out.getvalue())

    def test_an_unknown_word_or_none_prints_every_word_and_gives_the_start_failure_code(self) -> None:
        for argv in (["nope"], []):
            with self.subTest(argv=argv):
                with contextlib.redirect_stderr(io.StringIO()) as err:
                    code = ENGINE.main(argv)
                self.assertEqual(code, START_FAILURE_EXIT_CODE)
                listed = [line.strip() for line in err.getvalue().splitlines()]
                for word in ENGINE.SCRIPT_WORDS:
                    self.assertIn(word, listed)
                if argv:
                    self.assertIn("nope", err.getvalue())

    def test_a_python_older_than_the_minimum_is_refused_with_one_line(self) -> None:
        minimum = tuple(MINIMUM_PYTHON_VERSION)
        older = (minimum[0] - 1, 0, 0)
        with self.assertRaises(SystemExit) as raised:
            ENGINE.main(["wire"], version=older)
        self.assertEqual(raised.exception.code, ENGINE.python_refusal(older, minimum))
        self.assertEqual(len(raised.exception.code.splitlines()), 1)
        self.assertIsNone(ENGINE.python_refusal(minimum + (0,), minimum))
        self.assertIsNone(ENGINE.python_refusal((minimum[0], minimum[1] + 1, 0), minimum))
        self.assertEqual(ENGINE.minimum_python_version(), minimum)

    def test_the_entry_script_holds_no_syntax_an_old_python_cannot_read(self) -> None:
        tree = ast.parse(ENTRY_SCRIPT.read_text(encoding="utf-8"))
        nodes = list(ast.walk(tree))
        self.assertFalse([node for node in nodes if isinstance(node, (ast.JoinedStr, ast.AnnAssign))])
        self.assertFalse([node for node in nodes if isinstance(node, ast.FunctionDef) and node.returns is not None])
        self.assertFalse([node for node in nodes if isinstance(node, ast.arg) and node.annotation is not None])

    def test_the_entry_script_runs_the_engine_of_a_root_made_of_links(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(os.path.abspath(temporary))
            engine = link_engine_parts(base / "engine", (BASELINE_FOLDER_NAME, LIB_FOLDER_NAME, ENGINE_VERSION_FILE_NAME, ENTRY_SCRIPT_FILE_NAME))
            write_json(engine / MODULES_FOLDER_NAME / "tidy" / MODULE_FILE_NAME, {"name": "tidy"})
            write_stock_profile(engine)
            shop = base / "profiles" / "shop"
            write_json(shop / PROFILE_FILE_NAME, {"name": "shop", **profile_parts([{"path": f"{ENGINE_PATH_PREFIX}{MODULES_FOLDER_NAME}/tidy"}])})
            home = base / "home"
            home.mkdir()
            done = subprocess.run(
                [sys.executable, str(engine / ENTRY_SCRIPT_FILE_NAME), "load-order", "--profile", str(shop)],
                cwd=str(base),
                env={**system_variables(), "HOME": str(home), "PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1"},
                capture_output=True,
                text=True,
                timeout=TIMEOUT_SECONDS,
            )
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn(str(engine / MODULES_FOLDER_NAME / "tidy"), done.stdout)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()

"""Tests of the script that creates a module, in temporary folders only."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import write_json
from baseline.file_names import ENGINE_ROOT, MODULE_FILE_NAME, PROFILE_FILE_NAME
from baseline.features.entry.scripts import create_module as create_module_script
from baseline.features.entry.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_MODULE = "baseline.features.entry.scripts.create_module"
TIMEOUT_SECONDS = 60

# CORE - CREATE MODULE SCRIPT TESTS ---------------------------------------------------------------- #


class CreateModuleScriptTest(unittest.TestCase):
    def run_script(self, *arguments: str) -> "subprocess.CompletedProcess[str]":
        """Run the script as a subprocess from the engine's folder."""
        return subprocess.run(
            [sys.executable, "-m", SCRIPT_MODULE, *arguments],
            cwd=str(ENGINE_ROOT), capture_output=True, text=True, timeout=TIMEOUT_SECONDS,
        )

    def test_creates_the_module_and_prints_its_name_in_the_profile(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            write_json(root / "profile" / PROFILE_FILE_NAME, {})
            done = self.run_script("--folder", str(root / "recipes"), "--name", "recipes", "--profile", str(root / "profile"))
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn(": recipes", done.stdout)
            self.assertTrue((root / "recipes" / MODULE_FILE_NAME).is_file())

    def test_main_returns_the_code_and_does_not_exit(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            environ = {"HOME": str(root), "USERPROFILE": str(root)}
            with contextlib.redirect_stdout(io.StringIO()):
                done = create_module_script.main(["--folder", str(root / "recipes"), "--name", "recipes"], environ)
                self.assertEqual(done, 0)
                with contextlib.redirect_stderr(io.StringIO()):
                    refused = create_module_script.main(["--folder", str(root / "no" / "recipes"), "--name", "recipes"], environ)
            self.assertEqual(refused, FAILURE_EXIT_CODE)
            self.assertTrue((root / "recipes" / MODULE_FILE_NAME).is_file())

    def test_an_abbreviated_option_is_refused_and_the_usage_names_the_entry_script(self) -> None:
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as refused:
            create_module_script.parse_arguments(["--fol", "x", "--name", "n"])
        self.assertEqual(refused.exception.code, USAGE_EXIT_CODE)
        self.assertTrue(stderr.getvalue().startswith(f"usage: engine.py {create_module_script.SCRIPT_NAME}"))

    def test_a_call_without_the_folder_flag_fails_and_names_it(self) -> None:
        done = self.run_script("--name", "recipes")
        self.assertNotEqual(done.returncode, 0)
        self.assertRegex(done.stderr, r"required:.*--folder")

    def test_a_call_without_the_name_flag_fails_and_names_it(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            done = self.run_script("--folder", str(Path(temporary) / "recipes"))
        self.assertNotEqual(done.returncode, 0)
        self.assertRegex(done.stderr, r"required:.*--name")

    def test_a_refused_call_exits_with_the_failure_code_and_the_problem(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            done = self.run_script("--folder", str(Path(temporary) / "no" / "recipes"), "--name", "recipes")
            self.assertEqual(done.returncode, FAILURE_EXIT_CODE)
            self.assertIn("does not exist", done.stderr)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()

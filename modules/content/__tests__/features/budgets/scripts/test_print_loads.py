"""Tests of the script `loads`: it prints the loads file of a wired folder, its exit code with `--check`, and a missing wired folder or loads file."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import write_json
from baseline.features.launching.variables import MODULE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from baseline.features.entry.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE
from baseline.features.modules.module_code import import_module_file
from baseline.features.wired_folder.places import places_of
from baseline.file_names import PLACES_PATH
from lib.names.names import path_key, path_words

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[4]
SCRIPT_FOLDER = MODULE_FOLDER / "features" / "budgets" / "scripts"
# The folder of the module that the script is started for, as engine.py run sets it, and the key that names its files in the wired folder.
MODULE_KEY = path_key(MODULE_FOLDER)
WIRED_MODULE = f"engine/modules/{path_words(MODULE_FOLDER)}"
ENTRY = {MODULE_FOLDER_VARIABLE: str(MODULE_FOLDER)}

# VARIABLES ---------------------------------------------------------------- #

print_loads = import_module_file(SCRIPT_FOLDER / "print_loads.py")

# HELPERS ---------------------------------------------------------------- #


def load(path: str, chars: int, over: bool, exempt: bool = False) -> dict:
    """Build one judged load of the loads file."""
    return {"path": path, "module": "bakery", "module_folder": "/shop/bakery", "module_label": "Bakery", "content_type": "notes", "part": "body", "chars": chars, "limit": 50, "exempt": exempt, "over": over}


# CORE - TESTS ---------------------------------------------------------------- #


class PrintLoadsTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.wired = Path(temporary.name)
        write_json(self.wired / PLACES_PATH, places_of(self.wired / "profile", self.wired / "engine", {MODULE_KEY: MODULE_FOLDER}).to_dict())

    def write_loads(self, loads: list, totals: list) -> None:
        """Write a loads file into the temporary wired folder."""
        target = self.wired / WIRED_MODULE / print_loads.LOADS_FILE_NAME
        target.parent.mkdir(parents=True)
        target.write_text(json.dumps({"headroom_percent": 0, "loads": loads, "always_on_totals": totals}), encoding="utf-8")

    def run_script(self, argv: list, environ: dict) -> tuple:
        """Run the script, giving its exit code and what it printed."""
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(io.StringIO()):
            code = print_loads.main(argv, environ)
        return code, printed.getvalue().splitlines()

    def test_the_session_s_wired_folder_is_read_and_check_exits_one_for_a_load_over_its_limit(self) -> None:
        self.write_loads([load("a.md", 60, True), load("b.md", 10, False, exempt=True)], [])
        code, lines = self.run_script(["--check"], {**ENTRY, WIRED_FOLDER_VARIABLE: str(self.wired)})
        self.assertEqual(code, FAILURE_EXIT_CODE)
        self.assertTrue(lines[0].endswith("OVER") and lines[1].endswith("exempt"))
        self.assertEqual(lines[-1], "over its limit: body of notes (module /shop/bakery (Bakery), a.md): 60 of 50")
        self.assertNotIn("bakery,", "".join(lines))

    def test_an_always_on_total_over_its_limit_fails_the_check_and_without_check_the_exit_is_zero(self) -> None:
        self.write_loads([load("a.md", 10, False)], [{"path": "main.md", "chars": 90, "limit": 80, "over": True}])
        session = {**ENTRY, WIRED_FOLDER_VARIABLE: str(self.wired)}
        self.assertEqual(self.run_script(["--check"], session)[0], FAILURE_EXIT_CODE)
        self.assertEqual(self.run_script([], session)[0], 0)

    def test_no_wired_folder_no_module_folder_or_no_loads_file_of_the_module_exit_with_the_usage_code(self) -> None:
        self.assertEqual(self.run_script([], ENTRY)[0], USAGE_EXIT_CODE)
        wired = {WIRED_FOLDER_VARIABLE: str(self.wired)}
        self.assertEqual(self.run_script([], {**ENTRY, **wired})[0], USAGE_EXIT_CODE)
        self.write_loads([load("a.md", 10, False)], [])
        self.assertEqual(self.run_script([], wired)[0], USAGE_EXIT_CODE)
        self.assertEqual(self.run_script([], {**wired, MODULE_FOLDER_VARIABLE: str(MODULE_FOLDER.parent / "other-module")})[0], USAGE_EXIT_CODE)


if __name__ == "__main__":
    unittest.main()

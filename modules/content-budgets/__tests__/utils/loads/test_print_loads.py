"""Tests of the script `loads`: it prints the loads file of a wired folder, its exit code with `--check`, and a missing wired folder or loads file."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

from baseline.launching.variables import ENTRY_NAME_VARIABLE, WIRED_FOLDER_VARIABLE
from baseline.scripts.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
SCRIPT_FOLDER = MODULE_FOLDER / "utils" / "loads"
# The entry name that the script is started under, and its variable as `run.sh run` sets it.
ENTRY_NAME = "budgets-entry"
ENTRY = {ENTRY_NAME_VARIABLE: ENTRY_NAME}

# HELPERS ---------------------------------------------------------------- #


def load_script():
    """Import the script with its folder on the path, as it runs, writing no bytecode beside it."""
    sys.path.insert(0, str(SCRIPT_FOLDER))
    writes_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location("content_budgets_print_loads", SCRIPT_FOLDER / "print_loads.py")
        loaded = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(loaded)
    finally:
        sys.dont_write_bytecode = writes_bytecode
        sys.path.remove(str(SCRIPT_FOLDER))
    return loaded


def load(path: str, chars: int, over: bool, exempt: bool = False) -> dict:
    """Build one judged load of the loads file."""
    return {"path": path, "module": "bakery", "content_type": "notes", "part": "body", "chars": chars, "limit": 50, "exempt": exempt, "over": over}


# VARIABLES ---------------------------------------------------------------- #

print_loads = load_script()

# CORE - TESTS ---------------------------------------------------------------- #


class PrintLoadsTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.wired = Path(temporary.name)

    def write_loads(self, loads: list, totals: list) -> None:
        """Write a loads file into the temporary wired folder."""
        target = self.wired / print_loads.loads_path(ENTRY_NAME)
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
        self.assertEqual(lines[-1], "over its limit: body of notes (module bakery, a.md): 60 of 50")

    def test_an_always_on_total_over_its_limit_fails_the_check_and_without_check_the_exit_is_zero(self) -> None:
        self.write_loads([load("a.md", 10, False)], [{"path": "main.md", "chars": 90, "limit": 80, "over": True}])
        self.assertEqual(self.run_script(["--wired", str(self.wired), "--check"], ENTRY)[0], FAILURE_EXIT_CODE)
        self.assertEqual(self.run_script(["--wired", str(self.wired)], ENTRY)[0], 0)

    def test_no_wired_folder_no_entry_name_or_no_loads_file_of_the_entry_exit_with_the_usage_code(self) -> None:
        self.assertEqual(self.run_script([], ENTRY)[0], USAGE_EXIT_CODE)
        self.assertEqual(self.run_script(["--wired", str(self.wired)], ENTRY)[0], USAGE_EXIT_CODE)
        self.write_loads([load("a.md", 10, False)], [])
        self.assertEqual(self.run_script(["--wired", str(self.wired)], {})[0], USAGE_EXIT_CODE)
        self.assertEqual(self.run_script(["--wired", str(self.wired)], {ENTRY_NAME_VARIABLE: "other-entry"})[0], USAGE_EXIT_CODE)


if __name__ == "__main__":
    unittest.main()

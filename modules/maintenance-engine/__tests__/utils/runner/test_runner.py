"""Tests of the scripts of an audit run: the settings in effect and the run folder in a session of a temporary profile, the inventory of a temporary engine with this module's audit items, and the gate over ledgers that pass and fail."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from typing import Callable, List, Optional, Tuple

from baseline.__tests__.engine_test_helpers import link_engine_parts, write_json, write_stock_profile
from baseline.file_names import BASELINE_FOLDER_NAME, ENGINE_VERSION_FILE_NAME, LIB_FOLDER_NAME, LOAD_ORDER_FILE_NAME, MODULE_FILE_NAME, PLACES_FILE_NAME, PROFILE_FILE_NAME
from baseline.launching.variables import ENGINE_ROOT_VARIABLE, MODULE_FOLDER_VARIABLE, PROFILE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from baseline.scripts.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE
from baseline.wired_folder.places import places_of
from lib.files.files import render_json_object
from lib.files.python_file import load_python_file
from lib.forms.audit_items import read_audit_items
from lib.names.names import path_key
from lib.runs.runs import ENTRY_SCRIPT_FILE_NAME

MODULE_FOLDER = Path(__file__).resolve().parents[3]
RUN_FOLDER = MODULE_FOLDER / "utils" / "runner"

gate = load_python_file(RUN_FOLDER / "gate.py", once=True)
inventory = load_python_file(RUN_FOLDER / "inventory.py", once=True)
run_folder = load_python_file(RUN_FOLDER / "run_folder.py", once=True)
runner_settings = load_python_file(RUN_FOLDER / "runner_settings.py", once=True)

# CONSTANTS ---------------------------------------------------------------- #

DEFAULTS = json.loads((MODULE_FOLDER / "module.json").read_text(encoding="utf-8"))["options"]
MODULE_KEY = path_key(MODULE_FOLDER)
AREA_CHARS = 200

# HELPERS ---------------------------------------------------------------- #


def run_script(main: Callable[..., int], *arguments) -> Tuple[int, str, str]:
    """Run a script's main in this process, giving its exit code, standard output, and standard error."""
    out, error = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(error):
        code = main(*arguments)
    return code, out.getvalue(), error.getvalue()


def write_text(path: Path, text: str) -> None:
    """Write a text file, creating the folders above it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class SessionFolders:
    """A temporary engine, a profile that loads this module, and the environment of a session in it."""

    def __init__(self, root: Path) -> None:
        home = root / "home"
        home.mkdir()
        self.engine = link_engine_parts(root / "engine", (BASELINE_FOLDER_NAME, LIB_FOLDER_NAME, ENGINE_VERSION_FILE_NAME, ENTRY_SCRIPT_FILE_NAME))
        write_stock_profile(self.engine, [str(MODULE_FOLDER)])
        self.profile = root / "profiles" / "workshop"
        write_json(self.profile / PROFILE_FILE_NAME, {"name": "workshop"})
        places = places_of(self.profile, self.engine, {MODULE_KEY: MODULE_FOLDER})
        self.module_data = Path(places.module_data_folder) / MODULE_KEY
        wired = root / "wired"
        write_text(wired / PLACES_FILE_NAME, render_json_object(places.to_dict()))
        self.environ = {
            ENGINE_ROOT_VARIABLE: str(self.engine),
            MODULE_FOLDER_VARIABLE: str(MODULE_FOLDER),
            PROFILE_FOLDER_VARIABLE: str(self.profile),
            WIRED_FOLDER_VARIABLE: str(wired),
            "HOME": str(home),
            "USERPROFILE": str(home),
        }

    def set_options(self, options: dict) -> None:
        """Set this module's options in the profile's load order."""
        write_json(self.profile / LOAD_ORDER_FILE_NAME, {"modules": [{"path": str(MODULE_FOLDER), "options": options}]})


# CORE - TESTS ---------------------------------------------------------------- #


class SessionScriptsTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.session = SessionFolders(Path(os.path.realpath(temporary.name)))

    def test_the_settings_in_effect_are_printed_with_the_profile_laid_over_the_defaults(self) -> None:
        self.session.set_options({"tiers": {"reader": "lg"}})
        code, out, error = run_script(runner_settings.main, [], self.session.environ)
        self.assertEqual(code, 0, error)
        lines = out.splitlines()
        self.assertTrue(any(line.startswith('tiers.reader = "lg"  [') for line in lines), lines)
        self.assertTrue(any(line.startswith(f"tiers.verifier = {json.dumps(DEFAULTS['tiers']['verifier'])}  [") for line in lines), lines)
        self.assertTrue(any(line.startswith(f"area_chars = {DEFAULTS['area_chars']}  [") for line in lines), lines)

    def test_a_tier_that_is_no_worker_tier_is_reported_and_fails(self) -> None:
        self.session.set_options({"tiers": {"verifier": "huge"}})
        code, _out, error = run_script(runner_settings.main, [], self.session.environ)
        self.assertEqual(code, FAILURE_EXIT_CODE)
        self.assertIn("tiers.verifier", error)

    def test_outside_a_session_the_settings_are_the_defaults_with_the_module_file_as_source(self) -> None:
        code, out, error = run_script(runner_settings.main, [], {})
        self.assertEqual(code, 0, error)
        lines = out.splitlines()
        self.assertTrue(any(line.startswith(f"area_chars = {DEFAULTS['area_chars']}  [{MODULE_FILE_NAME}]") for line in lines), lines)
        self.assertTrue(all(line.endswith(f"[{MODULE_FILE_NAME}]") for line in lines), lines)

    def test_without_a_session_the_run_folder_is_refused(self) -> None:
        self.assertEqual(run_script(run_folder.main, [], {})[0], USAGE_EXIT_CODE)

    def test_each_run_folder_is_new_and_empty_in_the_module_data_folder_of_the_session(self) -> None:
        first, second = (Path(run_script(run_folder.main, [], self.session.environ)[1].strip()) for _ in range(2))
        self.assertNotEqual(first, second)
        for folder in (first, second):
            self.assertTrue(folder.is_dir())
            self.assertEqual(list(folder.iterdir()), [])
            self.assertIn(self.session.module_data, folder.parents)


class InventoryAndGateTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))
        self.session = SessionFolders(self.root)
        self.engine = self.root / "made-up-engine"
        write_text(self.engine / "README.md", "# A made-up engine\n\nIt bakes bread.\n")
        write_text(self.engine / "lib" / "big.md", "".join(f"Line {number} of a long document.\n" for number in range(1, 21)))
        write_text(self.engine / "lib" / "__fixtures__" / "left-out.md", "left out\n")
        write_text(self.engine / "modules" / "stock" / "README.md", "# A stock module\n")
        self.inventory_file = self.root / "run" / "inventory.json"
        code, _out, error = self.run_inventory(AREA_CHARS, "--out", str(self.inventory_file))
        self.assertEqual(code, 0, error)
        self.inventory = json.loads(self.inventory_file.read_text(encoding="utf-8"))
        self.ledgers = self.inventory_file.parent

    def run_inventory(self, area_chars: Optional[object], *arguments: str) -> Tuple[int, str, str]:
        """Run the inventory of the temporary engine with the option `area_chars` set in the session's profile."""
        self.session.set_options({"area_chars": area_chars})
        return run_script(inventory.main, ["--root", str(self.engine), *arguments], self.session.environ)

    def write_full_ledgers(self, findings: List[dict]) -> None:
        """Write a ledger for each area that reads every run of lines and answers every item with a quote of the area, with the findings given in the first area."""
        for position, area in enumerate(self.inventory["areas"]):
            files_read = [{"path": entry["path"], "first_line": entry["first_line"], "last_line": entry["last_line"]} for entry in area["files"]]
            first = area["files"][0]
            quote = (self.engine / first["path"]).read_text(encoding="utf-8").splitlines()[first["first_line"] - 1]
            answers = [{"item": item["id"], "status": "answered", "evidence": [quote]} for item in area["items"]]
            write_json(self.ledgers / f"{area['id']}.json", {"files_read": files_read, "answers": answers, "findings": findings if position == 0 else []})

    def test_the_inventory_splits_the_engine_outside_modules_into_areas_with_every_item_of_this_module(self) -> None:
        items, problems = read_audit_items(MODULE_FOLDER)
        self.assertEqual(problems, [])
        areas = self.inventory["areas"]
        self.assertGreater(len(areas), 1)
        self.assertTrue(all(area["chars"] <= AREA_CHARS for area in areas))
        self.assertEqual({entry["path"] for area in areas for entry in area["files"]}, {"README.md", "lib/big.md"})
        for area in areas:
            self.assertEqual([item["name"] for item in area["items"]], [item["name"] for item in items])
            self.assertEqual({item["source"] for item in area["items"]}, {MODULE_KEY})

    def test_the_inventory_refuses_an_area_size_that_is_no_whole_number_above_zero(self) -> None:
        for area_chars in (0, "many"):
            with self.subTest(area_chars=area_chars):
                code, _out, error = self.run_inventory(area_chars)
                self.assertEqual(code, USAGE_EXIT_CODE)
                self.assertIn("area_chars", error)

    def test_the_gate_passes_full_ledgers_with_a_verdict_for_each_finding(self) -> None:
        self.write_full_ledgers([{"id": "f1", "summary": "a problem", "file": "README.md", "quote": "It bakes bread."}])
        write_json(self.ledgers / "verdicts.json", {"verdicts": [{"finding": f"{self.inventory['areas'][0]['id']}/f1", "verdict": "kept", "reason": "it holds"}]})
        code, out, _error = run_script(gate.main, [str(self.inventory_file), str(self.ledgers)])
        self.assertEqual(code, 0, out)
        self.assertTrue(out.startswith("passed: "))

    def test_the_gate_refuses_a_missing_ledger_and_a_finding_without_a_verdict(self) -> None:
        self.write_full_ledgers([{"id": "f1", "summary": "a problem", "file": "README.md", "quote": "It bakes bread."}])
        last = self.inventory["areas"][-1]["id"]
        (self.ledgers / f"{last}.json").unlink()
        code, out, _error = run_script(gate.main, [str(self.inventory_file), str(self.ledgers)])
        self.assertEqual(code, FAILURE_EXIT_CODE)
        self.assertIn(f"{last}: no ledger", out)
        self.assertIn("has no verdict of the second reader", out)

    def test_the_gate_refuses_an_inventory_it_cannot_read_or_a_missing_ledger_folder(self) -> None:
        self.assertEqual(run_script(gate.main, [str(self.root / "missing.json"), str(self.ledgers)])[0], USAGE_EXIT_CODE)
        self.assertEqual(run_script(gate.main, [str(self.inventory_file), str(self.root / "no-folder")])[0], USAGE_EXIT_CODE)


if __name__ == "__main__":
    unittest.main()

"""Tests of content-lookup: a temporary profile that loads it, two fixture modules with content and a procedure, and the agent module of a brand wires on a temporary engine root and a temporary home with only the listed issues, and the script `lookup` reads the wired folder's definitions; and the definitions in effect when a piece loaded on demand takes an entry's place."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, stock_brand, wire_temporary_profile
from baseline.content.entry import Entry
from baseline.contributions.collect import OnDemandPiece
from baseline.launching.variables import ENTRY_NAME_VARIABLE, WIRED_FOLDER_VARIABLE
from baseline.scripts.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
FIXTURES = MODULE_FOLDER / "__fixtures__" / "wiring" / "shared"
NOTES_MODULE = FIXTURES / "garden-notes"
EXTRA_MODULE = FIXTURES / "garden-extra"
SCRIPT_FOLDER = MODULE_FOLDER / "utils" / "lookup"
BRAND = stock_brand()
# The profile lists this module under an entry name of its own, so that its definitions file and its script are found by the entry name alone.
ENTRY_NAME = "lookup"

# HELPERS ---------------------------------------------------------------- #


def load_file(name: str, path: Path, folder_on_path: bool = False):
    """Import a file by its path, with its folder on the path when it imports its siblings, writing no bytecode beside it."""
    if folder_on_path:
        sys.path.insert(0, str(path.parent))
    writes_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        loaded = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(loaded)
    finally:
        sys.dont_write_bytecode = writes_bytecode
        if folder_on_path:
            sys.path.remove(str(path.parent))
    return loaded


def run_lookup(argv: list, environ: dict) -> tuple:
    """Run the script `lookup`, giving its exit code and what it printed."""
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(io.StringIO()):
        code = lookup.main(argv, environ)
    return code, printed.getvalue().splitlines()


# VARIABLES ---------------------------------------------------------------- #

lookup = load_file("content_lookup_script", SCRIPT_FOLDER / "lookup.py", folder_on_path=True)
definitions = load_file("content_lookup_definitions", MODULE_FOLDER / "wiring" / "shared" / "definitions.py")

# CORE - TESTS ---------------------------------------------------------------- #


class LookupWiringTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.temporary = tempfile.TemporaryDirectory()
        modules = [
            LoadedModule(MODULE_FOLDER, name=ENTRY_NAME),
            LoadedModule(NOTES_MODULE),
            LoadedModule(EXTRA_MODULE),
            LoadedModule(agent_module_folder(BRAND), settings={"install_plugins": False}),
        ]
        cls.result = wire_temporary_profile(Path(os.path.realpath(cls.temporary.name)), BRAND, modules, profile_name="garden").result
        cls.session = {ENTRY_NAME_VARIABLE: ENTRY_NAME, WIRED_FOLDER_VARIABLE: str(cls.result.wired_folder)}

    @classmethod
    def tearDownClass(cls) -> None:
        cls.temporary.cleanup()

    def test_the_wiring_has_no_issue_and_places_the_definitions_file_by_the_entry_name(self) -> None:
        self.assertEqual(self.result.issues.as_dicts(), [])
        self.assertTrue((self.result.wired_folder / lookup.definitions_path(ENTRY_NAME)).is_file())
        self.assertFalse((self.result.wired_folder / MODULE_FOLDER.name).exists())

    def test_a_script_started_under_another_entry_name_or_none_exits_two(self) -> None:
        for environ in ({WIRED_FOLDER_VARIABLE: str(self.result.wired_folder)}, {**self.session, ENTRY_NAME_VARIABLE: MODULE_FOLDER.name}):
            with self.subTest(environ=environ):
                self.assertEqual(run_lookup(["mint"], environ)[0], USAGE_EXIT_CODE)

    def test_a_replaced_entry_prints_only_the_definition_in_effect_with_its_module_s_folder(self) -> None:
        code, lines = run_lookup(["mint"], self.session)
        self.assertEqual(code, 0)
        self.assertEqual(lines[:2], ["# plants/mint", f"- module {EXTRA_MODULE.name} ({EXTRA_MODULE})"])
        self.assertEqual(json.loads("\n".join(lines[2:])), {"care": "Cut it back each month."})

    def test_a_procedure_is_found_under_the_procedures_and_a_content_type_limits_the_search(self) -> None:
        code, lines = run_lookup(["water-beds"], self.session)
        self.assertEqual((code, lines[0]), (0, "# procedures/water-beds"))
        self.assertEqual(run_lookup(["water-beds", "--content-type", "plants"], self.session)[0], FAILURE_EXIT_CODE)

    def test_an_unknown_name_exits_one_and_an_unknown_content_type_exits_two(self) -> None:
        self.assertEqual(run_lookup(["thyme"], self.session), (FAILURE_EXIT_CODE, []))
        self.assertEqual(run_lookup(["mint", "--content-type", "trees"], self.session)[0], USAGE_EXIT_CODE)

    def test_no_wired_folder_or_one_without_its_places_file_exits_two(self) -> None:
        self.assertEqual(run_lookup(["mint"], {})[0], USAGE_EXIT_CODE)
        with tempfile.TemporaryDirectory() as empty:
            self.assertEqual(run_lookup(["mint", "--wired", empty], {})[0], USAGE_EXIT_CODE)


class DefinitionsInEffectTest(unittest.TestCase):
    def test_a_piece_loaded_on_demand_takes_an_entry_s_place_only_when_another_module_brings_it(self) -> None:
        contributions = SimpleNamespace(
            content={"herbs": (Entry("mint", "a", {"body": "Mint."}), Entry("basil", "a", {"body": "Basil."}))},
            procedures={},
            on_demand=(
                OnDemandPiece("mint", "herbs", "a", "", "Mint.", ()),
                OnDemandPiece("basil", "herbs", "b", "", "Basil from b.", ()),
                OnDemandPiece("sage", "herbs", "c", "", "Sage.", ("*.herb",)),
            ),
        )
        found = definitions.definitions_in_effect(contributions)
        self.assertEqual([(item["name"], item["module"]) for item in found], [("mint", "a"), ("basil", "b"), ("sage", "c")])
        self.assertEqual(found[0]["fields"], {"body": "Mint."})
        self.assertEqual(found[2]["fields"]["filetypes"], ["*.herb"])


if __name__ == "__main__":
    unittest.main()

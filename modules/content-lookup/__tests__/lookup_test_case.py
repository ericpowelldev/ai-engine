"""Helpers of the tests of content-lookup: the fixture modules, a base class that wires a temporary profile loading them, and a runner of the script `lookup`."""

from __future__ import annotations

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, stock_brand, wire_temporary_profile
from baseline.launching.variables import MODULE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from lib.files.python_file import load_python_file
from lib.names.names import path_key

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[1]
FIXTURES = MODULE_FOLDER / "__fixtures__" / "wiring" / "shared"
NOTES_MODULE = FIXTURES / "garden-notes"
EXTRA_MODULE = FIXTURES / "garden-extra"
SCRIPT_FOLDER = MODULE_FOLDER / "utils" / "lookup"
BRAND = stock_brand()
# The key that the engine keys this module by: the one made from its folder's path.
MODULE_KEY = path_key(MODULE_FOLDER)

# VARIABLES ---------------------------------------------------------------- #

lookup = load_python_file(SCRIPT_FOLDER / "lookup.py", "content_lookup_script")

# HELPERS ---------------------------------------------------------------- #


def run_lookup(argv: list, environ: dict) -> tuple:
    """Run the script `lookup`, giving its exit code and what it printed."""
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(io.StringIO()):
        code = lookup.main(argv, environ)
    return code, printed.getvalue().splitlines()


def fixture_fields(module_folder: Path, name: str) -> dict:
    """Give the fields of one plant of a fixture module, as its content file states them without the name."""
    plants = json.loads((module_folder / "content" / "plants" / "plants.json").read_text(encoding="utf-8"))["plants"]
    item = next(plant for plant in plants if plant["name"] == name)
    return {key: value for key, value in item.items() if key != "name"}


# CORE - BASE CLASS ---------------------------------------------------------------- #


class WiredGardenCase(unittest.TestCase):
    """A test case whose class wires a temporary profile that loads this module, the two fixture modules, and a brand's agent module."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.temporary = tempfile.TemporaryDirectory()
        modules = [
            LoadedModule(MODULE_FOLDER),
            LoadedModule(NOTES_MODULE),
            LoadedModule(EXTRA_MODULE),
            LoadedModule(agent_module_folder(BRAND)),
        ]
        cls.result = wire_temporary_profile(Path(os.path.realpath(cls.temporary.name)), BRAND, modules, profile_name="garden").result
        cls.session = {MODULE_FOLDER_VARIABLE: str(MODULE_FOLDER), WIRED_FOLDER_VARIABLE: str(cls.result.wired_folder)}

    @classmethod
    def tearDownClass(cls) -> None:
        cls.temporary.cleanup()

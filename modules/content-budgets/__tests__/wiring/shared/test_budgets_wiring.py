"""Tests of wiring a temporary profile that loads content-budgets, a fixture module that hands procedures and always-on text, and the agent module of a brand, on a temporary engine root and a temporary home: the loads over their limits are the listed issues, and the loads file lists every load."""

# IMPORTS ---------------------------------------------------------------- #

import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, stock_brand, wire_temporary_profile
from baseline.connectors.wire_profile import WireProfileResult

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "wiring" / "shared" / "bakery-notes"
BRAND = stock_brand()
# The profile lists this module under an entry name of its own, so that its loads file is placed by the entry name alone.
ENTRY_NAME = "budgets"
SOURCE = f"module {ENTRY_NAME}"

# Settings under which the fixture's greeting, the description and body of `close-till`, and the body of `open-till` are over their limits less the headroom, and `open-till` is exempt.
HEADROOM_PERCENT = 50
SETTINGS = {
    "load_limits": {"always_on_chars": 8000, "description_chars": 20, "body_chars": 40},
    "content_type_limits": {"notes": {"always_on_chars": 10}},
    "headroom_percent": HEADROOM_PERCENT,
    "exempt_procedures": ["open-till"],
}

# HELPERS ---------------------------------------------------------------- #


def load_file(name: str, path: Path):
    """Import a file by its path, writing no bytecode beside it."""
    spec = importlib.util.spec_from_file_location(name, path)
    loaded = importlib.util.module_from_spec(spec)
    writes_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(loaded)
    finally:
        sys.dont_write_bytecode = writes_bytecode
    return loaded


def over_message(part: str, content_type: str, path: str, size: int, limit: int) -> str:
    """Write the issue of one load over its limit less the headroom."""
    threshold = limit * (100 - HEADROOM_PERCENT) / 100
    return (
        f"the {part} of {content_type} from module {FIXTURE_MODULE.name} in {path} is {size} characters, "
        f"over its limit of {limit} less a headroom of {HEADROOM_PERCENT} percent ({threshold:g})"
    )


def path_of(loads: List[dict], content_type: str, part: str, name: str = "") -> str:
    """Find the file of the one load of a content-type and part whose path names the given text."""
    found = [load["path"] for load in loads if load["content_type"] == content_type and load["part"] == part and name in load["path"]]
    assert len(found) == 1, found
    return found[0]


# VARIABLES ---------------------------------------------------------------- #

FIXTURE = load_file("content_budgets_fixture_connectors", FIXTURE_MODULE / "wiring" / "shared" / "connectors.py")
LOADS_FILE_FORM = load_file("content_budgets_loads_file", MODULE_FOLDER / "utils" / "loads" / "loads_file.py")
LOADS_FILE = LOADS_FILE_FORM.loads_path(ENTRY_NAME)

# CORE - TESTS ---------------------------------------------------------------- #


class BudgetsWiringTest(unittest.TestCase):
    def wire(self, settings: Dict) -> WireProfileResult:
        """Wire the profile with the given settings of this module, the agent module installing no plugin."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        modules = [
            LoadedModule(MODULE_FOLDER, name=ENTRY_NAME, settings=settings),
            LoadedModule(FIXTURE_MODULE),
            LoadedModule(agent_module_folder(BRAND), settings={"install_plugins": False}),
        ]
        return wire_temporary_profile(Path(os.path.realpath(temporary.name)), BRAND, modules).result

    def test_the_loads_over_their_limits_are_the_listed_issues_and_the_loads_file_lists_every_load(self) -> None:
        result = self.wire(SETTINGS)
        data = LOADS_FILE_FORM.read_loads(result.wired_folder, ENTRY_NAME)
        self.assertFalse((result.wired_folder / MODULE_FOLDER.name).exists())
        loads = data["loads"]
        greeting_path = path_of(loads, "notes", "always_on")
        close_description_path = path_of(loads, "procedures", "description", FIXTURE.CLOSE_TILL["name"])
        close_body_path = path_of(loads, "procedures", "body", FIXTURE.CLOSE_TILL["name"])
        limits = SETTINGS["load_limits"]
        expected = [
            over_message("always_on", "notes", greeting_path, len(FIXTURE.GREETING["text"]), SETTINGS["content_type_limits"]["notes"]["always_on_chars"]),
            over_message("description", "procedures", close_description_path, len(FIXTURE.CLOSE_TILL["description"]), limits["description_chars"]),
            over_message("body", "procedures", close_body_path, len(FIXTURE.CLOSE_TILL["body"]), limits["body_chars"]),
        ]
        self.assertEqual(result.issues.as_dicts(), [{"source": SOURCE, "message": message} for message in expected])
        exempt_body = [load for load in loads if load["exempt"]]
        self.assertEqual([load["path"] for load in exempt_body], [path_of(loads, "procedures", "body", FIXTURE.OPEN_TILL["name"])])
        self.assertFalse(exempt_body[0]["over"])
        self.assertEqual(data["always_on_totals"], [{"path": greeting_path, "chars": len(FIXTURE.GREETING["text"]), "limit": limits["always_on_chars"], "over": False}])

    def test_options_that_cannot_be_used_are_an_issue_each_and_no_load_is_judged(self) -> None:
        result = self.wire({**SETTINGS, "headroom_percent": 100, "exempt_procedures": "open-till"})
        own = [issue for issue in result.issues.as_dicts() if issue["source"] == SOURCE]
        self.assertEqual(len(own), 2)
        self.assertTrue(all(issue["message"].endswith("so no load is judged") for issue in own))
        self.assertFalse((result.wired_folder / LOADS_FILE).exists())


if __name__ == "__main__":
    unittest.main()

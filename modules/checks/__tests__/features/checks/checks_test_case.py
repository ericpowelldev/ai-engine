"""The helpers of the neutral tests of running checks: the loaded files of the feature, a declared check, and the test case that runs checks in a temporary folder with a file to write and a folder of sessions."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
SCRIPTS = MODULE_FOLDER / "__fixtures__" / "features" / "checks" / "scripts"
BASE_ENVIRONMENT = {"PATH": os.environ.get("PATH", "")}
SESSION_ID = "session-1"
TIME_LIMIT_SECONDS = 20

# HELPERS ---------------------------------------------------------------- #


def checks_file(name: str):
    """Import a file of the checks inside the module's package, as their runner does."""
    return import_module_file(MODULE_FOLDER / "features" / "checks" / f"{name}.py")


def declared(script: str, **given) -> dict:
    """Build the declaration of one check that runs a fixture script."""
    return {"name": "label-year", "when": "before_write", "on_finding": "blocks", "script": str(SCRIPTS / script), "patterns": [], "needs": [], **given}


def declaration(checks: list, **settings) -> dict:
    """Build the declaration of the checks of one event, with every setting that one states."""
    return {"timeout_seconds": TIME_LIMIT_SECONDS, "message_limit": 0, "sessions_folder": "", "transcript_reader": "", "checks": checks, **settings}


# CORE - TEST CASE ---------------------------------------------------------------- #


class ChecksTestCase(unittest.TestCase):
    """A test that runs checks, with the file `label` and the folder `sessions` in a temporary folder."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))
        self.label = self.root / "label.txt"
        self.sessions = self.root / "sessions"

    def blocked_path(self) -> Path:
        """Give a path that cannot be written as a folder: a plain file, under which nothing can be made."""
        blocked = self.root / "a-file"
        blocked.write_text("", encoding="utf-8")
        return blocked

    def run_all(self, checks: list, action, environment: dict = None, **settings) -> list:
        """Run a declaration of checks for an action, giving their outcomes in order."""
        given = declaration(checks, **{"sessions_folder": str(self.sessions), **settings})
        results = checks_file("check_run").run_checks(given, action, {**BASE_ENVIRONMENT, **(environment or {})})
        return [outcome for _check, outcome in results]

    def kinds(self, checks: list, action, environment: dict = None, **settings) -> list:
        """Run a declaration of checks for an action, giving the kinds of their outcomes in order."""
        return [outcome.kind for outcome in self.run_all(checks, action, environment, **settings)]

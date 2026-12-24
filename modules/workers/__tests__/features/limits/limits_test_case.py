"""The helpers of the neutral limits' tests: the loaded limits files, the engine's own limits, and the test case that writes a settings file and a fixture worker transcript in a temporary folder."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import stock_limits, write_test_places
from baseline.features.modules.module_code import import_module_file
from lib.forms.worker_tiers import WORKER_TIERS

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
LIMITS_FOLDER = MODULE_FOLDER / "features" / "limits"
FIXTURE_READER = MODULE_FOLDER / "__fixtures__" / "features" / "limits" / "list_reader.py"
DEFAULT_OPTIONS = json.loads((MODULE_FOLDER / "module.json").read_text(encoding="utf-8"))["options"]["limits"]
SMALLEST, LARGEST = WORKER_TIERS[0], WORKER_TIERS[-1]
SESSION_ID = "session-1"
WORKER_ID = "w1"
MODULE_KEY = "limits-entry"

# HELPERS ---------------------------------------------------------------- #


def limits_file(name: str):
    """Import a file of the limits inside the module's package, as the scripts import it."""
    return import_module_file(LIMITS_FOLDER / f"{name}.py")


def tiers_with(changes: dict) -> dict:
    """Give the engine's own limits of each tier, with the changes given laid over every tier."""
    return {tier: {**limits, **changes} for tier, limits in stock_limits()["workers"]["tiers"].items()}


# HELPERS - LOADED FILES ---------------------------------------------------------------- #

SETTINGS = limits_file("limit_settings")
RULES = limits_file("limit_rules")
READING = limits_file("worker_reading")
CHECKS = limits_file("limit_checks")

# CORE - TEST CASE ---------------------------------------------------------------- #


class LimitsTestCase(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))
        self.wired = self.root / "wired"
        places = write_test_places(self.wired, [MODULE_KEY])
        self.settings_file = self.wired / places.wired_module_file(MODULE_KEY, SETTINGS.SETTINGS_FILE_NAME)
        self.sessions = self.root / "sessions"
        self.transcript = self.root / "transcripts" / f"{SESSION_ID}.jsonl"

    def write_settings(self, headroom_percent=None, own_tiers=None, brief_limit=0, reader=str(FIXTURE_READER), **changes) -> None:
        """Write the settings file of the temporary wired folder from the engine's own limits, with the changes laid over every tier and then a tier's own over it, and with no limit of a brief unless one is given."""
        path = self.settings_file
        path.parent.mkdir(parents=True, exist_ok=True)
        tiers = tiers_with(changes)
        for tier, own in (own_tiers or {}).items():
            tiers[tier].update(own)
        percent = stock_limits()["workers"]["headroom_percent"] if headroom_percent is None else headroom_percent
        path.write_text(SETTINGS.render_limit_settings(tiers, percent, brief_limit, str(self.sessions), reader), encoding="utf-8")

    def write_worker_transcript(self, contexts) -> None:
        """Write the worker's transcript in the fixture reader's form."""
        path = self.transcript.with_suffix("") / f"{WORKER_ID}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(contexts), encoding="utf-8")

    def worker_call(self, worker_id: str = WORKER_ID, worker_type: str = f"worker-{SMALLEST}", finished: bool = False):
        """Give a call of a tool by a worker of the session."""
        return READING.WorkerCall(SESSION_ID, worker_id, worker_type, str(self.transcript), finished)

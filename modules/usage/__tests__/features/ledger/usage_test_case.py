"""The helpers of the usage ledger's tests: the fixture session, the runs and ledgers built from it, and the test case that writes a settings file."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import shutil
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, profile_parts, write_json, write_stock_profile
from baseline.features.launching.variables import ENGINE_ROOT_VARIABLE, MODULE_FOLDER_VARIABLE, PROFILE_FOLDER_VARIABLE
from baseline.features.modules.module_code import import_module_file
from baseline.features.wired_folder.places import places_of
from baseline.file_names import ENGINE_VERSION_FILE_NAME, PLACES_PATH, PROFILE_FILE_NAME
from lib.names.names import path_key
from lib.sessions.flow import FLOW_VALUE_NAME
from lib.sessions.values import set_value
from lib.transcripts.readers import load_reader, token_weights

MODULE_FOLDER = Path(__file__).resolve().parents[3]
LEDGER_FOLDER = MODULE_FOLDER / "features" / "ledger"

collector = import_module_file(LEDGER_FOLDER / "collector.py")
measure_session = import_module_file(LEDGER_FOLDER / "scripts" / "measure_session.py")
usage_ledger = import_module_file(LEDGER_FOLDER / "usage_ledger.py")
usage_report = import_module_file(LEDGER_FOLDER / "scripts" / "usage_report.py")
usage_settings = import_module_file(LEDGER_FOLDER / "usage_settings.py")
usage_state = import_module_file(LEDGER_FOLDER / "usage_state.py")

# CONSTANTS ---------------------------------------------------------------- #

FIXTURES = MODULE_FOLDER / "__fixtures__" / "features" / "ledger"
READER_FILE = FIXTURES / "fixture_reader.py"
READER = load_reader(READER_FILE)
WEIGHTS = token_weights(READER)
TRANSCRIPT = FIXTURES / "sess1.jsonl"
WORKER_TRANSCRIPT = READER.worker_transcript(TRANSCRIPT, "w1")
NOW = datetime(2026, 3, 4, 12, 0, 0, tzinfo=timezone.utc)
LABELS = {"profile": "orchard", "project": "harvest", "flow": "build"}
REPORT_LABELS = {"profile": "orchard", "project": None, "flow": "build"}
LOCK_WAIT = 5.0
# The key that names the module's files in the wired folder.
MODULE_KEY = path_key(MODULE_FOLDER)
# The folder of the module that the scripts are started for, as `engine.py run` sets it.
ENTRY = {MODULE_FOLDER_VARIABLE: str(MODULE_FOLDER)}

# HELPERS ---------------------------------------------------------------- #


def make_run(**changes) -> collector.UsageRun:
    """Give a collector run over the fixture session, with the labels and the time fixed."""
    values = {"session": "sess1", "turn_end": True, "transcript": TRANSCRIPT, "labels": LABELS, "now": NOW, "weights": WEIGHTS}
    values.update(changes)
    return collector.UsageRun(**values)


def worker_run(**changes) -> collector.UsageRun:
    """Give a collector run of the fixture worker ending, with its launch named."""
    meta = READER.read_thread(WORKER_TRANSCRIPT)
    values = {"turn_end": False, "worker_transcript": WORKER_TRANSCRIPT, "worker_id": "w1", "worker_type": meta.agent_type, "launch_id": meta.launch_id}
    values.update(changes)
    return make_run(**values)


def ledger_lines(folder: Path) -> list:
    """Give every line that the ledger folder holds, asserting that each parses."""
    lines, skipped = usage_ledger.read_ledger(folder)
    assert skipped == 0
    return lines


def lines_of_kind(folder: Path, kind: str) -> list:
    """Give the lines of one kind that the ledger folder holds."""
    return [line for line in ledger_lines(folder) if line["kind"] == kind]


def copy_lines(source: Path, target: Path, count: int) -> None:
    """Write the first lines of a transcript to another file."""
    lines = source.read_text(encoding="utf-8").splitlines(keepends=True)
    target.write_text("".join(lines[:count]), encoding="utf-8")


def run_main(main, argv: list, environ: dict):
    """Run a report's main with its output captured, giving the exit code, the output, and the error output."""
    out, error = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(error):
        code = main(argv, environ)
    return code, out.getvalue(), error.getvalue()


def write_ledger(folder: Path) -> None:
    """Collect the fixture session into a ledger: its prompts, then its worker."""
    worker = READER.read_thread(WORKER_TRANSCRIPT)
    for run in (
        collector.UsageRun(session="sess1", turn_end=True, transcript=TRANSCRIPT, labels=REPORT_LABELS, now=NOW),
        collector.UsageRun(
            session="sess1",
            turn_end=False,
            transcript=TRANSCRIPT,
            labels=REPORT_LABELS,
            worker_transcript=WORKER_TRANSCRIPT,
            worker_id="w1",
            worker_type=worker.agent_type,
            launch_id=worker.launch_id,
            now=NOW,
        ),
    ):
        collector.collect(run, READER.read_increment, folder, LOCK_WAIT)


def write_run_profile(root: Path, limits: dict = None) -> dict:
    """Write a temporary engine root and a profile that states the limits given, and give the variables under which a script runs with that profile."""
    engine, profile, home = root / "engine", root / "profile", root / "home"
    engine.mkdir(exist_ok=True)
    home.mkdir(exist_ok=True)
    shutil.copy(ENGINE_SOURCE_ROOT / ENGINE_VERSION_FILE_NAME, engine / ENGINE_VERSION_FILE_NAME)
    write_stock_profile(engine)
    write_json(profile / PROFILE_FILE_NAME, {"name": "orchard", **profile_parts([]), "limits": limits or {}})
    return {ENGINE_ROOT_VARIABLE: str(engine), PROFILE_FOLDER_VARIABLE: str(profile), "HOME": str(home)}


def write_places_file(wired: Path, root: Path) -> Path:
    """Write the places file of a wired folder that loads this module, and give the place of the module's usage settings file."""
    places = places_of(root / "profile", root / "engine", {MODULE_KEY: MODULE_FOLDER})
    write_json(wired / PLACES_PATH, places.to_dict())
    return wired / places.wired_module_file(MODULE_KEY, usage_settings.SETTINGS_FILE_NAME)


def write_wired_folder(root: Path, ledger: Path) -> Path:
    """Write a wired folder whose usage settings of the entry name the ledger and the fixture reader."""
    wired = root / "wired"
    path = write_places_file(wired, root)
    path.parent.mkdir(parents=True)
    path.write_text(usage_settings.render_usage_settings(ledger, str(root / "sessions"), str(READER_FILE), "orchard", "", ""), encoding="utf-8")
    return wired


# CORE - TEST CASE ---------------------------------------------------------------- #


class UsageSettingsTestCase(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.wired = self.root / "wired"
        self.settings_file = write_places_file(self.wired, self.root)
        self.sessions_folder = self.root / "sessions"
        set_value(self.sessions_folder, "sess1", FLOW_VALUE_NAME, "review")

    def settings(self, project: str = "harvest", reader: Path = READER_FILE, starting_flow: str = "") -> dict:
        """Write the settings file of the test's wired folder and give what a script reads of it."""
        text = usage_settings.render_usage_settings(self.root / "ledger", str(self.sessions_folder), str(reader), "orchard", project, starting_flow)
        self.settings_file.parent.mkdir(parents=True, exist_ok=True)
        self.settings_file.write_text(text, encoding="utf-8")
        return usage_settings.read_usage_settings(self.wired, MODULE_KEY)

    def ledger(self) -> Path:
        """Give the ledger's folder of the test's settings."""
        return self.root / "ledger"

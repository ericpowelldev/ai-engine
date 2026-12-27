"""Tests of wiring a temporary profile that loads usage and the agent module of the brand Claude, on a temporary engine root and a temporary home: the issues of each wiring, the hooks in the settings file, the usage settings file, and the hooks, the reports, and the part of the orientation report run through the entry script on a fixture transcript."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from typing import List

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, module_source, wire_temporary_profile, wiring_file
from baseline.features.wired_folder.places import read_places
from baseline.features.wiring.wire_profile import WireProfileResult
from baseline.features.modules.declaration import FEATURES_FOLDER_NAME
from baseline.features.modules.module_code import import_module_file
from lib.names.names import path_key
from lib.runs.runs import run_line

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
FEATURE = "ledger"
# The module key that the engine keys this module by.
MODULE_KEY = path_key(MODULE_FOLDER)
BRAND = "claude"
FIXTURES = MODULE_FOLDER / "__fixtures__" / "features" / FEATURE / "wiring" / BRAND
SESSION_TRANSCRIPT = FIXTURES / "sess1.jsonl"
SUBAGENT_TRANSCRIPT = FIXTURES / "sess1" / "subagents" / "agent-a1.jsonl"
SUBAGENT_META = json.loads(SUBAGENT_TRANSCRIPT.with_name("agent-a1.meta.json").read_text(encoding="utf-8"))
SESSION_ID = "sess1"
PROFILE_NAME = "orchard"
SETTINGS_FILE_NAME = "settings.json"
TIMEOUT_SECONDS = 30

# VARIABLES ---------------------------------------------------------------- #

USAGE_HOOKS = wiring_file(MODULE_FOLDER, FEATURE, BRAND, "usage_hooks")
CONNECTORS = wiring_file(MODULE_FOLDER, FEATURE, "shared", "connectors")
USAGE_SETTINGS = import_module_file(MODULE_FOLDER / FEATURES_FOLDER_NAME / FEATURE / "usage_settings.py")
USAGE_STATE = import_module_file(MODULE_FOLDER / FEATURES_FOLDER_NAME / FEATURE / "usage_state.py")

# HELPERS ---------------------------------------------------------------- #


def hook_groups(settings: dict, event: str) -> List[dict]:
    """Give every hook that the settings file runs on an event."""
    return [hook for group in settings.get("hooks", {}).get(event, []) for hook in group["hooks"]]

# CORE - TESTS ---------------------------------------------------------------- #


class UsageWiringTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))

    def wire(self, with_agent_module: bool = True) -> WireProfileResult:
        """Wire a profile that loads this module, and the agent module unless told not to."""
        modules = [LoadedModule(MODULE_FOLDER)]
        if with_agent_module:
            modules.append(LoadedModule(agent_module_folder(BRAND)))
        wiring = wire_temporary_profile(self.root, BRAND, modules, profile_name=PROFILE_NAME)
        self.home, self.engine, self.profile = wiring.home, wiring.engine, wiring.profile
        return wiring.result

    def usage_settings_file(self, result: WireProfileResult) -> Path:
        """Give the place of the usage settings file in the wired folder."""
        return result.wired_folder / read_places(result.wired_folder).wired_module_file(MODULE_KEY, USAGE_SETTINGS.SETTINGS_FILE_NAME)

    def ledger_folder(self, result: WireProfileResult) -> Path:
        """Give the ledger's folder: the module's data folder of the temporary profile."""
        return read_places(result.wired_folder).data_folder(MODULE_KEY)

    def run_command(self, result: WireProfileResult, command: str, stdin: str) -> subprocess.CompletedProcess:
        """Run a command of the wired folder through the entry script of the temporary engine root, in a session with no session variable."""
        environment = {"HOME": str(self.home), "PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1"}
        return subprocess.run(["bash", "-c", command], input=stdin, capture_output=True, text=True, env=environment, timeout=TIMEOUT_SECONDS)

    def collect(self, result: WireProfileResult, event: dict) -> subprocess.CompletedProcess:
        """Run the collector's hook command of the turn events on an event's input."""
        wired = str(result.wired_folder)
        command = run_line(str(self.engine), wired, MODULE_FOLDER, USAGE_HOOKS.COLLECT_SCRIPT, [str(USAGE_HOOKS.LOCK_WAIT_SECONDS)])
        return self.run_command(result, command, json.dumps(event))

    def ledger_lines(self, result: WireProfileResult) -> List[dict]:
        """Give every line of the ledger in the temporary profile."""
        return [json.loads(line) for path in sorted(self.ledger_folder(result).glob("*/*.jsonl")) for line in path.read_text(encoding="utf-8").splitlines()]

    # The Wiring //

    def test_the_hooks_and_the_usage_settings_are_written_with_no_issue(self) -> None:
        result = self.wire()
        self.assertEqual(result.issues.as_dicts(), [])
        settings = json.loads((result.wired_folder / SETTINGS_FILE_NAME).read_text(encoding="utf-8"))
        for event in USAGE_HOOKS.BACKGROUND_EVENTS:
            (hook,) = hook_groups(settings, event)
            self.assertTrue(hook["async"])
            self.assertIn(str(result.wired_folder), hook["command"])
        (session_end,) = hook_groups(settings, USAGE_HOOKS.SESSION_END_EVENT)
        self.assertNotIn("async", session_end)
        self.assertLess(USAGE_HOOKS.SESSION_END_LOCK_WAIT_SECONDS, session_end["timeout"])
        usage = json.loads(self.usage_settings_file(result).read_text(encoding="utf-8"))
        self.assertEqual(Path(usage["ledger_folder"]), self.ledger_folder(result))
        self.assertEqual((usage["profile"], usage["project"]), (PROFILE_NAME, ""))
        self.assertTrue(Path(usage["transcript_reader"]).is_file())

    def test_without_a_transcript_reader_no_hook_and_no_settings_are_written(self) -> None:
        result = self.wire(with_agent_module=False)
        self.assertCountEqual([issue["source"] for issue in result.issues.as_dicts()], [module_source(MODULE_FOLDER)])
        self.assertFalse(self.usage_settings_file(result).exists())

    # The Hooks And Reports Through The Entry Script //

    def test_no_hook_stops_its_event_when_the_engine_is_gone(self) -> None:
        result = self.wire()
        settings = json.loads((result.wired_folder / SETTINGS_FILE_NAME).read_text(encoding="utf-8"))
        self.engine.rename(self.root / "moved-engine")
        for event in (USAGE_HOOKS.BACKGROUND_EVENTS[0], USAGE_HOOKS.SESSION_END_EVENT):
            with self.subTest(event=event):
                (hook,) = hook_groups(settings, event)
                done = self.run_command(result, hook["command"], "{}")
                self.assertEqual((done.returncode, done.stdout), (0, ""))
                self.assertEqual(done.stderr, "")

    def test_the_hooks_fill_the_ledger_of_the_profile_and_the_report_reads_it(self) -> None:
        result = self.wire()
        stop = {"hook_event_name": "Stop", "session_id": SESSION_ID, "transcript_path": str(SESSION_TRANSCRIPT)}
        ran = self.collect(result, stop)
        self.assertEqual((ran.returncode, ran.stdout, ran.stderr), (0, "", ""))
        prompts = self.ledger_lines(result)
        self.assertTrue(prompts)
        self.assertEqual({(line["kind"], line["profile"]) for line in prompts}, {("prompt", PROFILE_NAME)})
        subagent_stop = dict(stop, hook_event_name="SubagentStop", agent_id="a1", agent_transcript_path=str(SUBAGENT_TRANSCRIPT))
        self.assertEqual(self.collect(result, subagent_stop).returncode, 0)
        (worker,) = [line for line in self.ledger_lines(result) if line["kind"] == "worker"]
        self.assertEqual((worker["worker"], worker["worker_type"], worker["prompt"]), ("a1", SUBAGENT_META["agentType"], 1))
        self.assertEqual(self.collect(result, {"hook_event_name": "Stop"}).returncode, 0)
        report = self.run_command(result, run_line(str(self.engine), result.wired_folder, MODULE_FOLDER, "usage-report"), "")
        self.assertEqual(report.returncode, 0, report.stderr)
        self.assertIn("1 sessions", report.stdout)
        measured = self.run_command(result, run_line(str(self.engine), result.wired_folder, MODULE_FOLDER, "measure-session", ["--session", SESSION_ID]), "")
        self.assertEqual(measured.returncode, 0, measured.stderr)
        self.assertIn(f"session {SESSION_ID}", measured.stdout)

    def test_the_part_of_the_orientation_report_names_a_failure_until_a_run_of_the_collector_succeeds(self) -> None:
        result = self.wire()
        command = run_line(str(self.engine), result.wired_folder, MODULE_FOLDER, CONNECTORS.SCRIPT_NAME)
        ledger = self.ledger_folder(result)
        ledger.mkdir(parents=True, exist_ok=True)
        USAGE_STATE.record_failure(ledger, RuntimeError("cannot read"), datetime.now(timezone.utc))
        failed = self.run_command(result, command, "")
        self.assertEqual((failed.returncode, failed.stderr), (0, ""))
        self.assertIn("RuntimeError: cannot read", failed.stdout)
        self.collect(result, {"hook_event_name": "Stop", "session_id": SESSION_ID, "transcript_path": str(SESSION_TRANSCRIPT)})
        cleared = self.run_command(result, command, "")
        self.assertEqual((cleared.returncode, cleared.stdout, cleared.stderr), (0, "", ""))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()

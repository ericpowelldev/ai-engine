"""Tests of wiring a temporary profile that loads session-usage and the agent module of the brand Claude, on a temporary engine root and a temporary home: the issues of each wiring, the hooks in the settings file, the usage settings file, the handed part for the status line, and the hooks and reports run through the entry script on a fixture transcript."""

# IMPORTS ---------------------------------------------------------------- #

import importlib
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import List

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, wire_temporary_profile
from baseline.connectors.wire_profile import WireProfileResult
from baseline.connectors.wiring_load import PHASE_HAND, PHASE_READ, SHARED_FOLDER_NAME, load_wiring
from baseline.file_names import LOCAL_FOLDER_NAME, MODULE_DATA_FOLDER_NAME
from baseline.issues.issues import Issues
from lib.forms.status_line_part import STATUS_LINE_PART, status_line_part_problem
from lib.runs.runs import run_line

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
WIRING_FOLDER = MODULE_FOLDER / "wiring" / "claude"
# The profile lists this module under an entry name of its own, so that its files and scripts are found by the entry name alone.
ENTRY_NAME = "usage"
BRAND = WIRING_FOLDER.name
FIXTURES = MODULE_FOLDER / "__fixtures__" / "wiring" / "claude"
SESSION_TRANSCRIPT = FIXTURES / "sess1.jsonl"
SUBAGENT_TRANSCRIPT = FIXTURES / "sess1" / "subagents" / "agent-a1.jsonl"
SUBAGENT_META = json.loads(SUBAGENT_TRANSCRIPT.with_name("agent-a1.meta.json").read_text(encoding="utf-8"))
SESSION_ID = "sess1"
PROFILE_NAME = "orchard"
SETTINGS_FILE_NAME = "settings.json"
TIMEOUT_SECONDS = 30

# The issues of a wiring with the agent module: the forms that a module hands and no module of the run reads.
LISTED_ISSUES = [
    {"source": f"handoff {STATUS_LINE_PART}", "message": f"handed by {ENTRY_NAME}, and no loaded module reads it"},
]

# HELPERS ---------------------------------------------------------------- #


def connectors_file(phase: str, folder: str = BRAND):
    """Load this module's wiring for the brand and give the file of its first connector of a phase in a wiring folder."""
    wirings = load_wiring([SimpleNamespace(name=ENTRY_NAME, folder=str(MODULE_FOLDER))], BRAND, Issues())
    connectors = [connector for connector in wirings[0].connectors[phase] if connector.folder == folder]
    return importlib.import_module(connectors[0].function.__module__)


def hook_groups(settings: dict, event: str) -> List[dict]:
    """Give every hook that the settings file runs on an event."""
    return [hook for group in settings.get("hooks", {}).get(event, []) for hook in group["hooks"]]


# VARIABLES ---------------------------------------------------------------- #

USAGE_HOOKS = connectors_file(PHASE_READ)
USAGE_PART = connectors_file(PHASE_HAND)
USAGE_HOOKS_SETTINGS_PATH = connectors_file(PHASE_READ, SHARED_FOLDER_NAME).USAGE_SETTINGS.settings_path(ENTRY_NAME)

# CORE - TESTS ---------------------------------------------------------------- #


class UsageWiringTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))

    def wire(self, with_agent_module: bool = True) -> WireProfileResult:
        """Wire a profile that loads this module under its entry name, and the agent module unless told not to."""
        modules = [LoadedModule(MODULE_FOLDER, name=ENTRY_NAME)]
        if with_agent_module:
            modules.append(LoadedModule(agent_module_folder(BRAND), settings={"install_plugins": False}))
        wiring = wire_temporary_profile(self.root, BRAND, modules, profile_name=PROFILE_NAME)
        self.home, self.engine, self.profile = wiring.home, wiring.engine, wiring.profile
        return wiring.result

    def ledger_folder(self) -> Path:
        """Give the ledger's folder in the temporary profile's module data."""
        return self.profile / LOCAL_FOLDER_NAME / MODULE_DATA_FOLDER_NAME / ENTRY_NAME

    def run_command(self, result: WireProfileResult, command: str, stdin: str) -> subprocess.CompletedProcess:
        """Run a command of the wired folder through the entry script of the temporary engine root, in a session with no session variable."""
        environment = {"HOME": str(self.home), "PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1"}
        return subprocess.run(["bash", "-c", command], input=stdin, capture_output=True, text=True, env=environment, timeout=TIMEOUT_SECONDS)

    def collect(self, result: WireProfileResult, event: dict) -> subprocess.CompletedProcess:
        """Run the collector's hook command of the turn events on an event's input."""
        wired = str(result.wired_folder)
        command = run_line(str(self.engine), wired, ENTRY_NAME, USAGE_HOOKS.COLLECT_SCRIPT, [wired, str(USAGE_HOOKS.LOCK_WAIT_SECONDS)])
        return self.run_command(result, command, json.dumps(event))

    def ledger_lines(self) -> List[dict]:
        """Give every line of the ledger in the temporary profile."""
        return [json.loads(line) for path in sorted(self.ledger_folder().glob("*.jsonl")) for line in path.read_text(encoding="utf-8").splitlines()]

    # The Wiring //

    def test_the_hooks_and_the_usage_settings_are_written_with_only_the_listed_issues(self) -> None:
        result = self.wire()
        self.assertCountEqual(result.issues.as_dicts(), LISTED_ISSUES)
        settings = json.loads((result.wired_folder / SETTINGS_FILE_NAME).read_text(encoding="utf-8"))
        for event in USAGE_HOOKS.BACKGROUND_EVENTS:
            (hook,) = hook_groups(settings, event)
            self.assertTrue(hook["async"])
            self.assertIn(str(result.wired_folder), hook["command"])
        (session_end,) = hook_groups(settings, USAGE_HOOKS.SESSION_END_EVENT)
        self.assertNotIn("async", session_end)
        self.assertLess(USAGE_HOOKS.SESSION_END_LOCK_WAIT_SECONDS, session_end["timeout"])
        usage = json.loads((result.wired_folder / USAGE_HOOKS_SETTINGS_PATH).read_text(encoding="utf-8"))
        self.assertEqual(Path(usage["ledger_folder"]), self.ledger_folder())
        self.assertEqual((usage["profile"], usage["project"]), (PROFILE_NAME, ""))
        self.assertTrue(Path(usage["transcript_reader"]).is_file())
        self.assertFalse((result.wired_folder / MODULE_FOLDER.name).exists())

    def test_without_a_transcript_reader_no_hook_and_no_settings_are_written(self) -> None:
        result = self.wire(with_agent_module=False)
        self.assertCountEqual([issue["source"] for issue in result.issues.as_dicts()], [f"module {ENTRY_NAME}", f"handoff {STATUS_LINE_PART}"])
        self.assertFalse((result.wired_folder / USAGE_HOOKS_SETTINGS_PATH).exists())

    # The Status Line Part //

    def test_the_handed_part_is_of_its_form_and_prints_the_usage_from_the_brands_input(self) -> None:
        result = self.wire()
        handed = []
        context = SimpleNamespace(places=SimpleNamespace(engine_root=str(self.engine)), writer=SimpleNamespace(wired_folder=result.wired_folder), module=ENTRY_NAME, handoffs=SimpleNamespace(hand=lambda name, value: handed.append((name, value))))
        USAGE_PART.hand_usage_part(context)
        ((name, part),) = handed
        self.assertEqual((name, status_line_part_problem(part)), (STATUS_LINE_PART, None))
        status_input = {"context_window": {"used_percentage": 20, "context_window_size": 200000, "current_usage": {"input_tokens": 1000}}}
        shown = self.run_command(result, part["command"], json.dumps(status_input))
        self.assertEqual((shown.returncode, shown.stderr), (0, ""))
        self.assertIn("CTX", shown.stdout)
        self.assertEqual(self.run_command(result, part["command"], "not json").stdout, "")

    # The Hooks And Reports Through The Entry Script //

    def test_the_hooks_fill_the_ledger_of_the_profile_and_the_report_reads_it(self) -> None:
        result = self.wire()
        stop = {"hook_event_name": "Stop", "session_id": SESSION_ID, "transcript_path": str(SESSION_TRANSCRIPT)}
        ran = self.collect(result, stop)
        self.assertEqual((ran.returncode, ran.stdout, ran.stderr), (0, "", ""))
        prompts = self.ledger_lines()
        self.assertTrue(prompts)
        self.assertEqual({(line["kind"], line["profile"]) for line in prompts}, {("prompt", PROFILE_NAME)})
        subagent_stop = dict(stop, hook_event_name="SubagentStop", agent_id="a1", agent_transcript_path=str(SUBAGENT_TRANSCRIPT))
        self.assertEqual(self.collect(result, subagent_stop).returncode, 0)
        (worker,) = [line for line in self.ledger_lines() if line["kind"] == "worker"]
        self.assertEqual((worker["worker"], worker["worker_type"], worker["prompt"]), ("a1", SUBAGENT_META["agentType"], 1))
        self.assertEqual(self.collect(result, {"hook_event_name": "Stop"}).returncode, 0)
        report = self.run_command(result, run_line(str(self.engine), result.wired_folder, ENTRY_NAME, "usage-report"), "")
        self.assertEqual(report.returncode, 0, report.stderr)
        self.assertIn("1 sessions", report.stdout)
        measured = self.run_command(result, run_line(str(self.engine), result.wired_folder, ENTRY_NAME, "measure-session", ["--session", SESSION_ID]), "")
        self.assertEqual(measured.returncode, 0, measured.stderr)
        self.assertIn(f"session {SESSION_ID}", measured.stdout)


if __name__ == "__main__":
    unittest.main()

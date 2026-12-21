"""Tests of wiring a temporary profile that loads content-type-checks, a fixture module with checks, and the agent module of the brand Claude, on a temporary engine root of links and a temporary home: the declarations, the hooks in the written settings file, a hook run through the entry script, and the issues of a check that cannot be wired."""

# IMPORTS ---------------------------------------------------------------- #

import importlib
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, wire_temporary_profile
from baseline.connectors.wire_profile import WireProfileResult
from baseline.connectors.wiring_load import PHASE_HAND, load_wiring
from baseline.issues.issues import Issues
# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
WIRING_FOLDER = MODULE_FOLDER / "wiring" / "claude"
BRAND = WIRING_FOLDER.name
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "wiring" / "claude" / "label-shop"
SETTINGS_FILE_NAME = "settings.json"
PROJECT = "/work/project"
TIMEOUT_SECONDS = 30

# HELPERS ---------------------------------------------------------------- #


def hand_connector_file():
    """Load this module's wiring for the brand and give the file of its hand connector."""
    wirings = load_wiring([type("Loaded", (), {"key": MODULE_FOLDER.name, "folder": str(MODULE_FOLDER)})()], BRAND, Issues())
    return importlib.import_module(wirings[0].connectors[PHASE_HAND][0].function.__module__)


def hooks_of(settings: dict, event: str) -> list:
    """List the (matcher or None, hook) of every hook entry of an event in the settings."""
    return [(entry.get("matcher"), hook) for entry in settings.get("hooks", {}).get(event, []) for hook in entry["hooks"]]


# CORE - TESTS ---------------------------------------------------------------- #


class ChecksWiringTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.check_hooks = hand_connector_file()

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))

    def wire(self, settings: dict) -> WireProfileResult:
        """Wire the profile with the given settings of this module, the agent module installing no plugin."""
        modules = [LoadedModule(MODULE_FOLDER, options=settings), LoadedModule(FIXTURE_MODULE), LoadedModule(agent_module_folder(BRAND))]
        wiring = wire_temporary_profile(self.root, BRAND, modules, profile_name="labels")
        self.home, self.engine = wiring.home, wiring.engine
        return wiring.result

    def run_hook(self, command: str, hook_input: dict) -> subprocess.CompletedProcess:
        """Run a hook's command as the agent does, in a shell with no session variable and the hook's input."""
        environment = {"HOME": str(self.home), "PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1"}
        return subprocess.run(["bash", "-c", command], input=json.dumps(hook_input), capture_output=True, text=True, env=environment, timeout=TIMEOUT_SECONDS)

    def test_each_check_that_runs_is_in_the_written_settings_and_its_hook_answers_through_the_entry_script(self) -> None:
        result = self.wire({})
        self.assertEqual(result.issues.as_dicts(), [])
        wired = result.wired_folder
        self.assertEqual(sorted(path.name for path in (wired / "checks").iterdir()), ["label-year.json", "tidy-desk.json"])
        settings = json.loads((wired / SETTINGS_FILE_NAME).read_text(encoding="utf-8"))
        (matcher, hook), = hooks_of(settings, "PreToolUse")
        self.assertEqual(matcher, self.check_hooks.when_events.WRITE_MATCHER)
        declaration = str(wired / "checks" / "label-year.json")
        self.assertEqual(hook["command"], self.check_hooks.check_command(str(self.engine), str(wired), str(MODULE_FOLDER), declaration))
        self.assertEqual(hook["timeout"], json.loads((MODULE_FOLDER / "module.json").read_text(encoding="utf-8"))["options"]["timeout_seconds"] + self.check_hooks.HOOK_TIMEOUT_MARGIN_SECONDS)
        self.assertEqual([matcher for matcher, _hook in hooks_of(settings, "UserPromptSubmit")], [None])
        denied = self.run_hook(hook["command"], {"session_id": "s1", "cwd": PROJECT, "tool_input": {"file_path": f"{PROJECT}/labels/2026/tomato.txt"}})
        self.assertEqual(denied.returncode, 0, denied.stderr)
        self.assertEqual(json.loads(denied.stdout)["hookSpecificOutput"]["permissionDecision"], "deny")
        passed = self.run_hook(hook["command"], {"session_id": "s1", "cwd": PROJECT, "tool_input": {"file_path": f"{PROJECT}/notes/tomato.md"}})
        self.assertEqual((passed.returncode, passed.stdout), (0, ""))
        unreachable_command = self.check_hooks.check_command(str(self.engine), str(self.root / "no-wired-folder"), str(MODULE_FOLDER), declaration)
        unreachable = self.run_hook(unreachable_command, {"session_id": "s1", "cwd": PROJECT, "tool_input": {"file_path": f"{PROJECT}/labels/2026/tomato.txt"}})
        self.assertEqual((unreachable.returncode, unreachable.stdout), (0, ""))

    def test_a_check_with_an_unknown_value_of_when_or_with_files_for_a_when_without_one_is_left_out_with_an_issue(self) -> None:
        result = self.wire({"each": {"late-check": True, "prompt-files": True}})
        extra = result.issues.as_dicts()
        self.assertEqual(sorted(issue["source"].rsplit("/", 1)[-1] for issue in extra), ["late-check", "prompt-files"])
        self.assertEqual(sorted(path.name for path in (result.wired_folder / "checks").iterdir()), ["label-year.json", "tidy-desk.json"])

    def test_a_check_at_before_shell_is_wired_for_the_brands_shell_event(self) -> None:
        result = self.wire({"each": {"shell-note": True}})
        self.assertEqual(result.issues.as_dicts(), [])
        wired = result.wired_folder
        self.assertEqual(sorted(path.name for path in (wired / "checks").iterdir()), ["label-year.json", "shell-note.json", "tidy-desk.json"])
        settings = json.loads((wired / SETTINGS_FILE_NAME).read_text(encoding="utf-8"))
        shell_hooks = [hook for matcher, hook in hooks_of(settings, "PreToolUse") if matcher == self.check_hooks.when_events.SHELL_MATCHER]
        self.assertEqual(len(shell_hooks), 1)
        declaration = str(wired / "checks" / "shell-note.json")
        self.assertEqual(shell_hooks[0]["command"], self.check_hooks.check_command(str(self.engine), str(wired), str(MODULE_FOLDER), declaration))

    def test_a_key_of_each_that_names_no_check_is_one_issue(self) -> None:
        result = self.wire({"each": {"no-such-check": False}})
        extra = result.issues.as_dicts()
        self.assertEqual(len(extra), 1)
        self.assertIn("no-such-check",extra[0]["message"])

    def test_a_time_limit_that_is_no_whole_number_above_zero_takes_its_default_with_one_issue(self) -> None:
        result = self.wire({"timeout_seconds": 0})
        [issue] = result.issues.as_dicts()
        self.assertIn("so its default applies", issue["message"])
        declaration = json.loads((result.wired_folder / "checks" / "label-year.json").read_text(encoding="utf-8"))
        default = json.loads((MODULE_FOLDER / "module.json").read_text(encoding="utf-8"))["options"]["timeout_seconds"]
        self.assertEqual(declaration["timeout_seconds"], default)

    def test_an_each_with_a_value_that_is_no_true_or_false_takes_its_default_with_one_issue(self) -> None:
        result = self.wire({"each": {"label-year": "no"}})
        [issue] = result.issues.as_dicts()
        self.assertIn("so its default applies", issue["message"])


class WhenEventsTest(unittest.TestCase):
    def test_every_value_of_when_has_an_event_of_the_brand(self) -> None:
        check_hooks = hand_connector_file()
        for when in check_hooks.when_values.WHEN_VALUES:
            with self.subTest(when=when):
                self.assertIsNotNone(check_hooks.when_events.event_of(when))

    def test_the_command_names_are_no_values_of_when(self) -> None:
        check_hooks = hand_connector_file()
        for name in ("before_command", "after_command"):
            with self.subTest(name=name):
                self.assertFalse(check_hooks.when_values.is_when_value(name))
                self.assertIsNone(check_hooks.when_events.event_of(name))


if __name__ == "__main__":
    unittest.main()

"""Tests of wiring a temporary profile that loads this module, a fixture module with checks, and the agent module of the brand Claude, on a temporary engine root of links and a temporary home: the declarations, the one hook of each event in the written settings file, a hook run through the entry script, and the issues of a check that cannot be wired."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import subprocess
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, wire_temporary_profile, wiring_file
from baseline.features.entry.script_output import START_FAILURE_EXIT_CODE, USAGE_EXIT_CODE
from baseline.features.wiring.wire_profile import WireProfileResult
from lib.files.python_file import load_python_file

kit = load_python_file(Path(__file__).resolve().parents[2] / "checks_test_case.py", once=True)

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
BRAND = Path(__file__).resolve().parent.name
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "features" / "checks" / "wiring" / BRAND / "label-shop"
SETTINGS_FILE_NAME = "settings.json"
PROJECT = os.path.abspath("/work/project")
TIMEOUT_SECONDS = 30
LABEL_WRITE = {"session_id": "s1", "cwd": PROJECT, "tool_input": {"file_path": f"{PROJECT}/labels/2026/tomato.txt"}}
# What the module of the brand's agent gives no reader of transcripts with.
NO_READER = {"features": {"transcripts": False}}
OTHER_WRITE = {"session_id": "s1", "cwd": PROJECT, "tool_input": {"file_path": f"{PROJECT}/notes/tomato.md"}}

# VARIABLES ---------------------------------------------------------------- #

CHECK_HOOKS = wiring_file(MODULE_FOLDER, "checks", BRAND, "check_hooks")

# HELPERS ---------------------------------------------------------------- #


def default_options() -> dict:
    """Give the options of this module's `module.json`."""
    return json.loads((MODULE_FOLDER / "module.json").read_text(encoding="utf-8"))["options"]


def hooks_of(settings: dict, event: str) -> list:
    """List the (matcher or None, hook) of every hook entry of an event in the settings."""
    return [(entry.get("matcher"), hook) for entry in settings.get("hooks", {}).get(event, []) for hook in entry["hooks"]]


def declarations_of(wired: Path) -> dict:
    """Give the names of the checks of each declaration of a wired folder."""
    return {path.name: [check["name"] for check in json.loads(path.read_text(encoding="utf-8"))["checks"]] for path in (wired / "engine" / "checks").iterdir()}


# CORE - TESTS ---------------------------------------------------------------- #


class ChecksWiringTest(kit.ChecksTestCase):
    def wire(self, settings: dict, agent_options: dict = None, limits: dict = None) -> WireProfileResult:
        """Wire the profile with the given settings of this module, which loads before the module that hands the transcript reader."""
        modules = [LoadedModule(MODULE_FOLDER, options=settings), LoadedModule(FIXTURE_MODULE), LoadedModule(agent_module_folder(BRAND), options=agent_options)]
        wiring = wire_temporary_profile(self.root, BRAND, modules, profile_name="labels", limits=limits)
        self.home, self.engine = wiring.home, wiring.engine
        return wiring.result

    def settings_of(self, result: WireProfileResult) -> dict:
        """Read the written settings file."""
        return json.loads((result.wired_folder / SETTINGS_FILE_NAME).read_text(encoding="utf-8"))

    def run_hook(self, command: str, hook_input: dict) -> subprocess.CompletedProcess:
        """Run a hook's command as the agent does, in a shell with no session variable and the hook's input."""
        environment = {"HOME": str(self.home), "PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1"}
        return subprocess.run(["bash", "-c", command], input=json.dumps(hook_input), capture_output=True, text=True, env=environment, timeout=TIMEOUT_SECONDS)

    def write_hook(self, result: WireProfileResult, event: str = "PreToolUse") -> dict:
        """Give the one hook at an event of a write."""
        [hook] = [hook for matcher, hook in hooks_of(self.settings_of(result), event) if matcher == CHECK_HOOKS.when_events.WRITE_MATCHER]
        return hook

    def declaration_of(self, result: WireProfileResult, when: str) -> dict:
        """Read the declaration of the checks at a value of when."""
        return json.loads((result.wired_folder / "engine" / "checks" / f"{when}.json").read_text(encoding="utf-8"))

    def answer_of(self, command: str, hook_input: dict) -> dict:
        """Run a hook's command, giving the fields of its answer, empty when it says nothing."""
        done = self.run_hook(command, hook_input)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)["hookSpecificOutput"] if done.stdout else {}

    def test_the_checks_of_one_event_have_one_hook_with_a_time_limit_above_theirs(self) -> None:
        result = self.wire({"each": {"label-size": True, "label-slow": True}})
        self.assertEqual(result.issues.as_dicts(), [])
        self.assertEqual(declarations_of(result.wired_folder), {"before_write.json": ["label-size", "label-slow", "label-year"], "prompt.json": ["tidy-desk"]})
        hook = self.write_hook(result)
        declaration = str(result.wired_folder / "engine" / "checks" / "before_write.json")
        self.assertEqual(hook["command"], CHECK_HOOKS.check_command(str(self.engine), str(result.wired_folder), str(MODULE_FOLDER), declaration))
        self.assertGreater(hook["timeout"], default_options()["timeout_seconds"])
        self.assertEqual([matcher for matcher, _hook in hooks_of(self.settings_of(result), "UserPromptSubmit")], [None])

    def test_one_hook_answers_for_a_blocking_a_warning_and_a_timed_out_check_together(self) -> None:
        result = self.wire({"each": {"label-broken": True, "label-size": True, "label-slow": True}, "timeout_seconds": 2})
        hook = self.write_hook(result)
        denied = self.run_hook(hook["command"], LABEL_WRITE)
        self.assertEqual(denied.returncode, 0, denied.stderr)
        answer = json.loads(denied.stdout)["hookSpecificOutput"]
        self.assertEqual(answer["permissionDecision"], "deny")
        messages = answer["permissionDecisionReason"].split("\n\n")
        self.assertEqual(len(messages), 4)
        for message, words in zip(messages, ("label-broken failed", "The label is long.", "label-slow ran over", "The label has no year.")):
            self.assertIn(words, message)

    def test_a_hook_whose_checks_do_not_apply_to_the_action_answers_nothing(self) -> None:
        result = self.wire({"each": {"label-size": True}})
        passed = self.run_hook(self.write_hook(result)["command"], OTHER_WRITE)
        self.assertEqual((passed.returncode, passed.stdout), (0, ""), passed.stderr)

    def test_a_hook_that_cannot_start_never_blocks_the_action_and_says_why(self) -> None:
        self.wire({})
        absent = str(self.root / "no-wired-folder")
        command = CHECK_HOOKS.check_command(str(self.engine), absent, str(MODULE_FOLDER), f"{absent}/checks/before_write.json")
        unreachable = self.run_hook(command, LABEL_WRITE)
        self.assertEqual((unreachable.returncode, unreachable.stdout), (START_FAILURE_EXIT_CODE, ""))
        self.assertNotEqual(START_FAILURE_EXIT_CODE, USAGE_EXIT_CODE)
        self.assertTrue(unreachable.stderr)

    def test_the_declarations_and_hooks_of_two_events_stay_apart(self) -> None:
        result = self.wire({"each": {"shell-note": True}})
        self.assertEqual(result.issues.as_dicts(), [])
        self.assertEqual(declarations_of(result.wired_folder)["before_shell.json"], ["shell-note"])
        self.assertEqual(declarations_of(result.wired_folder)["before_write.json"], ["label-year"])
        matchers = sorted(matcher for matcher, _hook in hooks_of(self.settings_of(result), "PreToolUse"))
        self.assertEqual(matchers, sorted([CHECK_HOOKS.when_events.SHELL_MATCHER, CHECK_HOOKS.when_events.WRITE_MATCHER]))
        [shell_hook] = [hook for matcher, hook in hooks_of(self.settings_of(result), "PreToolUse") if matcher == CHECK_HOOKS.when_events.SHELL_MATCHER]
        noted = self.run_hook(shell_hook["command"], {"session_id": "s1", "cwd": PROJECT, "tool_input": {"command": "ls"}})
        self.assertEqual(json.loads(noted.stdout)["hookSpecificOutput"]["additionalContext"], "Mind the command.", noted.stderr)

    def test_a_check_with_an_unknown_value_of_when_or_with_files_for_a_when_without_one_is_left_out_with_an_issue(self) -> None:
        result = self.wire({"each": {"late-check": True, "prompt-files": True}})
        self.assertEqual(sorted(issue["source"].rsplit("/", 1)[-1] for issue in result.issues.as_dicts()), ["late-check", "prompt-files"])
        self.assertEqual(declarations_of(result.wired_folder), {"before_write.json": ["label-year"], "prompt.json": ["tidy-desk"]})

    def test_a_pausing_check_reads_the_new_text_and_the_latest_message_and_stops_the_main_agent_and_a_worker_once_each(self) -> None:
        result = self.wire({"each": {"label-draft": True, "label-year": False}})
        self.assertEqual(result.issues.as_dicts(), [])
        self.assertTrue(Path(self.declaration_of(result, "before_write")["transcript_reader"]).is_file())
        transcript = self.root / "session.jsonl"
        transcript.write_text(json.dumps({"type": "user", "origin": {"kind": "human"}, "message": {"content": "Write batch-7."}}) + "\n", encoding="utf-8")
        command = self.write_hook(result)["command"]
        named, unnamed = ({**LABEL_WRITE, "transcript_path": str(transcript), "tool_input": {**LABEL_WRITE["tool_input"], "content": f"{batch} tomato"}} for batch in ("batch-7", "batch-8"))
        self.assertEqual(self.answer_of(command, named), {})
        for agent in ({}, {"agent_id": "w1"}):
            stopped = self.answer_of(command, {**unnamed, **agent})
            self.assertEqual((stopped["permissionDecision"], stopped["permissionDecisionReason"]), ("deny", "No message names the batch batch-8."))
            self.assertEqual(self.answer_of(command, {**unnamed, **agent}), {})

    def test_two_corrections_of_one_written_file_are_context_for_the_agent_and_have_a_time_limit_each(self) -> None:
        result = self.wire({"each": {"label-case": True, "label-trim": True}})
        hook = self.write_hook(result, "PostToolUse")
        self.assertEqual(hook["timeout"], 2 * default_options()["timeout_seconds"] + CHECK_HOOKS.HOOK_TIMEOUT_MARGIN_SECONDS)
        label = self.root / "labels" / "tomato.txt"
        label.parent.mkdir()
        label.write_text("  Tomato\n", encoding="utf-8")
        answer = self.answer_of(hook["command"], {"session_id": "s1", "cwd": str(self.root), "tool_input": {"file_path": str(label)}})
        self.assertEqual(label.read_text(encoding="utf-8"), "tomato")
        self.assertEqual(answer["additionalContext"].split("\n\n"), ["Changed the label to lower case.", "Removed the spaces around the label."])

    def test_a_check_that_needs_the_message_is_wired_with_an_issue_where_no_reader_is_handed(self) -> None:
        result = self.wire({"each": {"label-draft": True}}, NO_READER)
        [issue] = [issue for issue in result.issues.as_dicts() if "label-draft" in issue["source"]]
        self.assertIn("no transcript reader", issue["message"])
        self.assertIn("label-draft", declarations_of(result.wired_folder)["before_write.json"])

    def test_the_reader_is_declared_only_where_a_check_needs_it(self) -> None:
        result = self.wire({"each": {"label-draft": True}})
        self.assertFalse(self.declaration_of(result, "prompt")["transcript_reader"])

    def test_a_result_and_a_fact_at_a_wrong_time_are_an_issue_each_and_the_check_is_left_out(self) -> None:
        result = self.wire({"each": {"late-pause": True}})
        self.assertEqual([issue["source"].rsplit("/", 1)[-1] for issue in result.issues.as_dicts()], ["late-pause"] * 2)
        self.assertNotIn("after_shell.json", declarations_of(result.wired_folder))

    def test_the_limit_of_a_message_comes_from_the_profile_and_the_whole_is_in_the_sessions_folder(self) -> None:
        result = self.wire({}, limits={"checks": {"message": 12}})
        self.assertEqual(result.issues.as_dicts(), [])
        self.assertEqual(self.declaration_of(result, "before_write")["message_limit"], 12)
        start, note = self.answer_of(self.write_hook(result)["command"], LABEL_WRITE)["permissionDecisionReason"].split("\n")
        self.assertEqual(start, "The label")
        whole = Path(note.split(": ", 1)[1])
        self.assertEqual(whole.read_text(encoding="utf-8"), "The label has no year.\n")

    def test_a_key_of_each_that_names_no_check_is_one_issue(self) -> None:
        [issue] = self.wire({"each": {"no-such-check": False}}).issues.as_dicts()
        self.assertIn("no-such-check", issue["message"])

    def test_a_time_limit_that_is_no_whole_number_above_zero_takes_its_default_with_one_issue(self) -> None:
        result = self.wire({"timeout_seconds": 0})
        [issue] = result.issues.as_dicts()
        self.assertIn("so its default applies", issue["message"])
        declaration = json.loads((result.wired_folder / "engine" / "checks" / "before_write.json").read_text(encoding="utf-8"))
        self.assertEqual(declaration["timeout_seconds"], default_options()["timeout_seconds"])

    def test_an_each_with_a_value_that_is_no_true_or_false_takes_its_default_with_one_issue(self) -> None:
        [issue] = self.wire({"each": {"label-year": "no"}}).issues.as_dicts()
        self.assertIn("so its default applies", issue["message"])


class CheckSelectionTest(unittest.TestCase):
    def test_each_decides_by_the_name_and_the_enabled_field_decides_otherwise(self) -> None:
        cases = (({}, {}, True), ({"enabled": False}, {}, False), ({"enabled": False}, {"label-year": True}, True), ({}, {"label-year": False}, False))
        for fields, each, expected in cases:
            with self.subTest(fields=fields, each=each):
                self.assertEqual(CHECK_HOOKS.is_enabled("label-year", fields, each), expected)


class WhenEventsTest(unittest.TestCase):
    def test_every_value_of_when_has_an_event_of_the_brand(self) -> None:
        for when in CHECK_HOOKS.when_values.WHEN_VALUES:
            with self.subTest(when=when):
                self.assertIsNotNone(CHECK_HOOKS.when_events.event_of(when))

    def test_the_command_names_are_no_values_of_when(self) -> None:
        for name in ("before_command", "after_command"):
            with self.subTest(name=name):
                self.assertFalse(CHECK_HOOKS.when_values.is_when_value(name))
                self.assertIsNone(CHECK_HOOKS.when_events.event_of(name))


if __name__ == "__main__":
    unittest.main()

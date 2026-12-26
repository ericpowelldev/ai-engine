"""Tests of the adapter for Claude: the action read from a hook's input, the one answer of a hook's outcomes at each event, and the adapter's run that never fails the session."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import json
import os
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import wiring_file
from lib.files.python_file import load_python_file

kit = load_python_file(Path(__file__).resolve().parents[2] / "checks_test_case.py", once=True)

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
BRAND = Path(__file__).resolve().parent.name
MESSAGE = "The label has no year."

# VARIABLES ---------------------------------------------------------------- #

ADAPTER = wiring_file(MODULE_FOLDER, "checks", BRAND, "check_adapter")
CHECK_RUN = ADAPTER.check_run

# HELPERS ---------------------------------------------------------------- #


def result(on_finding: str, kind: str, message: str = ""):
    """Build the result of one check."""
    return {"on_finding": on_finding}, CHECK_RUN.Outcome(kind, message)


def action_of(hook_input: dict, environ: dict = None):
    """Build the action of a hook's input at no event and without a transcript reader."""
    return ADAPTER.action_of(hook_input, environ or {}, "", "")


# CORE - TESTS ---------------------------------------------------------------- #


class ActionTest(unittest.TestCase):
    def test_the_file_of_a_write_or_a_notebook_the_command_and_the_session_come_from_the_input(self) -> None:
        # A first folder of one letter would be read as a drive on Windows
        write = action_of({"session_id": "s1", "cwd": "/shop", "tool_input": {"file_path": "/shop/a.txt"}})
        self.assertEqual((write.file, write.command, write.project_folder, write.session_id, write.worker_id), (os.path.normpath("/shop/a.txt"), "", "/shop", "s1", ""))
        notebook = action_of({"tool_input": {"notebook_path": "/shop/a.ipynb"}})
        self.assertEqual(notebook.file, "/shop/a.ipynb")
        command = action_of({"tool_input": {"command": "ls"}, "prompt": "hello"})
        self.assertEqual((command.file, command.command), ("", "ls"))

    def test_a_hook_of_a_subagent_names_the_worker(self) -> None:
        self.assertEqual(action_of({"agent_id": "w1"}).worker_id, "w1")

    def test_the_message_at_a_prompt_is_the_events_own_and_needs_no_transcript(self) -> None:
        self.assertEqual(ADAPTER.latest_message("UserPromptSubmit", {"prompt": "hello"}, ""), "hello")
        self.assertIsNone(ADAPTER.latest_message("PreToolUse", {"prompt": "hello", "transcript_path": "/t.jsonl"}, ""))

    def test_the_project_folder_of_the_environment_wins_over_the_working_folder_of_the_input(self) -> None:
        hook_input = {"cwd": "/work/project/labels"}
        self.assertEqual(action_of(hook_input).project_folder, "/work/project/labels")
        self.assertEqual(action_of(hook_input, {ADAPTER.PROJECT_FOLDER_VARIABLE: "/work/project"}).project_folder, "/work/project")


class AnswerTest(unittest.TestCase):
    def test_a_block_denies_a_tool_and_blocks_a_prompt_or_a_tool_result(self) -> None:
        out, err = ADAPTER.finding_answer("PreToolUse", True, MESSAGE)
        self.assertEqual((json.loads(out), err), ({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": MESSAGE}}, ""))
        for event in ("PostToolUse", "UserPromptSubmit"):
            with self.subTest(event=event):
                out, err = ADAPTER.finding_answer(event, True, MESSAGE)
                self.assertEqual((json.loads(out), err), ({"decision": "block", "reason": MESSAGE}, ""))

    def test_a_message_that_does_not_block_and_a_block_at_a_session_start_are_context(self) -> None:
        cases = [(event, False) for event in ("PreToolUse", "PostToolUse", "UserPromptSubmit", "SessionStart")] + [("SessionStart", True)]
        for event, blocks in cases:
            with self.subTest(event=event, blocks=blocks):
                out, err = ADAPTER.finding_answer(event, blocks, MESSAGE)
                self.assertEqual((json.loads(out), err), ({"hookSpecificOutput": {"hookEventName": event, "additionalContext": MESSAGE}}, ""))

    def test_a_finding_at_an_event_without_an_answer_goes_to_standard_error(self) -> None:
        for blocks in (True, False):
            self.assertEqual(ADAPTER.finding_answer("SessionEnd", blocks, MESSAGE), ("", MESSAGE))

    def test_one_blocking_finding_blocks_with_every_message_in_the_order_of_the_checks(self) -> None:
        results = [result("blocks", "failed", "first failed"), result("warns", "pass"), result("warns", "finding", "second"), result("blocks", "finding", "third")]
        out, _err = ADAPTER.answer_for("PreToolUse", results)
        self.assertEqual(json.loads(out)["hookSpecificOutput"]["permissionDecisionReason"].split(ADAPTER.MESSAGE_SEPARATOR), ["first failed", "second", "third"])

    def test_a_pause_denies_and_meets_a_block_in_one_answer(self) -> None:
        for results in ([result("pauses", "finding", "pause")], [result("pauses", "finding", "pause"), result("blocks", "finding", "block")]):
            answer = json.loads(ADAPTER.answer_for("PreToolUse", results)[0])["hookSpecificOutput"]
            self.assertEqual(answer["permissionDecision"], "deny")
            self.assertEqual(answer["permissionDecisionReason"].split(ADAPTER.MESSAGE_SEPARATOR), [outcome.message for _check, outcome in results])

    def test_a_pause_without_a_record_and_a_correction_stop_nothing(self) -> None:
        for event, found in (("PreToolUse", result("pauses", "warning", MESSAGE)), ("PostToolUse", result("corrects", "finding", MESSAGE))):
            self.assertEqual(json.loads(ADAPTER.answer_for(event, [found])[0]), {"hookSpecificOutput": {"hookEventName": event, "additionalContext": MESSAGE}})

    def test_a_blocking_check_that_fails_blocks_nothing(self) -> None:
        out, _err = ADAPTER.answer_for("PreToolUse", [result("blocks", "failed", "it failed"), result("warns", "finding", "a warning")])
        self.assertIn("additionalContext", json.loads(out)["hookSpecificOutput"])

    def test_only_passes_answer_nothing(self) -> None:
        self.assertEqual(ADAPTER.answer_for("PreToolUse", [result("blocks", "pass")]), ("", ""))


class AdapterRunTest(kit.ChecksTestCase):
    def run_main(self, declaration_file: Path, input_text: str):
        """Run the adapter's main, giving its exit code, standard output, and standard error."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = ADAPTER.main([str(declaration_file)], {}, input_text)
        return code, out.getvalue(), err.getvalue()

    def declare(self, script: str) -> Path:
        """Write a declaration of a blocking check that runs a fixture script, giving its path."""
        path = self.root / "before_write.json"
        path.write_text(json.dumps(kit.declaration([kit.declared(script)])), encoding="utf-8")
        return path

    def test_a_blocking_finding_before_a_write_denies_it_with_exit_zero(self) -> None:
        code, out, err = self.run_main(self.declare("finds.py"), json.dumps({"session_id": "s", "cwd": "/w", "tool_input": {"file_path": "/w/a.txt"}}))
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(out)["hookSpecificOutput"]["permissionDecisionReason"], MESSAGE)

    def test_a_pass_prints_nothing_and_a_crash_is_context_for_the_agent(self) -> None:
        self.assertEqual(self.run_main(self.declare("passes.py"), "{}"), (0, "", ""))
        code, out, err = self.run_main(self.declare("crashes.py"), "{}")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("label-year", json.loads(out)["hookSpecificOutput"]["additionalContext"])

    def test_a_missing_declaration_a_short_one_and_bad_input_never_fail_the_session(self) -> None:
        short = self.root / "short.json"
        short.write_text(json.dumps({"name": "label-year"}), encoding="utf-8")
        for declaration, input_text in ((self.root / "absent.json", "{}"), (short, "{}"), (self.declare("passes.py"), "{ not json")):
            with self.subTest(declaration=declaration.name, input_text=input_text):
                code, out, _err = self.run_main(declaration, input_text)
                self.assertEqual(code, 0)
                self.assertLessEqual(len(out.strip().splitlines()), 1)


if __name__ == "__main__":
    unittest.main()

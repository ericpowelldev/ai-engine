"""Tests of the adapter for Claude: the action read from a hook's input, the answer of a finding at each event, and the adapter's run that never fails the session."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
WIRING_FOLDER = MODULE_FOLDER / "wiring" / "claude"
SCRIPTS = MODULE_FOLDER / "__fixtures__" / "utils" / "checks" / "scripts"
MESSAGE = "The label has no year."

# HELPERS ---------------------------------------------------------------- #


def wiring_file(name: str):
    """Load one file of this wiring by its path, writing no bytecode into the module's folder."""
    spec = importlib.util.spec_from_file_location(f"content_type_checks_claude_{name}", WIRING_FOLDER / f"{name}.py")
    loaded = importlib.util.module_from_spec(spec)
    writes_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(loaded)
    finally:
        sys.dont_write_bytecode = writes_bytecode
    return loaded


# VARIABLES ---------------------------------------------------------------- #

ADAPTER = wiring_file("check_adapter")
CHECK_RUN = ADAPTER.load_python_file(ADAPTER.CHECK_RUN_FILE, "content_type_checks_check_run_of_test")

# CORE - TESTS ---------------------------------------------------------------- #


class ActionTest(unittest.TestCase):
    def test_the_file_of_a_write_or_a_notebook_the_command_and_the_session_come_from_the_input(self) -> None:
        write = ADAPTER.action_of({"session_id": "s1", "cwd": "/w", "tool_input": {"file_path": "/w/a.txt"}}, {}, CHECK_RUN)
        self.assertEqual(write, CHECK_RUN.Action(file="/w/a.txt", project_folder="/w", session_id="s1"))
        notebook = ADAPTER.action_of({"tool_input": {"notebook_path": "/w/a.ipynb"}}, {}, CHECK_RUN)
        self.assertEqual(notebook.file, "/w/a.ipynb")
        command = ADAPTER.action_of({"tool_input": {"command": "ls"}, "prompt": "hello"}, {}, CHECK_RUN)
        self.assertEqual((command.file, command.command), ("", "ls"))

    def test_the_project_folder_of_the_environment_wins_over_the_working_folder_of_the_input(self) -> None:
        hook_input = {"cwd": "/work/project/labels"}
        self.assertEqual(ADAPTER.action_of(hook_input, {}, CHECK_RUN).project_folder, "/work/project/labels")
        self.assertEqual(ADAPTER.action_of(hook_input, {ADAPTER.PROJECT_FOLDER_VARIABLE: "/work/project"}, CHECK_RUN).project_folder, "/work/project")


class FindingAnswerTest(unittest.TestCase):
    def test_a_blocking_finding_denies_a_tool_and_blocks_a_prompt_or_a_tool_result(self) -> None:
        out, err = ADAPTER.finding_answer("PreToolUse", "blocks", MESSAGE)
        self.assertEqual((json.loads(out), err), ({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": MESSAGE}}, ""))
        for event in ("PostToolUse", "UserPromptSubmit"):
            with self.subTest(event=event):
                out, err = ADAPTER.finding_answer(event, "blocks", MESSAGE)
                self.assertEqual((json.loads(out), err), ({"decision": "block", "reason": MESSAGE}, ""))

    def test_a_warning_and_a_blocking_finding_at_a_session_start_are_context_for_the_agent(self) -> None:
        cases = [(event, "warns") for event in ("PreToolUse", "PostToolUse", "UserPromptSubmit", "SessionStart")] + [("SessionStart", "blocks")]
        for event, on_finding in cases:
            with self.subTest(event=event, on_finding=on_finding):
                out, err = ADAPTER.finding_answer(event, on_finding, MESSAGE)
                self.assertEqual((json.loads(out), err), ({"hookSpecificOutput": {"hookEventName": event, "additionalContext": MESSAGE}}, ""))

    def test_a_finding_at_an_event_without_an_answer_goes_to_standard_error(self) -> None:
        for on_finding in ("blocks", "warns"):
            self.assertEqual(ADAPTER.finding_answer("SessionEnd", on_finding, MESSAGE), ("", MESSAGE))


class AdapterRunTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def run_main(self, declaration_file: Path, input_text: str):
        """Run the adapter's main, giving its exit code, standard output, and standard error."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = ADAPTER.main([str(declaration_file)], {}, input_text)
        return code, out.getvalue(), err.getvalue()

    def declare(self, script: str, moment: str = "before_write") -> Path:
        """Write a declaration of a blocking check that runs a fixture script, giving its path."""
        declaration = {"name": "label-year", "moment": moment, "on_finding": "blocks", "script": str(SCRIPTS / script), "patterns": [], "timeout_seconds": 20}
        path = self.root / "label-year.json"
        path.write_text(json.dumps(declaration), encoding="utf-8")
        return path

    def test_a_blocking_finding_before_a_write_denies_it_with_exit_zero(self) -> None:
        code, out, err = self.run_main(self.declare("finds.py"), json.dumps({"session_id": "s", "cwd": "/w", "tool_input": {"file_path": "/w/a.txt"}}))
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(out)["hookSpecificOutput"]["permissionDecisionReason"], MESSAGE)

    def test_a_pass_prints_nothing_and_a_failure_prints_one_line(self) -> None:
        self.assertEqual(self.run_main(self.declare("passes.py"), "{}"), (0, "", ""))
        code, out, err = self.run_main(self.declare("crashes.py"), "{}")
        self.assertEqual((code, err, len(out.strip().splitlines())), (0, "", 1))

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

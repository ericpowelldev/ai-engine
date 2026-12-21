"""Tests of running one check for one action: the variables, the file patterns, the time limit, and each outcome."""

# IMPORTS ---------------------------------------------------------------- #

import importlib.util
import json
import os
import re
import signal
import sys
import tempfile
import time
import unittest
from pathlib import Path

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
UTILS_FOLDER = MODULE_FOLDER / "utils" / "checks"
SCRIPTS = MODULE_FOLDER / "__fixtures__" / "utils" / "checks" / "scripts"
README = MODULE_FOLDER / "README.md"
BASE_ENVIRONMENT = {"PATH": os.environ.get("PATH", "")}

# HELPERS ---------------------------------------------------------------- #


def load_check_run():
    """Load the runner's file by its path, writing no bytecode into the module's folder."""
    spec = importlib.util.spec_from_file_location("check_run_under_test", UTILS_FOLDER / "check_run.py")
    loaded = importlib.util.module_from_spec(spec)
    writes_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(loaded)
    finally:
        sys.dont_write_bytecode = writes_bytecode
    return loaded


# VARIABLES ---------------------------------------------------------------- #

CHECK_RUN = load_check_run()

# CORE - TESTS ---------------------------------------------------------------- #


class CheckRunTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def declaration(self, script: str, **given) -> dict:
        """Build a declaration of a check that runs a fixture script."""
        return {"name": "label-year", "moment": "before_write", "on_finding": "blocks", "script": str(SCRIPTS / script), "patterns": [], "timeout_seconds": 20, **given}

    def write_action(self, file: str = "/work/project/labels/tomato.txt", project_folder: str = "/work/project"):
        """Build an action that writes a file."""
        return CHECK_RUN.Action(file=file, project_folder=project_folder, session_id="session-1")

    def outcome(self, declaration: dict, action, environment: dict = None):
        """Run the check for the action with the test's environment."""
        return CHECK_RUN.outcome_for(declaration, action, {**BASE_ENVIRONMENT, **(environment or {})})

    def show(self, declaration_fields: dict, action, names: list, environment: dict = None) -> dict:
        """Run the script that reports the named variables, giving what it saw."""
        found = self.outcome(self.declaration("show_env.py", **declaration_fields), action, {"SHOW": ",".join(names), **(environment or {})})
        self.assertEqual(found.kind, CHECK_RUN.OUTCOME_FINDING, found.message)
        return json.loads(found.message)

    # Variables //

    def test_the_script_receives_the_variables_of_the_action(self) -> None:
        seen = self.show({}, self.write_action(), [name for name, _meaning in CHECK_RUN.VARIABLES])
        self.assertEqual(seen[CHECK_RUN.MOMENT_VARIABLE], "before_write")
        self.assertEqual(seen[CHECK_RUN.FILE_VARIABLE], "/work/project/labels/tomato.txt")
        self.assertEqual(seen[CHECK_RUN.COMMAND_VARIABLE], "")
        self.assertEqual(seen[CHECK_RUN.VARIABLES[3][0]], "session-1")

    def test_the_script_receives_the_command_and_the_sessions_environment(self) -> None:
        action = CHECK_RUN.Action(command="ls labels", project_folder="/w")
        seen = self.show({"moment": "before_command"}, action, [CHECK_RUN.COMMAND_VARIABLE, CHECK_RUN.FILE_VARIABLE, "SHOP_NOTE"], {"SHOP_NOTE": "open"})
        self.assertEqual(seen, {CHECK_RUN.COMMAND_VARIABLE: "ls labels", CHECK_RUN.FILE_VARIABLE: "", "SHOP_NOTE": "open"})

    def test_a_variable_of_the_check_wins_over_one_of_the_same_name(self) -> None:
        seen = self.show({}, self.write_action(), [CHECK_RUN.MOMENT_VARIABLE], {CHECK_RUN.MOMENT_VARIABLE: "forged"})
        self.assertEqual(seen[CHECK_RUN.MOMENT_VARIABLE], "before_write")

    # File Patterns //

    def test_a_check_with_patterns_runs_only_for_a_file_that_matches(self) -> None:
        declaration = self.declaration("finds.py", patterns=[r"^labels/(.*/)?[^/]*\.txt$"])
        self.assertEqual(self.outcome(declaration, self.write_action("/work/project/labels/a/tomato.txt")), CHECK_RUN.Outcome(CHECK_RUN.OUTCOME_FINDING, "The label has no year."))
        self.assertEqual(self.outcome(declaration, self.write_action("/work/project/notes/tomato.md")).kind, CHECK_RUN.OUTCOME_PASS)

    def test_a_file_outside_the_project_folder_matches_without_its_leading_slashes(self) -> None:
        declaration = self.declaration("finds.py", patterns=[r"^elsewhere/labels/[^/]*\.txt$"])
        self.assertEqual(self.outcome(declaration, self.write_action("/elsewhere/labels/a.txt")).kind, CHECK_RUN.OUTCOME_FINDING)
        self.assertEqual(self.outcome(declaration, self.write_action("/work/project/labels/a.txt")).kind, CHECK_RUN.OUTCOME_PASS)

    def test_a_check_with_patterns_skips_an_action_without_a_file_and_one_without_runs_for_every_action(self) -> None:
        command = CHECK_RUN.Action(command="ls", project_folder="/w")
        self.assertEqual(self.outcome(self.declaration("finds.py", patterns=[r"^.*$"]), command).kind, CHECK_RUN.OUTCOME_PASS)
        self.assertEqual(self.outcome(self.declaration("finds.py"), command).kind, CHECK_RUN.OUTCOME_FINDING)

    def test_a_private_prefix_on_either_side_is_ignored(self) -> None:
        declaration = self.declaration("finds.py", patterns=[r"^labels/[^/]*\.txt$"])
        for file, folder in (("/private/tmp/p/labels/a.txt", "/tmp/p"), ("/tmp/p/labels/a.txt", "/private/tmp/p")):
            with self.subTest(file=file, folder=folder):
                self.assertEqual(self.outcome(declaration, self.write_action(file, folder)).kind, CHECK_RUN.OUTCOME_FINDING)

    @unittest.skipUnless(sys.platform == "darwin", "file names match without regard to case on macOS only")
    def test_patterns_match_without_regard_to_case_on_macos(self) -> None:
        declaration = self.declaration("finds.py", patterns=[r"^labels/[^/]*\.txt$"])
        self.assertEqual(self.outcome(declaration, self.write_action("/Work/Project/Labels/A.TXT", "/work/project")).kind, CHECK_RUN.OUTCOME_FINDING)

    # Outcomes //

    def test_a_passing_script_is_a_pass_whatever_it_prints(self) -> None:
        self.assertEqual(self.outcome(self.declaration("passes.py"), self.write_action()), CHECK_RUN.Outcome(CHECK_RUN.OUTCOME_PASS))

    def test_a_finding_without_a_message_gets_one_that_names_the_check(self) -> None:
        self.assertIn("label-year", self.outcome(self.declaration("finds_quietly.py"), self.write_action()).message)

    def test_a_script_that_is_not_python_runs_with_bash(self) -> None:
        self.assertEqual(self.outcome(self.declaration("finds_in_bash.sh"), self.write_action()), CHECK_RUN.Outcome(CHECK_RUN.OUTCOME_FINDING, "The tray has no label."))

    def test_a_crash_a_missing_script_and_a_run_over_the_time_limit_are_failures_of_one_line(self) -> None:
        for script, given, words in (("crashes.py", {}, "code 1"), ("absent.py", {}, "could not run"), ("runs_long.py", {"timeout_seconds": 1}, "time limit")):
            with self.subTest(script=script):
                found = self.outcome(self.declaration(script, **given), self.write_action())
                self.assertEqual(found.kind, CHECK_RUN.OUTCOME_FAILED)
                self.assertIn(words, found.message)
                self.assertNotIn("\n", found.message)

    def test_a_script_over_its_time_limit_leaves_no_process_behind(self) -> None:
        pid_file = self.root / "child.pid"
        found = self.outcome(self.declaration("starts_child.py", timeout_seconds=1), self.write_action(), {"CHILD_PID_FILE": str(pid_file)})
        self.assertIn("time limit", found.message)
        pid = int(pid_file.read_text(encoding="utf-8"))
        for _attempt in range(50):
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                return
            time.sleep(0.1)
        os.kill(pid, signal.SIGKILL)
        self.fail("the child of the script outlived the time limit")

    # Declaration //

    def test_a_declaration_that_lacks_a_field_or_is_no_object_is_refused(self) -> None:
        path = self.root / "declaration.json"
        for text in (json.dumps({"name": "label-year"}), json.dumps([1]), "{ not json"):
            with self.subTest(text=text):
                path.write_text(text, encoding="utf-8")
                with self.assertRaises(ValueError):
                    CHECK_RUN.read_declaration(path)


class VariablesSectionTest(unittest.TestCase):
    def test_the_readmes_section_equals_the_one_built_from_the_runners_variables(self) -> None:
        text = README.read_text(encoding="utf-8")
        found = re.search(rf"^(#+) {re.escape(CHECK_RUN.VARIABLES_HEADING)}$", text, re.MULTILINE)
        self.assertIsNotNone(found)
        start = found.start()
        level = len(found.group(1))
        following = re.search(rf"^#{{1,{level}}} ", text[found.end() :], re.MULTILINE)
        end = found.end() + following.start() if following else len(text)
        rows = [f"| `{name}` | {meaning} |" for name, meaning in CHECK_RUN.VARIABLES]
        expected = "\n".join([found.group(0), "", "| Variable | Holds |", "|---|---|", *rows, "", CHECK_RUN.ENVIRONMENT_NOTE])
        self.assertEqual(text[start:end].strip(), expected)


if __name__ == "__main__":
    unittest.main()

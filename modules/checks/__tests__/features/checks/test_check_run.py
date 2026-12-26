"""Tests of running the checks of a hook for one action: the variables, the file patterns, the time limit, each outcome, and checks side by side."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import re
import signal
import time
import unittest
from pathlib import Path

from lib.files.lock_folder import process_exists
from lib.files.python_file import load_python_file

kit = load_python_file(Path(__file__).resolve().parent / "checks_test_case.py", once=True)
declared = kit.declared

# CONSTANTS ---------------------------------------------------------------- #

CHECKS_DOCUMENT = kit.MODULE_FOLDER / "docs" / "checks.md"
BASE_ENVIRONMENT = kit.BASE_ENVIRONMENT
TIME_LIMIT_SECONDS = kit.TIME_LIMIT_SECONDS
# What the section of the checks' variables in the document of checks holds besides its table.
ENVIRONMENT_NOTE = "Every other variable of the session's environment reaches the script as it is."
VARIABLES_HEADING = "Variables of a check"

# VARIABLES ---------------------------------------------------------------- #

CHECK_RUN = kit.checks_file("check_run")

# HELPERS ---------------------------------------------------------------- #


def write_action(file: str = "/work/project/labels/tomato.txt", project_folder: str = "/work/project"):
    """Build an action that writes a file."""
    return CHECK_RUN.Action(file=file, project_folder=project_folder, session_id=kit.SESSION_ID)


def outcome(check: dict, action, environment: dict = None, time_limit: float = TIME_LIMIT_SECONDS):
    """Run a declaration of one check for the action, giving its outcome, or None when it does not apply."""
    results = CHECK_RUN.run_checks(kit.declaration([check], timeout_seconds=time_limit), action, {**BASE_ENVIRONMENT, **(environment or {})})
    return results[0][1] if results else None


# CORE - TESTS ---------------------------------------------------------------- #


class CheckRunTest(kit.ChecksTestCase):
    def show(self, check: dict, action, names: list, environment: dict = None) -> dict:
        """Run the script that reports the named variables, giving what it saw."""
        found = outcome(check, action, {"SHOW": ",".join(names), **(environment or {})})
        self.assertEqual(found.kind, CHECK_RUN.OUTCOME_FINDING, found.message)
        return json.loads(found.message)

    # Variables //

    def test_the_script_receives_the_variables_of_the_action(self) -> None:
        seen = self.show(declared("show_env.py"), write_action(), [name for name, _meaning in CHECK_RUN.VARIABLES])
        self.assertEqual(seen[CHECK_RUN.WHEN_VARIABLE], "before_write")
        self.assertEqual(seen[CHECK_RUN.FILE_VARIABLE], "/work/project/labels/tomato.txt")
        self.assertEqual(seen[CHECK_RUN.COMMAND_VARIABLE], "")
        self.assertEqual(seen[CHECK_RUN.SESSION_ID_VARIABLE], kit.SESSION_ID)

    def test_the_script_receives_the_command_and_the_sessions_environment(self) -> None:
        action = CHECK_RUN.Action(command="ls labels", project_folder="/w")
        seen = self.show(declared("show_env.py", when="before_shell"), action, [CHECK_RUN.COMMAND_VARIABLE, CHECK_RUN.FILE_VARIABLE, "SHOP_NOTE"], {"SHOP_NOTE": "open"})
        self.assertEqual(seen, {CHECK_RUN.COMMAND_VARIABLE: "ls labels", CHECK_RUN.FILE_VARIABLE: "", "SHOP_NOTE": "open"})

    def test_a_variable_of_the_check_wins_over_one_of_the_same_name(self) -> None:
        seen = self.show(declared("show_env.py"), write_action(), [CHECK_RUN.WHEN_VARIABLE], {CHECK_RUN.WHEN_VARIABLE: "forged"})
        self.assertEqual(seen[CHECK_RUN.WHEN_VARIABLE], "before_write")

    # File Patterns //

    def test_a_check_with_patterns_runs_only_for_a_file_that_matches(self) -> None:
        check = declared("finds.py", patterns=[r"^labels/(.*/)?[^/]*\.txt$"])
        self.assertEqual(outcome(check, write_action("/work/project/labels/a/tomato.txt")), CHECK_RUN.Outcome(CHECK_RUN.OUTCOME_FINDING, "The label has no year."))
        self.assertIsNone(outcome(check, write_action("/work/project/notes/tomato.md")))

    def test_a_file_outside_the_project_folder_matches_without_its_leading_slashes(self) -> None:
        check = declared("finds.py", patterns=[r"^elsewhere/labels/[^/]*\.txt$"])
        self.assertEqual(outcome(check, write_action("/elsewhere/labels/a.txt")).kind, CHECK_RUN.OUTCOME_FINDING)
        self.assertIsNone(outcome(check, write_action("/work/project/labels/a.txt")))

    def test_a_check_with_patterns_skips_an_action_without_a_file_and_one_without_runs_for_every_action(self) -> None:
        command = CHECK_RUN.Action(command="ls", project_folder="/w")
        self.assertIsNone(outcome(declared("finds.py", patterns=[r"^.*$"]), command))
        self.assertEqual(outcome(declared("finds.py"), command).kind, CHECK_RUN.OUTCOME_FINDING)

    def test_a_private_prefix_on_either_side_is_ignored(self) -> None:
        check = declared("finds.py", patterns=[r"^labels/[^/]*\.txt$"])
        for file, folder in (("/private/tmp/p/labels/a.txt", "/tmp/p"), ("/tmp/p/labels/a.txt", "/private/tmp/p")):
            with self.subTest(file=file, folder=folder):
                self.assertEqual(outcome(check, write_action(file, folder)).kind, CHECK_RUN.OUTCOME_FINDING)

    @unittest.skipUnless(CHECK_RUN.PATHS_IGNORE_CASE, "file names match without regard to case on macOS and Windows only")
    def test_patterns_match_without_regard_to_case_where_the_system_does(self) -> None:
        check = declared("finds.py", patterns=[r"^labels/[^/]*\.txt$"])
        self.assertEqual(outcome(check, write_action("/Work/Project/Labels/A.TXT", "/work/project")).kind, CHECK_RUN.OUTCOME_FINDING)

    # Outcomes //

    def test_a_passing_script_is_a_pass_whatever_it_prints(self) -> None:
        self.assertEqual(outcome(declared("passes.py"), write_action()), CHECK_RUN.Outcome(CHECK_RUN.OUTCOME_PASS))

    def test_a_finding_without_a_message_gets_one_that_names_the_check(self) -> None:
        self.assertIn("label-year", outcome(declared("finds_quietly.py"), write_action()).message)

    def test_a_crash_a_missing_script_and_a_run_over_the_time_limit_are_failures_of_one_line(self) -> None:
        for script, time_limit, words in (("crashes.py", TIME_LIMIT_SECONDS, "code 1"), ("absent.py", TIME_LIMIT_SECONDS, "could not run"), ("runs_long.py", 1, "time limit")):
            with self.subTest(script=script):
                found = outcome(declared(script), write_action(), time_limit=time_limit)
                self.assertEqual(found.kind, CHECK_RUN.OUTCOME_FAILED)
                self.assertIn(words, found.message)
                self.assertNotIn("\n", found.message)

    def test_an_error_of_the_runner_for_one_check_leaves_the_others_their_outcome(self) -> None:
        checks = [{**declared("finds.py"), "script": None}, declared("finds.py")]
        results = CHECK_RUN.run_checks(kit.declaration(checks), write_action(), BASE_ENVIRONMENT)
        self.assertEqual([found.kind for _check, found in results], [CHECK_RUN.OUTCOME_FAILED, CHECK_RUN.OUTCOME_FINDING])

    def test_checks_run_side_by_side_and_come_back_in_the_order_declared(self) -> None:
        checks = [declared("runs_long.py", name="slow"), declared("runs_long.py", name="slower"), declared("finds.py", name="quick")]
        started = time.monotonic()
        results = CHECK_RUN.run_checks(kit.declaration(checks, timeout_seconds=2), write_action(), BASE_ENVIRONMENT)
        self.assertLess(time.monotonic() - started, 4)
        self.assertEqual([check["name"] for check, _found in results], ["slow", "slower", "quick"])

    def test_a_script_over_its_time_limit_leaves_no_process_behind(self) -> None:
        pid_file = self.root / "child.pid"
        found = outcome(declared("starts_child.py"), write_action(), {"CHILD_PID_FILE": str(pid_file)}, time_limit=1)
        self.assertIn("time limit", found.message)
        pid = int(pid_file.read_text(encoding="utf-8"))
        for _attempt in range(50):
            if process_exists(pid) is False:
                return
            time.sleep(0.1)
        os.kill(pid, getattr(signal, "SIGKILL", signal.SIGTERM))
        self.fail("the child of the script outlived the time limit")

    @unittest.skipUnless(hasattr(os, "killpg"), "every run of the time limit has no process groups here")
    def test_a_script_over_its_time_limit_is_stopped_where_the_system_has_no_process_groups(self) -> None:
        original = os.killpg
        self.addCleanup(setattr, os, "killpg", original)
        del os.killpg
        found = outcome(declared("runs_long.py"), write_action(), time_limit=1)
        self.assertEqual(found.kind, CHECK_RUN.OUTCOME_FAILED)
        self.assertIn("time limit", found.message)

    # Declaration //

    def test_a_declaration_that_lacks_a_field_or_is_no_object_is_refused(self) -> None:
        path = self.root / "declaration.json"
        path.write_text(json.dumps(kit.declaration([declared("finds.py")])), encoding="utf-8")
        self.assertTrue(CHECK_RUN.read_declaration(path)["checks"])
        lacking = [kit.declaration([{"name": "label-year"}]), [1]]
        for field in CHECK_RUN.SETTING_FIELDS:
            lacking.append({key: value for key, value in kit.declaration([declared("finds.py")]).items() if key != field})
        for field in CHECK_RUN.CHECK_FIELDS:
            lacking.append(kit.declaration([{key: value for key, value in declared("finds.py").items() if key != field}]))
        for text in [*map(json.dumps, lacking), "{ not json"]:
            with self.subTest(text=text):
                path.write_text(text, encoding="utf-8")
                with self.assertRaises(ValueError):
                    CHECK_RUN.read_declaration(path)


class VariablesSectionTest(unittest.TestCase):
    def test_the_documents_section_equals_the_one_built_from_the_runners_variables(self) -> None:
        text = CHECKS_DOCUMENT.read_text(encoding="utf-8")
        found = re.search(rf"^(#+) {re.escape(VARIABLES_HEADING)}$", text, re.MULTILINE)
        self.assertIsNotNone(found)
        start = found.start()
        level = len(found.group(1))
        following = re.search(rf"^#{{1,{level}}} ", text[found.end() :], re.MULTILINE)
        end = found.end() + following.start() if following else len(text)
        rows = [f"| `{name}` | {meaning} |" for name, meaning in CHECK_RUN.VARIABLES]
        expected = "\n".join([found.group(0), "", "| Variable | Holds |", "|---|---|", *rows, "", ENVIRONMENT_NOTE])
        self.assertEqual(text[start:end].strip(), expected)


if __name__ == "__main__":
    unittest.main()

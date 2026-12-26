"""Tests of the starter that runs a bash script as the script of a check."""

# IMPORTS ---------------------------------------------------------------- #

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from lib.runs.bash_check import COMMAND_VARIABLE, FILE_VARIABLE, FINDING_CODE, clean_path, run_bash_script
from lib.runs.shell import find_bash
from lib.sessions.values import SESSION_ID_VARIABLE

# CONSTANTS ---------------------------------------------------------------- #

ENGINE_ROOT = Path(__file__).resolve().parents[3]
TIMEOUT_SECONDS = 20

# CORE - TESTS ---------------------------------------------------------------- #


@unittest.skipIf(find_bash() is None, "no bash was found")
class BashCheckTest(unittest.TestCase):
    """The starter hands the variables of a check to the script and passes on its code and message."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)

    def write_script(self, body: str) -> Path:
        """Write a bash script of the given body."""
        script = self.folder / "check_it.sh"
        script.write_text(body, encoding="utf-8")
        return script

    def run_body(self, body: str, environ=None, overrides=None):
        """Run a bash script of the given body with the given variables over the PATH."""
        return run_bash_script(self.write_script(body), {"PATH": os.environ["PATH"], **(environ or {})}, overrides)

    def test_the_variables_of_a_check_reach_the_script_as_check_variables(self):
        body = 'echo "$CHECK_COMMAND|$CHECK_FILE|$CHECK_SESSION|$CHECK_DIR|$PATH_NOTES|$CHECK_RANGE|$CHECK_LEFT" >&2; exit 2'
        environ = {COMMAND_VARIABLE: "ls -a", FILE_VARIABLE: "/a//b\\c.md", SESSION_ID_VARIABLE: "s1", "PATH_NOTES": "/n", "CHECK_LEFT": "x", "CHECK_RANGE": "1:2"}
        self.assertEqual(self.run_body(body, environ), (FINDING_CODE, f"ls -a|/a/b/c.md|s1|{clean_path(os.getcwd())}|/n||"))

    def test_an_override_wins(self):
        self.assertEqual(self.run_body('echo "$CHECK_TIMEOUT" >&2', overrides={"CHECK_TIMEOUT": "9"}), (0, "9"))

    def test_a_script_that_bash_cannot_read_is_no_finding(self):
        code, message = self.run_body("if then\n")
        self.assertNotIn(code, (0, FINDING_CODE))
        self.assertIn("syntax error", message)

    def test_a_missing_script_is_no_finding(self):
        code, _message = run_bash_script(self.folder / "none.sh", dict(os.environ))
        self.assertNotIn(code, (0, FINDING_CODE))

    def test_the_script_of_a_check_passes_on_the_code_and_message_of_the_bash_script_beside_it(self):
        self.write_script('echo "found" >&2; exit 2')
        check = self.folder / "check.py"
        check.write_text('from pathlib import Path\n\nfrom lib.runs.bash_check import main\n\nraise SystemExit(main(Path(__file__).with_name("check_it.sh")))\n', encoding="utf-8")
        environment = {**os.environ, "PYTHONPATH": str(ENGINE_ROOT), "PYTHONDONTWRITEBYTECODE": "1"}
        result = subprocess.run([sys.executable, str(check)], env=environment, capture_output=True, text=True, timeout=TIMEOUT_SECONDS)
        self.assertEqual((result.returncode, result.stderr.strip()), (FINDING_CODE, "found"))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()

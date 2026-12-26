"""Tests of running a script as the main program inside this process: what the script sees, its exit code, its imports, and the caller's state after it, with nothing written beside the script."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Sequence, Tuple
from unittest import mock

from baseline.__tests__.engine_test_helpers import write_json, write_text
from baseline.features.entry.script_process import run_script_file
from baseline.file_names import ENGINE_ROOT, MODULE_FILE_NAME

# CONSTANTS ---------------------------------------------------------------- #

# Prints what a script sees of its process, and what a child process of it sees.
FACTS_SCRIPT = """\
import json, os, subprocess, sys
from dataclasses import dataclass
import sibling

@dataclass
class Fact:
    name: str

child = subprocess.run([sys.executable, "-c", "import os, lib.names.names; print(os.environ['KEY'])"], capture_output=True, text=True)
print(json.dumps({
    "name": __name__, "file": __file__, "main": sys.modules["__main__"].Fact is Fact, "argv": sys.argv, "place": sys.path[0],
    "root": sys.path[1], "key": os.environ.get("KEY"), "gone": os.environ.get("GONE"), "input": sys.stdin.read(),
    "cwd": os.getcwd(), "child": child.stdout.strip(), "sibling": sibling.VALUE,
}))
"""

# CORE - SCRIPT PROCESS TESTS ---------------------------------------------------------------- #


class ScriptProcessTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))
        write_json(self.root / MODULE_FILE_NAME, {})
        self.scripts = self.root / "features" / "till" / "scripts"
        self.environment = {**os.environ, "PYTHONPATH": ENGINE_ROOT, "KEY": "given"}

    def script(self, text: str) -> str:
        """Write the script and give its path."""
        write_text(self.scripts / "count.py", text)
        return str(self.scripts / "count.py")

    def run_script(self, text: str, arguments: Sequence[str] = (), cwd: str = "") -> Tuple[int, str, str]:
        """Run a script of the text, and give its exit code, its output, and its error output."""
        output, errors = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            code = run_script_file(self.script(text), arguments, self.environment, ENGINE_ROOT, cwd or None)
        return code, output.getvalue(), errors.getvalue()

    def test_a_script_sees_what_a_python_started_on_it_sees_and_the_caller_keeps_its_state(self) -> None:
        write_text(self.scripts / "sibling.py", "VALUE = 'beside'\n")
        write_text(self.scripts / "shelf.py", "VALUE = 'shelf'\n")
        with mock.patch.object(sys, "dont_write_bytecode", False), mock.patch.dict(os.environ, {"GONE": "yes"}), mock.patch.object(sys, "stdin", io.StringIO("typed")):
            before = (sys.modules["__main__"], sys.argv, list(sys.path), dict(os.environ), sys.stdin, sys.stdout, os.getcwd())
            code, output, errors = self.run_script(FACTS_SCRIPT + "from . import shelf\n", ["a", "--b"], str(self.root))
            self.assertEqual(before, (sys.modules["__main__"], sys.argv, sys.path, dict(os.environ), sys.stdin, sys.stdout, os.getcwd()))
            self.assertFalse(sys.dont_write_bytecode)
        self.assertEqual(list(self.root.rglob("__pycache__")), [])
        path = str(self.scripts / "count.py")
        self.assertEqual((code, errors), (0, ""))
        expected = {"name": "__main__", "file": path, "main": True, "argv": [path, "a", "--b"], "place": str(self.scripts), "root": ENGINE_ROOT}
        expected.update({"key": "given", "gone": None, "input": "typed", "cwd": str(self.root), "child": "given", "sibling": "beside"})
        self.assertEqual(json.loads(output), expected)

    def test_a_script_ends_as_a_python_started_on_it_ends(self) -> None:
        texts = ("pass", "import sys; sys.exit()", "import sys; sys.exit(7)", "import sys; sys.exit(-1)", "import sys; sys.exit(256)", "import sys; sys.exit(True)", "import sys; sys.exit('no till')", "def f():\n    raise ValueError('no coin')\n\nf()", "x = = 1")
        for text in texts:
            with self.subTest(text=text):
                own = subprocess.run([sys.executable, self.script(text)], env={**self.environment, "NO_COLOR": "1"}, capture_output=True, text=True, check=False)
                self.environment["NO_COLOR"] = "1"
                code, output, errors = self.run_script(text)
                # Windows gives a process's exit code back as an unsigned number
                self.assertEqual((code % 2**32, output, errors), (own.returncode % 2**32, own.stdout, own.stderr))

    def test_an_interrupt_reaches_the_caller_who_keeps_its_state(self) -> None:
        arguments = sys.argv
        with self.assertRaises(KeyboardInterrupt):
            self.run_script("raise KeyboardInterrupt")
        self.assertIs(sys.argv, arguments)

    def test_a_script_of_a_feature_or_of_an_item_imports_its_modules_code_by_relative_imports(self) -> None:
        write_text(self.root / "features" / "till" / "ledger.py", "from ..drawer.coins import VALUE\n")
        write_text(self.root / "features" / "drawer" / "coins.py", "VALUE = 'coins'\n")
        self.assertEqual(self.run_script("from ..ledger import VALUE\nprint(VALUE)"), (0, "coins\n", ""))
        self.scripts = self.root / "content" / "skills" / "tidy-up" / "scripts"
        self.assertEqual(self.run_script("from .....features.till.ledger import VALUE\nprint(VALUE)"), (0, "coins\n", ""))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()

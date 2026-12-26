"""Tests of the fixes script on a temporary copy of a fixture engine: a fix applied and proven, and each fix refused or put back."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import json
import os
import shutil
import signal
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List, Tuple
from unittest import mock

from baseline.features.entry.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE
from baseline.features.launching.variables import ENGINE_ROOT_VARIABLE
from baseline.features.modules.module_code import import_module_file

MODULE_FOLDER = Path(__file__).resolve().parents[4]
SCRIPTS_FOLDER = MODULE_FOLDER / "features" / "engine_audit" / "scripts"

fixes_script = import_module_file(SCRIPTS_FOLDER / "fixes.py")

# CONSTANTS ---------------------------------------------------------------- #

FIXTURE_ENGINE = MODULE_FOLDER / "__fixtures__" / "features" / "engine_audit" / "engine"
PROOF_TEST = "__tests__/test_greeting.py"
PROOF_SECONDS = 30

# HELPERS ---------------------------------------------------------------- #


def make_fix(file: str, old: str, new: str, **proof: object) -> Dict[str, object]:
    """Make one fix of the fixes file, with the proof fields given or the fixture's proof."""
    return {"file": file, "old": old, "new": new, **{"proof_test": PROOF_TEST, "proof_seconds": PROOF_SECONDS, **proof}}


# CORE - TESTS ---------------------------------------------------------------- #


class FixesTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.work = Path(os.path.realpath(temporary.name))
        self.engine = self.work / "engine"
        shutil.copytree(FIXTURE_ENGINE, self.engine)

    def run_fixes(self, fixes: List[Dict[str, object]]) -> Tuple[int, str, str]:
        """Write the fixes file beside the engine copy and run the script on the copy, which the session's variable names."""
        fixes_file = self.work / "fixes.json"
        fixes_file.write_text(json.dumps({"fixes": fixes}), encoding="utf-8")
        return self.run_main([str(fixes_file)], {ENGINE_ROOT_VARIABLE: str(self.engine)})

    def run_main(self, argv: List[str], environ: dict) -> Tuple[int, str, str]:
        """Run the script's main in this process, giving its exit code, standard output, and standard error."""
        out, error = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(error):
            code = fixes_script.main(argv, environ)
        return code, out.getvalue(), error.getvalue()

    def read(self, name: str) -> bytes:
        """Read a file of the engine copy as bytes."""
        return (self.engine / name).read_bytes()

    def test_a_fix_whose_old_text_occurs_once_is_applied_and_proven(self) -> None:
        code, out, error = self.run_fixes([make_fix("greeting.py", '"hello"', '"hi"')])
        self.assertEqual(code, 0, error)
        self.assertEqual(out.splitlines(), ["fix 1 greeting.py: applied", "1 applied, 0 refused, 0 restored"])
        self.assertIn(b'GREETING = "hi"', self.read("greeting.py"))

    def test_a_fix_whose_old_text_occurs_twice_or_not_at_all_is_refused_and_changes_nothing(self) -> None:
        before = self.read("repeated.py")
        code, out, _error = self.run_fixes([make_fix("repeated.py", " = 1", " = 2"), make_fix("repeated.py", "absent", "present")])
        self.assertEqual(code, FAILURE_EXIT_CODE)
        self.assertIn("occurs 2 times", out)
        self.assertIn("occurs 0 times", out)
        self.assertEqual(self.read("repeated.py"), before)

    def test_each_fix_is_handled_on_its_own_in_order_and_a_failed_proof_puts_the_file_back_byte_for_byte(self) -> None:
        original = self.read("greeting.py").replace(b"\n", b"\r\n")
        (self.engine / "greeting.py").write_bytes(original)
        code, out, _error = self.run_fixes([make_fix("greeting.py", "{GREETING}, {name}", "{GREETING} {name}")])
        self.assertEqual(code, FAILURE_EXIT_CODE)
        self.assertIn("fix 1 greeting.py: restored, the proof failed", out)
        self.assertEqual(self.read("greeting.py"), original)
        code, out, _error = self.run_fixes([make_fix("greeting.py", '"hello"', '"hi"'), make_fix("greeting.py", '"hi"', '"hey"')])
        self.assertEqual(code, 0)
        self.assertIn(b'GREETING = "hey"', self.read("greeting.py"))

    def test_a_file_outside_the_engine_folder_or_missing_is_refused(self) -> None:
        outside = self.work / "outside.txt"
        outside.write_text("keep", encoding="utf-8")
        _code, out, _error = self.run_fixes([make_fix("../outside.txt", "keep", "lost"), make_fix("none.py", "a", "b")])
        self.assertEqual(out.count("not a file inside the engine folder"), 2)
        self.assertEqual(outside.read_text(encoding="utf-8"), "keep")

    def test_a_proof_that_is_not_one_test_file_within_a_time_limit_or_an_unknown_field_is_refused_before_anything_changes(self) -> None:
        before = self.read("greeting.py")
        proofs = [
            {"proof_test": "discover"},
            {"proof_test": [PROOF_TEST]},
            {"proof_test": "__tests__/test_missing.py"},
            {"proof_test": "../outside.py"},
            {"proof_seconds": fixes_script.PROOF_MIN_SECONDS - 1},
            {"proof_seconds": fixes_script.PROOF_MAX_SECONDS + 1},
            {"proof_seconds": 1.5},
            {"proof_seconds": "30"},
            {"proof_seconds": True},
            {"proof": "a command of its own"},
        ]
        fixes = [make_fix("greeting.py", '"hello"', '"hi"', **proof) for proof in proofs]
        fixes += [make_fix("greeting.py", "", "x"), make_fix("greeting.py", "hello", "hello")]
        code, out, _error = self.run_fixes(fixes)
        self.assertEqual(code, FAILURE_EXIT_CODE)
        self.assertIn(f"0 applied, {len(fixes)} refused, 0 restored", out)
        self.assertIn("fields that are not known: proof", out)
        self.assertEqual(self.read("greeting.py"), before)

    def test_a_proof_that_cannot_start_or_runs_past_its_time_limit_puts_the_file_back(self) -> None:
        before = self.read("greeting.py")
        fix = fixes_script.Fix(file="greeting.py", old='"hello"', new='"hi"', proof_test=PROOF_TEST, proof_seconds=PROOF_SECONDS)
        for result, wording in (({"side_effect": OSError("no interpreter")}, "could not start"), ({"return_value": "ran over its time limit of 1 seconds"}, "time limit")):
            with self.subTest(wording=wording), mock.patch.object(fixes_script, "run_test_file", **result):
                outcome = fixes_script.apply_fix(self.engine, fix)
            self.assertTrue(outcome.startswith("restored, the proof failed"), outcome)
            self.assertIn(wording, outcome)
            self.assertEqual(self.read("greeting.py"), before)

    @unittest.skipIf(os.name == "nt", "Windows ends a process without a chance to answer")
    def test_a_fix_is_put_back_when_the_script_is_told_to_end_during_the_proof(self) -> None:
        self.addCleanup(signal.signal, signal.SIGTERM, signal.getsignal(signal.SIGTERM))
        before = self.read("greeting.py")
        ending = "import os\nimport signal\nimport time\n\nos.kill(os.getppid(), signal.SIGTERM)\ntime.sleep(30)\n"
        (self.engine / "__tests__" / "test_ending.py").write_text(ending, encoding="utf-8")
        with self.assertRaises(SystemExit):
            self.run_fixes([make_fix("greeting.py", '"hello"', '"hi"', proof_test="__tests__/test_ending.py")])
        self.assertEqual(self.read("greeting.py"), before)

    def test_an_unreadable_fixes_file_or_engine_folder_exits_2(self) -> None:
        bad = self.work / "bad.json"
        for content in ("not json", json.dumps({"fixes": "no"}), json.dumps({"fixes": [{"file": "a"}]})):
            with self.subTest(content=content):
                bad.write_text(content, encoding="utf-8")
                code, _out, error = self.run_main([str(bad), "--root", str(self.engine)], {})
                self.assertEqual(code, USAGE_EXIT_CODE)
                self.assertTrue(error.startswith(f"{fixes_script.SCRIPT_NAME}: "))
        self.assertEqual(self.run_main([str(bad), "--root", str(self.work / "none")], {})[0], USAGE_EXIT_CODE)


if __name__ == "__main__":
    unittest.main()

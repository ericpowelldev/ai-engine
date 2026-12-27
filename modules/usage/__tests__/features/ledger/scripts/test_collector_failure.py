"""Tests of the line that names a failure of the usage collector: printed while the failure file is there, also a damaged one, and nothing without the file, the settings, or a wired folder."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from baseline.features.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.features.modules.module_code import import_module_file
from lib.files.python_file import load_python_file

kit = load_python_file(Path(__file__).resolve().parents[1] / "usage_test_case.py", once=True)

collector_failure = import_module_file(kit.LEDGER_FOLDER / "scripts" / "collector_failure.py")
usage_state = kit.usage_state
NOW = kit.NOW

# CORE - TESTS ---------------------------------------------------------------- #


class CollectorFailureTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.ledger = self.root / "ledger"
        self.ledger.mkdir()
        self.environ = {**kit.ENTRY, WIRED_FOLDER_VARIABLE: str(kit.write_wired_folder(self.root, self.ledger))}

    def printed(self, environ: dict = None) -> str:
        """Run the script, assert that it succeeds without an error, and give what it prints."""
        code, out, error = kit.run_main(lambda _argv, given: collector_failure.main(given), [], self.environ if environ is None else environ)
        self.assertEqual((code, error), (0, ""))
        return out

    def test_a_recorded_failure_prints_one_line_with_its_time_and_error_until_it_is_cleared(self) -> None:
        usage_state.record_failure(self.ledger, RuntimeError("cannot read\nthe rest"), NOW)
        [line] = self.printed().splitlines()
        self.assertIn(NOW.strftime(usage_state.FAILURE_TIME_FORMAT), line)
        self.assertIn("RuntimeError: cannot read", line)
        usage_state.clear_failure(self.ledger)
        self.assertEqual(self.printed(), "")

    def test_a_damaged_failure_file_still_prints_one_line(self) -> None:
        (self.ledger / usage_state.FAILURE_FILE).write_bytes(b"\xff\x00")
        self.assertEqual(len(self.printed().splitlines()), 1)

    def test_nothing_is_printed_where_no_ledger_is_known(self) -> None:
        usage_state.record_failure(self.ledger, RuntimeError("cannot read"), NOW)
        for name, environ in (("no wired folder", kit.ENTRY), ("no settings", {**kit.ENTRY, WIRED_FOLDER_VARIABLE: str(self.root / "none")})):
            with self.subTest(name):
                self.assertEqual(self.printed(environ), "")


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()

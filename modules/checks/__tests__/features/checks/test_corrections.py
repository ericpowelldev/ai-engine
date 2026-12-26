"""Tests of checks that correct the written file: their order, what the other checks see, and the file after a correction that fails or is stopped halfway."""

# IMPORTS ---------------------------------------------------------------- #

import os
import unittest
from pathlib import Path

from lib.__tests__.links import make_link
from lib.files.python_file import load_python_file

kit = load_python_file(Path(__file__).resolve().parent / "checks_test_case.py", once=True)

# CONSTANTS ---------------------------------------------------------------- #

# Bytes that are no UTF-8 text, with line endings of both kinds.
RAW_LABEL = b"tomato\r\n\xff\xfe\n"

# Why a test of folder modes is skipped where they stop nothing.
MODES_STOP = os.name != "nt" and not (hasattr(os, "geteuid") and os.geteuid() == 0)

# VARIABLES ---------------------------------------------------------------- #

CORRECTIONS = kit.checks_file("corrections")
Action = kit.checks_file("action").Action

# HELPERS ---------------------------------------------------------------- #


def correcting(script: str, name: str = "label-fix") -> dict:
    """Build the declaration of a check that corrects."""
    return kit.declared(script, name=name, when="after_write", on_finding="corrects")


# CORE - TESTS ---------------------------------------------------------------- #


class CorrectionsTest(kit.ChecksTestCase):
    def test_two_corrections_run_one_after_another_and_every_other_check_sees_the_corrected_file(self) -> None:
        self.label.write_text("tomato\n", encoding="utf-8")
        seeing = kit.declared("show_file.py", when="after_write", on_finding="warns")
        seen, first, second = self.run_all([seeing, correcting("adds_year.py"), correcting("adds_weight.py", "label-weight")], Action(file=str(self.label)))
        self.assertEqual(self.label.read_text(encoding="utf-8"), "tomato\nyear\nweight\n")
        self.assertEqual(seen.message.split(), ["tomato", "year", "weight"])
        self.assertEqual(first.message, "Added the year.")
        self.assertIn("label-weight corrected", second.message)

    def test_a_correction_that_fails_or_is_stopped_halfway_leaves_the_file_as_it_was_and_stops_nothing(self) -> None:
        for script, time_limit in (("fails_halfway.py", kit.TIME_LIMIT_SECONDS), ("stalls_halfway.py", 1)):
            with self.subTest(script=script):
                self.label.write_bytes(RAW_LABEL)
                self.label.chmod(0o640)
                mode = self.label.stat().st_mode
                [outcome] = self.run_all([correcting(script)], Action(file=str(self.label)), timeout_seconds=time_limit)
                self.assertEqual(outcome.kind, "failed")
                self.assertTrue(outcome.message.endswith(CORRECTIONS.PUT_BACK_NOTE), outcome.message)
                self.assertEqual((self.label.read_bytes(), self.label.stat().st_mode), (RAW_LABEL, mode))

    def test_a_failure_that_changed_nothing_says_nothing_of_putting_back(self) -> None:
        self.label.write_bytes(RAW_LABEL)
        [outcome] = self.run_all([correcting("crashes.py")], Action(file=str(self.label)))
        self.assertEqual(outcome.kind, "failed")
        self.assertNotIn(CORRECTIONS.PUT_BACK_NOTE, outcome.message)

    @unittest.skipIf(os.name == "nt", "links and modes are not those of this system")
    def test_a_link_that_a_failed_correction_replaced_is_made_again_with_its_file_as_it_was(self) -> None:
        target = self.root / "real.txt"
        for text in ("real.txt", str(target)):
            with self.subTest(text=text):
                target.write_bytes(RAW_LABEL)
                self.label.unlink(missing_ok=True)
                make_link(text, self.label)
                self.assertEqual(self.kinds([correcting("replaces_link.py")], Action(file=str(self.label))), ["failed"])
                self.assertEqual((os.readlink(self.label), target.read_bytes()), (text, RAW_LABEL))

    @unittest.skipIf(os.name == "nt", "links and modes are not those of this system")
    def test_a_mode_that_a_failed_correction_changed_is_put_back(self) -> None:
        self.label.write_bytes(RAW_LABEL)
        self.label.chmod(0o640)
        mode = self.label.stat().st_mode
        [outcome] = self.run_all([correcting("changes_mode.py")], Action(file=str(self.label)))
        self.assertEqual(self.label.stat().st_mode, mode)
        self.assertTrue(outcome.message.endswith(CORRECTIONS.PUT_BACK_NOTE), outcome.message)

    @unittest.skipUnless(MODES_STOP, "folder modes do not stop this process")
    def test_a_file_in_a_folder_that_cannot_be_written_is_put_back_in_place(self) -> None:
        self.label.write_bytes(RAW_LABEL)
        self.addCleanup(self.root.chmod, 0o700)
        self.root.chmod(0o500)
        [outcome] = self.run_all([correcting("fails_halfway.py")], Action(file=str(self.label)))
        self.assertEqual(self.label.read_bytes(), RAW_LABEL)
        self.assertTrue(outcome.message.endswith(CORRECTIONS.PUT_BACK_NOTE), outcome.message)

    def test_a_file_that_cannot_be_read_is_not_handed_to_the_check(self) -> None:
        [outcome] = self.run_all([correcting("adds_year.py")], Action(file=str(self.root / "absent.txt")))
        self.assertEqual(outcome.kind, "failed")
        self.assertIn("cannot be read", outcome.message)

    def test_a_file_with_its_own_bytes_is_not_written_again(self) -> None:
        self.label.write_bytes(RAW_LABEL)
        state = CORRECTIONS.read_state(str(self.label))
        before = self.label.stat().st_ino
        self.assertFalse(CORRECTIONS.put_back(state))
        self.assertEqual(self.label.stat().st_ino, before)


if __name__ == "__main__":
    unittest.main()

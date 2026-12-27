"""Tests of how the hang check judges one background task: the file that its first line names, the time of its last output, its hang, and when a hang is due."""

# IMPORTS ---------------------------------------------------------------- #

import os
import tempfile
import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file
from lib.names.system_paths import one_spelling

MODULE_FOLDER = Path(__file__).resolve().parents[3]

task_hangs = import_module_file(MODULE_FOLDER / "features" / "hang_check" / "task_hangs.py")
RunningTask = task_hangs.RunningTask

# CONSTANTS ---------------------------------------------------------------- #

START = 1000.0
WAIT = 600
REPEAT = 1800

# HELPERS ---------------------------------------------------------------- #


def hang_at(task: RunningTask, now: float, since: float = START):
    """Give the hang of a task at a time."""
    return task_hangs.task_hang("t1", task, now, since, WAIT)


# CORE - TASK TESTS ---------------------------------------------------------------- #


class TaskHangTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)

    def make_file(self, name: str, text: str = "", at: float = START) -> str:
        """Write a file, last written at a time, and give its path."""
        path = self.folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
        os.utime(path, (at, at))
        return str(path)

    # The First Line //

    def test_a_path_at_the_end_of_a_line_is_found_in_each_way_it_is_written(self) -> None:
        path = self.make_file("a b/c d.log")
        shell_temporary = "/tmp/" + Path(path).relative_to(tempfile.gettempdir()).as_posix()
        ways = [path, Path(path).as_posix(), shell_temporary]
        if os.name == "nt":
            drive, rest = os.path.splitdrive(Path(path).as_posix())
            ways.append(f"/{drive[0].lower()}{rest}")
        for way in ways:
            for line in (way, f"output: {way}\r\n", f"output:{way}\n", f'Writes "{way}"\n', f"see /no/such file, then {way} \n"):
                with self.subTest(line=line):
                    self.assertTrue(os.path.samefile(task_hangs.file_at_end(line), path))

    def test_a_line_that_ends_with_no_existing_file_names_none(self) -> None:
        path = one_spelling(self.make_file("c.log"))
        lines = ("", "started", "c.log", f"{path} is ready", f"{path}.gone", str(self.folder), f"https:/{path}", "/", "//host/share/c.log")
        for line in lines:
            with self.subTest(line=line):
                self.assertEqual(task_hangs.file_at_end(line), "")

    def test_only_a_whole_first_line_within_the_limit_is_read(self) -> None:
        long_text = "x" * task_hangs.FIRST_LINE_BYTES
        cases = {"first\nsecond\n": "first\n", "still being writ": "", f"{long_text}\n": "", "": ""}
        for number, (text, line) in enumerate(cases.items()):
            with self.subTest(number=number):
                self.assertEqual(task_hangs.first_line(self.make_file(f"{number}.output", text)), line)
        self.assertEqual(task_hangs.first_line(str(self.folder / "gone")), "")

    # The Judgement //

    def test_a_write_to_the_file_that_the_first_line_names_counts_as_output(self) -> None:
        log = self.make_file("quiet.log", at=START + WAIT)
        wrapped = RunningTask(START, "wrapper test", self.make_file("t1.output", f"output: {log}\n"))
        self.assertIsNone(hang_at(wrapped, START + WAIT + 1))
        self.assertEqual(hang_at(wrapped, START + WAIT * 2).last_output, START + WAIT)

    def test_a_task_whose_output_file_is_not_known_or_not_there_is_judged_by_its_age(self) -> None:
        for output_path in ("", str(self.folder / "gone.output")):
            with self.subTest(output_path=output_path):
                task = RunningTask(START, "npm test", output_path)
                self.assertIsNone(hang_at(task, START + WAIT - 1))
                hang = hang_at(task, START + WAIT)
                self.assertIn("has been running", hang.words)
                self.assertIsNone(hang.last_output)

    def test_output_dated_far_ahead_is_not_believed_and_output_written_during_the_look_is(self) -> None:
        now = START + WAIT * 2
        self.assertIsNotNone(hang_at(RunningTask(START, "npm test", self.make_file("ahead.output", at=now + WAIT * 10)), now))
        self.assertIsNone(hang_at(RunningTask(START, "npm test", self.make_file("fresh.output", at=now + 1)), now))

    def test_no_wait_counts_from_before_the_watcher_looked(self) -> None:
        for output_path in ("", self.make_file("t1.output")):
            with self.subTest(output_path=output_path):
                task = RunningTask(START, "", output_path)
                self.assertIsNone(hang_at(task, START + WAIT * 2, since=START + WAIT * 1.5))

    def test_a_command_is_shown_on_one_line_and_cut(self) -> None:
        words = hang_at(RunningTask(START, "npm run \\\n  build"), START + WAIT).words
        self.assertIn("t1 (npm run \\ build)", words)
        shown = task_hangs.one_line("word " * task_hangs.SHOWN_COMMAND_CHARS)
        self.assertEqual(len(shown), task_hangs.SHOWN_COMMAND_CHARS)
        self.assertTrue(shown.endswith(task_hangs.CUT_MARK))

    # When It Is Due //

    def test_a_hang_judged_by_output_is_due_again_only_after_new_output_and_the_repeat_time(self) -> None:
        named, later = START + WAIT, START + WAIT + REPEAT
        silent, printed, by_age = (task_hangs.Hang("task-t1", "words", at) for at in (START, named + 1, None))
        for hang, last_named, now, due in (
            (silent, None, named, True),
            (silent, named, later, False),
            (printed, named, later - 1, False),
            (printed, named, later, True),
            (by_age, named, later - 1, False),
            (by_age, named, later, True),
        ):
            with self.subTest(hang=hang, last_named=last_named, now=now):
                self.assertEqual(task_hangs.is_due(hang, last_named, now, REPEAT), due)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()

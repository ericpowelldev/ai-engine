"""Tests of the parts that watchers share: an event's text fields, the waits, the newest-runner mark, and a file's last write."""

# IMPORTS ---------------------------------------------------------------- #

import shutil
import tempfile
import unittest
from pathlib import Path

from lib.sessions.watching import SECONDS_PER_MINUTE, SHORTEST_STEP_SECONDS, is_newest, last_write, minutes, step_seconds, take_over, text_of

# CORE - WATCHING TESTS ---------------------------------------------------------------- #


class TextOfTest(unittest.TestCase):
    def test_gives_a_text_field_or_an_empty_text(self) -> None:
        self.assertEqual(text_of({"key": "value"}, "key"), "value")
        self.assertEqual(text_of({}, "key"), "")
        self.assertEqual(text_of({"key": 5}, "key"), "")


class StepSecondsTest(unittest.TestCase):
    def test_a_long_wait_sleeps_the_longest_step(self) -> None:
        self.assertEqual(step_seconds(10_000, 7), 7)

    def test_a_short_wait_sleeps_a_tenth_of_it(self) -> None:
        self.assertEqual(step_seconds(5, 60), 0.5)

    def test_a_zero_wait_still_sleeps_the_shortest_step(self) -> None:
        self.assertEqual(step_seconds(0, 60), SHORTEST_STEP_SECONDS)


class MinutesTest(unittest.TestCase):
    def test_counts_whole_minutes_and_at_least_one(self) -> None:
        self.assertEqual(minutes(3 * SECONDS_PER_MINUTE + 1), "3 minutes")
        self.assertEqual(minutes(0), "1 minute")


class NewestRunnerTest(unittest.TestCase):
    def setUp(self) -> None:
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder, True)
        self.mark = self.folder / "session" / "newest"

    def test_a_later_runner_takes_over_from_an_earlier_one(self) -> None:
        first = take_over(self.mark)
        self.assertTrue(is_newest(self.mark, first))
        second = take_over(self.mark)
        self.assertFalse(is_newest(self.mark, first))
        self.assertTrue(is_newest(self.mark, second))

    def test_a_missing_mark_names_no_runner(self) -> None:
        self.assertFalse(is_newest(self.mark, "anyone"))


class LastWriteTest(unittest.TestCase):
    def test_a_change_of_size_shows_and_a_missing_file_gives_zeros(self) -> None:
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder, True)
        path = folder / "log"
        self.assertEqual(last_write(path), (0, 0))
        path.write_text("a", encoding="utf-8")
        before = last_write(path)
        path.write_text("ab", encoding="utf-8")
        self.assertNotEqual(last_write(path), before)


if __name__ == "__main__":
    unittest.main()

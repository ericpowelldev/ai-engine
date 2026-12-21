"""Tests of running a watcher to its message, with watcher files written in a temporary folder and a fixed clock."""

# IMPORTS ---------------------------------------------------------------- #

import json
import shutil
import tempfile
import textwrap
import unittest
from pathlib import Path

from lib.sessions.watchers import run_watcher
from lib.sessions.watching import Clock

# CONSTANTS ---------------------------------------------------------------- #

ENTRY_NAME = "oven-watch"

SPEAKS = """
def watch(event, wired_folder, entry_name, clock):
    return f"{event['name']} {wired_folder.name} {entry_name} {clock.now()}"
"""
SILENT = "def watch(event, wired_folder, entry_name, clock):\n    return None\n"
EMPTY = "def watch(event, wired_folder, entry_name, clock):\n    return ''\n"
NOT_TEXT = "def watch(event, wired_folder, entry_name, clock):\n    return 5\n"
CRASHES = "def watch(event, wired_folder, entry_name, clock):\n    raise RuntimeError('broken')\n"
NO_WATCH = "VALUE = 1\n"
BAD_SYNTAX = "def watch(:\n"

# CORE - WATCHERS TESTS ---------------------------------------------------------------- #


class RunWatcherTest(unittest.TestCase):
    def setUp(self) -> None:
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder, True)
        self.wired = self.folder / "wired"
        self.clock = Clock(now=lambda: 42.0, sleep=lambda seconds: None)

    def watcher(self, name: str, text: str) -> Path:
        path = self.folder / f"{name}.py"
        path.write_text(textwrap.dedent(text), encoding="utf-8")
        return path

    def run_on(self, path: Path, event_text: str):
        """Run a watcher file on an event for the entry name, with the fixed clock."""
        return run_watcher(path, event_text, self.wired, ENTRY_NAME, self.clock)

    def test_a_message_is_given_from_the_event_the_wired_folder_the_entry_name_and_the_clock(self) -> None:
        message = self.run_on(self.watcher("speaks", SPEAKS), json.dumps({"name": "stop"}))
        self.assertEqual(message, f"stop wired {ENTRY_NAME} 42.0")

    def test_no_message_an_empty_one_or_one_that_is_not_text_gives_none(self) -> None:
        for name, text in (("silent", SILENT), ("empty", EMPTY), ("not_text", NOT_TEXT)):
            self.assertIsNone(self.run_on(self.watcher(name, text), "{}"), name)

    def test_a_broken_watcher_gives_none(self) -> None:
        for name, text in (("crashes", CRASHES), ("no_watch", NO_WATCH), ("bad_syntax", BAD_SYNTAX)):
            self.assertIsNone(self.run_on(self.watcher(name, text), "{}"), name)
        self.assertIsNone(self.run_on(self.folder / "missing.py", "{}"))

    def test_an_event_that_is_not_a_json_object_gives_none(self) -> None:
        speaks = self.watcher("speaks", SPEAKS)
        for event_text in ("", "{broken", "[1]", '"text"'):
            self.assertIsNone(self.run_on(speaks, event_text), event_text)


if __name__ == "__main__":
    unittest.main()

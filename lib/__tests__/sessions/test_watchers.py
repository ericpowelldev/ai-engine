"""Tests of running a watcher to its message, with watcher files written in a temporary folder and a fixed clock."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import shutil
import tempfile
import textwrap
import unittest
from pathlib import Path
from types import SimpleNamespace

from baseline.features.modules.module_code import import_module_file
from baseline.features.wired_folder.places import places_of
from lib.forms.transcript_reader import TRANSCRIPT_READER, build_transcript_reader
from lib.options.number_checks import is_positive_number
from lib.options.settings_file import STATE_FOLDER_KEY, TRANSCRIPT_READER_KEY
from lib.sessions.watchers import (
    TIMEOUT_MARGIN_SECONDS,
    last_handed_wake,
    report_missing_wake,
    run_watcher,
    watcher_handler,
    write_watcher_settings,
)
from lib.sessions.watching import Clock

# TYPES ---------------------------------------------------------------- #


class Handed:
    """Anything with `get`: the values handed under each name."""

    def __init__(self, values: dict) -> None:
        self.values = values

    def get(self, name: str):
        """Give the values handed under a name."""
        return self.values.get(name, [])


class Issues:
    """Records each issue added, with its source."""

    def __init__(self) -> None:
        self.added = []

    def module_source(self, module_key: str) -> str:
        """Name a module as an issue's source."""
        return f"module {module_key}"

    def add(self, source: str, message: str) -> None:
        """Record an issue."""
        self.added.append((source, message))


class Writer:
    """Records each file written, by its path under the wired folder."""

    def __init__(self) -> None:
        self.written = {}

    def write(self, path: str, text: str) -> None:
        """Record a written file."""
        self.written[path] = text


def make_context(options: dict, handed: dict):
    """Build the part of a wiring's context that a watcher's wiring reads."""
    return SimpleNamespace(
        options=options,
        option_defaults={"wait_seconds": 9},
        handoffs=Handed(handed),
        brand=BRAND,
        module_key=MODULE_KEY,
        places=places_of("/profile", "/engine", {MODULE_KEY: f"/{MODULE_KEY}"}),
        issues=Issues(),
        writer=Writer(),
    )


# CONSTANTS ---------------------------------------------------------------- #

MODULE_KEY = "oven-watch"

SPEAKS = """
def watch(event, wired_folder, module_key, clock):
    return f"{event['name']} {wired_folder.name} {module_key} {clock.now()}"
"""
SILENT = "def watch(event, wired_folder, module_key, clock):\n    return None\n"
EMPTY = "def watch(event, wired_folder, module_key, clock):\n    return ''\n"
NOT_TEXT = "def watch(event, wired_folder, module_key, clock):\n    return 5\n"
CRASHES = "def watch(event, wired_folder, module_key, clock):\n    raise RuntimeError('broken')\n"
NO_WATCH = "VALUE = 1\n"
BAD_SYNTAX = "def watch(:\n"

WAKE_NAME = "wake_adapter"
BRAND = "brandx"
SETTINGS_FILE_NAME = "oven.json"
WHAT = "oven check"
CHECKS = {"wait_seconds": is_positive_number}

# CORE - WATCHERS TESTS ---------------------------------------------------------------- #


class RunWatcherTest(unittest.TestCase):
    def setUp(self) -> None:
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder, True)
        (self.folder / "module.json").write_text("{}", encoding="utf-8")
        self.wired = self.folder / "wired"
        self.clock = Clock(now=lambda: 42.0, sleep=lambda seconds: None)

    def watcher(self, name: str, text: str) -> Path:
        """Write a watcher file and give its path."""
        path = self.folder / f"{name}.py"
        path.write_text(textwrap.dedent(text), encoding="utf-8")
        return path

    def run_on(self, path: Path, event_text: str):
        """Run a watcher file on an event for the module key, with the fixed clock."""
        return run_watcher(path, event_text, self.wired, MODULE_KEY, import_module_file, self.clock)

    def test_a_message_is_given_from_the_event_the_wired_folder_the_module_key_and_the_clock(self) -> None:
        message = self.run_on(self.watcher("speaks", SPEAKS), json.dumps({"name": "stop"}))
        self.assertEqual(message, f"stop wired {MODULE_KEY} 42.0")

    def test_no_message_an_empty_one_or_one_that_is_not_text_gives_none(self) -> None:
        for name, text in (("silent", SILENT), ("empty", EMPTY), ("not_text", NOT_TEXT)):
            self.assertIsNone(self.run_on(self.watcher(name, text), "{}"), name)

    def test_a_broken_watcher_gives_none(self) -> None:
        for name, text in (("crashes", CRASHES), ("no_watch", NO_WATCH), ("bad_syntax", BAD_SYNTAX)):
            self.assertIsNone(self.run_on(self.watcher(name, text), "{}"), name)
        self.assertIsNone(self.run_on(self.folder / "missing.py", "{}"))

    def test_a_watcher_reaches_another_file_of_its_module_by_a_relative_import(self) -> None:
        self.watcher("words", 'GREETING = "hello"\n')
        text = "from .words import GREETING\n\ndef watch(event, wired_folder, module_key, clock):\n    return GREETING\n"
        self.assertEqual(self.run_on(self.watcher("greets", text), "{}"), "hello")

    def test_an_event_that_is_not_a_json_object_gives_none(self) -> None:
        speaks = self.watcher("speaks", SPEAKS)
        for event_text in ("", "{broken", "[1]", '"text"'):
            self.assertIsNone(self.run_on(speaks, event_text), event_text)


class WatcherWiringTest(unittest.TestCase):
    def test_the_last_wake_with_a_command_and_a_handler_is_given(self) -> None:
        first = {"command": "one", "handler": {"type": "command"}}
        last = {"command": "two", "handler": {"type": "command"}}
        broken = [{"command": "", "handler": {}}, {"command": "x", "handler": "text"}, {"handler": {}}, "text"]
        self.assertEqual(last_handed_wake(Handed({WAKE_NAME: [first, last, *broken]}), WAKE_NAME), last)

    def test_no_wake_is_given_when_none_is_handed_or_none_is_whole(self) -> None:
        self.assertIsNone(last_handed_wake(Handed({}), WAKE_NAME))
        self.assertIsNone(last_handed_wake(Handed({WAKE_NAME: [{"command": "x"}]}), WAKE_NAME))

    def test_a_missing_wake_is_reported_with_what_is_not_wired(self) -> None:
        context = make_context({}, {})
        report_missing_wake(context, WAKE_NAME, WHAT)
        [(source, message)] = context.issues.added
        self.assertEqual(source, f"module {MODULE_KEY}")
        self.assertIn(WAKE_NAME, message)
        self.assertIn(f"no {WHAT} is wired", message)

    def test_the_handler_runs_the_watcher_with_a_timeout_above_its_longest_run(self) -> None:
        wake = {"command": "run wake", "handler": {"type": "command", "asyncRewake": True}}
        handler = watcher_handler(wake, Path("/a b/watch.py"), Path("/wired"), MODULE_KEY, 10.2)
        self.assertEqual(handler["command"], f"run wake '/a b/watch.py' /wired {MODULE_KEY}")
        self.assertEqual(handler["timeout"], 11 + TIMEOUT_MARGIN_SECONDS)
        self.assertIs(handler["asyncRewake"], True)
        self.assertNotIn("command", wake["handler"])

    def test_the_settings_are_written_with_the_options_the_state_folder_and_the_reader_path(self) -> None:
        reader = build_transcript_reader(BRAND, "/reader.py")
        context = make_context({"wait_seconds": 5}, {TRANSCRIPT_READER: [reader]})
        values = write_watcher_settings(context, CHECKS, SETTINGS_FILE_NAME, WHAT)
        expected = {"wait_seconds": 5, STATE_FOLDER_KEY: context.places.state_folder, TRANSCRIPT_READER_KEY: "/reader.py"}
        self.assertEqual(values, expected)
        self.assertEqual(json.loads(context.writer.written[f"engine/modules/{MODULE_KEY}/{SETTINGS_FILE_NAME}"]), expected)
        self.assertEqual(context.issues.added, [])

    def test_a_bad_option_takes_its_default_with_one_issue_and_the_settings_are_written(self) -> None:
        reader = build_transcript_reader(BRAND, "/reader.py")
        context = make_context({"wait_seconds": 0}, {TRANSCRIPT_READER: [reader]})
        values = write_watcher_settings(context, CHECKS, SETTINGS_FILE_NAME, WHAT)
        self.assertEqual(values["wait_seconds"], context.option_defaults["wait_seconds"])
        [(_source, message)] = context.issues.added
        self.assertIn("wait_seconds", message)
        self.assertIn("so its default applies", message)
        self.assertIn(f"engine/modules/{MODULE_KEY}/{SETTINGS_FILE_NAME}", context.writer.written)

    def test_a_missing_reader_is_reported_with_the_bad_options_and_nothing_is_written(self) -> None:
        context = make_context({"wait_seconds": "x"}, {})
        self.assertIsNone(write_watcher_settings(context, CHECKS, SETTINGS_FILE_NAME, WHAT))
        self.assertEqual(len(context.issues.added), 2)
        self.assertEqual(context.writer.written, {})


if __name__ == "__main__":
    unittest.main()

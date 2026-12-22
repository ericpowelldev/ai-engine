"""Tests of the wake adapter of Claude and of the handed `claude_wake`: the wake by exit code, the quiet exits, the script that `module.json` names, and the form a module builds a watcher's settings entry from."""

# IMPORTS ---------------------------------------------------------------- #

import io
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import wiring_file
from baseline.features.wiring.wiring_load import PHASE_HAND
from baseline.file_names import ENGINE_ROOT
from baseline.features.issues.issues import Issues
from baseline.features.entry.scripts.run import script_path_of
from baseline.features.wired_folder.writer import Writer
from lib.runs.runs import WIRED_OPTION, event_run_line
from lib.sessions.watching import Clock

from .....wiring_test_kit import BRAND, MODULE_FOLDER, brand_wiring_folder, connector_context

# CONSTANTS ---------------------------------------------------------------- #

WAKE_SCRIPT = brand_wiring_folder("waking") / "wake.py"
WATCHER_MODULE_KEY = "oven-watch"
SPEAKS = "def watch(event, wired_folder, module_key, clock):\n    return f\"{event['name']} {wired_folder.name} {module_key} {clock.now()}\"\n"
SILENT = "def watch(event, wired_folder, module_key, clock):\n    return None\n"
EVENT_TEXT = json.dumps({"name": "idle"})

# CORE - WAKE ADAPTER TESTS ---------------------------------------------------------------- #


class WakeAdapterTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.wake = wiring_file(MODULE_FOLDER, "waking", BRAND, "wake")

    def setUp(self) -> None:
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder, True)
        (self.folder / "module.json").write_text("{}", encoding="utf-8")
        self.wired = self.folder / "wired"
        self.clock = Clock(now=lambda: 7.0, sleep=lambda seconds: None)

    def watcher(self, name: str, text: str) -> Path:
        """Write a watcher file into the test's folder."""
        path = self.folder / f"{name}.py"
        path.write_text(text, encoding="utf-8")
        return path

    def run_adapter(self, arguments, event_text: str = EVENT_TEXT):
        """Run the adapter in this process, giving its exit code and what it wrote on standard error."""
        stderr = io.StringIO()
        code = self.wake.run([str(argument) for argument in arguments], io.StringIO(event_text), stderr, self.clock)
        return code, stderr.getvalue()

    def test_a_message_wakes_with_its_exit_code_and_the_message_on_standard_error(self) -> None:
        code, error = self.run_adapter([self.watcher("speaks", SPEAKS), self.wired, WATCHER_MODULE_KEY])
        self.assertEqual(code, self.wake.WAKE_EXIT_CODE)
        self.assertEqual(error.strip(), f"idle wired {WATCHER_MODULE_KEY} 7.0")

    def test_no_message_exits_quietly(self) -> None:
        self.assertEqual(self.run_adapter([self.watcher("silent", SILENT), self.wired, WATCHER_MODULE_KEY]), (self.wake.QUIET_EXIT_CODE, ""))

    def test_input_that_is_no_object_exits_quietly(self) -> None:
        self.assertEqual(self.run_adapter([self.watcher("speaks", SPEAKS), self.wired, WATCHER_MODULE_KEY], "not json"), (self.wake.QUIET_EXIT_CODE, ""))

    def test_only_the_print_mode_environment_is_a_print_mode_run(self) -> None:
        self.assertTrue(self.wake.is_print_mode_run({self.wake.ENTRYPOINT_VARIABLE: self.wake.PRINT_MODE_ENTRYPOINT}))
        self.assertFalse(self.wake.is_print_mode_run({self.wake.ENTRYPOINT_VARIABLE: "interactive"}))
        self.assertFalse(self.wake.is_print_mode_run({}))

    def test_a_print_mode_run_starts_no_watcher(self) -> None:
        environment = {self.wake.ENTRYPOINT_VARIABLE: self.wake.PRINT_MODE_ENTRYPOINT}
        stderr = io.StringIO()
        arguments = [str(self.watcher("speaks", SPEAKS)), str(self.wired), WATCHER_MODULE_KEY]
        self.assertEqual(self.wake.run(arguments, io.StringIO(EVENT_TEXT), stderr, self.clock, environment), self.wake.QUIET_EXIT_CODE)
        self.assertEqual(stderr.getvalue(), "")

    def test_a_missing_or_extra_argument_exits_quietly(self) -> None:
        speaks = self.watcher("speaks", SPEAKS)
        for arguments in ([speaks, self.wired], [speaks, self.wired, WATCHER_MODULE_KEY, "extra"], []):
            with self.subTest(arguments=arguments):
                self.assertEqual(self.run_adapter(arguments), (self.wake.QUIET_EXIT_CODE, ""))

    def test_started_as_a_program_with_the_engine_on_its_path_it_wakes_through_its_exit_code(self) -> None:
        environment = {name: value for name, value in os.environ.items() if name != self.wake.ENTRYPOINT_VARIABLE}
        environment["PYTHONPATH"] = ENGINE_ROOT
        done = subprocess.run(
            [sys.executable, str(WAKE_SCRIPT), str(self.watcher("speaks", SPEAKS)), str(self.wired), WATCHER_MODULE_KEY],
            input=EVENT_TEXT,
            capture_output=True,
            text=True,
            timeout=30,
            env=environment,
        )
        self.assertEqual(done.returncode, self.wake.WAKE_EXIT_CODE)
        self.assertTrue(done.stderr.startswith(f"idle wired {WATCHER_MODULE_KEY} "))
        self.assertEqual(done.stdout, "")


class WakeHandoffTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.handoff = wiring_file(MODULE_FOLDER, "waking", BRAND, "connectors")

    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)

    def handed_form(self) -> dict:
        """Run the hand connector on a temporary profile and give the one value it hands under `claude_wake`."""
        issues = Issues()
        writer = Writer(self.root / "wired", brand=BRAND)
        context = connector_context(self.root, "hand_wake", PHASE_HAND, writer, issues)
        self.handoff.hand_wake(context)
        handed = context.handoffs.get(self.handoff.WAKE_HANDOFF)
        self.assertEqual(len(handed), 1)
        self.assertEqual(issues.as_dicts(), [])
        return handed[0]

    def test_the_command_starts_the_wake_script_of_this_module_for_the_wired_folder(self) -> None:
        command = self.handed_form()[self.handoff.COMMAND_KEY]
        parts = shlex.split(command)
        wired_folder = parts[parts.index(WIRED_OPTION) + 1]
        self.assertEqual(command, event_run_line(self.root / "engine", wired_folder, MODULE_FOLDER, self.handoff.WAKE_SCRIPT_NAME))

    def test_a_missing_engine_wakes_no_session(self) -> None:
        done = subprocess.run(["bash", "-c", self.handed_form()[self.handoff.COMMAND_KEY]], input="{}", capture_output=True, text=True, timeout=30)
        self.assertEqual((done.returncode, done.stderr), (0, ""))

    def test_the_script_that_module_json_names_is_the_wake_adapter_of_the_brand(self) -> None:
        path = script_path_of(str(MODULE_FOLDER), self.handoff.WAKE_SCRIPT_NAME, ENGINE_ROOT, BRAND)
        self.assertEqual(Path(path).resolve(), WAKE_SCRIPT.resolve())

    def test_a_handler_built_from_the_form_wakes_in_the_background_and_quotes_its_paths(self) -> None:
        form = self.handed_form()
        watcher, wired = "/a folder/watcher.py", "/the wired"
        handler = dict(form[self.handoff.HANDLER_KEY], command=f"{form[self.handoff.COMMAND_KEY]} {shlex.quote(watcher)} {shlex.quote(wired)} {shlex.quote(WATCHER_MODULE_KEY)}")
        self.assertIs(handler["asyncRewake"], True)
        self.assertEqual(handler["type"], "command")
        self.assertEqual(shlex.split(handler["command"])[-3:], [watcher, wired, WATCHER_MODULE_KEY])

    def test_the_handed_handler_is_a_copy(self) -> None:
        form = self.handed_form()
        form[self.handoff.HANDLER_KEY]["timeout"] = 1
        self.assertNotIn("timeout", self.handed_form()[self.handoff.HANDLER_KEY])


if __name__ == "__main__":
    unittest.main()

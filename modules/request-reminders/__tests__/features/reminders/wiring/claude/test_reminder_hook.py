"""Tests of request reminders for Claude: a wiring run of a temporary profile that loads this module, a fixture module with reminders, and the brand's agent module, on a temporary engine root and a temporary home, and the written hook run as Claude runs it, through the entry script."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import List

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, instruction_file_name, wire_temporary_profile, wiring_file

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
BRAND = Path(__file__).resolve().parent.name
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "features" / "reminders" / "wiring" / "shared" / "allotment"
SETTINGS_FILE_NAME = "settings.json"
TIMEOUT_SECONDS = 30
REQUEST = "Plan the spring beds."

# VARIABLES ---------------------------------------------------------------- #

TEXTS = wiring_file(MODULE_FOLDER, "reminders", "shared", "reminder_texts")

# CORE - TESTS ---------------------------------------------------------------- #


class ReminderHookTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))

    def wire(self, fixtures: List[Path]) -> Path:
        """Wire the profile with the fixture modules and give the wired folder."""
        modules = [LoadedModule(MODULE_FOLDER), *(LoadedModule(folder) for folder in fixtures), LoadedModule(agent_module_folder(BRAND))]
        wiring = wire_temporary_profile(self.root, BRAND, modules, profile_name="garden")
        self.home = wiring.home
        return wiring.wired_folder

    def hook_commands(self, wired: Path) -> List[str]:
        """Give the commands of this module's prompt hooks in the written settings file."""
        settings = json.loads((wired / SETTINGS_FILE_NAME).read_text(encoding="utf-8"))
        return [hook["command"] for entry in settings.get("hooks", {}).get("UserPromptSubmit", []) for hook in entry["hooks"] if str(MODULE_FOLDER) in hook["command"]]

    def run_hook(self, command: str, input_text: str) -> str:
        """Run the hook's command as Claude runs it, check that it exits 0 with no error text, and give what it prints."""
        environment = {"HOME": str(self.home), "PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1"}
        done = subprocess.run(["bash", "-c", command], input=input_text, capture_output=True, text=True, env=environment, timeout=TIMEOUT_SECONDS)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        return done.stdout

    def test_the_always_on_piece_is_written(self) -> None:
        wired = self.wire([FIXTURE_MODULE])
        self.assertIn(TEXTS.GUIDANCE_TEXT, (wired / instruction_file_name(BRAND)).read_text(encoding="utf-8"))

    def test_no_hook_and_no_always_on_piece_are_written_without_a_reminder(self) -> None:
        wired = self.wire([])
        self.assertEqual(self.hook_commands(wired), [])
        instruction_file = wired / instruction_file_name(BRAND)
        self.assertNotIn(TEXTS.GUIDANCE_TEXT, instruction_file.read_text(encoding="utf-8") if instruction_file.is_file() else "")

    def test_the_hook_adds_the_note_to_a_request_and_to_a_command_with_text(self) -> None:
        wired = self.wire([FIXTURE_MODULE])
        [command] = self.hook_commands(wired)
        for prompt in (REQUEST, "/deploy staging"):
            with self.subTest(prompt=prompt):
                answer = json.loads(self.run_hook(command, json.dumps({"prompt": prompt})))["hookSpecificOutput"]
                self.assertEqual(answer["hookEventName"], "UserPromptSubmit")
                label, *lines = answer["additionalContext"].splitlines()
                self.assertEqual(label, TEXTS.NOTE_LABEL)
                self.assertEqual(len(lines), 2)

    def test_the_hook_stays_silent_for_what_is_no_request(self) -> None:
        [command] = self.hook_commands(self.wire([FIXTURE_MODULE]))
        events = (
            {"prompt": "/wrap"},
            {"prompt": "<task-notification>\n<status>completed</status>"},
            {"prompt": '<agent-message from="worker-7">\ndone\n</agent-message>'},
            {"prompt": '<cross-session-message from="other">\ndone\n</cross-session-message>'},
            {"prompt": "Another Claude session sent a message:\ndone"},
            {"prompt": REQUEST, "agent_id": "worker-7"},
        )
        for input_text in (*(json.dumps(event) for event in events), "not json", "[]"):
            with self.subTest(input_text=input_text):
                self.assertEqual(self.run_hook(command, input_text), "")

    def test_the_hook_stays_silent_when_the_notes_file_is_missing(self) -> None:
        wired = self.wire([FIXTURE_MODULE])
        [command] = self.hook_commands(wired)
        [note_file] = wired.rglob(TEXTS.REMINDERS_FILE_NAME)
        note_file.unlink()
        self.assertEqual(self.run_hook(command, json.dumps({"prompt": REQUEST})), "")


if __name__ == "__main__":
    unittest.main()

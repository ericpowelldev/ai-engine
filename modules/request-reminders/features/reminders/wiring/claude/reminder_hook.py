"""Hand connector: hands to Claude's settings file the hook that adds the note of the reminders to a prompt."""

# IMPORTS ---------------------------------------------------------------- #

from pathlib import Path

from lib.runs.runs import event_run_line

from ..shared.reminder_texts import REMINDERS_FILE_NAME, main_reminders

# CONSTANTS ---------------------------------------------------------------- #

# The handoff that the settings file of Claude's wiring reads, in the form `{"settings": <object>}`.
SETTINGS_HANDOFF = "claude_settings"

HOOK_TIMEOUT_SECONDS = 10
PROMPT_EVENT = "UserPromptSubmit"

# This module's script, by its name in its `module.json`.
REMIND_SCRIPT = "remind"

# CORE - SETTINGS HANDOFF ---------------------------------------------------------------- #


def hand_reminder_hook(context) -> None:
    """Hand the settings entry of the hook that runs `remind` on the note's file, when a reminder is for the main session."""
    if not main_reminders(context.content):
        return
    places = context.places
    wired_folder = str(context.writer.wired_folder)
    note_file = Path(wired_folder) / places.wired_module_file(context.module_key, REMINDERS_FILE_NAME)
    command = event_run_line(places.engine_root, wired_folder, context.module_folder, REMIND_SCRIPT, [str(note_file)])
    hook = {"type": "command", "command": command, "timeout": HOOK_TIMEOUT_SECONDS}
    context.handoffs.hand(SETTINGS_HANDOFF, {"settings": {"hooks": {PROMPT_EVENT: [{"hooks": [hook]}]}}})

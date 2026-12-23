"""remind.py: add the note of the architect's standing reminders to a prompt that the architect typed or set up.

It reads the hook's JSON on standard input and prints the note's file as added context of the event `UserPromptSubmit`. It prints nothing for an automatic turn, a command with nothing after it, a worker's call, input that is no JSON object or has no prompt, and a missing or empty file. It always exits 0.

Usage: engine.py run --wired <wired folder> <module path> remind <reminders file>
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Mapping, Optional, Sequence

from lib.files.files import json_object_of
from lib.forms.handed import text_of

# CONSTANTS ---------------------------------------------------------------- #

PROMPT_EVENT = "UserPromptSubmit"

# How the text of a turn that nobody typed starts: a background task's notice, a message from a worker or from another session, and the line that opens such a message in a transcript.
AUTOMATIC_TURN_MARKS = ("<task-notification", "<agent-message", "<cross-session-message", "Another Claude session sent a message:")

# A prompt that is only a command: a slash and one word.
COMMAND_ALONE = re.compile(r"/\S+")

# HELPERS ---------------------------------------------------------------- #


def is_request(event: Mapping) -> bool:
    """Tell whether an event carries a request that gets the reminders: a prompt of the main session that is neither automatic nor a command alone."""
    prompt = text_of(event, "prompt").strip()
    if not prompt or text_of(event, "agent_id"):
        return False
    return not prompt.startswith(AUTOMATIC_TURN_MARKS) and not COMMAND_ALONE.fullmatch(prompt)


def read_note(path: Path) -> str:
    """Read the note's file, empty when it is missing or cannot be read."""
    try:
        return path.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeDecodeError):
        return ""


def context_answer(note: str) -> str:
    """Render the hook's answer that adds the note to the context of the prompt."""
    return json.dumps({"hookSpecificOutput": {"hookEventName": PROMPT_EVENT, "additionalContext": note}})


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, input_text: Optional[str] = None) -> int:
    """Answer one prompt event and give 0."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    event = json_object_of(sys.stdin.read() if input_text is None else input_text)
    if not arguments or not is_request(event):
        return 0
    note = read_note(Path(arguments[0]))
    if note:
        print(context_answer(note))
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())

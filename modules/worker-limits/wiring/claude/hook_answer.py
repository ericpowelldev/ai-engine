"""hook_answer.py: the shared frame of the limit scripts for Claude: read the hook's input as a call of a tool, run a limit's check, and answer in the form that Claude's hooks read.

`LIMITS_FOLDER` is the module's `utils/limits/` folder, from which each limit script loads the neutral checks by path.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from pathlib import Path
from typing import Callable, Optional, TextIO

from lib.files.python_file import load_python_file

LIMITS_FOLDER = Path(__file__).resolve().parents[2] / "utils" / "limits"

limit_rules = load_python_file(LIMITS_FOLDER / "limit_rules.py", once=True)
Verdict = limit_rules.Verdict
worker_reading = load_python_file(LIMITS_FOLDER / "worker_reading.py", once=True)
WorkerCall = worker_reading.WorkerCall

# CONSTANTS ---------------------------------------------------------------- #

# The exit code that Claude's hooks read as a block, with the words on standard error.
BLOCK_EXIT_CODE = 2

# HELPERS ---------------------------------------------------------------- #


def text_of(event: dict, key: str) -> str:
    """Give a text field of the hook's input, or an empty text."""
    value = event.get(key)
    return value if isinstance(value, str) else ""


def worker_call_of(event: dict) -> WorkerCall:
    """Read the hook's input as a call of a tool. Claude names the subagent that makes a call by `agent_id`, and the main agent's call names none."""
    return WorkerCall(text_of(event, "session_id"), text_of(event, "agent_id"), text_of(event, "agent_type"), text_of(event, "transcript_path"))


def note_output(event: dict, text: str) -> str:
    """Render a note as the JSON that adds context beside the tool's result."""
    return json.dumps({"hookSpecificOutput": {"hookEventName": text_of(event, "hook_event_name"), "additionalContext": text}})


# CORE - HOOK ANSWER ---------------------------------------------------------------- #


def run_hook(check: Callable[[WorkerCall], Optional[Verdict]], stdin: TextIO, stdout: TextIO, stderr: TextIO) -> int:
    """Give the exit code of one run: 2 with the words on standard error for a block, else 0 with a note on standard output. A crash or bad input exits 0, so that a broken script never disturbs a session."""
    try:
        event = json.loads(stdin.read())
        verdict = check(worker_call_of(event)) if isinstance(event, dict) else None
    except Exception:  # noqa: BLE001
        return 0
    if verdict is None:
        return 0
    if verdict.block:
        print(verdict.text, file=stderr)
        return BLOCK_EXIT_CODE
    print(note_output(event, verdict.text), file=stdout)
    return 0

"""hook_answer.py: the shared frame of the limit scripts for Claude: find the wired folder and the script's entry, read the hook's input as a call of a tool or as the launch of a subagent, run a limit's check, and answer in the form that Claude's hooks read.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable, Mapping, Optional, TextIO, Tuple

from baseline.features.entry.script_session import ScriptSessionError, script_module_key
from baseline.features.launching.variables import WIRED_FOLDER_VARIABLE
from lib.files.files import json_object_of
from lib.forms.handed import text_of

from ...limit_rules import Verdict
from ...worker_reading import WorkerCall, WorkerLaunch

# CONSTANTS ---------------------------------------------------------------- #

# The events of Claude around a call of a tool: before it runs, and after it, a failed call included.
BEFORE_TOOL_EVENT = "PreToolUse"
TOOL_RAN_EVENT = "PostToolUse"
AFTER_TOOL_EVENTS = (TOOL_RAN_EVENT, "PostToolUseFailure")

# HELPERS ---------------------------------------------------------------- #


def worker_call_of(event: dict) -> WorkerCall:
    """Read the hook's input as a call of a tool. Claude names the subagent that makes a call by `agent_id`, and the main agent's call names none."""
    finished = text_of(event, "hook_event_name") in AFTER_TOOL_EVENTS
    return WorkerCall(text_of(event, "session_id"), text_of(event, "agent_id"), text_of(event, "agent_type"), text_of(event, "transcript_path"), finished)


def worker_launch_of(event: dict) -> WorkerLaunch:
    """Read the hook's input as the launch of a subagent, from the tool's own input."""
    tool_input = event.get("tool_input")
    launched = tool_input if isinstance(tool_input, dict) else {}
    return WorkerLaunch(text_of(event, "agent_id"), text_of(launched, "subagent_type"), text_of(launched, "prompt"))


def note_output(event: dict, text: str) -> str:
    """Render a note as the JSON that adds context beside the tool's result."""
    return json.dumps({"hookSpecificOutput": {"hookEventName": text_of(event, "hook_event_name"), "additionalContext": text}})


def denial_output(reason: str) -> str:
    """Render a block as the JSON that denies the call of a tool, with the reason that the subagent reads."""
    return json.dumps({"hookSpecificOutput": {"hookEventName": BEFORE_TOOL_EVENT, "permissionDecision": "deny", "permissionDecisionReason": reason}})


# CORE - SCRIPT PLACE ---------------------------------------------------------------- #


def script_place(environ: Mapping[str, str]) -> Tuple[Path, str]:
    """Give the session's wired folder and the module key of the script's entry. Without either, the script ends with no output, so the call goes on unjudged."""
    wired_text = environ.get(WIRED_FOLDER_VARIABLE, "")
    if not wired_text:
        raise SystemExit(0)
    try:
        return Path(wired_text), script_module_key(environ)
    except ScriptSessionError:
        raise SystemExit(0)


# CORE - HOOK ANSWER ---------------------------------------------------------------- #


def run_hook(read_event: Callable[[dict], Any], check: Callable[[Any], Optional[Verdict]], stdin: TextIO, stdout: TextIO) -> None:
    """Give what is read of the event to the check, and print the answer of one run: the denial of the call for a block, else a note beside the result. A crash or bad input prints nothing, so that a broken script never disturbs a session."""
    try:
        event = json_object_of(stdin.read())
        verdict = check(read_event(event)) if event else None
    except Exception:  # noqa: BLE001
        # A broken script never disturbs a session, so the call of the tool goes on unjudged.
        return
    if verdict is not None:
        print(denial_output(verdict.text) if verdict.block else note_output(event, verdict.text), file=stdout)

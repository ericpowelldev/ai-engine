"""check_adapter.py: run one check for a hook of Claude and give the check's outcome as the hook's answer.

It reads the hook's JSON on standard input, takes from it the file that the action writes, the command it runs, the project's folder, and the session's identifier, runs the check through the module's check runner, and prints the answer in the form of the hook's event. It always exits 0, so a check that cannot run never stops the action: a blocking finding stops it through the printed answer.

Usage: run.sh run --wired <wired folder> <entry name> check <declaration file>
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, Mapping, Optional, Sequence, Tuple

from lib.files.python_file import load_python_file

# CONSTANTS ---------------------------------------------------------------- #

WIRING_FOLDER = Path(__file__).resolve().parent
CHECK_RUN_FILE = WIRING_FOLDER.parents[1] / "utils" / "checks" / "check_run.py"
MOMENT_EVENTS_FILE = WIRING_FOLDER / "moment_events.py"

PROJECT_FOLDER_VARIABLE = "CLAUDE_PROJECT_DIR"
WRITTEN_FILE_KEYS = ("file_path", "notebook_path")
ON_FINDING_BLOCKS = "blocks"

EVENT_AFTER_TOOL = "PostToolUse"
EVENT_BEFORE_TOOL = "PreToolUse"
EVENT_PROMPT = "UserPromptSubmit"
EVENT_SESSION_START = "SessionStart"
# The events whose answer can stop what the agent does with a top-level decision.
EVENTS_WITH_DECISION = (EVENT_AFTER_TOOL, EVENT_PROMPT)
# The events whose answer can add context for the agent.
EVENTS_WITH_CONTEXT = (EVENT_AFTER_TOOL, EVENT_BEFORE_TOOL, EVENT_PROMPT, EVENT_SESSION_START)

# HELPERS ---------------------------------------------------------------- #


def read_json_object_from_text(text: str) -> Dict[str, Any]:
    """Read a JSON object from a text, giving an empty one for anything else."""
    try:
        value = json.loads(text)
    except ValueError:
        return {}
    return value if isinstance(value, dict) else {}


def written_file(tool_input: Dict[str, Any]) -> str:
    """Give the path of the file that an action writes, or an empty text."""
    for key in WRITTEN_FILE_KEYS:
        if isinstance(tool_input.get(key), str) and tool_input[key]:
            return tool_input[key]
    return ""


def hook_output(event: str, fields: dict) -> str:
    """Render the JSON answer of a hook with fields specific to its event."""
    return json.dumps({"hookSpecificOutput": {"hookEventName": event, **fields}})


# CORE - ANSWER ---------------------------------------------------------------- #


def action_of(hook_input: Dict[str, Any], environ: Mapping[str, str], check_run) -> Any:
    """Build the action of the check runner from the hook's input: the project's folder is the one that Claude names in its environment, else the input's working folder."""
    tool_input = hook_input.get("tool_input") if isinstance(hook_input.get("tool_input"), dict) else {}
    return check_run.Action(
        file=written_file(tool_input),
        command=str(tool_input.get("command") or ""),
        project_folder=environ.get(PROJECT_FOLDER_VARIABLE) or str(hook_input.get("cwd") or ""),
        session_id=str(hook_input.get("session_id") or ""),
    )


def finding_answer(event: str, on_finding: str, message: str) -> Tuple[str, str]:
    """Give the standard output and the standard error that report a finding at an event: a blocking finding stops the action where the event allows it, and any other reaches the agent as context where the event allows that."""
    blocks = on_finding == ON_FINDING_BLOCKS
    if blocks and event == EVENT_BEFORE_TOOL:
        return hook_output(event, {"permissionDecision": "deny", "permissionDecisionReason": message}), ""
    if blocks and event in EVENTS_WITH_DECISION:
        return json.dumps({"decision": "block", "reason": message}), ""
    if event in EVENTS_WITH_CONTEXT:
        return hook_output(event, {"additionalContext": message}), ""
    return "", message


def answer_for(declaration: dict, outcome, check_run, moment_events) -> Tuple[str, str]:
    """Give the standard output and the standard error of a check's outcome: nothing for a pass, one line for a failure, and the finding in the form of the moment's event."""
    if outcome.kind == check_run.OUTCOME_PASS:
        return "", ""
    if outcome.kind == check_run.OUTCOME_FINDING:
        found = moment_events.event_of(declaration["moment"])
        return finding_answer(found[0] if found else "", declaration["on_finding"], outcome.message)
    return outcome.message, ""


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None, input_text: Optional[str] = None) -> int:
    """Answer one hook call and give 0. Whatever goes wrong inside the adapter prints one line, so a check never fails the session."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    try:
        check_run = load_python_file(CHECK_RUN_FILE, "content_type_checks_check_run")
        moment_events = load_python_file(MOMENT_EVENTS_FILE, "content_type_checks_moment_events")
        declaration = check_run.read_declaration(Path(arguments[0]))
        hook_input = read_json_object_from_text(sys.stdin.read() if input_text is None else input_text)
        outcome = check_run.outcome_for(declaration, action_of(hook_input, environ, check_run), environ)
        out, err = answer_for(declaration, outcome, check_run, moment_events)
    except Exception as error:  # a hook never fails the session
        print(f"check adapter could not run: {type(error).__name__}: {error}")
        return 0
    if out:
        print(out)
    if err:
        print(err, file=sys.stderr)
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())

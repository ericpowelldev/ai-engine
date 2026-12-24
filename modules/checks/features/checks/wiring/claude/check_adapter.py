"""check_adapter.py: run the checks of one hook of Claude and give their outcomes as the hook's one answer.

It reads the hook's JSON on standard input, takes from it the file that the action writes, the command it runs, the project's folder, the session's identifier, the subagent, and the sources of the facts, runs the checks of the declaration that apply through the module's check runner, and prints the answer in the form of the hook's event. It always exits 0, so a check that cannot run never stops the action: a finding that blocks or pauses stops it through the printed answer.

Usage: engine.py run --wired <wired folder> <module path> check <declaration file>
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import sys
from functools import partial
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from lib.files.files import json_object_of
from lib.forms.handed import text_of

from ... import check_run, facts, outcomes
from . import when_events, written_text

# CONSTANTS ---------------------------------------------------------------- #

PROJECT_FOLDER_VARIABLE = "CLAUDE_PROJECT_DIR"
MESSAGE_SEPARATOR = "\n\n"

EVENT_AFTER_TOOL = "PostToolUse"
EVENT_BEFORE_TOOL = "PreToolUse"
EVENT_PROMPT = "UserPromptSubmit"
EVENT_SESSION_START = "SessionStart"
# The events whose answer can stop what the agent does with a top-level decision.
EVENTS_WITH_DECISION = (EVENT_AFTER_TOOL, EVENT_PROMPT)
# The events whose answer can add context for the agent.
EVENTS_WITH_CONTEXT = (EVENT_AFTER_TOOL, EVENT_BEFORE_TOOL, EVENT_PROMPT, EVENT_SESSION_START)

# HELPERS ---------------------------------------------------------------- #


def hook_output(event: str, fields: dict) -> str:
    """Render the JSON answer of a hook with fields specific to its event."""
    return json.dumps({"hookSpecificOutput": {"hookEventName": event, **fields}})


# CORE - ANSWER ---------------------------------------------------------------- #


def latest_message(event: str, hook_input: Dict[str, Any], transcript_reader: str) -> Optional[str]:
    """Give the architect's latest message: the text of the event at a prompt, else the one that the reader finds in the session's transcript, which Claude names also for a hook of a subagent."""
    if event == EVENT_PROMPT:
        return hook_input.get("prompt")
    return facts.latest_prompt(transcript_reader, text_of(hook_input, "transcript_path"))


def action_of(hook_input: Dict[str, Any], environ: Mapping[str, str], event: str, transcript_reader: str) -> check_run.Action:
    """Build the action of the check runner from the hook's input: the project's folder is the one that Claude names in its environment, else the input's working folder, and only a subagent's hook names an agent."""
    tool_input = hook_input.get("tool_input") if isinstance(hook_input.get("tool_input"), dict) else {}
    working_folder = text_of(hook_input, "cwd")
    file = written_text.written_file(tool_input, working_folder)
    return check_run.Action(
        file=file,
        command=text_of(tool_input, "command"),
        project_folder=environ.get(PROJECT_FOLDER_VARIABLE) or working_folder,
        session_id=text_of(hook_input, "session_id"),
        worker_id=text_of(hook_input, "agent_id"),
        raw_input=json.dumps(tool_input, sort_keys=True),
        fact_sources={
            facts.NEW_TEXT: partial(written_text.new_text, tool_input, file),
            facts.OLD_TEXT: partial(written_text.old_text, tool_input, file),
            facts.PROMPT: partial(latest_message, event, hook_input, transcript_reader),
        },
    )


def finding_answer(event: str, blocks: bool, message: str) -> Tuple[str, str]:
    """Give the standard output and the standard error that report findings at an event: a block stops the action where the event allows it, and any other message reaches the agent as context where the event allows that."""
    if blocks and event == EVENT_BEFORE_TOOL:
        return hook_output(event, {"permissionDecision": "deny", "permissionDecisionReason": message}), ""
    if blocks and event in EVENTS_WITH_DECISION:
        return json.dumps({"decision": "block", "reason": message}), ""
    if event in EVENTS_WITH_CONTEXT:
        return hook_output(event, {"additionalContext": message}), ""
    return "", message


def answer_for(event: str, results: List[Tuple[dict, outcomes.Outcome]]) -> Tuple[str, str]:
    """Give the standard output and the standard error of one answer for the outcomes of a hook's checks: nothing when all pass, else every message in the order of the checks, as a block when the finding of a check that blocks or pauses is among them."""
    reported = [(check, outcome) for check, outcome in results if outcome.kind != outcomes.OUTCOME_PASS]
    if not reported:
        return "", ""
    blocks = any(outcomes.stops_action(check, outcome) for check, outcome in reported)
    return finding_answer(event, blocks, MESSAGE_SEPARATOR.join(outcome.message for _check, outcome in reported))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None, input_text: Optional[str] = None) -> int:
    """Answer one hook call and give 0. Whatever goes wrong inside the adapter prints one line, so a check never fails the session."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    try:
        declaration = check_run.read_declaration(Path(arguments[0]))
        hook_input = json_object_of(sys.stdin.read() if input_text is None else input_text)
        found = when_events.event_of(declaration["checks"][0]["when"])
        event = found[0] if found else ""
        action = action_of(hook_input, environ, event, declaration["transcript_reader"])
        out, err = answer_for(event, check_run.run_checks(declaration, action, environ))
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

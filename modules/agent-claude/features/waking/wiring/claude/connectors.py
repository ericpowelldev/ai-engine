"""Connectors file of waking: hands `claude_wake`, what the wiring for Claude of any module needs to build the settings entry of a watcher that wakes an idle session.

The handed value is `{"command": <text>, "handler": <object>}`:
- `command` is the shell line that starts this module's wake adapter through the engine's entry script, stating the wired folder, each part quoted. A watcher's line is `command`, then the watcher file's absolute path, the wired folder's absolute path, and the module key of the watcher's module, each after a space and quoted for a shell. The watcher is the form of `lib/forms/forms.md`.
- `handler` holds the fields of a hook handler that runs in the background and wakes the session when the adapter exits 2. A module adds `command` (the watcher's line) and `timeout` (seconds above its watcher's longest run, since Claude stops such a handler at its timeout).
The module hands `{"settings": {"hooks": {<event>: [{"hooks": [<handler with command and timeout>]}]}}}` under `claude_settings`.
"""

# IMPORTS ---------------------------------------------------------------- #

from lib.runs.runs import event_run_line

# CONSTANTS ---------------------------------------------------------------- #

WAKE_HANDOFF = "claude_wake"
WAKE_SCRIPT_NAME = "wake"
COMMAND_KEY = "command"
HANDLER_KEY = "handler"
# A command hook with `asyncRewake` runs in the background and wakes the session on exit code 2, showing its standard error to the session.
WAKE_HANDLER = {"type": "command", "asyncRewake": True}

# HELPERS ---------------------------------------------------------------- #


def wake_form(engine_root: str, wired_folder: str, module_folder: str) -> dict:
    """Build the handed value of `claude_wake`: the line that starts the wake adapter of the wired folder, and the fields of a waking handler."""
    return {
        COMMAND_KEY: event_run_line(engine_root, wired_folder, module_folder, WAKE_SCRIPT_NAME),
        HANDLER_KEY: dict(WAKE_HANDLER),
    }


# CORE - WAKE HANDOFF ---------------------------------------------------------------- #


def hand_wake(context) -> None:
    """Hand `claude_wake` for this wiring's engine, wired folder, and this module's folder."""
    context.handoffs.hand(WAKE_HANDOFF, wake_form(context.places.engine_root, str(context.writer.wired_folder), context.module_folder))


HAND = [hand_wake]

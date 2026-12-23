"""Running a watcher to its message, and the wiring of one: its settings file and the handler that runs it at an event. A watcher is a Python file of a module with `watch(event, wired_folder, module_key, clock)`, which gives a message or nothing. The module key is the one of the module that wires the watcher."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import math
import shlex
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, Mapping, Optional

from lib.forms.handed import is_text
from lib.forms.transcript_reader import transcript_reader_for
from lib.options.settings_file import SESSIONS_FOLDER_KEY, TRANSCRIPT_READER_KEY, OptionCheck, add_issue, read_options, read_settings, render_settings
from lib.sessions.watching import Clock

# CONSTANTS ---------------------------------------------------------------- #

WATCH_FUNCTION_NAME = "watch"
# The option of a watcher that sets its longest run.
GIVE_UP_SECONDS = "give_up_seconds"
# What a watcher's option must be.
SECONDS_WANTED = "a number of seconds above zero"
# A background handler is stopped at its timeout, which is set this far above the watcher's own end.
TIMEOUT_MARGIN_SECONDS = 60

# CORE - WATCHER RUNS ---------------------------------------------------------------- #


def run_watcher(path: Path, event_text: str, wired_folder: Path, module_key: str, load_file: Callable[[Path], ModuleType], clock: Optional[Clock] = None) -> Optional[str]:
    """Run the watcher of a file on an event given as JSON text, for the module of the module key, and give its message. `load_file` loads the file inside its module's package, so that its relative imports work. A crash, an event that is not an object, and a message that is empty or not text all give None, so a broken watcher never disturbs a session."""
    try:
        event = json.loads(event_text)
        if not isinstance(event, dict):
            return None
        watch = getattr(load_file(Path(path)), WATCH_FUNCTION_NAME)
        message = watch(event, Path(wired_folder), module_key, clock or Clock())
    except Exception:  # a watcher is a module's code, and a broken one never disturbs a session
        return None
    return message if isinstance(message, str) and message else None


# CORE - WATCHER WIRING ---------------------------------------------------------------- #


def last_handed_wake(handoffs, name: str) -> Optional[dict]:
    """Give the last value handed under `name` that holds a text `command` and an object `handler`, or None."""
    for value in reversed(handoffs.get(name) or []):
        if isinstance(value, dict) and isinstance(value.get("command"), str) and value["command"] and isinstance(value.get("handler"), dict):
            return value
    return None


def report_missing_wake(context, name: str, what: str) -> None:
    """Report that no loaded module hands the wake adapter under `name`, so that `what` is not wired."""
    add_issue(context, f"no loaded module hands {name} with a command and a handler, so no {what} is wired")


def watcher_handler(wake: dict, watcher_file: Path, wired_folder: Path, module_key: str, give_up_seconds: float) -> dict:
    """Build the event handler that runs a watcher file through the wake adapter for the module's key, with a timeout above the watcher's longest run."""
    command = f"{wake['command']} {shlex.quote(str(watcher_file))} {shlex.quote(str(wired_folder))} {shlex.quote(module_key)}"
    return dict(wake["handler"], command=command, timeout=math.ceil(give_up_seconds) + TIMEOUT_MARGIN_SECONDS)


def write_watcher_settings(context, checks: Mapping[str, Callable[[Any], bool]], file_name: str, what: str, group: str = "") -> Optional[Dict[str, Any]]:
    """Check the options named in `checks`, in the feature's group `group` when there is one, and write the settings file `file_name` into the module's folder of the wired folder with the options, the sessions folder, and the path of the transcript reader handed for the brand, and give its values. An option of the wrong form takes its default, with a wiring issue. With no transcript reader it reports it and gives None, so that no `what` is wired."""
    options = read_options(context, {name: OptionCheck(check, SECONDS_WANTED) for name, check in checks.items()}, group=group)
    reader, reader_problem = transcript_reader_for(context.handoffs, context.brand)
    if reader is None:
        add_issue(context, f"{reader_problem}, so no {what} is wired")
        return None
    values = {**options, SESSIONS_FOLDER_KEY: context.places.sessions_folder, TRANSCRIPT_READER_KEY: reader["path"]}
    context.writer.write(context.places.wired_module_file(context.module_key, file_name), render_settings(values))
    return values


def watcher_handler_for(context, wake_name: str, watcher_file: Path, option_checks: Mapping[str, Callable[[Any], bool]], file_name: str, what: str, group: str = "") -> Optional[dict]:
    """Write the watcher's settings file, and give the handler that runs the watcher through the wake adapter handed under `wake_name`, or None when the adapter or the transcript reader is missing."""
    wake = last_handed_wake(context.handoffs, wake_name)
    if wake is None:
        report_missing_wake(context, wake_name, what)
    settings = write_watcher_settings(context, option_checks, file_name, what, group)
    if wake is None or settings is None:
        return None
    return watcher_handler(wake, watcher_file, Path(context.writer.wired_folder), context.module_key, settings[GIVE_UP_SECONDS])


# CORE - SETTINGS READING ---------------------------------------------------------------- #


def read_watcher_settings(path: Optional[Path], option_checks: Mapping[str, Callable[[Any], bool]]) -> Optional[Dict[str, Any]]:
    """Read a watcher's settings file, or give None when there is no path, or the file is missing or not of its form."""
    checks = {**option_checks, SESSIONS_FOLDER_KEY: is_text, TRANSCRIPT_READER_KEY: is_text}
    return read_settings(path, checks) if path is not None else None

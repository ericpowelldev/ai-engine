"""Running a watcher to its message, and the wiring of one: its settings file and the handler that runs it at an event. A watcher is a Python file with `watch(event, wired_folder, module_key, clock)`, which gives a message or nothing. The module key is the one of the module that wires the watcher."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import math
import shlex
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, Mapping, Optional

from lib.files.python_file import load_python_file
from lib.forms.transcript_reader import transcript_reader_for
from lib.names.names import module_file_path
from lib.options.settings_file import STATE_FOLDER_KEY, TRANSCRIPT_READER_KEY, OptionCheck, check_options, render_settings
from lib.sessions.watching import Clock

# CONSTANTS ---------------------------------------------------------------- #

WATCHER_MODULE_NAME = "engine_watcher"
WATCH_FUNCTION_NAME = "watch"
# What a watcher's option must be.
SECONDS_WANTED = "a number of seconds above zero"
# A background handler is stopped at its timeout, which is set this far above the watcher's own end.
TIMEOUT_MARGIN_SECONDS = 60

# CORE - WATCHER RUNS ---------------------------------------------------------------- #


def load_watcher(path: Path) -> ModuleType:
    """Load a watcher file as a module of its own, raising ImportError when it cannot be loaded."""
    return load_python_file(path, WATCHER_MODULE_NAME)


def run_watcher(path: Path, event_text: str, wired_folder: Path, module_key: str, clock: Optional[Clock] = None) -> Optional[str]:
    """Run the watcher of a file on an event given as JSON text, for the module of the module key, and give its message. A crash, an event that is not an object, and a message that is empty or not text all give None, so a broken watcher never disturbs a session."""
    try:
        event = json.loads(event_text)
        if not isinstance(event, dict):
            return None
        watch = getattr(load_watcher(Path(path)), WATCH_FUNCTION_NAME)
        message = watch(event, Path(wired_folder), module_key, clock or Clock())
    except Exception:  # noqa: BLE001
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
    context.issues.add(context.issues.module_source(context.module_key), f"no loaded module hands {name} with a command and a handler, so no {what} is wired")


def watcher_handler(wake: dict, watcher_file: Path, wired_folder: Path, module_key: str, give_up_seconds: float) -> dict:
    """Build the event handler that runs a watcher file through the wake adapter for the module's key, with a timeout above the watcher's longest run."""
    command = f"{wake['command']} {shlex.quote(str(watcher_file))} {shlex.quote(str(wired_folder))} {shlex.quote(module_key)}"
    return dict(wake["handler"], command=command, timeout=math.ceil(give_up_seconds) + TIMEOUT_MARGIN_SECONDS)


def write_watcher_settings(context, checks: Mapping[str, Callable[[Any], bool]], file_name: str, what: str) -> Optional[Dict[str, Any]]:
    """Check the options named in `checks`, and write the settings file `file_name` into the module's folder of the wired folder with the options, the state folder, and the path of the transcript reader handed for the brand, and give its values. An option of the wrong form takes its default, with a wiring issue. With no transcript reader it reports it and gives None, so that no `what` is wired."""
    checked = check_options(context.options, {name: OptionCheck(check, SECONDS_WANTED) for name, check in checks.items()}, context.option_defaults)
    source = context.issues.module_source(context.module_key)
    for problem in checked.problems:
        context.issues.add(source, problem)
    reader, reader_problem = transcript_reader_for(context.handoffs, context.brand)
    if reader is None:
        context.issues.add(source, f"{reader_problem}, so no {what} is wired")
        return None
    values = {**checked.values, STATE_FOLDER_KEY: context.places.state_folder, TRANSCRIPT_READER_KEY: reader["path"]}
    context.writer.write(module_file_path(context.module_key, file_name),render_settings(values))
    return values

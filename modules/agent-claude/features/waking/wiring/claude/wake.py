"""wake.py: the wake adapter of Claude, which a hook handler that runs in the background starts to run one watcher.

Usage: engine.py run --wired <wired folder> <module path> wake <watcher file> <wired folder> <module key>
The hook's JSON input arrives on standard input, and the watcher runs on it through `lib/sessions/watchers.run_watcher`.
With a message, the script prints it on standard error and exits 2, which wakes an idle session when the handler sets `asyncRewake`. In a print-mode run it exits 0 at once without starting the watcher. In every other case it exits 0, so a broken watcher or bad input never disturbs a session.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import List, Mapping, Optional, TextIO

from baseline.features.modules.module_code import import_module_file
from lib.sessions.watchers import run_watcher
from lib.sessions.watching import Clock

# CONSTANTS ---------------------------------------------------------------- #

# The exit code by which a hook handler that sets `asyncRewake` wakes the session, its standard error being the message.
WAKE_EXIT_CODE = 2
QUIET_EXIT_CODE = 0
ARGUMENT_COUNT = 3
# The environment variable that names how Claude was started, and its value in a print-mode run (`claude -p`).
ENTRYPOINT_VARIABLE = "CLAUDE_CODE_ENTRYPOINT"
PRINT_MODE_ENTRYPOINT = "sdk-cli"

# HELPERS ---------------------------------------------------------------- #


def is_print_mode_run(environment: Mapping[str, str]) -> bool:
    """Tell whether the environment is that of a print-mode run. Such a run waits for a background handler that wakes the session before it starts its first turn, so the adapter must end at once there."""
    return environment.get(ENTRYPOINT_VARIABLE) == PRINT_MODE_ENTRYPOINT


def read_event_text(stdin: TextIO) -> Optional[str]:
    """Give the hook's input as text, or None when standard input cannot be read."""
    try:
        return stdin.read()
    except (OSError, ValueError):
        return None


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def run(arguments: List[str], stdin: TextIO, stderr: TextIO, clock: Optional[Clock] = None, environment: Optional[Mapping[str, str]] = None) -> int:
    """Run the watcher that the arguments name on the hook's input, and give the exit code: 2 with the message on standard error, else 0. A print-mode run of the environment starts no watcher."""
    if len(arguments) != ARGUMENT_COUNT or is_print_mode_run(environment or {}):
        return QUIET_EXIT_CODE
    event_text = read_event_text(stdin)
    if event_text is None:
        return QUIET_EXIT_CODE
    watcher_file, wired_folder, module_key = arguments
    message = run_watcher(Path(watcher_file), event_text, Path(wired_folder), module_key, import_module_file, clock)
    if message is None:
        return QUIET_EXIT_CODE
    print(message, file=stderr)
    return WAKE_EXIT_CODE


def main() -> None:
    """Run the watcher that the command line names, and exit with its code."""
    raise SystemExit(run(sys.argv[1:], sys.stdin, sys.stderr, environment=os.environ))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    main()

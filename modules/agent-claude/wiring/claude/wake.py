"""wake.py: the wake adapter of Claude, which a hook handler that runs in the background starts to run one watcher.

Usage: wake.py <watcher file> <wired folder> <entry name of the watcher's module>
The hook's JSON input arrives on standard input, and the watcher runs on it through `lib/sessions/watchers.run_watcher`.
With a message, the script prints it on standard error and exits 2, which wakes an idle session when the handler sets `asyncRewake`. In every other case it exits 0, so a broken watcher or bad input never disturbs a session.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import sys
from pathlib import Path
from typing import List, Optional, TextIO

from lib.sessions.watchers import run_watcher
from lib.sessions.watching import Clock

# CONSTANTS ---------------------------------------------------------------- #

# The exit code by which a hook handler that sets `asyncRewake` wakes the session, its standard error being the message.
WAKE_EXIT_CODE = 2
QUIET_EXIT_CODE = 0
ARGUMENT_COUNT = 3

# HELPERS ---------------------------------------------------------------- #


def read_event_text(stdin: TextIO) -> Optional[str]:
    """Give the hook's input as text, or None when standard input cannot be read."""
    try:
        return stdin.read()
    except (OSError, ValueError):
        return None


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def run(arguments: List[str], stdin: TextIO, stderr: TextIO, clock: Optional[Clock] = None) -> int:
    """Run the watcher that the arguments name on the hook's input, and give the exit code: 2 with the message on standard error, else 0."""
    if len(arguments) != ARGUMENT_COUNT:
        return QUIET_EXIT_CODE
    event_text = read_event_text(stdin)
    if event_text is None:
        return QUIET_EXIT_CODE
    watcher_file, wired_folder, entry_name = arguments
    message = run_watcher(Path(watcher_file), event_text, Path(wired_folder), entry_name, clock)
    if message is None:
        return QUIET_EXIT_CODE
    print(message, file=stderr)
    return WAKE_EXIT_CODE


def main() -> None:
    """Run the watcher that the command line names, and exit with its code."""
    raise SystemExit(run(sys.argv[1:], sys.stdin, sys.stderr))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    main()

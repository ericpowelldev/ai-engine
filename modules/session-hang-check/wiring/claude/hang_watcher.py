"""The hang check's watcher file for Claude, which the wake adapter loads and calls on the input of each hook of the check.

It turns the hook's input into the neutral event of the module's watcher (the session's process, its subagents, and its background tasks), and runs that watcher on it.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import sys
from pathlib import Path
from typing import List, Optional

from lib.sessions.watching import Clock, text_of

HANG_FOLDER = str(Path(__file__).resolve().parents[2] / "utils" / "hang")
if HANG_FOLDER not in sys.path:
    sys.path.insert(0, HANG_FOLDER)

import hang_check  # noqa: E402
from hang_check import SessionEvent  # noqa: E402

# CONSTANTS ---------------------------------------------------------------- #

# The ways a session starts that begin a new process, which runs none of the old subagents and tasks.
NEW_PROCESS_SOURCES = ("fork", "resume", "startup")
RUNNING_STATUS = "running"

# HELPERS ---------------------------------------------------------------- #


def running_tasks(event: dict) -> Optional[List[str]]:
    """Give the identifiers of the background tasks that the hook's list shows running, or None when the input has no list."""
    tasks = event.get("background_tasks")
    if not isinstance(tasks, list):
        return None
    return [str(task["id"]) for task in tasks if isinstance(task, dict) and task.get("status") == RUNNING_STATUS and task.get("id")]


def session_event(event: dict) -> SessionEvent:
    """Turn a hook's input into the neutral event of the watcher."""
    name, agent = text_of(event, "hook_event_name"), text_of(event, "agent_id")
    return SessionEvent(
        session_id=text_of(event, "session_id"),
        transcript=text_of(event, "transcript_path"),
        new_process=name == "SessionStart" and text_of(event, "source") in NEW_PROCESS_SOURCES,
        worker_started=agent if name == "SubagentStart" else "",
        worker_stopped=agent if name == "SubagentStop" else "",
        running_commands=running_tasks(event),
    )


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def watch(event: dict, wired_folder: Path, entry_name: str, clock: Clock) -> Optional[str]:
    """Watch the session of the hook's input with the settings of the module's entry, and give the wake message, or None."""
    return hang_check.watch_session(session_event(event), wired_folder, entry_name, clock)

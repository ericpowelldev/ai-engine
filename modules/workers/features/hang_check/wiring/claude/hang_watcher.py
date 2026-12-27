"""The hang check's watcher file for Claude, which the wake adapter loads and calls on the input of each hook of the check.

It turns the hook's input into the event of the module's watcher (the session's process, its subagents, and its background tasks), and runs that watcher on it.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Dict, Optional

from lib.forms.handed import text_of
from lib.sessions.watching import Clock

from ... import hang_check
from ...hang_check import SessionEvent

# CONSTANTS ---------------------------------------------------------------- #

# The ways a session starts that begin a new process, which runs none of the old subagents and tasks.
NEW_PROCESS_SOURCES = ("fork", "resume", "startup")
RUNNING_STATUS = "running"
# The type of a background task that is a subagent, which the check follows as a worker.
SUBAGENT_TYPE = "subagent"

# HELPERS ---------------------------------------------------------------- #


def running_tasks(event: dict) -> Optional[Dict[str, str]]:
    """Give the background tasks of every type but subagent that the hook's list shows running, each identifier with the task's command, empty for a task that has none, or None when the input has no list."""
    tasks = event.get("background_tasks")
    if not isinstance(tasks, list):
        return None
    counted = [task for task in tasks if isinstance(task, dict) and task.get("type") != SUBAGENT_TYPE and task.get("status") == RUNNING_STATUS and task.get("id")]
    return {str(task["id"]): text_of(task, "command") for task in counted}


def session_event(event: dict) -> SessionEvent:
    """Turn a hook's input into the event of the watcher."""
    name, agent = text_of(event, "hook_event_name"), text_of(event, "agent_id")
    return SessionEvent(
        session_id=text_of(event, "session_id"),
        transcript=text_of(event, "transcript_path"),
        new_process=name == "SessionStart" and text_of(event, "source") in NEW_PROCESS_SOURCES,
        worker_started=agent if name == "SubagentStart" else "",
        worker_stopped=agent if name == "SubagentStop" else "",
        running_tasks=running_tasks(event),
    )


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def watch(event: dict, wired_folder: Path, module_key: str, clock: Clock) -> Optional[str]:
    """Watch the session of the hook's input with the settings of the module, and give the wake message, or None."""
    return hang_check.watch_session(session_event(event), wired_folder, module_key, clock)

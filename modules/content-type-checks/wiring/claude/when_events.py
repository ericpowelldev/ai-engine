"""The event of Claude, and for a value of `when` of one kind of tool its matcher of the tools, that each value of `when` stands for."""

# IMPORTS ---------------------------------------------------------------- #

from typing import Dict, Optional, Tuple

# CONSTANTS ---------------------------------------------------------------- #

WRITE_MATCHER = "Write|Edit|MultiEdit|NotebookEdit"
SHELL_MATCHER = "Bash"

# Per value of `when`: the event of Claude and its matcher, which is empty for an event that has none.
WHEN_EVENTS: Dict[str, Tuple[str, str]] = {
    "session_start": ("SessionStart", ""),
    "prompt": ("UserPromptSubmit", ""),
    "before_write": ("PreToolUse", WRITE_MATCHER),
    "after_write": ("PostToolUse", WRITE_MATCHER),
    "before_shell": ("PreToolUse", SHELL_MATCHER),
    "after_shell": ("PostToolUse", SHELL_MATCHER),
    "session_end": ("SessionEnd", ""),
}

# CORE - WHEN EVENTS ---------------------------------------------------------------- #


def event_of(when: str) -> Optional[Tuple[str, str]]:
    """Give the event and the matcher of a value of `when`, or None for one that Claude has no event for."""
    return WHEN_EVENTS.get(when)

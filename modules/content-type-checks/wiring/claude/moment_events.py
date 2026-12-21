"""The event of Claude, and for a moment of one kind of tool its matcher of the tools, that each moment of a check stands for."""

# IMPORTS ---------------------------------------------------------------- #

from typing import Dict, Optional, Tuple

# CONSTANTS ---------------------------------------------------------------- #

WRITE_MATCHER = "Write|Edit|MultiEdit|NotebookEdit"
COMMAND_MATCHER = "Bash"

# Per moment: the event of Claude and its matcher, which is empty for an event that has none.
MOMENT_EVENTS: Dict[str, Tuple[str, str]] = {
    "session_start": ("SessionStart", ""),
    "prompt": ("UserPromptSubmit", ""),
    "before_write": ("PreToolUse", WRITE_MATCHER),
    "after_write": ("PostToolUse", WRITE_MATCHER),
    "before_command": ("PreToolUse", COMMAND_MATCHER),
    "after_command": ("PostToolUse", COMMAND_MATCHER),
    "session_end": ("SessionEnd", ""),
}

# CORE - MOMENT EVENTS ---------------------------------------------------------------- #


def event_of(moment: str) -> Optional[Tuple[str, str]]:
    """Give the event and the matcher of a moment, or None for a moment that Claude has no event for."""
    return MOMENT_EVENTS.get(moment)

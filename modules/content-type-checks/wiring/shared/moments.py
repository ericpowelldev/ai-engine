"""The moments of a session at which a check runs, the same names for every brand, and the moments whose action has a file."""

# CONSTANTS ---------------------------------------------------------------- #

# Every moment, in the order a session meets them.
MOMENTS = ("session_start", "prompt", "before_write", "after_write", "before_command", "after_command", "session_end")

# The moments whose action writes a file, so that a check can name file patterns.
FILE_MOMENTS = ("before_write", "after_write")

# CORE - MOMENTS ---------------------------------------------------------------- #


def is_moment(name: str) -> bool:
    """Tell whether a name is a moment."""
    return name in MOMENTS


def has_file(moment: str) -> bool:
    """Tell whether the action of a moment writes a file."""
    return moment in FILE_MOMENTS

"""The values of `when` at which a check runs, the same names for every brand, and the values whose action has a file."""

# CONSTANTS ---------------------------------------------------------------- #

# Every value of `when`, in the order a session meets them.
WHEN_VALUES = ("session_start", "prompt", "before_write", "after_write", "before_shell", "after_shell", "session_end")

# The values of `when` whose action writes a file, so that a check can name file patterns.
FILE_WHEN_VALUES = ("before_write", "after_write")

# CORE - WHEN VALUES ---------------------------------------------------------------- #


def is_when_value(name: str) -> bool:
    """Tell whether a name is a value of `when`."""
    return name in WHEN_VALUES


def has_file(when: str) -> bool:
    """Tell whether the action of a value of `when` writes a file."""
    return when in FILE_WHEN_VALUES

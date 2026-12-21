import sys

# CONSTANTS ---------------------------------------------------------------- #

LIMIT = 1

# IMPORTS ---------------------------------------------------------------- #

# CORE ---------- #


def called():
    return LIMIT


def never_called():
    """A docstring
    over two lines."""
    return 0


if __name__ == "__main__":
    sys.exit(called())

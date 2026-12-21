"""A fixture script of a group: print the oven's group with the session's identifier and the size of the input it was given."""

# IMPORTS ---------------------------------------------------------------- #

import os
import sys

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main() -> None:
    """Print one group."""
    given = sys.stdin.read()
    print(f"Oven {os.environ.get('ENGINE_SESSION_ID', 'none')} {'fed' if given.strip() else 'hungry'}")


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    main()

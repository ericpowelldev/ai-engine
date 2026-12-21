"""A fixture script of a part: print its arguments before the folder, the folder, and the session's identifier."""

# IMPORTS ---------------------------------------------------------------- #

import os
import sys

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main() -> None:
    """Print one line that names what the script was given."""
    *before, folder = sys.argv[1:]
    print(f"given {' '.join(before)}; folder {folder}; session {os.environ.get('ENGINE_SESSION_ID', 'none')}")


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    main()

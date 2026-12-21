"""A fixture script of a part: print its arguments, the working folder, and the session's identifier."""

# IMPORTS ---------------------------------------------------------------- #

import os
import sys

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main() -> None:
    """Print one line that names what the script was given."""
    print(f"given {' '.join(sys.argv[1:])}; folder {os.getcwd()}; session {os.environ.get('ENGINE_SESSION_ID', 'none')}")


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    main()

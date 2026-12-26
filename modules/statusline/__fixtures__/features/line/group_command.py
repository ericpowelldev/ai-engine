"""A fixture command of a group: print the input and the session's identifier, or fail, or print a byte that is not UTF-8, or print nothing, as the first argument asks."""

# IMPORTS ---------------------------------------------------------------- #

import os
import sys

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main() -> None:
    """Read the input and print the group that the first argument asks for."""
    mode = sys.argv[1] if len(sys.argv) > 1 else "show"
    given = sys.stdin.read().strip()
    if mode == "fail":
        print("never shown")
        raise SystemExit(1)
    if mode == "stray":
        sys.stdout.buffer.write(b"caf\xe9\n")
    if mode == "show":
        print(f"{given} for {os.environ.get('ENGINE_SESSION_ID', 'none')} in {os.environ.get('ENGINE_WIRED_FOLDER', 'none')}")


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    main()

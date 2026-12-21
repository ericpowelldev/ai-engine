"""drive.py: a fixture tooling for an outside type of record. It answers `show`, `log`, and `verify`, and exits 3 for any other action."""

# IMPORTS ---------------------------------------------------------------- #

import sys

# CONSTANTS ---------------------------------------------------------------- #

ANSWERS = {
    "show": "Board: 4 cards open",
    "log": "Board: entry noted",
    "verify": "Board: sound",
}
LACKS_ACTION_EXIT_CODE = 3

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv) -> int:
    """Print the compact answer for the action, or exit 3 when the tooling lacks it."""
    action = argv[0] if argv else ""
    if action not in ANSWERS:
        return LACKS_ACTION_EXIT_CODE
    print(ANSWERS[action])
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

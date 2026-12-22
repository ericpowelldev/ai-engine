"""list_catalogue.py: print the seed catalogue file given as the first argument, one variety per line, sorted.

Usage: list_catalogue.py <catalogue file>
"""

# IMPORTS ---------------------------------------------------------------- #

import sys
from pathlib import Path
from typing import List

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: List[str]) -> int:
    """Print the lines of the catalogue file sorted, or say on standard error what is missing and give 1."""
    if not argv:
        print("usage: list_catalogue.py <catalogue file>", file=sys.stderr)
        return 1
    try:
        lines = Path(argv[0]).read_text(encoding="utf-8").splitlines()
    except OSError as error:
        print(f"list_catalogue.py: {error}", file=sys.stderr)
        return 1
    for line in sorted(lines):
        print(line)
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

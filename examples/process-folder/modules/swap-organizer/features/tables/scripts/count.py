"""count.py: print one line with the number of swap tables that a tables file lists.

Usage: count.py <tables file>
"""

# IMPORTS ---------------------------------------------------------------- #

import json
import sys
from pathlib import Path
from typing import List

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: List[str]) -> int:
    """Print the number of tables in the file, or say on standard error what is wrong and give 1."""
    if not argv:
        print("usage: count.py <tables file>", file=sys.stderr)
        return 1
    try:
        tables = json.loads(Path(argv[0]).read_text(encoding="utf-8"))["tables"]
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"count.py: {error}", file=sys.stderr)
        return 1
    if not isinstance(tables, list):
        print("count.py: the tables file has no list of tables", file=sys.stderr)
        return 1
    print(f"{len(tables)} tables")
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

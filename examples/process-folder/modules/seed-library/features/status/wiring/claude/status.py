"""status.py: print one line with the number of seed varieties that the library brings.

Usage: status.py
"""

# IMPORTS ---------------------------------------------------------------- #

import sys
from pathlib import Path

# CONSTANTS ---------------------------------------------------------------- #

VARIETIES_FOLDER = Path(__file__).resolve().parents[4] / "content" / "varieties"

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main() -> int:
    """Print the count of variety documents, or 0 when the folder is missing."""
    count = len(list(VARIETIES_FOLDER.glob("*.md"))) if VARIETIES_FOLDER.is_dir() else 0
    print(f"{count} varieties")
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())

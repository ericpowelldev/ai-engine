"""prompt_line.py: print the line that the session adds to each prompt.

It prints the text of the file given, and nothing when the file is missing, unreadable, or empty. It always exits 0, so a prompt never fails on it.

Usage: engine.py run <module path> prompt-line <file of the line>
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional, Sequence

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Print the line of the file given, and give 0 whatever happens."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    try:
        line = Path(arguments[0]).read_text(encoding="utf-8").strip() if arguments else ""
    except (OSError, ValueError):
        line = ""
    if line:
        print(line)
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())

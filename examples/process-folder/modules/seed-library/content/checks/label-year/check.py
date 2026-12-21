"""check.py: block the write of a label file whose name lacks a four-digit year."""

# IMPORTS ---------------------------------------------------------------- #

import os
import re
import sys

# CONSTANTS ---------------------------------------------------------------- #

FILE_VARIABLE = "ENGINE_CHECK_FILE"
YEAR_PATTERN = re.compile(r"(?<![0-9])[0-9]{4}(?![0-9])")
FINDING_CODE = 2

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main() -> None:
    """Exit with the finding code and a message when the label file's name holds no year."""
    name = os.path.basename(os.environ.get(FILE_VARIABLE, ""))
    if name and not YEAR_PATTERN.search(name):
        print(f"The label file {name} has no harvest year in its name. Name it like tomato-2026.txt.", file=sys.stderr)
        sys.exit(FINDING_CODE)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    main()

"""predict.py: print the activities whose file patterns match a file of the working folder, for the orientation report at the start of a session.

It reads the patterns file that the wiring writes, walks the folder, skipping each folder whose name starts with a dot, and prints a lead line and one line for each matching activity, with its first matching file and how many more match. It prints nothing when no activity matches or a file cannot be read, and always exits 0, so a session's start never fails on it.

Usage: engine.py run <module path> predict <patterns file>
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Optional, Sequence, Tuple

from lib.files.python_file import load_python_file

file_patterns = load_python_file(Path(__file__).resolve().parent / "file_patterns.py", once=True)
folder_files = file_patterns.folder_files
matching_files = file_patterns.matching_files
read_patterns = file_patterns.read_patterns

# CONSTANTS ---------------------------------------------------------------- #

LEAD_LINE = "These activities have file patterns that match files of this folder. Load an activity before you work on a file it matches."

# HELPERS ---------------------------------------------------------------- #


def prediction_line(name: str, matching: Sequence[str]) -> str:
    """Write the line of one predicted activity: its first matching file, and how many more match."""
    more = len(matching) - 1
    return f"- {name}: matches {matching[0]}" + (f" and {more} more" if more else "")


def prediction_text(found: Sequence[Tuple[str, Sequence[str]]]) -> str:
    """Write the text of the part: the lead line, then one line per predicted activity, or nothing when none is."""
    if not found:
        return ""
    return "\n".join([LEAD_LINE, "", *(prediction_line(name, matching) for name, matching in found)])


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Print the predicted activities of the working folder, and give 0 whatever happens."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    if len(arguments) != 1:
        return 0
    try:
        working_folder = Path(os.getcwd())
    except OSError:
        return 0
    patterns = read_patterns(Path(arguments[0]))
    text = prediction_text(matching_files(folder_files(working_folder), patterns)) if patterns else ""
    if text:
        print(text)
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())

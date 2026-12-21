"""predict.py: print the activities whose file patterns match a file of the folder given, for the orientation report at the start of a session.

It reads the patterns file that the wiring writes, walks the folder, skipping each folder whose name starts with a dot, and prints a lead line and one line for each matching activity, with its first matching file and how many more match. It prints nothing when no activity matches or a file cannot be read, and always exits 0, so a session's start never fails on it.

Usage: run.sh run <entry name> predict <patterns file> <folder>
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from lib.files.python_file import load_python_file

file_patterns = load_python_file(Path(__file__).resolve().parent / "file_patterns.py", once=True)
folder_files = file_patterns.folder_files
matching_files = file_patterns.matching_files

# CONSTANTS ---------------------------------------------------------------- #

LEAD_LINE = "These activities have file patterns that match files of this folder. Load an activity before you work on a file it matches."
PATTERNS_KEY = "activities"

# HELPERS ---------------------------------------------------------------- #


def read_patterns(path: Path) -> Dict[str, List[str]]:
    """Read the file patterns of each activity from a patterns file, empty when the file cannot be read or is not in its form."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    activities = data.get(PATTERNS_KEY) if isinstance(data, dict) else None
    if not isinstance(activities, dict):
        return {}
    return {
        name: list(patterns)
        for name, patterns in activities.items()
        if isinstance(patterns, list) and all(isinstance(pattern, str) for pattern in patterns)
    }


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
    """Print the predicted activities of the folder given, and give 0 whatever happens."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    if len(arguments) != 2 or not Path(arguments[1]).is_dir():
        return 0
    patterns = read_patterns(Path(arguments[0]))
    text = prediction_text(matching_files(folder_files(Path(arguments[1])), patterns)) if patterns else ""
    if text:
        print(text)
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())

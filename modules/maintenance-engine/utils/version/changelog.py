"""changelog.py: write the changelog entry of the engine's current version and record the engine's forms.

The entry has the heading `## <version> (<date>)`, a comment line where an agent writes the brief description, and the list `Changes of form:` of what changed in form since the recorded forms, which is `none` when nothing changed or nothing was recorded yet. The date is today unless `--date` gives one. The entry goes first in `changelog.md` at the engine's root, and the computed forms are then recorded in `version-forms.json` beside it. When the changelog already has an entry of the current version, nothing changes. The engine is the folder given with `--root`, else the engine's root that the session's variable names, else the engine that runs the script.
It prints the path of the changelog it wrote, or that the entry exists. Exit 2 when a file cannot be read.

Usage: run.sh run <entry name> changelog [--root <engine folder>] [--date <YYYY-MM-DD>]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import datetime
import os
import sys
from pathlib import Path
from typing import List, Mapping, Optional, Sequence

from baseline.modules.engine_version import read_engine_version
from baseline.scripts.script_output import USAGE_EXIT_CODE, say
from lib.files.files import write_whole

# The files of this topic sit beside this script, which a run through the entry script does not put on the import path.
VERSION_FOLDER = str(Path(__file__).resolve().parent)
if VERSION_FOLDER not in sys.path:
    sys.path.insert(0, VERSION_FOLDER)

import forms  # noqa: E402

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "changelog"
CHANGELOG_FILE_NAME = "changelog.md"
CHANGELOG_TITLE = "# Changelog"
ENTRY_PREFIX = "## "
DESCRIPTION_PLACEHOLDER = "<!-- Brief description of this version, written by an agent. -->"
NO_CHANGE_TEXT = "none"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Optional[Sequence[str]]) -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Write the changelog entry of the current version and record the forms.")
    parser.add_argument("--root", default=None, help="the engine's folder, by default the session's engine root, else the engine that runs this script")
    parser.add_argument("--date", default=None, help="the date of the entry, by default today")
    return parser.parse_args(argv)


def has_entry(text: str, version: str) -> bool:
    """Tell whether a changelog has an entry of a version."""
    return any(line.split()[1:2] == [version] for line in text.splitlines() if line.startswith(ENTRY_PREFIX))


def render_entry(version: str, date: str, changes: List[str]) -> str:
    """Render the entry of a version."""
    lines = [f"{ENTRY_PREFIX}{version} ({date})", "", DESCRIPTION_PLACEHOLDER, "", "Changes of form:", ""]
    lines += [f"- {change}" for change in changes] if changes else [f"- {NO_CHANGE_TEXT}"]
    return "\n".join(lines) + "\n"


def with_entry(text: str, entry: str) -> str:
    """Put an entry first among the entries of a changelog, making the changelog when the text is empty."""
    body = text.split("\n", 1)[1].lstrip("\n") if text.startswith(CHANGELOG_TITLE) else text
    return f"{CHANGELOG_TITLE}\n\n{entry}" + (f"\n{body}" if body.strip() else "")


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def write_entry(root: Path, date: str) -> Optional[Path]:
    """Write the entry of the current version and record the forms, giving the changelog's path, or None when the entry exists."""
    version = str(read_engine_version(str(root)))
    path = Path(root) / CHANGELOG_FILE_NAME
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    if has_entry(text, version):
        return None
    write_whole(path, with_entry(text, render_entry(version, date, forms.changed_forms(root))))
    forms.record_forms(root)
    return path


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Write the entry and give the exit code."""
    arguments = parse_arguments(argv)
    root = forms.engine_root_of(arguments.root, os.environ if environ is None else environ)
    date = arguments.date or datetime.date.today().isoformat()
    try:
        path = write_entry(root, date)
    except (OSError, ValueError) as error:
        say(SCRIPT_NAME, str(error))
        return USAGE_EXIT_CODE
    print(f"wrote {path}" if path else "the entry of the current version exists, nothing changed")
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    sys.exit(main())

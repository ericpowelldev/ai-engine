"""print_loads.py: print each load of a wired folder with its size, its estimated tokens, and its limit, then each file's always-on total, then each load over its limit.

The loads come from the loads file that the wiring wrote in the wired folder for the entry the script was started under, and nothing is changed. The wired folder is the one given with `--wired`, else the session's.
With `--check` the exit code is 1 when a load is over its limit. A missing or unreadable loads file exits 2.

Usage: run.sh run <entry name> loads [--wired <folder>] [--check]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import List, Mapping, Optional, Sequence

from baseline.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.scripts.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE, say
from baseline.scripts.script_session import ScriptSessionError, script_entry_name
from lib.files.python_file import load_python_file

loads_file = load_python_file(Path(__file__).resolve().parent / "loads_file.py", once=True)
loads_path = loads_file.loads_path
read_loads = loads_file.read_loads

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "loads"
CHARS_PER_TOKEN = 4

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the wired folder and the switch `--check`."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Print the loads of a wired folder.")
    parser.add_argument("--wired", help="the wired folder, in place of the session's")
    parser.add_argument("--check", action="store_true", help="exit 1 when a load is over its limit")
    return parser.parse_args(list(argv))


def estimated_tokens(chars: int) -> int:
    """Estimate the tokens of a text from its characters, rounded up."""
    return -(-chars // CHARS_PER_TOKEN)


def limit_text(limit: Optional[int]) -> str:
    """Write a load's limit, or say that it has none of its own."""
    return f"limit {limit}" if limit is not None else "no limit of its own"


def load_line(load: Mapping) -> str:
    """Write one load: its part, content-type, module, file, size, estimated tokens, and limit, and whether it is over or exempt."""
    flag = " OVER" if load["over"] else (" exempt" if load["exempt"] else "")
    return (
        f"{load['part']} of {load['content_type']} (module {load['module']}, {load['path']}): {load['chars']} characters, "
        f"about {estimated_tokens(load['chars'])} tokens, {limit_text(load['limit'])}{flag}"
    )


def total_line(total: Mapping) -> str:
    """Write one file's always-on total with its limit, and whether it is over."""
    flag = " OVER" if total["over"] else ""
    return f"always-on text in {total['path']}: {total['chars']} characters, about {estimated_tokens(total['chars'])} tokens, limit {total['limit']}{flag}"


def report_lines(data: Mapping) -> List[str]:
    """Give every line of the report: the loads, their sum, the always-on totals, then each load and total over its limit."""
    loads = data["loads"]
    total_chars = sum(load["chars"] for load in loads)
    lines = [load_line(load) for load in loads]
    lines.append(f"{len(loads)} loads, {total_chars} characters, about {estimated_tokens(total_chars)} tokens")
    lines += [total_line(total) for total in data["always_on_totals"]]
    lines += [f"over its limit: {load['part']} of {load['content_type']} (module {load['module']}, {load['path']}): {load['chars']} of {load['limit']}" for load in loads if load["over"]]
    lines += [f"over its limit: always-on text in {total['path']}: {total['chars']} of {total['limit']}" for total in data["always_on_totals"] if total["over"]]
    return lines


def has_over(data: Mapping) -> bool:
    """Tell whether a load or an always-on total is over its limit."""
    return any(item["over"] for item in [*data["loads"], *data["always_on_totals"]])


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Print the loads of the wired folder, and give the exit code."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    wired_folder = arguments.wired or environ.get(WIRED_FOLDER_VARIABLE, "")
    if not wired_folder:
        say(SCRIPT_NAME, f"no wired folder: give --wired, or run the script in a session, where {WIRED_FOLDER_VARIABLE} is set")
        return USAGE_EXIT_CODE
    try:
        entry_name = script_entry_name(environ)
    except ScriptSessionError as error:
        say(SCRIPT_NAME, str(error))
        return USAGE_EXIT_CODE
    data = read_loads(Path(wired_folder), entry_name)
    if data is None:
        say(SCRIPT_NAME, f"no readable {loads_path(entry_name)} in the wired folder {wired_folder}")
        return USAGE_EXIT_CODE
    for line in report_lines(data):
        print(line)
    return FAILURE_EXIT_CODE if arguments.check and has_over(data) else 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())

"""report.py: what the two usage reports share: the number and table formats, and how a report reads its command line and its limits, fails, and prints."""

# IMPORTS ---------------------------------------------------------------- #

import argparse
from typing import Callable, Dict, List, Mapping

from baseline.features.entry.script_output import USAGE_EXIT_CODE, say
from baseline.features.entry.script_session import ScriptSessionError, resolve_script_profile, script_engine_root, script_limits
from baseline.features.issues.issues import Issues
from lib.options.limits import ONE_OR_MORE

# TYPES ---------------------------------------------------------------- #


class ReportError(Exception):
    """A problem that stops a report from running, printed on the error output."""


class ReportParser(argparse.ArgumentParser):
    """A parser that raises a `ReportError` instead of exiting."""

    def error(self, message: str):
        """Raise the message as a ReportError, so that a bad argument ends the run with a message."""
        raise ReportError(message)


# CONSTANTS ---------------------------------------------------------------- #

# The group of the limits on what a script prints.
LIMITS_GROUP = "script_output"

# HELPERS ---------------------------------------------------------------- #


def whole(number: float) -> str:
    """Give a number rounded to a whole number, with thousands separators."""
    return f"{round(number):,}"


def share(part: float, total: float) -> str:
    """Give a part of a total as a percentage, or a dash when the total is zero."""
    return f"{part / total:.0%}" if total else "-"


def mean(numbers: List[float]) -> float:
    """Give the mean of some numbers, or zero when there are none."""
    return sum(numbers) / len(numbers) if numbers else 0


def render_table(rows: List[List[str]]) -> List[str]:
    """Align rows of cells into plain text lines: the first column on the left, the others on the right."""
    widths = [max(len(row[index]) for row in rows) for index in range(len(rows[0]))]
    return ["  ".join(cell.ljust(width) if index == 0 else cell.rjust(width) for index, (cell, width) in enumerate(zip(row, widths))).rstrip() for row in rows]


# CORE - LIMITS ---------------------------------------------------------------- #


def report_limits(script_name: str, environ: Mapping[str, str], *names: str) -> Dict[str, int]:
    """Give the named limits of the run's profile, each 1 or more, raising ReportError when the profile cannot be resolved."""
    try:
        resolved = resolve_script_profile(environ, script_engine_root(environ), Issues())
    except ScriptSessionError as error:
        raise ReportError(str(error)) from error
    return script_limits(resolved, script_name, LIMITS_GROUP, {name: ONE_OR_MORE for name in names})


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def run_report(script_name: str, report: Callable[[], List[str]]) -> int:
    """Print the lines that a report gives and return 0, or name why it could not run and return the usage exit code."""
    try:
        lines = report()
    except ReportError as error:
        say(script_name, str(error))
        return USAGE_EXIT_CODE
    print("\n".join(lines))
    return 0

"""runner_settings.py: print this module's settings in effect in the session, one line each with the file it comes from, and check them.

The settings are those of the script's own entry in the session's profile, else, in no session or under no entry name, this module's defaults. Each line reads `<option> = <value>  [<file>]`. Each number must be a whole number above zero and each worker tier the name of a tier: a setting that is not prints a line on standard error, and the script exits 1. Exit 0 otherwise.

Usage: run.sh run <entry name> settings
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from baseline.file_names import MODULE_FILE_NAME
from baseline.scripts.script_output import FAILURE_EXIT_CODE, say
from lib.audits.runner_settings import count_problems, default_sources, tier_problems
from lib.files.python_file import load_python_file
from lib.options.stack_lines import setting_lines

AUDITS_FOLDER = Path(__file__).resolve().parents[1] / "audits"
audit_session = load_python_file(AUDITS_FOLDER / "audit_session.py", once=True)
default_settings = audit_session.default_settings
own_entry = audit_session.own_entry

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "settings"
COUNT_OPTIONS = ("area_chars", "test_timeout_seconds")
TIERS_OPTION = "tiers"
TIER_ROLES = ("reader", "verifier")

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line of `settings`."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Print this module's settings in effect.")
    return parser.parse_args(list(argv))


def settings_and_sources(environ: Mapping[str, str]) -> Tuple[Dict[str, object], Dict[str, str]]:
    """Give the settings and the source of each path: of the script's own entry when the session's profile loads it, else this module's defaults."""
    loaded = own_entry(environ)
    if loaded is not None:
        return dict(loaded.settings), dict(loaded.setting_sources)
    defaults = default_settings()
    return defaults, default_sources(defaults, MODULE_FILE_NAME)


def settings_problems(settings: Mapping[str, object]) -> List[str]:
    """Give a line for each count that is no whole number above zero, and each role whose tier is no worker tier."""
    return count_problems(settings, COUNT_OPTIONS) + tier_problems(settings, TIERS_OPTION, TIER_ROLES)


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Print the settings in effect, and report each one that is not usable."""
    parse_arguments(sys.argv[1:] if argv is None else argv)
    settings, sources = settings_and_sources(os.environ if environ is None else environ)
    for line in setting_lines(settings, sources):
        print(line)
    problems = settings_problems(settings)
    for problem in problems:
        say(SCRIPT_NAME, problem)
    return FAILURE_EXIT_CODE if problems else 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())

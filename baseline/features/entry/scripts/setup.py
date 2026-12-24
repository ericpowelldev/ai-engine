"""setup.py: set up a process folder on this machine, a new one or one that was used on another machine, and again after a move or a change.

It makes a first profile when the folder has none, finds this machine's file in `machines/`, fills in the values that the profiles need on this machine, wires each profile and writes its launchers, puts the launchers on the path, and says what is left to do. It asks in a terminal, and never without one.

Usage: engine.py setup <process folder> [--name <name>] [--machine <name>] [--set [<profile>:]<NAME>=<value>]... [--desktop-app-profile <profile>] [--startup-file <file>] [--yes]

It prints one line per profile and a list of what is left to do, and each warning on stderr. It exits 0 when only a new terminal, the logins, and sharing the machine file are left, and 1 otherwise.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import platform
from pathlib import Path
from typing import List, Mapping, Optional, Sequence

from baseline.features.entry.script_output import FAILURE_EXIT_CODE, say
from baseline.features.launching.machine import Machine, this_machine
from baseline.features.launching.ready import ReadyProfile
from baseline.features.machines.machine_files import MachineFile, write_machine_file
from baseline.features.setup.change_step import change_machine
from baseline.features.setup.desktop_app import app_variables, ask_app_profile, settle_app_profiles
from baseline.features.setup.env_values import GivenValue, ValueFiller
from baseline.features.setup.first_profile import profile_folders_of_run
from baseline.features.setup.profile_state import made_ready, state_line
from baseline.features.setup.questions import Questions, QuestionsStopped, terminal_questions
from baseline.features.setup.setup_run import SCRIPT_NAME, SetupRun, SetupStopped
from baseline.features.setup.this_machine_file import file_of_this_machine
from baseline.file_names import ENGINE_ROOT
from lib.names.names import VARIABLE_NAME_PATTERN

# HELPERS ---------------------------------------------------------------- #


def read_given_value(text: str) -> GivenValue:
    """Read one `[<profile>:]<NAME>=<value>`, whose value may hold both marks."""
    place, mark, value = text.partition("=")
    profile, _colon, name = place.rpartition(":")
    if not mark or VARIABLE_NAME_PATTERN.match(name) is None:
        raise argparse.ArgumentTypeError("a value is given as NAME=VALUE, or as PROFILE:NAME=VALUE for one profile")
    return GivenValue(profile, name, value)


def parse_arguments(argv: Optional[Sequence[str]]) -> argparse.Namespace:
    """Read the command line of `setup`."""
    parser = argparse.ArgumentParser(prog=f"engine.py {SCRIPT_NAME}", description="Set up a process folder on this machine, or again after a move or a change.", allow_abbrev=False)
    parser.add_argument("folder", help="the process folder, which holds your profiles; one that is missing or has no profile gets a first one")
    parser.add_argument("--name", default="", help="the name of the first profile, when the folder has none")
    parser.add_argument("--machine", default="", help="the name of this machine, for its file machines/<name>.json (by default found by the host name)")
    parser.add_argument("--set", dest="given", action="append", default=[], type=read_given_value, metavar="NAME=VALUE", help="a value of this machine for every profile, or for one as PROFILE:NAME=VALUE; an empty value says that the machine has none, and a secret is refused")
    parser.add_argument("--desktop-app-profile", default="", metavar="PROFILE", help="the profile that the agent's desktop app uses on this machine")
    parser.add_argument("--startup-file", metavar="FILE", help="the startup file of your shell, when it is not the usual one")
    parser.add_argument("--yes", action="store_true", help="put the launchers on this machine's path without asking")
    return parser.parse_args(argv)


def save_machine_file(run: SetupRun, machine_file: MachineFile) -> bool:
    """Write the machine file when it differs from the one on disk, and tell whether it did."""
    try:
        return write_machine_file(machine_file)
    except OSError as error:
        run.leave(f"Correct what kept {machine_file.path} from being written, then run setup again: {error}")
        return False


def report_lines(run: SetupRun, changed_file: str, launchers: Sequence[str]) -> List[str]:
    """Give what is left to do as a numbered list, or the line that says that nothing is but a new terminal and the logins."""
    log_in = f"start each launcher once to log in: {', '.join(launchers)}" if launchers else ""
    share = [f"Share {changed_file}, which changed, with your other machines, such as by a commit and a push"] if changed_file else []
    if not run.left_to_do and not share:
        return ["Nothing is left to do" + (f", but, where you have not yet, to open a new terminal and {log_in}" if log_in else "")]
    items = [*run.left_to_do, *share, *([f"Open a new terminal, and {log_in}"] if log_in else [])]
    return ["Left to do:", *(f"  {number}. {item}" for number, item in enumerate(items, start=1))]


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def change_for_launchers(run: SetupRun, arguments: argparse.Namespace, machine_file: MachineFile, readies: Sequence[ReadyProfile]) -> None:
    """Change the machine for the launchers and the desktop app, when there is one of either."""
    desktops = [pair for ready in readies if ready.name == machine_file.desktop_app_profile for pair in app_variables(ready)]
    if arguments.desktop_app_profile and arguments.desktop_app_profile == machine_file.desktop_app_profile and not desktops:
        say(SCRIPT_NAME, f"no agent of the profile {arguments.desktop_app_profile} has a desktop app that a variable points at it, so no app was changed")
    if desktops or any(ready.launchers for ready in readies):
        change_machine(run, desktops, arguments.startup_file, arguments.yes)


def set_up(run: SetupRun, arguments: argparse.Namespace, host: str) -> int:
    """Run the steps of setup in their order, and give the exit code."""
    folders = profile_folders_of_run(run, arguments.name)
    machine_file, is_new = file_of_this_machine(run, host, arguments.machine)
    names = ValueFiller(run, folders, machine_file, arguments.given).fill()
    settle_app_profiles(run, machine_file, arguments.desktop_app_profile, names)
    is_changed = save_machine_file(run, machine_file)

    readies = [made_ready(run, folder) for folder in folders]
    if is_new:
        ask_app_profile(run, machine_file, readies)
        is_changed = save_machine_file(run, machine_file) or is_changed
    change_for_launchers(run, arguments, machine_file, readies)

    print("\nProfiles:")
    for ready in readies:
        print(f"  {state_line(run, ready)}")
    launchers = [name for ready in readies for name in ready.launchers.values()]
    print("\n" + "\n".join(report_lines(run, machine_file.path if is_changed else "", launchers)))
    return FAILURE_EXIT_CODE if run.left_to_do else 0


def main(
    argv: Optional[Sequence[str]] = None,
    environ: Optional[Mapping[str, str]] = None,
    engine_root: Optional[str] = None,
    machine: Optional[Machine] = None,
    questions: Optional[Questions] = None,
    host: Optional[str] = None,
) -> int:
    """Set up the process folder on this machine, or give 1 with one line when it cannot go on or the person stops it."""
    arguments = parse_arguments(argv)
    environ = os.environ if environ is None else environ
    try:
        machine = machine or this_machine(environ, platform.system())
    except ValueError as error:
        say(SCRIPT_NAME, str(error))
        return FAILURE_EXIT_CODE
    try:
        run = SetupRun(os.path.abspath(arguments.folder), Path(engine_root or ENGINE_ROOT), machine, environ, questions or terminal_questions())
        return set_up(run, arguments, platform.node() if host is None else host)
    except SetupStopped as error:
        say(SCRIPT_NAME, str(error))
    except QuestionsStopped:
        say(SCRIPT_NAME, "stopped. What was answered is kept: run the same command again to go on")
    return FAILURE_EXIT_CODE


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())

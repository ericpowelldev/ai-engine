"""doctor.py: check that a profile is set up and wired correctly on this machine, one point at a time, changing nothing.

The points: the Python that runs the engine, the profile resolves with no issue, the profile is one of the engine's known profiles, each brand it lists has its launcher, and a dry run of the wiring of each of its wired folders reports no issue. The profile is the one given with `--profile`, else the session's.

It prints one line per point (`pass: <name>: <sentence>` or `fail: <name>: <sentence>`, where a failing sentence names the repair) and a closing line. It exits 0 when every point holds, 1 when one does not, and 2 when no profile can be checked.

Usage: run.sh run <entry name> doctor [--profile <folder>]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import platform
import sys
from pathlib import Path
from typing import Mapping, Optional, Sequence

from baseline.file_names import ENGINE_ROOT
from baseline.issues.issues import Issues
from baseline.launching.path_entry import home_folder_of, machine_platform
from baseline.launching.variables import ENGINE_ROOT_VARIABLE, PROFILE_FOLDER_VARIABLE
from baseline.profiles.resolve import ProfileFolderError, ResolvedProfile, resolve_profile_folder
from baseline.scripts.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE, say
from lib.files.python_file import load_python_file

doctor_points = load_python_file(Path(__file__).resolve().parent / "doctor_points.py", once=True)
DoctorMachine = doctor_points.DoctorMachine
check_points = doctor_points.check_points
closing_line = doctor_points.closing_line
point_line = doctor_points.point_line

# TYPES ---------------------------------------------------------------- #


class DoctorError(Exception):
    """The profile cannot be checked, with the reason as its message."""


# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "doctor"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line of `doctor`."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Check a profile on this machine, changing nothing.")
    parser.add_argument("--profile", help="the profile's folder, in place of the session's")
    return parser.parse_args(list(argv))


def profile_folder_of(given_profile: Optional[str], environ: Mapping[str, str]) -> str:
    """Give the profile's folder: the one given, else the session's, raising DoctorError when no profile is known."""
    if given_profile:
        return os.path.abspath(given_profile)
    if not environ.get(PROFILE_FOLDER_VARIABLE):
        raise DoctorError(f"no profile: give --profile, or run the script in a session, where {PROFILE_FOLDER_VARIABLE} is set")
    return environ[PROFILE_FOLDER_VARIABLE]


def doctor_machine(engine_root: str, environ: Mapping[str, str]) -> DoctorMachine:
    """Describe this machine for the doctor, raising DoctorError when the home folder is unknown."""
    machine = machine_platform(platform.system())
    home_folder = home_folder_of(environ, machine)
    if home_folder is None:
        raise DoctorError("the home folder is not known")
    return DoctorMachine(engine_root, home_folder, machine)


def resolve_doctor_profile(profile_folder: str, machine: DoctorMachine, issues: Issues) -> ResolvedProfile:
    """Resolve the profile alone, raising DoctorError when the folder is no profile."""
    try:
        return resolve_profile_folder(profile_folder, None, machine.engine_root, machine.home_folder, issues)
    except ProfileFolderError as error:
        raise DoctorError(str(error)) from error


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None, engine_root: Optional[str] = None) -> int:
    """Print each point of the profile and the closing line, and give 0 when every point holds, else 1, or print why no profile can be checked and give 2."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    engine_root = engine_root or environ.get(ENGINE_ROOT_VARIABLE) or ENGINE_ROOT
    issues = Issues()
    try:
        machine = doctor_machine(engine_root, environ)
        resolved = resolve_doctor_profile(profile_folder_of(arguments.profile, environ), machine, issues)
    except DoctorError as error:
        say(SCRIPT_NAME, str(error))
        return USAGE_EXIT_CODE
    points = check_points(resolved, issues, machine)
    for point in points:
        print(point_line(point))
    print(closing_line(points))
    return 0 if all(point.holds for point in points) else FAILURE_EXIT_CODE


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())

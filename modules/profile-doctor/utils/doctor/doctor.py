"""doctor.py: check that a profile is set up and wired correctly on this machine, one point at a time, and with `--repair` first mend what making the profile ready again mends.

The points: the Python that runs the engine, the profile resolves with no issue, the profile is one of the engine's known profiles, each of its brands has its launcher, and a dry run of the wiring of each of its wired folders reports no issue. The profile is the one given with `--profile`, else the session's.

It prints one line per point (`pass: <name>: <sentence>` or `fail: <name>: <sentence>`, where a failing sentence names the repair) and a closing line. It exits 0 when every point holds, 1 when one does not, and 2 when no profile can be checked.

With `--repair`, when the profile point holds and a point that making the profile ready mends fails (the known point, the launchers point, or the point of the profile's own wired folder of one of its brands), it prints a line per such point, makes the profile ready again, prints a note per line that this gives, then checks again and prints that check. It writes only in the profile's `.local/` and the engine's `.local/`. Without `--repair` it writes nothing.

Usage: engine.py run <module path> doctor [--profile <folder>] [--repair]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import platform
import sys
from pathlib import Path
from typing import List, Mapping, Optional, Sequence, Tuple

from baseline.issues.issues import Issues
from baseline.launching.machine import home_folder_of, machine_platform, this_machine
from baseline.launching.ready import ready_profile
from baseline.profiles.brands import brands_of_profile
from baseline.profiles.resolve import ResolvedProfile
from baseline.scripts.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE, say
from baseline.scripts.script_session import ScriptSessionError, resolve_script_profile, script_engine_root
from lib.files.python_file import load_python_file

doctor_points = load_python_file(Path(__file__).resolve().parent / "doctor_points.py", once=True)
DoctorMachine = doctor_points.DoctorMachine
check_points = doctor_points.check_points
closing_line = doctor_points.closing_line
point_line = doctor_points.point_line
KNOWN_POINT = doctor_points.KNOWN_POINT
LAUNCHERS_POINT = doctor_points.LAUNCHERS_POINT
PROFILE_POINT = doctor_points.PROFILE_POINT
Point = doctor_points.Point
wired_point_name = doctor_points.wired_point_name

# TYPES ---------------------------------------------------------------- #


class DoctorError(Exception):
    """The profile cannot be checked, with the reason as its message."""


# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "doctor"
REPAIR_OPTION = "--repair"

# The lines that close a run with --repair that mends nothing
REPAIR_BLOCKED_LINE = f"Repair: not run, since the point {PROFILE_POINT} does not hold. The architect fixes the profile's files, then runs the doctor again."
NOTHING_TO_REPAIR_LINE = "Repair: no failing point is one that making the profile ready again mends."

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line of `doctor`."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Check a profile on this machine, and with --repair first mend what making it ready again mends.")
    parser.add_argument("--profile", help="the profile's folder, in place of the session's")
    parser.add_argument(REPAIR_OPTION, action="store_true", help="first mend the failing points that making the profile ready again mends, writing only in the .local/ folders, then check again")
    return parser.parse_args(list(argv))


def doctor_machine(engine_root: str, environ: Mapping[str, str]) -> DoctorMachine:
    """Describe this machine for the doctor, raising DoctorError when the home folder is unknown."""
    machine = machine_platform(platform.system())
    home_folder = home_folder_of(environ, machine)
    if home_folder is None:
        raise DoctorError("the home folder is not known")
    return DoctorMachine(engine_root, home_folder, machine)


def repairing_line(name: str) -> str:
    """Give the line that names a failing point that the repair mends."""
    return f"repairing: {name}"


def note_line(line: str) -> str:
    """Give the line that shows one line of making the profile ready again."""
    return f"note: {line}"


def repaired_point_names(points: Sequence[Point], brands: Sequence[str]) -> List[str]:
    """Name each failing point that making the profile ready again mends, in the order of the points: the known point, the launchers point, and the point of the profile's own wired folder of each of its brands."""
    mended = {KNOWN_POINT, LAUNCHERS_POINT} | {wired_point_name(brand, None) for brand in brands}
    return [point.name for point in points if not point.holds and point.name in mended]


# CORE - REPAIR ---------------------------------------------------------------- #


def repair_and_check(
    points: List[Point],
    resolved: ResolvedProfile,
    resolve_issues: Issues,
    machine: DoctorMachine,
    environ: Mapping[str, str],
) -> Tuple[List[Point], List[str]]:
    """Mend the failing points that making the profile ready again mends, printing a line per point mended and a note per line that making it ready gives, and give the points of a second check with no closing lines. Give the points unchanged with the one closing line that says why nothing was mended when the profile point fails or no failing point is one it mends."""
    if not all(point.holds for point in points if point.name == PROFILE_POINT):
        return points, [REPAIR_BLOCKED_LINE]
    names = repaired_point_names(points, brands_of_profile(resolved.profile.folder, machine.home_folder, machine.engine_root))
    if not names:
        return points, [NOTHING_TO_REPAIR_LINE]
    for name in names:
        print(repairing_line(name))
    ready_machine = this_machine(environ, platform.system())
    ready = ready_profile(resolved.profile.folder, engine_root=Path(machine.engine_root), machine=ready_machine, environ=environ)
    for line in [ready.problem] if ready.problem else ready.lines:
        print(note_line(line))
    return check_points(resolved, resolve_issues, machine), []


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None, engine_root: Optional[str] = None) -> int:
    """Check the profile and print each point and the closing line, with --repair first mending what making the profile ready again mends; give 0 when every point holds, else 1, or print why no profile can be checked and give 2."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    engine_root = script_engine_root(environ, engine_root)
    issues = Issues()
    try:
        machine = doctor_machine(engine_root, environ)
        resolved = resolve_script_profile(environ, engine_root, issues, arguments.profile)
    except (DoctorError, ScriptSessionError) as error:
        say(SCRIPT_NAME, str(error))
        return USAGE_EXIT_CODE
    points = check_points(resolved, issues, machine)
    after_closing: List[str] = []
    if arguments.repair and not all(point.holds for point in points):
        points, after_closing = repair_and_check(points, resolved, issues, machine, environ)
    for point in points:
        print(point_line(point))
    print(closing_line(points))
    for line in after_closing:
        print(line)
    return 0 if all(point.holds for point in points) else FAILURE_EXIT_CODE


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())

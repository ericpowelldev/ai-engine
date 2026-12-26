"""The doctor's points for one profile: what each checks, the line each prints, and the exit code of the whole. Every point reads, and none writes."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import shlex
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from baseline.features.entry.python_version import MINIMUM_PYTHON_VERSION
from baseline.features.issues.issues import Issues
from baseline.features.launching.launchers import BRAND_KEY, LAUNCHERS_KEY, PROFILE_KEY, load_record
from baseline.features.launching.machine import bin_folder_of
from baseline.features.profiles.brands import brands_of_profile
from baseline.features.profiles.env_file import env_file_path
from baseline.features.profiles.known import is_known_folder, read_known_profiles
from baseline.features.profiles.named_envs import named_envs, unset_envs
from baseline.features.profiles.resolve import ResolvedProfile
from baseline.features.wired_folder.location import wired_folder_of, wired_folders_in
from baseline.features.wired_folder.log import read_log
from baseline.features.wiring.wire_profile import wire_profile
from baseline.file_names import WIRING_LOG_PATH, stock_profile_folder_of
from lib.names.names import same_folder
from lib.runs.runs import python_word

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Point:
    """One point of the doctor: its name, whether it holds, and the sentence that says why or names the repair."""

    name: str
    holds: bool
    sentence: str


@dataclass(frozen=True)
class DoctorMachine:
    """Where the doctor looks: the engine's root, the home folder, and the platform that a dry run of a wiring is for."""

    engine_root: str
    home_folder: str
    platform: str


# CONSTANTS ---------------------------------------------------------------- #

RUN_SCRIPT = f'{python_word()} "$ENGINE_ROOT/engine.py"'

# The names of the points that are not one per wired folder
PYTHON_POINT = "Python"
PROFILE_POINT = "profile"
KNOWN_POINT = "known"
LAUNCHERS_POINT = "launchers"
ENVS_POINT = "envs"

# HELPERS ---------------------------------------------------------------- #


def _first_issue(issues: Issues) -> str:
    """Give the first issue as text."""
    first = next(iter(issues))
    return f"{first.source}: {first.message}"


def issues_point(name: str, issues: Issues, holds_sentence: str, repair: str) -> Point:
    """Give a point that holds when no issue was reported, and otherwise names the count, the first issue, and the repair."""
    if not len(issues):
        return Point(name, True, holds_sentence)
    return Point(name, False, f"{len(issues)} issue(s), the first is {_first_issue(issues)}. {repair}")


def wire_command(profile_folder: str, brand: str, project_folder: Optional[str] = None) -> str:
    """Give the command that wires a profile for a brand, with a project's profile when one is laid over."""
    command = f"{RUN_SCRIPT} wire --profile {shlex.quote(profile_folder)} --brand {brand}"
    return f"{command} --project-profile {shlex.quote(project_folder)}" if project_folder else command


def recorded_launchers(engine_root: str, profile_folder: str) -> Tuple[Optional[Dict[str, List[str]]], Optional[str]]:
    """Map each brand to the file names of the recorded launchers of a profile folder, or give the problem when the record cannot be read."""
    record, lines = load_record(Path(engine_root))
    if record is None:
        return None, "; ".join(lines)
    entries = record.get(LAUNCHERS_KEY)
    found: Dict[str, List[str]] = {}
    for file_name, entry in sorted(entries.items() if isinstance(entries, dict) else ()):
        if isinstance(entry, dict) and isinstance(entry.get(PROFILE_KEY), str) and same_folder(entry[PROFILE_KEY], profile_folder):
            found.setdefault(str(entry.get(BRAND_KEY, "")), []).append(file_name)
    return found, None


def wired_point_name(brand: str, project_folder: Optional[str]) -> str:
    """Name the point of one wired folder: by its brand, and by the project's profile that its log names when it names one."""
    return f"wired {brand} with {project_folder}" if project_folder else f"wired {brand}"


def dry_run_issues(profile_folder: str, brand: str, project_folder: Optional[str], machine: DoctorMachine) -> Issues:
    """Wire a profile for a brand as a dry run, writing nothing, and give its issues, a failed run being one issue."""
    try:
        result = wire_profile(
            profile_folder,
            brand,
            engine_root=machine.engine_root,
            stock_profile_folder=stock_profile_folder_of(machine.engine_root),
            home_folder=machine.home_folder,
            platform=machine.platform,
            environ=os.environ,
            project_profile_folder=project_folder,
            dry_run=True,
        )
    except (OSError, ValueError) as error:
        issues = Issues()
        issues.add("dry run", f"the wiring failed: {error}")
        return issues
    return result.issues


# CORE - POINTS ---------------------------------------------------------------- #


def python_point(version_info: Sequence[Any] = sys.version_info) -> Point:
    """Check the version of the Python that runs the doctor."""
    version = ".".join(str(part) for part in version_info[:3])
    needed = ".".join(str(part) for part in MINIMUM_PYTHON_VERSION)
    if tuple(version_info[:2]) >= MINIMUM_PYTHON_VERSION:
        return Point(PYTHON_POINT, True, f"Python {version} runs the engine")
    return Point(PYTHON_POINT, False, f"Python {version} is older than {needed}: install Python {needed} or newer")


def profile_point(resolved: ResolvedProfile, issues: Issues) -> Point:
    """Check that the profile resolves with no issue: its chain, its load order, its modules, and its settings."""
    repair = f"Repair that file, then check the load order with {RUN_SCRIPT} load-order --profile {shlex.quote(str(resolved.profile.folder))}."
    return issues_point(PROFILE_POINT, issues, f"the profile {resolved.profile.name} resolves with no issue", repair)


def envs_point(resolved: ResolvedProfile) -> Point:
    """Check that each env that the profile names is set on this machine, an empty one counting as set."""
    unset = unset_envs(resolved, named_envs(resolved))
    if not unset:
        return Point(ENVS_POINT, True, "each env that the profile names is set on this machine")
    named = "; ".join(f"{name} ({description})" if description else name for name, description in unset.items())
    file = env_file_path(resolved.profile.folder)
    return Point(ENVS_POINT, False, f"not set: {named}. State each in {file}, as an empty text when this machine lacks the thing.")


def known_point(engine_root: str, profile_folder: str) -> Point:
    """Check that the profile is one of the engine's known profiles."""
    known, lines = read_known_profiles(Path(engine_root))
    if lines:
        return Point(KNOWN_POINT, False, f"{'; '.join(lines)}. Repair or remove that file, then add the profile with {RUN_SCRIPT} register {shlex.quote(profile_folder)}.")
    if is_known_folder(known, profile_folder):
        return Point(KNOWN_POINT, True, "the profile is one of the engine's known profiles")
    return Point(KNOWN_POINT, False, f"the profile is not one of the engine's known profiles. Add it with {RUN_SCRIPT} register {shlex.quote(profile_folder)}.")


def launchers_point(engine_root: str, profile_folder: str, brands: Sequence[str]) -> Point:
    """Check that each of the profile's brands has its recorded launcher, and that each recorded launcher file is in the engine's launcher folder."""
    if not brands:
        return Point(LAUNCHERS_POINT, True, "the profile loads no agent module, so it has no launcher")
    launchers, problem = recorded_launchers(engine_root, profile_folder)
    if launchers is None:
        return Point(LAUNCHERS_POINT, False, f"{problem}. Repair that file, then wire the profile again.")
    bin_folder = bin_folder_of(Path(engine_root))
    missing = [
        brand
        for brand in brands
        if not launchers.get(brand) or not all((bin_folder / name).is_file() for name in launchers[brand])
    ]
    if not missing:
        return Point(LAUNCHERS_POINT, True, f"each brand of the profile has its launcher in {bin_folder}")
    repairs = "; ".join(wire_command(profile_folder, brand) for brand in missing)
    return Point(LAUNCHERS_POINT, False, f"no launcher for the brand(s) {', '.join(missing)}. Wire the profile for each: {repairs}.")


def wired_point(folder: Path, profile_folder: str, machine: DoctorMachine) -> Point:
    """Check one wired folder of the profile by a dry run of its wiring, with the project's profile that its log names."""
    brand = folder.name
    log = read_log(folder / WIRING_LOG_PATH)
    project_folder = log.project_profile_folder if log is not None else None
    name = wired_point_name(brand, project_folder)
    if project_folder and not os.path.isdir(project_folder):
        return Point(name, False, f"the project's profile {project_folder} of this wired folder is gone. Remove the folder {folder}, which no launch uses.")
    repair = f"Repair it, then wire again with {wire_command(profile_folder, brand, project_folder)}."
    return issues_point(name, dry_run_issues(profile_folder, brand, project_folder, machine), "a dry run of the wiring reports no issue", repair)


def unwired_brand_points(profile_folder: str, brands: Sequence[str]) -> List[Point]:
    """Give a failing point for each of the profile's brands whose own wired folder has no wiring's log."""
    return [
        Point(wired_point_name(brand, None), False, f"the profile is not wired for the brand {brand}. Wire it with {wire_command(profile_folder, brand)}.")
        for brand in brands
        if not (wired_folder_of(Path(profile_folder), brand) / WIRING_LOG_PATH).is_file()
    ]


# CORE - REPORT ---------------------------------------------------------------- #


def point_line(point: Point) -> str:
    """Give the line that a point prints."""
    return f"{'pass' if point.holds else 'fail'}: {point.name}: {point.sentence}"


def closing_line(points: Sequence[Point]) -> str:
    """Give the closing line of the doctor."""
    failing = sum(1 for point in points if not point.holds)
    if not failing:
        return "Doctor: every point holds."
    return f"Doctor: {failing} of {len(points)} points do not hold."


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def check_points(resolved: ResolvedProfile, resolve_issues: Issues, machine: DoctorMachine) -> List[Point]:
    """Check every point of a resolved profile in order, changing nothing."""
    profile = resolved.profile
    brands = brands_of_profile(profile.folder, machine.home_folder, machine.engine_root)
    points = [
        python_point(),
        profile_point(resolved, resolve_issues),
        envs_point(resolved),
        known_point(machine.engine_root, profile.folder),
        launchers_point(machine.engine_root, profile.folder, brands),
    ]
    points += [wired_point(folder, profile.folder, machine) for folder in wired_folders_in(Path(profile.folder))]
    points += unwired_brand_points(profile.folder, brands)
    return points

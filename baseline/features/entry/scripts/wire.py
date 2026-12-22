"""wire.py: wire one profile for one brand, with a project's profile laid over it when given, then make the profile ready to launch.

Without `--dry-run`, the profile is added to the known profiles, and its launchers are written for the brand of each agent module it loads. A dry run writes nothing and lists the changes it would make.

Usage: engine.py wire --profile <folder> --brand <brand> [--project-profile <folder>] [--dry-run]

It prints the wired folder, one line per change (`<action> <path>`, the path relative to the wired folder), one line per wiring issue (`issue: <source>: <message>`), and in a dry run one line per amendment that changed no text, which is no issue (`amends nothing: <file>: <part>`). Other lines go to stderr. It exits 1 when the profile cannot be read or wired.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import platform
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence

from baseline.features.wiring.wire_profile import WireProfileResult, wire_profile
from baseline.file_names import ENGINE_ROOT, stock_profile_folder_of
from baseline.features.issues.issues import Issues
from baseline.features.launching.launch_facts import LaunchFacts
from baseline.features.launching.machine import Machine, this_machine
from baseline.features.launching.ready import ReadyProfile, stored_launch_facts, write_ready_launchers
from baseline.features.profiles.brands import brands_of_profile
from baseline.features.profiles.known import add_known_profile
from baseline.features.profiles.profile_file import ProfileFile
from baseline.features.profiles.resolve import read_named_profile
from baseline.features.entry.script_output import FAILURE_EXIT_CODE, say

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "wire"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Optional[Sequence[str]]) -> argparse.Namespace:
    """Read the command line of `wire`."""
    parser = argparse.ArgumentParser(prog=f"engine.py {SCRIPT_NAME}", description="Wire a profile for a brand and make it ready to launch.", allow_abbrev=False)
    parser.add_argument("--profile", required=True, help="the profile's folder")
    parser.add_argument("--brand", required=True, help="the brand of agent to wire for")
    parser.add_argument("--project-profile", help="a project's profile folder, laid over the profile")
    parser.add_argument("--dry-run", action="store_true", help="list the changes and write nothing")
    return parser.parse_args(argv)


def result_lines(result: WireProfileResult, dry_run: bool) -> List[str]:
    """Give the lines of a wiring run: its wired folder, each change, each issue, and in a dry run each amendment that changed no text."""
    lines = [f"wired folder: {result.wired_folder}"]
    lines += [f"{change.action} {change.path}" for change in result.changes]
    lines += [f"issue: {issue.source}: {issue.message}" for issue in result.issues]
    if dry_run:
        lines += [f"amends nothing: {amendment}" for amendment in result.unapplied_amendments]
    return lines


def launch_facts_by_brand(profile_folder: str, brands: Sequence[str], wired_brand: str, result: WireProfileResult) -> Dict[str, LaunchFacts]:
    """Map each of a profile's brands to its launch facts: this run's for the wired brand, and for each other brand those that its last wiring left."""
    facts: Dict[str, LaunchFacts] = {}
    for brand in brands:
        handed = result.launch_facts if brand == wired_brand else stored_launch_facts(profile_folder, brand)
        if handed is not None:
            facts[brand] = handed
    return facts


def make_ready(profile: ProfileFile, brand: str, result: WireProfileResult, engine_root: Path, machine: Machine, environ: Mapping[str, str]) -> ReadyProfile:
    """Add the profile to the known profiles and write its launchers for its brands."""
    ready = ReadyProfile(profile.folder, profile.name)
    ready.lines += add_known_profile(engine_root, Path(profile.folder))
    brands = brands_of_profile(profile.folder, str(machine.home), str(engine_root), environ)
    write_ready_launchers(ready, engine_root, brands, launch_facts_by_brand(profile.folder, brands, brand, result), machine, environ)
    return ready


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(
    argv: Optional[Sequence[str]] = None,
    environ: Optional[Mapping[str, str]] = None,
    engine_root: Optional[str] = None,
    machine: Optional[Machine] = None,
) -> int:
    """Wire the profile for the brand and print what the run did, then, unless it is a dry run, make the profile ready to launch."""
    arguments = parse_arguments(argv)
    environ = os.environ if environ is None else environ
    root = str(engine_root or ENGINE_ROOT)

    # Profile And Machine //

    try:
        machine = machine or this_machine(environ, platform.system())
    except ValueError as error:
        say(SCRIPT_NAME, str(error))
        return FAILURE_EXIT_CODE
    issues = Issues()
    profile = read_named_profile(arguments.profile, issues, engine_root=root, home_folder=str(machine.home), environ=environ)
    if profile is None:
        say(SCRIPT_NAME, "; ".join(issue.message for issue in issues))
        return FAILURE_EXIT_CODE
    for issue in issues:
        say(SCRIPT_NAME, f"{issue.source}: {issue.message}")
    project_folder = os.path.abspath(arguments.project_profile) if arguments.project_profile else None

    # Wiring //

    try:
        result = wire_profile(
            profile.folder,
            arguments.brand,
            engine_root=root,
            stock_profile_folder=stock_profile_folder_of(root),
            home_folder=str(machine.home),
            platform=machine.platform,
            environ=environ,
            project_profile_folder=project_folder,
            dry_run=arguments.dry_run,
        )
    except (OSError, ValueError) as error:
        say(SCRIPT_NAME, f"the wiring failed: {error}")
        return FAILURE_EXIT_CODE
    for line in result_lines(result, arguments.dry_run):
        print(line)
    if arguments.dry_run:
        say(SCRIPT_NAME, "a dry run: nothing was written, and the profile's launchers are as they were")
        return 0

    # Ready To Launch //

    ready = make_ready(profile, arguments.brand, result, Path(root), machine, environ)
    for line in ready.lines:
        say(SCRIPT_NAME, line)
    for brand, name in ready.launchers.items():
        print(f"launcher for {brand}: {name}")
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())

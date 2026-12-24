"""create_launchers.py: write into a project folder the launchers that start the project's own engine on a profile of the project, for each brand of that profile.

Usage: engine.py create-launchers --profile <folder> --folder <project folder>

The engine that runs this and the profile must both sit inside the project folder, since a launcher holds only paths relative to its own folder. It wires the profile for each of its brands, writes `launch_<brand>_cli` and, for a brand with a desktop app, `launch_<brand>_desktop`, each as `.command` and `.cmd`, and keeps `.local/` out of the project's version control. It changes nothing outside the project folder. It exits 1 when it writes not all of them.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import platform
from pathlib import Path
from typing import List, Mapping, Optional, Sequence, Tuple

from baseline.features.creating.process_folder import add_ignore_patterns
from baseline.file_names import ENGINE_ROOT, LOCAL_FOLDER_NAME, PROFILE_FILE_NAME
from baseline.features.launching.machine import WINDOWS, Machine, this_machine
from baseline.features.launching.project_launchers import ProjectPaths, ProjectRefusal, chmod_line, launcher_files, project_paths, write_launcher
from baseline.features.launching.ready import ReadyProfile, wire_brand
from baseline.features.profiles.brands import brands_of_profile
from baseline.features.profiles.resolve import read_named_profile
from baseline.features.issues.issues import Issues
from baseline.features.entry.script_output import FAILURE_EXIT_CODE, say

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "create-launchers"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Optional[Sequence[str]]) -> argparse.Namespace:
    """Read the command line of `create-launchers`."""
    parser = argparse.ArgumentParser(prog=f"engine.py {SCRIPT_NAME}", description="Write a project's launchers for its own engine and profile.", allow_abbrev=False)
    parser.add_argument("--profile", required=True, help="the profile's folder, inside the project folder")
    parser.add_argument("--folder", required=True, help="the project folder, which gets the launchers")
    return parser.parse_args(argv)


def checked_paths(folder: Path, engine_root: Path, profile_folder: Path) -> ProjectPaths:
    """Give the paths of the launchers, or refuse a folder that is missing, a folder with no profile, and a part outside the project."""
    if not folder.is_dir():
        raise ProjectRefusal(f"the project folder {folder} is not a folder")
    if not (profile_folder / PROFILE_FILE_NAME).is_file():
        raise ProjectRefusal(f"{profile_folder} has no {PROFILE_FILE_NAME}")
    return project_paths(folder, engine_root, profile_folder)


def profile_problems(profile_folder: Path, engine_root: Path, machine: Machine, environ: Mapping[str, str]) -> List[str]:
    """List a line for each issue that keeps the profile from being read, or nothing when it can be read."""
    issues = Issues()
    profile = read_named_profile(str(profile_folder), issues, engine_root=str(engine_root), home_folder=str(machine.home), environ=environ)
    if profile is not None:
        return []
    return [f"{issue.source}: {issue.message}" for issue in issues]


# CORE - LAUNCHER WRITING ---------------------------------------------------------------- #


def write_brand_launchers(folder: Path, paths: ProjectPaths, ready: ReadyProfile, brand: str, engine_root: Path, machine: Machine, environ: Mapping[str, str]) -> Tuple[List[str], bool]:
    """Wire the profile for a brand and write its launchers. Gives the names written and whether all of the brand's were, with its lines added to the profile's."""
    facts = wire_brand(ready, brand, engine_root, machine, environ)
    if facts is None:
        ready.lines.append(f"no launch facts for the brand {brand!r}, so it gets no launcher")
        return [], False
    written: List[str] = []
    complete = True
    for name, text in launcher_files(brand, facts, paths).items():
        line = write_launcher(folder / name, text)
        if line is None:
            written.append(name)
        else:
            ready.lines.append(line)
            complete = False
    return written, complete


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(
    argv: Optional[Sequence[str]] = None,
    environ: Optional[Mapping[str, str]] = None,
    engine_root: Optional[str] = None,
    machine: Optional[Machine] = None,
) -> int:
    """Write the launchers of a project and print their names, or print why none or not all were written and give 1."""
    arguments = parse_arguments(argv)
    environ = os.environ if environ is None else environ
    root = Path(engine_root or ENGINE_ROOT)
    folder = Path(os.path.abspath(arguments.folder))
    profile_folder = Path(os.path.abspath(arguments.profile))
    try:
        machine = machine or this_machine(environ, platform.system())
        paths = checked_paths(folder, root, profile_folder)
    except (ValueError, ProjectRefusal) as error:
        say(SCRIPT_NAME, str(error))
        return FAILURE_EXIT_CODE
    problems = profile_problems(profile_folder, root, machine, environ)
    if problems:
        for line in problems:
            say(SCRIPT_NAME, line)
        return FAILURE_EXIT_CODE
    brands = brands_of_profile(str(profile_folder), str(machine.home), str(root), environ)
    if not brands:
        say(SCRIPT_NAME, f"the profile in {profile_folder} launches no brand: load a brand's module in it")
        return FAILURE_EXIT_CODE

    # Version Control //

    # The pattern reaches a `.local/` at any depth, and is in place before the wiring writes one.
    add_ignore_patterns(folder, f"**/{LOCAL_FOLDER_NAME}/\n")

    # Launchers //

    ready = ReadyProfile(str(profile_folder), paths.profile)
    written: List[str] = []
    complete = True
    for brand in brands:
        names, brand_complete = write_brand_launchers(folder, paths, ready, brand, root, machine, environ)
        written += names
        complete = complete and brand_complete
    for line in ready.lines:
        say(SCRIPT_NAME, line)

    # Report //

    for name in written:
        print(f"Launcher {folder / name}")
    git_call = chmod_line(folder, written) if machine.platform == WINDOWS else None
    if git_call:
        print(f"Mark the shell launchers as executable before you commit them: {git_call}")
    return 0 if complete else FAILURE_EXIT_CODE


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())

"""study_places.py: print the places that a study of the engine reads: the engine's root with its README files, the profile's chain and a project's profile laid over it, the loaded modules in load order with each one's folder and README, and each content-type with the module that declares it. It writes nothing.

The profile is the one given with `--profile`, else the session's. A profile given here need not load this module, while one given to `run.sh run --profile` must. A project's profile is the one given with `--project-profile`, else the session's when the profile is the session's too.

Usage: run.sh run <entry name> places [--profile <folder>] [--project-profile <folder>]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import platform
import sys
from pathlib import Path
from typing import List, Mapping, Optional, Sequence

from baseline.file_names import BASELINE_FOLDER_NAME, ENGINE_ROOT, LIB_FOLDER_NAME
from baseline.issues.issues import Issues
from baseline.launching.path_entry import home_folder_of, machine_platform
from baseline.launching.variables import ENGINE_ROOT_VARIABLE
from baseline.profiles.resolve import LoadedModule, ProfileFolderError, ResolvedProfile, resolve_profile_folder
from baseline.scripts.script_output import USAGE_EXIT_CODE, say
from baseline.scripts.script_session import ScriptSessionError, run_profile_folders

# TYPES ---------------------------------------------------------------- #


class PlacesError(Exception):
    """The profile of the study cannot be found or resolved, with the reason as its message."""


# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "places"
README_NAME = "README.md"
NOTHING = "(none)"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line of `places`."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Print the places that a study of the engine reads.")
    parser.add_argument("--profile", help="the profile's folder, in place of the session's")
    parser.add_argument("--project-profile", help="a project's profile folder to lay over the profile")
    return parser.parse_args(list(argv))


def profile_folders(given_profile: Optional[str], given_project: Optional[str], environ: Mapping[str, str]) -> "tuple[str, Optional[str]]":
    """Give the profile's folder and the project's profile folder: the ones given, else the session's, raising PlacesError when no profile is known."""
    try:
        return run_profile_folders(environ, given_profile, given_project)
    except ScriptSessionError as error:
        raise PlacesError(str(error)) from error


def resolve_study_profile(profile_folder: str, project_folder: Optional[str], engine_root: str, environ: Mapping[str, str]) -> ResolvedProfile:
    """Resolve the profile under the engine's root, raising PlacesError when the home folder is unknown or the profile cannot be resolved."""
    home_folder = home_folder_of(environ, machine_platform(platform.system()))
    if home_folder is None:
        raise PlacesError("the home folder is not known")
    try:
        return resolve_profile_folder(profile_folder, project_folder, engine_root, home_folder, Issues())
    except ProfileFolderError as error:
        raise PlacesError(str(error)) from error


def readme_of(folder: str) -> str:
    """Name the README of a folder, or say that it has none."""
    readme = Path(folder) / README_NAME
    return str(readme) if readme.is_file() else NOTHING


# CORE - PLACES LINES ---------------------------------------------------------------- #


def engine_lines(engine_root: str) -> List[str]:
    """Give the lines of the engine: its root and the README files of the root, the baseline, and the library."""
    return [
        "# Engine",
        f"Engine root: {engine_root}",
        f"Engine README: {readme_of(engine_root)}",
        f"Baseline README: {readme_of(os.path.join(engine_root, BASELINE_FOLDER_NAME))}",
        f"Library README: {readme_of(os.path.join(engine_root, LIB_FOLDER_NAME))}",
    ]


def profile_lines(resolved: ResolvedProfile) -> List[str]:
    """Give the lines of the profile: its chain from the engine's own to the launched one, and a project's profile laid over it."""
    lines = ["", "# Profile, from the engine's own to the launched one"]
    lines += [f"- {profile.name}: {profile.folder}" for profile in resolved.chain]
    project = resolved.project_profile
    lines.append(f"Project's profile: {f'{project.name}: {project.folder}' if project is not None else NOTHING}")
    return lines


def module_lines(modules: Sequence[LoadedModule]) -> List[str]:
    """Give the lines of the loaded modules in load order, each with its folder and its README."""
    lines = ["", "# Loaded modules, in load order"]
    for position, module in enumerate(modules, start=1):
        lines += [f"{position}. {module.name}", f"   folder: {module.folder}", f"   README: {readme_of(module.folder)}"]
    return lines if modules else lines + [NOTHING]


def content_type_lines(modules: Sequence[LoadedModule]) -> List[str]:
    """Give the lines of each content-type with the module that declares it and its folder in a module."""
    lines = ["", "# Content-types"]
    found = [
        f"- {declared['name']}: declared by {module.name}, its content in a module at {declared['path']}"
        for module in modules
        for declared in module.declaration.content_types
    ]
    return lines + (found or [NOTHING])


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None, engine_root: Optional[str] = None) -> int:
    """Print the places of a study for the profile that the arguments or the session name, or print why it cannot and give 2."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    engine_root = engine_root or environ.get(ENGINE_ROOT_VARIABLE) or ENGINE_ROOT
    try:
        profile_folder, project_folder = profile_folders(arguments.profile, arguments.project_profile, environ)
        resolved = resolve_study_profile(profile_folder, project_folder, engine_root, environ)
    except PlacesError as error:
        say(SCRIPT_NAME, str(error))
        return USAGE_EXIT_CODE
    lines = engine_lines(engine_root) + profile_lines(resolved) + module_lines(resolved.modules) + content_type_lines(resolved.modules)
    print("\n".join(lines))
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())

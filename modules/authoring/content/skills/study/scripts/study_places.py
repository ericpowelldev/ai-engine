"""study_places.py: print the places that a study of the engine reads: the engine's root with its README files, the profile's chain and a project's profile laid over it, the loaded modules in load order with each one's folder and README, and each content-type with the module that declares it. It writes nothing.

The profile is the one given with `--profile`, else the session's. A profile given here need not load this module, while one given to `engine.py run --profile` must. A project's profile is the one given with `--project-profile`, else the session's when the profile is the session's too.

Usage: engine.py run <module path> content/skills/study/scripts/study_places.py [--profile <folder>] [--project-profile <folder>]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import List, Mapping, Optional, Sequence

from baseline.file_names import BASELINE_FOLDER_NAME, LIB_FOLDER_NAME
from baseline.features.content.gather import handled_content_types
from baseline.features.issues.issues import Issues, module_text, module_texts
from baseline.features.profiles.resolve import LoadedModule, ResolvedProfile
from baseline.features.entry.script_output import USAGE_EXIT_CODE, say
from baseline.features.entry.script_session import ScriptSessionError, resolve_script_profile, script_engine_root

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "study_places"
README_NAME = "README.md"
NOTHING = "(none)"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line of `places`."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Print the places that a study of the engine reads.")
    parser.add_argument("--profile", help="the profile's folder, in place of the session's")
    parser.add_argument("--project-profile", help="a project's profile folder to lay over the profile")
    return parser.parse_args(list(argv))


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
    """Give the lines of the loaded modules in load order, each with its folder (and label) and its README."""
    lines = ["", "# Loaded modules, in load order"]
    for position, module in enumerate(modules, start=1):
        lines += [f"{position}. {module_text(module.folder, module.label)}", f"   README: {readme_of(module.folder)}"]
    return lines if modules else lines + [NOTHING]


def content_type_lines(modules: Sequence[LoadedModule]) -> List[str]:
    """Give the lines of each content-type with the module that handles it and its folder in a module."""
    lines = ["", "# Content-types"]
    handlers = module_texts(modules)
    found = [
        f"- {name}: handled by {handlers[content_type.handler]}, its content in a module at {content_type.path}"
        for name, content_type in handled_content_types(modules).items()
    ]
    return lines + (found or [NOTHING])


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None, engine_root: Optional[str] = None) -> int:
    """Print the places of a study for the profile that the arguments or the session name, or print why it cannot and give 2."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    engine_root = script_engine_root(environ, engine_root)
    try:
        resolved = resolve_script_profile(environ, engine_root, Issues(), arguments.profile, arguments.project_profile)
    except ScriptSessionError as error:
        say(SCRIPT_NAME, str(error))
        return USAGE_EXIT_CODE
    lines = engine_lines(engine_root) + profile_lines(resolved) + module_lines(resolved.modules) + content_type_lines(resolved.modules)
    print("\n".join(lines))
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())

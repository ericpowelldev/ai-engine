"""stack.py: print the stack of a profile as the engine resolves it: its chain of profiles, a project's profile laid over it, the modules in load order, the entries that do not load, each module's settings in effect with the source of each value, the envs with each secret hidden, and the issues of resolving. It writes nothing.

The profile is the one given with `--profile`, else the session's. A profile given here need not load this module, while one given to `run.sh run --profile` must. A project's profile is the one given with `--project-profile`, else the session's when the profile is the session's too.

Usage: run.sh run <entry name> stack [--profile <folder>] [--project-profile <folder>]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import json
import os
import platform
import sys
from typing import List, Mapping, Optional, Sequence

from baseline.file_names import ENGINE_ROOT
from baseline.issues.issues import Issues
from baseline.launching.path_entry import home_folder_of, machine_platform
from baseline.launching.variables import ENGINE_ROOT_VARIABLE
from baseline.profiles.profile_file import ProfileFile
from baseline.profiles.resolve import ProfileFolderError, ResolvedEnvs, ResolvedProfile, resolve_profile_folder
from baseline.scripts.script_output import USAGE_EXIT_CODE, say
from baseline.scripts.script_session import ScriptSessionError, run_profile_folders
from lib.options.stack_lines import HIDDEN_TEXT, StackSection, render_stack, setting_lines

# TYPES ---------------------------------------------------------------- #


class StackError(Exception):
    """The profile of the stack cannot be found or resolved, with the reason as its message."""


# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "stack"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line of `stack`."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Print the stack of a profile, writing nothing.")
    parser.add_argument("--profile", help="the profile's folder, in place of the session's")
    parser.add_argument("--project-profile", help="a project's profile folder to lay over the profile")
    return parser.parse_args(list(argv))


def profile_folders(given_profile: Optional[str], given_project: Optional[str], environ: Mapping[str, str]) -> "tuple[str, Optional[str]]":
    """Give the profile's folder and the project's profile folder: the ones given, else the session's, raising StackError when no profile is known."""
    try:
        return run_profile_folders(environ, given_profile, given_project)
    except ScriptSessionError as error:
        raise StackError(str(error)) from error


def resolve_stack_profile(profile_folder: str, project_folder: Optional[str], engine_root: str, environ: Mapping[str, str], issues: Issues) -> ResolvedProfile:
    """Resolve the profile under the engine's root, raising StackError when the home folder is unknown or the profile cannot be resolved."""
    home_folder = home_folder_of(environ, machine_platform(platform.system()))
    if home_folder is None:
        raise StackError("the home folder is not known")
    try:
        return resolve_profile_folder(profile_folder, project_folder, engine_root, home_folder, issues)
    except ProfileFolderError as error:
        raise StackError(str(error)) from error


def profile_line(profile: ProfileFile) -> str:
    """Give the line of one profile: its name and its folder."""
    return f"{profile.name}  [{profile.folder}]"


def env_lines(envs: ResolvedEnvs) -> List[str]:
    """List each env as `name = value  [source]` in name order, a secret's value hidden."""
    return [
        f"{name} = {HIDDEN_TEXT if name in envs.secrets else json.dumps(envs.values[name], ensure_ascii=False)}  [{envs.sources.get(name, '')}]"
        for name in sorted(envs.values)
    ]


# CORE - STACK SECTIONS ---------------------------------------------------------------- #


def stack_sections(resolved: ResolvedProfile, issues: Issues) -> List[StackSection]:
    """Build the sections of the stack from a resolved profile and the issues of resolving it."""
    project = resolved.project_profile
    sections = [
        StackSection("Profiles, from the engine's own to the launched one:", tuple(profile_line(profile) for profile in resolved.chain)),
        StackSection("Project's profile:", (profile_line(project),) if project is not None else ()),
        StackSection("Modules, in load order:", tuple(f"{module.name}  [{module.folder}]" for module in resolved.modules)),
        StackSection("Entries that do not load:", tuple(f"{entry.name}: {entry.reason}  [{entry.file}]" for entry in resolved.skipped)),
    ]
    sections += [StackSection(f"Settings of {module.name}:", tuple(setting_lines(module.settings, module.setting_sources))) for module in resolved.modules]
    sections.append(StackSection("Envs:", tuple(env_lines(resolved.envs))))
    sections.append(StackSection("Issues of resolving:", tuple(f"{issue.source}: {issue.message}" for issue in issues)))
    return sections


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None, engine_root: Optional[str] = None) -> int:
    """Print the stack of the profile that the arguments or the session name, or print why it cannot and give 2."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    engine_root = engine_root or environ.get(ENGINE_ROOT_VARIABLE) or ENGINE_ROOT
    issues = Issues()
    try:
        profile_folder, project_folder = profile_folders(arguments.profile, arguments.project_profile, environ)
        resolved = resolve_stack_profile(profile_folder, project_folder, engine_root, environ, issues)
    except StackError as error:
        say(SCRIPT_NAME, str(error))
        return USAGE_EXIT_CODE
    print(render_stack(stack_sections(resolved, issues)), end="")
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())

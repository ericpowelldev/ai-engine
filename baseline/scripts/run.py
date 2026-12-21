"""engine.py run: start a script that the module at the given module path names in its `module.json`, in the current folder, with the arguments given.

Usage: engine.py run --wired <folder> <module path> <script name> [arguments...]
       engine.py run [--profile <folder>] [--project-profile <folder>] [--brand <brand>] <module path> <script name> [arguments...]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import platform
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Mapping, NoReturn, Optional, Sequence, Tuple

from baseline.file_names import ENGINE_ROOT, MODULE_FILE_NAME, WIRING_LOG_FILE_NAME
from baseline.issues.issues import Issues
from baseline.launching.machine import home_folder_of, machine_platform
from baseline.launching.variables import BRAND_VARIABLE, MODULE_FOLDER_VARIABLE, PROFILE_FOLDER_VARIABLE, PROJECT_PROFILE_FOLDER_VARIABLE, env_variables, session_variables
from baseline.modules.declaration import BRAND_PLACEHOLDER, read_declaration
from baseline.modules.engine_version import Version, read_engine_version
from baseline.profiles.profile_file import resolve_path
from baseline.profiles.resolve import ProfileFolderError, resolve_profile_folder
from baseline.scripts.script_output import START_FAILURE_EXIT_CODE, say
from baseline.wired_folder.log import read_log
from baseline.wired_folder.places import Places, PlacesError, read_places
from lib.names.names import is_inside, is_valid_path_name
from lib.runs.runs import BRAND_OPTION, PROFILE_OPTION, PROJECT_PROFILE_OPTION, WIRED_OPTION

# TYPES ---------------------------------------------------------------- #


class ScriptRunError(Exception):
    """A module's script cannot be found or started, with the reason as its message."""


@dataclass(frozen=True)
class WiredSession:
    """The session that a wired folder given with `--wired` sets for a script: the brand and the session's variables."""

    brand: str
    variables: Dict[str, str]


class RunArgumentParser(argparse.ArgumentParser):
    """An argument parser that exits with the start failure code on unusable arguments."""

    def error(self, message: str) -> NoReturn:
        """Print the usage and the problem, then exit with the start failure code."""
        self.print_usage(sys.stderr)
        self.exit(START_FAILURE_EXIT_CODE, f"{self.prog}: error: {message}\n")


# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "run"
PYTHON_SUFFIX = ".py"
PYTHON_PATH_VARIABLE = "PYTHONPATH"

# HELPERS ---------------------------------------------------------------- #


def engine_version_of(engine_root: str) -> Version:
    """Read the engine's version, raising ScriptRunError when its version file is unusable."""
    try:
        return read_engine_version(engine_root)
    except ValueError as error:
        raise ScriptRunError(str(error)) from error


def _places_of(wired_folder: str) -> Places:
    """Read the places file of a wired folder, raising ScriptRunError when it is missing or unusable."""
    try:
        return read_places(Path(wired_folder))
    except PlacesError as error:
        raise ScriptRunError(str(error)) from error


def wired_brand(wired_folder: str) -> str:
    """Give the brand that the wiring's log of a wired folder names, raising ScriptRunError when it names none."""
    log = read_log(Path(wired_folder) / WIRING_LOG_FILE_NAME)
    if log is None or not log.brand:
        raise ScriptRunError(f"the wired folder {wired_folder} has no wiring's log that names a brand")
    return log.brand


def session_brand(given_brand: Optional[str], environ: Mapping[str, str]) -> Optional[str]:
    """Give the brand given with `--brand`, else the session's brand, else None."""
    return given_brand or environ.get(BRAND_VARIABLE) or None


def fill_brand(relative: str, script_name: str, brand: Optional[str]) -> str:
    """Fill the brand placeholder of a script path, raising ScriptRunError when the path holds it and no valid brand is known."""
    if BRAND_PLACEHOLDER not in relative:
        return relative
    if not brand:
        raise ScriptRunError(f"the path of the script {script_name} holds {BRAND_PLACEHOLDER} and no brand is known: give {BRAND_OPTION}, or start the script in a session, where {BRAND_VARIABLE} is set")
    if not is_valid_path_name(brand):
        raise ScriptRunError(f"the brand {brand!r} cannot fill the path of the script {script_name}: a brand is lowercase letters and digits joined by single hyphens")
    return relative.replace(BRAND_PLACEHOLDER, brand)


# CORE - RUNNING ---------------------------------------------------------------- #


def module_folder_of(module_path: str, base_folder: str, environ: Mapping[str, str], engine_root: str) -> str:
    """Resolve a module path to the module's folder, a relative path from the base folder, raising ScriptRunError when the folder holds no `module.json`."""
    home_folder = home_folder_of(environ, machine_platform(platform.system())) or ""
    folder = resolve_path(module_path, base_folder, home_folder, engine_root)
    if not os.path.isfile(os.path.join(folder, MODULE_FILE_NAME)):
        raise ScriptRunError(f"the module path {module_path} reaches {folder}, which holds no {MODULE_FILE_NAME}")
    return folder


def wired_session(wired_folder: str, engine_root: str) -> WiredSession:
    """Give the session that a wired folder sets for a script, from its places file and its wiring's log, raising ScriptRunError when either is unusable."""
    folder = os.path.abspath(wired_folder)
    places = _places_of(folder)
    brand = wired_brand(folder)
    variables = session_variables(places.profile_folder, places.project_profile_folder, folder, engine_root, brand)
    return WiredSession(brand, variables)


def wired_environment(environ: Mapping[str, str], variables: Mapping[str, str]) -> Dict[str, str]:
    """Give a copy of an environment with the session's variables of a wired folder set in place of the session's own: the project's profile folder is left out when the wired folder has none."""
    environment = dict(environ)
    environment.pop(PROJECT_PROFILE_FOLDER_VARIABLE, None)
    environment.update(variables)
    return environment


def script_path_of(module_folder: str, script_name: str, engine_root: str, brand: Optional[str] = None) -> str:
    """Give the path of a script that a module's `module.json` names, with the brand filled in, raising ScriptRunError when it names none, the brand is missing, the file is missing, or the path leaves the module's folder."""
    issues = Issues()
    declaration = read_declaration(Path(module_folder), engine_version_of(engine_root), issues)
    if declaration is None:
        raise ScriptRunError(f"the module.json of {module_folder} cannot be used: " + "; ".join(issue.message for issue in issues))
    if script_name not in declaration.scripts:
        named = ", ".join(sorted(declaration.scripts)) or "none"
        raise ScriptRunError(f"the module of {module_folder} names no script {script_name} (it names: {named})")
    path = os.path.join(module_folder, fill_brand(declaration.scripts[script_name], script_name, brand))
    if not is_inside(path, module_folder, same_counts=False):
        raise ScriptRunError(f"the script {script_name} leads outside the module's folder {module_folder}")
    if not os.path.isfile(path):
        raise ScriptRunError(f"the script {script_name} of {module_folder} is missing: {path}")
    return path


def command_for(script_path: str, arguments: Sequence[str]) -> List[str]:
    """Give the command that starts a script: a `.py` script with the Python that runs the engine. Any other file is refused."""
    if os.path.splitext(script_path)[1] == PYTHON_SUFFIX:
        return [sys.executable, script_path, *arguments]
    raise ScriptRunError(f"{script_path} is not a {PYTHON_SUFFIX} script")


def given_profile_variables(environment: dict, profile_folder: Optional[str], project_folder: Optional[str]) -> None:
    """Set the session's profile variables of an environment to the profile given, as a launch sets them: the project's profile folder is left out when none is given. With no profile given, the environment stays as it is."""
    if not profile_folder:
        return
    environment[PROFILE_FOLDER_VARIABLE] = os.path.abspath(profile_folder)
    environment.pop(PROJECT_PROFILE_FOLDER_VARIABLE, None)
    if project_folder:
        environment[PROJECT_PROFILE_FOLDER_VARIABLE] = os.path.abspath(project_folder)


def add_profile_envs(environment: dict, engine_root: str) -> None:
    """Set the resolved envs of the environment's session profile, secrets included, in a script's environment, none replacing a variable of the machine or of the session. With no session profile, nothing is set; a profile that cannot be resolved, and each env that is not set, is a line on standard error."""
    profile_folder = environment.get(PROFILE_FOLDER_VARIABLE)
    if not profile_folder:
        return
    home_folder = home_folder_of(environment, machine_platform(platform.system())) or ""
    project_folder = environment.get(PROJECT_PROFILE_FOLDER_VARIABLE) or None
    try:
        resolved = resolve_profile_folder(profile_folder, project_folder, engine_root, home_folder, Issues(), environ=environment)
    except ProfileFolderError as error:
        say(SCRIPT_NAME, f"the envs of the profile {profile_folder} are not set: {error}")
        return
    kept, lines = env_variables(resolved.envs.values)
    for line in lines:
        say(SCRIPT_NAME, line)
    environment.update(kept)


def script_environment(environ: Mapping[str, str], engine_root: str, module_folder: str, profile_folder: Optional[str] = None, project_folder: Optional[str] = None) -> dict:
    """Give the environment of a script: the one given, with the module's real folder, the profile given in the session's profile variables, the engine's root first on `PYTHONPATH`, and the resolved envs of the session's profile, none replacing a variable of the machine or of the session."""
    environment = dict(environ)
    environment[MODULE_FOLDER_VARIABLE] = os.path.realpath(module_folder)
    given_profile_variables(environment, profile_folder, project_folder)
    existing = environment.get(PYTHON_PATH_VARIABLE)
    environment[PYTHON_PATH_VARIABLE] = os.pathsep.join([engine_root, existing]) if existing else engine_root
    add_profile_envs(environment, engine_root)
    return environment


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the arguments: the options come before the module path, and everything after the script's name passes on as it is."""
    parser = RunArgumentParser(prog=f"engine.py {SCRIPT_NAME}", description="Start a script that a module names.", allow_abbrev=False)
    parser.add_argument(WIRED_OPTION, help="the wired folder that sets the script's session, in place of the session's variables")
    parser.add_argument(PROFILE_OPTION, help="the profile's folder, in place of the session's")
    parser.add_argument(PROJECT_PROFILE_OPTION, help="a project's profile folder to lay over the profile given")
    parser.add_argument(BRAND_OPTION, help="the brand that fills a script path, in place of the session's")
    parser.add_argument("module_path", help="the module's folder: relative from the current folder, absolute, from the home folder with ~/, or from the engine's folder with engine:")
    parser.add_argument("script_name", help="the name of the script in the module's module.json")
    parser.add_argument("arguments", nargs=argparse.REMAINDER, help="the arguments of the script")
    arguments = parser.parse_args(list(argv))
    if arguments.wired and (arguments.profile or arguments.project_profile or arguments.brand):
        parser.error(f"{WIRED_OPTION} sets the profile and the brand, so it takes none of {PROFILE_OPTION}, {PROJECT_PROFILE_OPTION}, or {BRAND_OPTION}")
    return arguments


def wired_command(arguments: argparse.Namespace, module_folder: str, environ: Mapping[str, str], engine_root: str) -> Tuple[List[str], dict]:
    """Give the command of the script and its environment, set by the wired folder given."""
    session = wired_session(arguments.wired, engine_root)
    script_path = script_path_of(module_folder, arguments.script_name, engine_root, session.brand)
    environment = script_environment(wired_environment(environ, session.variables), engine_root, module_folder)
    return command_for(script_path, arguments.arguments), environment


def session_command(arguments: argparse.Namespace, module_folder: str, environ: Mapping[str, str], engine_root: str) -> Tuple[List[str], dict]:
    """Give the command of the script and its environment, set by the profile given or the session's variables."""
    script_path = script_path_of(module_folder, arguments.script_name, engine_root, session_brand(arguments.brand, environ))
    environment = script_environment(environ, engine_root, module_folder, arguments.profile, arguments.project_profile)
    return command_for(script_path, arguments.arguments), environment


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None, engine_root: Optional[str] = None, cwd: Optional[str] = None) -> int:
    """Start the script in the current folder, `cwd` when given, and give its exit code, or print the reason it cannot start and give the start failure code."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    engine_root = engine_root or ENGINE_ROOT
    current_folder = cwd or os.getcwd()
    try:
        module_folder = module_folder_of(arguments.module_path, current_folder, environ, engine_root)
        if arguments.wired:
            command, environment = wired_command(arguments, module_folder, environ, engine_root)
        else:
            command, environment = session_command(arguments, module_folder, environ, engine_root)
    except ScriptRunError as error:
        say(SCRIPT_NAME, str(error))
        return START_FAILURE_EXIT_CODE
    return subprocess.run(command, env=environment, cwd=current_folder).returncode


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())

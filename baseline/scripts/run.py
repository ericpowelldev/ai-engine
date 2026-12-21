"""run.py: start a script that a loaded module names in its `module.json`, with the arguments given.

A wired folder given with `--wired` sets the session for the script, whatever the session's variables say: the module is found in the places file of that wired folder, the brand is the one its wiring's log names, and the session's variables of the profile, the project's profile, the wired folder, the engine's root, and the brand reach the script as a launch sets them. A command that a wiring writes into a wired folder states that wired folder, so it works in a session that no launcher started. Without `--wired`, the module is found by its entry's name in the profile given with `--profile`, else in the places file of the session's wired folder, else in the session's profile, and a script path that holds `{brand}` is filled with the brand given with `--brand`, else with the session's brand. A profile given with `--profile` reaches the script in the session's profile variables, with the project's profile given with `--project-profile`, or none, as a launch sets them. A `.py` script starts with the Python that runs the engine, a `.sh` script with bash, each with the engine's root on `PYTHONPATH` and the entry name it was started under in the entry name's variable. The script's exit code is given back as it is. When the arguments are unusable or the script cannot be found or started, the reason goes to standard error and the code is START_FAILURE_EXIT_CODE of `script_output.py`, so that an exit 2 always comes from the script itself.

Usage: run.sh run --wired <folder> <entry name> <script name> [arguments...]
       run.sh run [--profile <folder>] [--project-profile <folder>] [--brand <brand>] <entry name> <script name> [arguments...]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import platform
import subprocess
import sys
from pathlib import Path
from dataclasses import dataclass
from typing import Dict, List, Mapping, NoReturn, Optional, Sequence, Tuple

from baseline.file_names import ENGINE_ROOT, WIRING_LOG_FILE_NAME
from baseline.issues.issues import Issues
from baseline.launching.path_entry import home_folder_of, machine_platform
from baseline.launching.variables import BRAND_VARIABLE, ENTRY_NAME_VARIABLE, PROFILE_FOLDER_VARIABLE, PROJECT_PROFILE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE, session_variables
from baseline.modules.declaration import BRAND_PLACEHOLDER, read_declaration
from baseline.modules.engine_version import Version, read_engine_version
from baseline.profiles.resolve import ProfileFolderError, ResolvedProfile, resolve_profile_folder
from baseline.scripts.script_output import START_FAILURE_EXIT_CODE, say
from baseline.wired_folder.log import read_log
from baseline.wired_folder.places import Places, PlacesError, read_places
from lib.names.names import is_valid_path_name
from lib.runs.runs import BRAND_OPTION, PROFILE_OPTION, PROJECT_PROFILE_OPTION, WIRED_OPTION

# TYPES ---------------------------------------------------------------- #


class ScriptRunError(Exception):
    """A module's script cannot be found or started, with the reason as its message."""


@dataclass(frozen=True)
class WiredSession:
    """The session that a wired folder given with `--wired` sets for a script: the module's folder, the brand, and the session's variables."""

    module_folder: str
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
SHELL_SUFFIX = ".sh"
SHELL_PROGRAM = "bash"
PYTHON_PATH_VARIABLE = "PYTHONPATH"

# HELPERS ---------------------------------------------------------------- #


def engine_version_of(engine_root: str) -> Version:
    """Read the engine's version, raising ScriptRunError when its version file is unusable."""
    try:
        return read_engine_version(engine_root)
    except ValueError as error:
        raise ScriptRunError(str(error)) from error


def script_home_folder(environ: Mapping[str, str]) -> str:
    """Give the home folder that the environment names for this machine, raising ScriptRunError when none is known."""
    home_folder = home_folder_of(environ, machine_platform(platform.system()))
    if home_folder is None:
        raise ScriptRunError("the home folder is not known")
    return home_folder


def resolved_profile_of(profile_folder: str, project_folder: Optional[str], engine_root: str, home_folder: str) -> ResolvedProfile:
    """Resolve the profile of a folder, with a project's profile laid over it when given, raising ScriptRunError when it cannot be resolved."""
    try:
        return resolve_profile_folder(profile_folder, project_folder, engine_root, home_folder, Issues())
    except ProfileFolderError as error:
        raise ScriptRunError(str(error)) from error


def _places_of(wired_folder: str) -> Places:
    """Read the places file of a wired folder, raising ScriptRunError when it is missing or unusable."""
    try:
        return read_places(Path(wired_folder))
    except PlacesError as error:
        raise ScriptRunError(str(error)) from error


def _module_folder_in(places: Places, wired_folder: str, entry_name: str) -> str:
    """Give the folder of a loaded module by its entry's name in the places of a wired folder."""
    if entry_name not in places.module_folders:
        raise ScriptRunError(f"no loaded module has the entry name {entry_name} in the places of {wired_folder}")
    return places.module_folders[entry_name]


def _module_folder_from_places(wired_folder: str, entry_name: str) -> str:
    """Give the folder of a loaded module by its entry's name from the places file of a wired folder."""
    return _module_folder_in(_places_of(wired_folder), wired_folder, entry_name)


def wired_brand(wired_folder: str) -> str:
    """Give the brand that the wiring's log of a wired folder names, raising ScriptRunError when it names none."""
    log = read_log(Path(wired_folder) / WIRING_LOG_FILE_NAME)
    if log is None or not log.brand:
        raise ScriptRunError(f"the wired folder {wired_folder} has no wiring's log that names a brand")
    return log.brand


def _module_folder_from_profile(entry_name: str, resolved: ResolvedProfile) -> str:
    """Give the folder of a loaded module by its entry's name in a resolved profile."""
    for module in resolved.modules:
        if module.name == entry_name:
            return module.folder
    raise ScriptRunError(f"no loaded module of the profile {resolved.profile.name} has the entry name {entry_name}")


def _is_inside(path: str, folder: str) -> bool:
    """Tell whether a path is inside a folder once every link is followed."""
    real_path = os.path.realpath(path)
    real_folder = os.path.realpath(folder)
    return os.path.commonpath([real_path, real_folder]) == real_folder and real_path != real_folder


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


def wired_session(wired_folder: str, entry_name: str, engine_root: str) -> WiredSession:
    """Give the session that a wired folder sets for a script, from its places file and its wiring's log, raising ScriptRunError when either is unusable or the module is not loaded there."""
    folder = os.path.abspath(wired_folder)
    places = _places_of(folder)
    brand = wired_brand(folder)
    variables = session_variables(places.profile_folder, places.project_profile_folder, folder, engine_root, brand)
    return WiredSession(_module_folder_in(places, folder, entry_name), brand, variables)


def wired_environment(environ: Mapping[str, str], variables: Mapping[str, str]) -> Dict[str, str]:
    """Give a copy of an environment with the session's variables of a wired folder set in place of the session's own: the project's profile folder is left out when the wired folder has none."""
    environment = dict(environ)
    environment.pop(PROJECT_PROFILE_FOLDER_VARIABLE, None)
    environment.update(variables)
    return environment


def find_module_folder(
    entry_name: str,
    profile_folder: Optional[str],
    project_folder: Optional[str],
    environ: Mapping[str, str],
    engine_root: str,
) -> str:
    """Find a loaded module's folder: in the profile given, else in the places file of the session's wired folder, which names each loaded module of the session's own wiring, else in the session's profile."""
    if profile_folder:
        resolved = resolved_profile_of(os.path.abspath(profile_folder), project_folder, engine_root, script_home_folder(environ))
        return _module_folder_from_profile(entry_name, resolved)
    if environ.get(WIRED_FOLDER_VARIABLE):
        return _module_folder_from_places(environ[WIRED_FOLDER_VARIABLE], entry_name)
    if environ.get(PROFILE_FOLDER_VARIABLE):
        session_project = environ.get(PROJECT_PROFILE_FOLDER_VARIABLE) or None
        resolved = resolved_profile_of(environ[PROFILE_FOLDER_VARIABLE], session_project, engine_root, script_home_folder(environ))
        return _module_folder_from_profile(entry_name, resolved)
    raise ScriptRunError(f"no profile: give --profile, or start the script in a session, where {WIRED_FOLDER_VARIABLE} or {PROFILE_FOLDER_VARIABLE} is set")


def script_path_of(module_folder: str, script_name: str, engine_root: str, brand: Optional[str] = None) -> str:
    """Give the path of a script that a module's `module.json` names, with the brand filled in, raising ScriptRunError when it names none, the brand is missing, the file is missing, or the path leaves the module's folder."""
    declaration = read_declaration(Path(module_folder), engine_version_of(engine_root), Issues())
    if declaration is None:
        raise ScriptRunError(f"the module.json of {module_folder} cannot be read")
    if script_name not in declaration.scripts:
        named = ", ".join(sorted(declaration.scripts)) or "none"
        raise ScriptRunError(f"the module of {module_folder} names no script {script_name} (it names: {named})")
    path = os.path.join(module_folder, fill_brand(declaration.scripts[script_name], script_name, brand))
    if not _is_inside(path, module_folder):
        raise ScriptRunError(f"the script {script_name} leads outside the module's folder {module_folder}")
    if not os.path.isfile(path):
        raise ScriptRunError(f"the script {script_name} of {module_folder} is missing: {path}")
    return path


def command_for(script_path: str, arguments: Sequence[str]) -> List[str]:
    """Give the command that starts a script: a `.py` script with the Python that runs the engine, a `.sh` script with bash."""
    suffix = os.path.splitext(script_path)[1]
    if suffix == PYTHON_SUFFIX:
        return [sys.executable, script_path, *arguments]
    if suffix == SHELL_SUFFIX:
        return [SHELL_PROGRAM, script_path, *arguments]
    raise ScriptRunError(f"{script_path} is neither a {PYTHON_SUFFIX} nor a {SHELL_SUFFIX} script")


def given_profile_variables(environment: dict, profile_folder: Optional[str], project_folder: Optional[str]) -> None:
    """Set the session's profile variables of an environment to the profile given, as a launch sets them: the project's profile folder is left out when none is given. With no profile given, the environment stays as it is."""
    if not profile_folder:
        return
    environment[PROFILE_FOLDER_VARIABLE] = os.path.abspath(profile_folder)
    environment.pop(PROJECT_PROFILE_FOLDER_VARIABLE, None)
    if project_folder:
        environment[PROJECT_PROFILE_FOLDER_VARIABLE] = os.path.abspath(project_folder)


def script_environment(environ: Mapping[str, str], engine_root: str, entry_name: str, profile_folder: Optional[str] = None, project_folder: Optional[str] = None) -> dict:
    """Give the environment of a script: the one given, with the script's entry name, the profile given in the session's profile variables, and the engine's root first on `PYTHONPATH`."""
    environment = dict(environ)
    environment[ENTRY_NAME_VARIABLE] = entry_name
    given_profile_variables(environment, profile_folder, project_folder)
    existing = environment.get(PYTHON_PATH_VARIABLE)
    environment[PYTHON_PATH_VARIABLE] = os.pathsep.join([engine_root, existing]) if existing else engine_root
    return environment


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the arguments: the options come before the entry's name, and everything after the script's name passes on as it is."""
    parser = RunArgumentParser(prog=f"run.sh {SCRIPT_NAME}", description="Start a script that a loaded module names.", allow_abbrev=False)
    parser.add_argument(WIRED_OPTION, help="the wired folder that sets the script's session, in place of the session's variables")
    parser.add_argument(PROFILE_OPTION, help="the profile's folder, in place of the session's")
    parser.add_argument(PROJECT_PROFILE_OPTION, help="a project's profile folder to lay over the profile given")
    parser.add_argument(BRAND_OPTION, help="the brand that fills a script path, in place of the session's")
    parser.add_argument("entry_name", help="the name of the module's entry in the load order")
    parser.add_argument("script_name", help="the name of the script in the module's module.json")
    parser.add_argument("arguments", nargs=argparse.REMAINDER, help="the arguments of the script")
    arguments = parser.parse_args(list(argv))
    if arguments.wired and (arguments.profile or arguments.project_profile or arguments.brand):
        parser.error(f"{WIRED_OPTION} sets the profile and the brand, so it takes none of {PROFILE_OPTION}, {PROJECT_PROFILE_OPTION}, or {BRAND_OPTION}")
    return arguments


def wired_command(arguments: argparse.Namespace, environ: Mapping[str, str], engine_root: str) -> Tuple[List[str], dict]:
    """Give the command of the script and its environment, set by the wired folder given."""
    session = wired_session(arguments.wired, arguments.entry_name, engine_root)
    script_path = script_path_of(session.module_folder, arguments.script_name, engine_root, session.brand)
    environment = script_environment(wired_environment(environ, session.variables), engine_root, arguments.entry_name)
    return command_for(script_path, arguments.arguments), environment


def session_command(arguments: argparse.Namespace, environ: Mapping[str, str], engine_root: str) -> Tuple[List[str], dict]:
    """Give the command of the script and its environment, set by the profile given or the session's variables."""
    module_folder = find_module_folder(arguments.entry_name, arguments.profile, arguments.project_profile, environ, engine_root)
    script_path = script_path_of(module_folder, arguments.script_name, engine_root, session_brand(arguments.brand, environ))
    environment = script_environment(environ, engine_root, arguments.entry_name, arguments.profile, arguments.project_profile)
    return command_for(script_path, arguments.arguments), environment


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None, engine_root: Optional[str] = None) -> int:
    """Start the script and give its exit code, or print the reason it cannot start and give the start failure code."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    engine_root = engine_root or ENGINE_ROOT
    try:
        if arguments.wired:
            command, environment = wired_command(arguments, environ, engine_root)
        else:
            command, environment = session_command(arguments, environ, engine_root)
    except ScriptRunError as error:
        say(SCRIPT_NAME, str(error))
        return START_FAILURE_EXIT_CODE
    return subprocess.run(command, env=environment).returncode


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())

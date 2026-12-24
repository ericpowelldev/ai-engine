"""launch.py: wire a profile for a brand and start that brand's agent on the wired folder. A launcher calls it.

The agent's environment holds the session's variables and the variable of the brand's configuration folder, and none of the profile's envs, which reach only the scripts that the engine runs. When the wiring fails, or no loaded module hands launch facts for the brand, the program that the launcher names starts with nothing wired, after one line that says why. So it does when the folder holds no profile, then without each variable that names a place in that folder.

A project's profile in the folder the launch starts in (`.profile/profile.json`, never in a folder above) is laid over the launched profile when this machine knows it, and is otherwise named in one line with the call that adds it.

Usage: engine.py launch --profile <folder> --brand <brand> --program <program> -- [the agent's own arguments...]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import platform
import shlex
import shutil
import signal
import subprocess
import sys
from typing import Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from baseline.features.wiring.wire_profile import WireProfileResult, wire_profile
from baseline.file_names import ENGINE_ROOT, PROFILE_FILE_NAME, PROJECT_PROFILE_FOLDER_NAME, WIRING_LOG_PATH, stock_profile_folder_of
from baseline.features.launching.machine import WINDOWS, Machine, this_machine
from baseline.features.launching.variables import LAUNCHED_WIRED_FOLDER_VARIABLE, session_environment, session_variables
from baseline.features.profiles.known import is_known_folder, list_known_profiles
from baseline.features.entry.script_output import FAILURE_EXIT_CODE, say
from lib.names.names import is_inside
from lib.runs.runs import entry_script_path

# TYPES ---------------------------------------------------------------- #

# Starts a program: the program, its arguments with the program first, and its environment. It gives the program's exit code when it waits for the program, and None when the program replaced this process.
StartProgram = Callable[[str, List[str], Mapping[str, str]], Optional[int]]

# CONSTANTS ---------------------------------------------------------------- #

ARGUMENTS_SEPARATOR = "--"
SCRIPT_NAME = "launch"

# The wiring issues shown at a start; the rest are in the wiring's log.
SHOWN_ISSUES = 5

# The word of the entry script that adds a folder's profiles to the known profiles.
REGISTER_WORD = "register"

# HELPERS ---------------------------------------------------------------- #


def split_arguments(argv: Sequence[str]) -> Tuple[List[str], List[str]]:
    """Split the arguments at the first `--`: the launch's own before it, and the agent's own after it."""
    words = list(argv)
    if ARGUMENTS_SEPARATOR not in words:
        return words, []
    position = words.index(ARGUMENTS_SEPARATOR)
    return words[:position], words[position + 1 :]


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the launch's own arguments."""
    parser = argparse.ArgumentParser(prog=f"engine.py {SCRIPT_NAME}", description="Wire a profile for a brand and start that brand's agent.", allow_abbrev=False)
    parser.add_argument("--profile", required=True, help="the launched profile's folder")
    parser.add_argument("--brand", required=True, help="the brand of agent to start")
    parser.add_argument("--program", required=True, help="the program that starts the brand's agent, as the launch facts named it when the launcher was written")
    return parser.parse_args(list(argv))


def register_call(engine_root: str, folder: str) -> str:
    """Give the call that adds the profile of a folder to the known profiles, with the Python that runs the engine."""
    words = [sys.executable, entry_script_path(engine_root), REGISTER_WORD, folder]
    return " ".join(shlex.quote(word) for word in words)


def project_profile_of(start_folder: str, profile_folder: str, engine_root: str) -> Tuple[Optional[str], List[str]]:
    """Find the project's profile in the start folder only: its folder when this machine knows it, else None with the line that gives the call that adds it. The launched profile itself is never laid over itself."""
    folder = os.path.join(os.path.abspath(start_folder), PROJECT_PROFILE_FOLDER_NAME)
    if not os.path.isfile(os.path.join(folder, PROFILE_FILE_NAME)) or os.path.samefile(folder, profile_folder):
        return None, []
    known, lines = list_known_profiles(engine_root)
    if is_known_folder(known, folder):
        return folder, lines
    line = f"{folder} is a project's profile that this machine does not know, so it is not used. Add it with: {register_call(engine_root, folder)}"
    return None, lines + [line]


def issue_lines(result: WireProfileResult) -> List[str]:
    """Give a few lines for the wiring's issues, with the count of the rest and where they are."""
    issues = list(result.issues)
    lines = [f"{issue.source}: {issue.message}" for issue in issues[:SHOWN_ISSUES]]
    if len(issues) > SHOWN_ISSUES:
        lines.append(f"and {len(issues) - SHOWN_ISSUES} more, in {result.wired_folder / WIRING_LOG_PATH}")
    return lines


def agent_environment(environ: Mapping[str, str], result: Optional[WireProfileResult], profile_folder: str, project_folder: Optional[str], engine_root: str, brand: str) -> Dict[str, str]:
    """Give the agent's environment: without the variables of an earlier session, with the session's variables when the wiring ran, and with the brand's configuration-folder variable when its launch facts are known."""
    if result is None:
        return session_environment(environ, {})
    wired_folder = str(result.wired_folder)
    variables = session_variables(profile_folder, project_folder, wired_folder, engine_root, brand)
    variables[LAUNCHED_WIRED_FOLDER_VARIABLE] = wired_folder
    if result.launch_facts is not None:
        variables[result.launch_facts.config_folder_variable] = wired_folder
    return session_environment(environ, variables)


def environment_without(environ: Mapping[str, str], profile_folder: str) -> Dict[str, str]:
    """Give the environment of an agent that starts without its profile: with no variable of a session, and with none whose value is a path in the profile's folder, where the agent would make its files."""
    kept = {name: value for name, value in environ.items() if os.pathsep in value or not os.path.isabs(value) or not is_inside(value, profile_folder)}
    return session_environment(kept, {})


def start_with_exec(program: str, arguments: List[str], environment: Mapping[str, str]) -> None:
    """Replace this process with the program, found on the environment's own path."""
    os.execvpe(program, arguments, dict(environment))


def start_and_wait(program: str, arguments: List[str], environment: Mapping[str, str]) -> int:
    """Start the program, found on the environment's own path, as a child on the same console and give its exit code. An interrupt reaches the child, and this process ignores it while it waits."""
    found = shutil.which(program, path=environment.get("PATH"))
    previous = signal.signal(signal.SIGINT, signal.SIG_IGN)
    try:
        return subprocess.run([found or program, *arguments[1:]], env=dict(environment)).returncode
    finally:
        signal.signal(signal.SIGINT, previous)


def starter_for(platform_name: str) -> StartProgram:
    """Pick how a platform starts the agent: Windows has no exec that replaces a process and keeps its console, so there the launch waits for the agent."""
    return start_and_wait if platform_name == WINDOWS else start_with_exec


def exit_code_of_agent(start_program: StartProgram, program: str, agent_arguments: Sequence[str], environment: Mapping[str, str]) -> int:
    """Start the agent, and give its exit code when the start waited for it, or 1 with a line when it cannot be started."""
    try:
        exit_code = start_program(program, [program, *agent_arguments], environment)
    except OSError as error:
        say(SCRIPT_NAME, f"cannot start {program}: {error}")
        return FAILURE_EXIT_CODE
    return 0 if exit_code is None else exit_code


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(
    argv: Optional[Sequence[str]] = None,
    environ: Optional[Mapping[str, str]] = None,
    cwd: Optional[str] = None,
    engine_root: Optional[str] = None,
    machine: Optional[Machine] = None,
    start_program: Optional[StartProgram] = None,
) -> int:
    """Wire the profile, set the session's variables, and start the agent, in place of this process where the platform allows. Gives 1 when the program cannot be started, and the agent's exit code when the launch waited for it."""
    own_arguments, agent_arguments = split_arguments(sys.argv[1:] if argv is None else argv)
    arguments = parse_arguments(own_arguments)
    environ = os.environ if environ is None else environ
    engine_root = engine_root or ENGINE_ROOT
    profile_folder = os.path.abspath(arguments.profile)

    # Machine And Project Profile //

    try:
        machine = machine or this_machine(environ, platform.system())
    except ValueError as error:
        say(SCRIPT_NAME, str(error))
        return FAILURE_EXIT_CODE
    start_program = start_program or starter_for(machine.platform)

    if not os.path.isfile(os.path.join(profile_folder, PROFILE_FILE_NAME)):
        say(SCRIPT_NAME, f"{profile_folder} has no {PROFILE_FILE_NAME}, so {arguments.program} starts with no profile")
        return exit_code_of_agent(start_program, arguments.program, agent_arguments, environment_without(environ, profile_folder))
    project_folder, lines = project_profile_of(cwd or os.getcwd(), profile_folder, engine_root)
    for line in lines:
        say(SCRIPT_NAME, line)

    # Wiring //

    result: Optional[WireProfileResult] = None
    try:
        result = wire_profile(
            profile_folder,
            arguments.brand,
            engine_root=engine_root,
            stock_profile_folder=stock_profile_folder_of(engine_root),
            home_folder=str(machine.home),
            platform=machine.platform,
            environ=environ,
            project_profile_folder=project_folder,
        )
    except Exception as error:  # no fault of a wiring keeps the agent from starting
        say(SCRIPT_NAME, f"the wiring failed, so {arguments.program} starts with nothing wired: {type(error).__name__}: {error}")
    if result is not None:
        for line in issue_lines(result):
            say(SCRIPT_NAME, line)
        if result.launch_facts is None:
            say(SCRIPT_NAME, f"no loaded module hands launch facts for the brand {arguments.brand!r}, so {arguments.program} starts with nothing wired")

    # Start //

    program = result.launch_facts.program if result is not None and result.launch_facts is not None else arguments.program
    environment = agent_environment(environ, result, profile_folder, project_folder, engine_root, arguments.brand)
    return exit_code_of_agent(start_program, program, agent_arguments, environment)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())

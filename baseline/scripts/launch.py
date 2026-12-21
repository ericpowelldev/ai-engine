"""launch.py: wire a profile for a brand and start that brand's agent on the wired folder. A launcher calls it.

The agent's environment holds the resolved envs of the profile, secret ones included, as written, beside the session's variables, which win over an env of the same name.

A project's profile in the folder the launch starts in (`.profile/profile.json`, never in a folder above) is laid over the launched profile when this machine knows it, and is otherwise named in one line with the call that adds it.

Usage: run.sh launch --profile <folder> --brand <brand> -- [the agent's own arguments...]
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
from typing import Callable, List, Mapping, Optional, Sequence, Tuple

from baseline.connectors.wire_profile import WireProfileResult, wire_profile
from baseline.file_names import ENGINE_ROOT, PROFILE_FILE_NAME, PROJECT_PROFILE_FOLDER_NAME, WIRING_LOG_FILE_NAME, stock_profile_folder_of
from baseline.launching.path_entry import WINDOWS, Machine, this_machine
from baseline.launching.variables import LAUNCHED_WIRED_FOLDER_VARIABLE, env_variables, session_environment, session_variables
from baseline.profiles.known import is_known_folder, list_known_profiles
from baseline.scripts.script_output import FAILURE_EXIT_CODE, say

# TYPES ---------------------------------------------------------------- #

# Starts a program: the program, its arguments with the program first, and its environment. It gives the program's exit code when it waits for the program, and None when the program replaced this process.
StartProgram = Callable[[str, List[str], Mapping[str, str]], Optional[int]]

# CONSTANTS ---------------------------------------------------------------- #

ARGUMENTS_SEPARATOR = "--"
SCRIPT_NAME = "launch"

# The wiring issues shown at a start; the rest are in the wiring's log.
SHOWN_ISSUES = 5

# The words of the call that adds a folder's profiles to the known profiles, before the folder.
REGISTER_CALL = ("{engine}/baseline/scripts/run.sh", "register")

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
    parser = argparse.ArgumentParser(prog="run.sh launch", description="Wire a profile for a brand and start that brand's agent.", allow_abbrev=False)
    parser.add_argument("--profile", required=True, help="the launched profile's folder")
    parser.add_argument("--brand", required=True, help="the brand of agent to start")
    return parser.parse_args(list(argv))


def register_call(engine_root: str, folder: str) -> str:
    """Give the call that adds the profile of a folder to the known profiles."""
    words = [word.format(engine=engine_root) for word in REGISTER_CALL] + [folder]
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
        lines.append(f"and {len(issues) - SHOWN_ISSUES} more, in {result.wired_folder / WIRING_LOG_FILE_NAME}")
    return lines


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


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(
    argv: Optional[Sequence[str]] = None,
    environ: Optional[Mapping[str, str]] = None,
    cwd: Optional[str] = None,
    engine_root: Optional[str] = None,
    machine: Optional[Machine] = None,
    start_program: Optional[StartProgram] = None,
) -> int:
    """Wire the profile, set the session's variables and the profile's envs, and start the agent, in place of this process where the platform allows. Gives 1 when nothing can be started, and the agent's exit code when the launch waited for it."""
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
        say(SCRIPT_NAME, f"{profile_folder} has no {PROFILE_FILE_NAME}, so it is no profile")
        return FAILURE_EXIT_CODE
    project_folder, lines = project_profile_of(cwd or os.getcwd(), profile_folder, engine_root)
    for line in lines:
        say(SCRIPT_NAME, line)

    # Wiring //

    try:
        result = wire_profile(
            profile_folder,
            arguments.brand,
            engine_root=engine_root,
            stock_profile_folder=stock_profile_folder_of(engine_root),
            home_folder=str(machine.home),
            platform=machine.platform,
            project_profile_folder=project_folder,
        )
    except (OSError, ValueError) as error:
        say(SCRIPT_NAME, f"the wiring failed, so the agent is not started: {error}")
        return FAILURE_EXIT_CODE
    for line in issue_lines(result):
        say(SCRIPT_NAME, line)
    facts = result.launch_facts
    if facts is None:
        say(SCRIPT_NAME, f"no loaded module hands launch facts for the brand {arguments.brand!r}, so there is no program to start")
        return FAILURE_EXIT_CODE

    # Start //

    wired_folder = str(result.wired_folder)
    variables = session_variables(profile_folder, project_folder, wired_folder, engine_root, arguments.brand)
    variables[facts.config_folder_variable] = wired_folder
    variables[LAUNCHED_WIRED_FOLDER_VARIABLE] = wired_folder
    envs, lines = env_variables(result.resolved.envs.values, variables)
    for line in lines:
        say(SCRIPT_NAME, line)
    try:
        exit_code = start_program(facts.program, [facts.program, *agent_arguments], session_environment(environ, {**envs, **variables}))
    except OSError as error:
        say(SCRIPT_NAME, f"cannot start {facts.program}: {error}")
        return FAILURE_EXIT_CODE
    return 0 if exit_code is None else exit_code


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())

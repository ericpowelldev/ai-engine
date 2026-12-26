"""launch.py: wire a profile for a brand and start that brand's agent on the wired folder. A launcher calls it.

The agent's environment holds the session's variables and the variable of the brand's configuration folder, and none of the profile's envs, which reach only the scripts that the engine runs. When the wiring fails, or no loaded module hands launch facts for the brand, the program that the launcher names starts with nothing wired, after one line that says why. So it does when the folder holds no profile, then without each variable that names a place in that folder. With `--wired-only`, none of these starts anything: one line says why, and the launch fails.

With `--desktop`, which implies `--wired-only`, the launch wires the profile and starts the brand's desktop app on the wired folder, with only the variable of the app set, on macOS and Windows. It takes no argument for the agent.

A project's profile in the folder the launch starts in (`.profile/profile.json`, never in a folder above) is laid over the launched profile when this machine knows it, and is otherwise named in one line with the call that adds it.

Usage: engine.py launch --profile <folder> --brand <brand> --program <program> -- [the agent's own arguments...]
       engine.py launch --profile <folder> --brand <brand> --wired-only -- [the agent's own arguments...]
       engine.py launch --profile <folder> --brand <brand> --desktop
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import platform
import re
import shlex
import shutil
import signal
import subprocess
import sys
from pathlib import Path
from typing import Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from baseline.features.wiring.wire_profile import WireProfileResult, wire_profile
from baseline.file_names import ENGINE_ROOT, PROFILE_FILE_NAME, PROJECT_PROFILE_FOLDER_NAME, WIRING_LOG_PATH, stock_profile_folder_of
from baseline.features.launching.desktop import DEFAULT_APP_LABEL, DesktopRefusal, start_platform_problem, start_words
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

# The line of a batch file that passes every argument to a program in its own folder.
PASSED_PROGRAM = re.compile(r'"%(?:~dp0|dp0%)\\?([^"%]+\.exe)"\s+%\*', re.IGNORECASE)
# The other lines that a package manager writes around it, none of which changes what the program gets.
WRAPPER_LINE = re.compile(r"@echo off|setlocal|endlocal|goto\s+[^\s&|<>]+|:[^&|<>]*|call :find_dp0|set dp0=%~dp0|exit /b|rem(?:\s.*)?", re.IGNORECASE)
SCRIPT_NAME = "launch"

# The wiring issues shown at a start; the rest are in the wiring's log.
SHOWN_ISSUES = 5

# The word of the entry script that adds a folder's profiles to the known profiles.
REGISTER_WORD = "register"

DESKTOP_QUIT_LINE = "{app} takes the folder only when it was quit completely before this start"

# HELPERS ---------------------------------------------------------------- #


def refuse(reason: str) -> int:
    """Say why nothing starts, and give the exit code of a failure."""
    say(SCRIPT_NAME, f"{reason}, so nothing starts")
    return FAILURE_EXIT_CODE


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
    parser.add_argument("--program", help="the program that starts the brand's agent with nothing wired, as the launch facts named it when the launcher was written; needed without --wired-only and --desktop")
    parser.add_argument("--wired-only", action="store_true", help="start nothing when the profile cannot be wired for the brand")
    parser.add_argument("--desktop", action="store_true", help="start the brand's desktop app on the wired folder; implies --wired-only")
    arguments = parser.parse_args(list(argv))
    arguments.wired_only = arguments.wired_only or arguments.desktop
    if not arguments.wired_only and not arguments.program:
        parser.error("the following arguments are required: --program")
    return arguments


def register_call(engine_root: str, folder: str) -> str:
    """Give the call that adds the profile of a folder to the known profiles, with the Python that runs the engine."""
    words = [sys.executable, entry_script_path(engine_root), REGISTER_WORD, folder]
    if os.name == "nt":
        return " ".join(f'"{word}"' for word in words) + " (in PowerShell, with `& ` before it)"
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


def passed_program(batch_text: str) -> str:
    """Give the program, by its path from the folder of the batch file, that a batch file passes its arguments to, or an empty text when the file does anything else too."""
    lines = [line.strip() for line in batch_text.splitlines()]
    others = [line for line in lines if line and not WRAPPER_LINE.fullmatch(line)]
    passed = PASSED_PROGRAM.fullmatch(others[0]) if len(others) == 1 else None
    return passed.group(1) if passed else ""


def program_to_start(program: str, environment: Mapping[str, str]) -> str:
    """Find a program on the environment's own path. For a batch file that does nothing but pass its arguments to a program beside it, as a package manager writes one, give that program, since a batch file reads `&`, `%`, `^`, and a line break in an argument as its own."""
    found = shutil.which(program, path=environment.get("PATH")) or program
    if not found.lower().endswith((".cmd", ".bat")):
        return found
    try:
        passed = passed_program(Path(found).read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return found
    behind = os.path.join(os.path.dirname(found), passed)
    return os.path.normpath(behind) if passed and os.path.isfile(behind) else found


def start_and_wait(program: str, arguments: List[str], environment: Mapping[str, str]) -> int:
    """Start the program, found on the environment's own path, as a child on the same console and give its exit code. An interrupt reaches the child, and this process ignores it while it waits."""
    found = program_to_start(program, environment)
    previous = signal.signal(signal.SIGINT, signal.SIG_IGN)
    try:
        return subprocess.run([found, *arguments[1:]], env=dict(environment)).returncode
    finally:
        signal.signal(signal.SIGINT, previous)


def starter_for(platform_name: str) -> StartProgram:
    """Pick how a platform starts the agent: Windows has no exec that replaces a process and keeps its console, so there the launch waits for the agent."""
    return start_and_wait if platform_name == WINDOWS else start_with_exec


def start_without_waiting(program: str, arguments: List[str], environment: Mapping[str, str]) -> int:
    """Start the program, found on the environment's own path, and leave it running."""
    found = program_to_start(program, environment)
    subprocess.Popen([found, *arguments[1:]], env=dict(environment))
    return 0


def desktop_starter_for(platform_name: str) -> StartProgram:
    """Pick how a platform starts a desktop app: on Windows the launch does not wait for the app, and elsewhere the program that opens it replaces this process."""
    return start_without_waiting if platform_name == WINDOWS else start_with_exec


def exit_code_of_agent(start_program: StartProgram, program: str, agent_arguments: Sequence[str], environment: Mapping[str, str]) -> int:
    """Start the agent, and give its exit code when the start waited for it, or 1 with a line when it cannot be started."""
    try:
        exit_code = start_program(program, [program, *agent_arguments], environment)
    except OSError as error:
        say(SCRIPT_NAME, f"cannot start {program}: {error}")
        return FAILURE_EXIT_CODE
    return 0 if exit_code is None else exit_code


# CORE - WIRING ---------------------------------------------------------------- #


def wire_or_say(arguments: argparse.Namespace, profile_folder: str, project_folder: Optional[str], engine_root: str, machine: Machine, environ: Mapping[str, str]) -> Optional[WireProfileResult]:
    """Wire the profile for the brand and say its issues. Gives None when the wiring raised and, with `--wired-only`, when it hands no launch facts or the profile cannot be read, each after a line that says so."""
    unwired_outcome = "nothing starts" if arguments.wired_only else f"{arguments.program} starts with nothing wired"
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
    except Exception as error:  # a fault of a wiring is said, and ends the launch only when it must be wired
        say(SCRIPT_NAME, f"the wiring failed, so {unwired_outcome}: {type(error).__name__}: {error}")
        return None
    for line in issue_lines(result):
        say(SCRIPT_NAME, line)
    if result.launch_facts is None:
        say(SCRIPT_NAME, f"no loaded module hands launch facts for the brand {arguments.brand!r}, so {unwired_outcome}")
        return None if arguments.wired_only else result
    if arguments.wired_only and not is_inside(str(result.wired_folder), profile_folder):
        refuse(f"the profile in {profile_folder} cannot be read")
        return None
    return result


# CORE - DESKTOP START ---------------------------------------------------------------- #


def exit_code_of_desktop(start_program: StartProgram, result: WireProfileResult, brand: str, platform_name: str, environ: Mapping[str, str]) -> int:
    """Start the brand's desktop app on the wired folder, after a line that says when the app takes the folder, or give 1 with a line when its facts do not allow it."""
    desktop = result.launch_facts.desktop
    try:
        words = start_words(desktop, brand, result.wired_folder, platform_name)
    except DesktopRefusal as refusal:
        return refuse(str(refusal))
    say(SCRIPT_NAME, DESKTOP_QUIT_LINE.format(app=desktop.app_label or DEFAULT_APP_LABEL))
    environment = session_environment(environ, {desktop.variable: str(result.wired_folder)})
    return exit_code_of_agent(start_program, words[0], words[1:], environment)


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(
    argv: Optional[Sequence[str]] = None,
    environ: Optional[Mapping[str, str]] = None,
    cwd: Optional[str] = None,
    engine_root: Optional[str] = None,
    machine: Optional[Machine] = None,
    start_program: Optional[StartProgram] = None,
) -> int:
    """Wire the profile, set the session's variables, and start the agent, in place of this process where the platform allows, or start the brand's desktop app. Gives 1 when nothing can be started, and the agent's exit code when the launch waited for it."""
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
    start_program = start_program or (desktop_starter_for if arguments.desktop else starter_for)(machine.platform)
    if arguments.desktop:
        problem = "the desktop app takes no argument for the agent" if agent_arguments else start_platform_problem(machine.platform)
        if problem:
            return refuse(problem)

    if not os.path.isfile(os.path.join(profile_folder, PROFILE_FILE_NAME)):
        if arguments.wired_only:
            return refuse(f"{profile_folder} has no {PROFILE_FILE_NAME}")
        say(SCRIPT_NAME, f"{profile_folder} has no {PROFILE_FILE_NAME}, so {arguments.program} starts with no profile")
        return exit_code_of_agent(start_program, arguments.program, agent_arguments, environment_without(environ, profile_folder))
    project_folder, lines = project_profile_of(cwd or os.getcwd(), profile_folder, engine_root)
    for line in lines:
        say(SCRIPT_NAME, line)

    # Wiring //

    result = wire_or_say(arguments, profile_folder, project_folder, engine_root, machine, environ)
    if arguments.wired_only and result is None:
        return FAILURE_EXIT_CODE

    # Start //

    if arguments.desktop:
        return exit_code_of_desktop(start_program, result, arguments.brand, machine.platform, environ)

    program = result.launch_facts.program if result is not None and result.launch_facts is not None else arguments.program
    environment = agent_environment(environ, result, profile_folder, project_folder, engine_root, arguments.brand)
    return exit_code_of_agent(start_program, program, agent_arguments, environment)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())

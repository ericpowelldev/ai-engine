"""Run the checks of one event for one action of a session: tell which apply to the action, run their scripts side by side, each within the time limit, and give their outcomes."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Tuple

from lib.patterns.file_patterns import relative_path
from lib.runs.bash_check import COMMAND_VARIABLE, FILE_VARIABLE, FINDING_CODE, WHEN_VARIABLE
from lib.sessions.values import SESSION_ID_VARIABLE

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Action:
    """The facts of the action at hand: the file it writes and the command it runs (each empty when it has none), the project's folder, and the session's identifier."""

    file: str = ""
    command: str = ""
    project_folder: str = ""
    session_id: str = ""


@dataclass(frozen=True)
class Outcome:
    """What one run of a check gave: `pass`, `finding` with the message for the agent, or `failed` with one line that says why the check gave no answer."""

    kind: str
    message: str = ""


# CONSTANTS ---------------------------------------------------------------- #

# The variables of a check with what each holds: the one source of the section of the module's document of checks.
VARIABLES = (
    (WHEN_VARIABLE, "The value of `when` that the check runs at."),
    (FILE_VARIABLE, "The path of the file that the action writes, or empty when the value of `when` has no file."),
    (COMMAND_VARIABLE, "The command that the action runs, or empty when the value of `when` has no command."),
    (SESSION_ID_VARIABLE, "The identifier of the session, or empty when the agent gives none."),
)

CHECK_FIELDS = ("name", "when", "on_finding", "script", "patterns")
# How long the output of a stopped script is waited for: a process that left the script's group can hold it open.
DRAIN_SECONDS = 1
OUTCOME_FAILED = "failed"
OUTCOME_FINDING = "finding"
OUTCOME_PASS = "pass"

# HELPERS ---------------------------------------------------------------- #


def _message_of(stdout: str, stderr: str) -> str:
    """Join what a script printed on standard error and on standard output."""
    return "\n".join(part.strip() for part in (stderr, stdout) if part.strip())


def _stop_group(process: "subprocess.Popen[str]") -> None:
    """Kill every process of the script's own process group, or only the script where the system has no process groups."""
    if hasattr(os, "killpg"):
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except OSError:
            process.kill()
    else:
        process.kill()


def script_command(script: str) -> List[str]:
    """Give the command that runs a check's script, which is a Python file: the Python that runs the engine, on the script."""
    return [sys.executable, script]


# CORE - DECLARATION ---------------------------------------------------------------- #


def read_declaration(path: Path) -> dict:
    """Read the declaration of the checks of one event, raising ValueError when it lacks the time limit or a field of a check, and OSError when it cannot be read."""
    declaration = json.loads(Path(path).read_text(encoding="utf-8"))
    checks = declaration.get("checks") if isinstance(declaration, dict) else None
    whole = isinstance(checks, list) and checks and all(isinstance(check, dict) and all(field in check for field in CHECK_FIELDS) for check in checks)
    if not whole or "timeout_seconds" not in declaration:
        raise ValueError(f"{Path(path).name} is no declaration of checks")
    return declaration


# CORE - RUN ---------------------------------------------------------------- #


def applies(check: dict, action: Action) -> bool:
    """Tell whether a check runs for this action: always when it names no file patterns, else when a pattern matches the path of the file it writes."""
    patterns = check["patterns"]
    if not patterns:
        return True
    if not action.file:
        return False
    path = relative_path(action.file, action.project_folder)
    flags = re.IGNORECASE if sys.platform == "darwin" else 0
    return any(re.match(pattern, path, flags) for pattern in patterns)


def check_environment(check: dict, action: Action, environment: Mapping[str, str]) -> Dict[str, str]:
    """Build the environment of a check's script: the given environment, then the variables of the check, which win over a variable of the same name."""
    built = dict(environment)
    built.update(
        {
            WHEN_VARIABLE: str(check["when"]),
            FILE_VARIABLE: action.file,
            COMMAND_VARIABLE: action.command,
            SESSION_ID_VARIABLE: action.session_id,
        }
    )
    return built


def run_script(check: dict, environment: Mapping[str, str], timeout_seconds: float) -> Tuple[Optional[int], str]:
    """Run a check's script within its time limit, giving its exit code and message, or None and a line when it did not finish. A script that is no file never runs, since Python exits with the code of a finding for it. The script runs in a session of its own, so the time limit stops every process that it started."""
    if not Path(check["script"]).is_file():
        return None, f"check {check['name']} could not run: script {check['script']} is not a file"
    try:
        process = subprocess.Popen(
            script_command(check["script"]),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            errors="replace",
            env=dict(environment),
            stdin=subprocess.DEVNULL,
            start_new_session=True,
        )
    except OSError as error:
        return None, f"check {check['name']} could not run: {error}"
    try:
        stdout, stderr = process.communicate(timeout=timeout_seconds)
    except subprocess.TimeoutExpired:
        _stop_group(process)
        try:
            process.communicate(timeout=DRAIN_SECONDS)
        except subprocess.TimeoutExpired:
            pass
        return None, f"check {check['name']} ran over its time limit and was stopped"
    return process.returncode, _message_of(stdout, stderr)


def outcome_for(check: dict, action: Action, environment: Mapping[str, str], timeout_seconds: float) -> Outcome:
    """Run one check for one action and give its outcome: a pass on exit 0, a finding on exit 2, and a failure for anything else, an error of the runner included."""
    try:
        code, message = run_script(check, check_environment(check, action, environment), timeout_seconds)
    except Exception as error:  # one check's failure never hides another's finding
        return Outcome(OUTCOME_FAILED, f"check {check['name']} could not run: {type(error).__name__}: {error}")
    if code is None:
        return Outcome(OUTCOME_FAILED, message)
    if code == 0:
        return Outcome(OUTCOME_PASS)
    if code == FINDING_CODE:
        return Outcome(OUTCOME_FINDING, message or f"check {check['name']} found a problem")
    return Outcome(OUTCOME_FAILED, f"check {check['name']} failed with code {code}")


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def run_checks(declaration: dict, action: Action, environment: Mapping[str, str]) -> List[Tuple[dict, Outcome]]:
    """Run side by side the checks of a declaration that apply to the action, and give each with its outcome, in the order declared."""
    checks = [check for check in declaration["checks"] if applies(check, action)]
    if not checks:
        return []
    with ThreadPoolExecutor(max_workers=len(checks)) as pool:
        outcomes = pool.map(lambda check: outcome_for(check, action, environment, declaration["timeout_seconds"]), checks)
        return list(zip(checks, outcomes))

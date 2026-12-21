"""Run one check for one action of a session: read its declaration, tell whether it applies to the action, run its script within its time limit, and give the outcome."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Tuple

from lib.patterns.file_patterns import relative_path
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

COMMAND_VARIABLE = "ENGINE_CHECK_COMMAND"
FILE_VARIABLE = "ENGINE_CHECK_FILE"
WHEN_VARIABLE = "ENGINE_CHECK_WHEN"

# The variables of a check with what each holds: the one source of the section of the module's document of forms.
VARIABLES = (
    (WHEN_VARIABLE, "The value of `when` that the check runs at."),
    (FILE_VARIABLE, "The path of the file that the action writes, or empty when the value of `when` has no file."),
    (COMMAND_VARIABLE, "The command that the action runs, or empty when the value of `when` has no command."),
    (SESSION_ID_VARIABLE, "The identifier of the session, or empty when the agent gives none."),
)
ENVIRONMENT_NOTE = "Every other variable of the session's environment reaches the script as it is."
VARIABLES_HEADING = "Variables of a check"

DECLARATION_FIELDS = ("name", "when","on_finding", "script", "patterns", "timeout_seconds")
FINDING_CODE = 2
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
    """Read the declaration of a check, raising ValueError when it is no object with every field, and OSError when it cannot be read."""
    declaration = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(declaration, dict):
        raise ValueError(f"{Path(path).name} holds no object")
    missing = [field for field in DECLARATION_FIELDS if field not in declaration]
    if missing:
        raise ValueError(f"{Path(path).name} lacks {', '.join(missing)}")
    return declaration


# CORE - RUN ---------------------------------------------------------------- #


def applies(declaration: dict, action: Action) -> bool:
    """Tell whether the check runs for this action: always when it names no file patterns, else when a pattern matches the path of the file it writes."""
    patterns = declaration.get("patterns") or []
    if not patterns:
        return True
    if not action.file:
        return False
    path = relative_path(action.file, action.project_folder)
    flags = re.IGNORECASE if sys.platform == "darwin" else 0
    return any(re.match(pattern, path, flags) for pattern in patterns)


def check_environment(declaration: dict, action: Action, environment: Mapping[str, str]) -> Dict[str, str]:
    """Build the environment of a check's script: the given environment, then the variables of the check, which win over a variable of the same name."""
    built = dict(environment)
    built.update(
        {
            WHEN_VARIABLE: str(declaration["when"]),
            FILE_VARIABLE: action.file,
            COMMAND_VARIABLE: action.command,
            SESSION_ID_VARIABLE: action.session_id,
        }
    )
    return built


def run_script(declaration: dict, environment: Mapping[str, str]) -> Tuple[Optional[int], str]:
    """Run the check's script within its time limit, giving its exit code and message, or None and a line when it did not finish. A script that is no file never runs, since Python exits with the code of a finding for it. The script runs in a session of its own, so the time limit stops every process that it started."""
    if not Path(declaration["script"]).is_file():
        return None, f"check {declaration['name']} could not run: script {declaration['script']} is not a file"
    try:
        process = subprocess.Popen(
            script_command(declaration["script"]),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=dict(environment),
            stdin=subprocess.DEVNULL,
            start_new_session=True,
        )
    except OSError as error:
        return None, f"check {declaration['name']} could not run: {error}"
    try:
        stdout, stderr = process.communicate(timeout=declaration["timeout_seconds"])
    except subprocess.TimeoutExpired:
        _stop_group(process)
        process.communicate()
        return None, f"check {declaration['name']} ran over its time limit and was stopped"
    return process.returncode, _message_of(stdout, stderr)


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def outcome_for(declaration: dict, action: Action, environment: Mapping[str, str]) -> Outcome:
    """Run the check for one action and give its outcome: a pass when it does not apply or its script exits 0, a finding on exit 2, and a failure for anything else."""
    if not applies(declaration, action):
        return Outcome(OUTCOME_PASS)
    code, message = run_script(declaration, check_environment(declaration, action, environment))
    if code is None:
        return Outcome(OUTCOME_FAILED, message)
    if code == 0:
        return Outcome(OUTCOME_PASS)
    if code == FINDING_CODE:
        return Outcome(OUTCOME_FINDING, message or f"check {declaration['name']} found a problem")
    return Outcome(OUTCOME_FAILED, f"check {declaration['name']} failed with code {code}")

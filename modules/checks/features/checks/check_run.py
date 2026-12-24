"""Run the checks of one event for one action of a session: tell which apply to the action, gather the facts that these need, run their scripts within the time limit, the corrections before all others, and give their outcomes with the pauses settled and the messages held to their limit."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass, fields, replace
from functools import lru_cache, partial
from pathlib import Path
from typing import IO, Callable, Dict, Iterator, List, Mapping, Optional, Sequence, Tuple, Union

from lib.patterns.file_patterns import relative_path
from lib.runs.bash_check import COMMAND_VARIABLE, FILE_VARIABLE, FINDING_CODE, WHEN_VARIABLE
from lib.sessions.values import SESSION_ID_VARIABLE

from .action import Action
from .corrections import run_correction
from .facts import NEEDS_FIELD, gather_facts, input_of
from .messages import shown_message
from .outcomes import ON_FINDING_CORRECTS, OUTCOME_FAILED, OUTCOME_FINDING, OUTCOME_PASS, Outcome
from .pauses import settle_pauses
from .session_files import checks_folder

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class RunSettings:
    """What the runner needs besides the checks: the time limit of one script, the characters of one message (0 for no limit), the folder of all sessions, and the path of the transcript reader, which is empty when no check needs one or none is handed."""

    timeout_seconds: int
    message_limit: int
    sessions_folder: str
    transcript_reader: str = ""


# CONSTANTS ---------------------------------------------------------------- #

# The variables of a check with what each holds: the one source of the section of the module's document of checks.
VARIABLES = (
    (WHEN_VARIABLE, "The value of `when` that the check runs at."),
    (FILE_VARIABLE, "The path of the file that the action writes, or empty when the value of `when` has no file."),
    (COMMAND_VARIABLE, "The command that the action runs, or empty when the value of `when` has no command."),
    (SESSION_ID_VARIABLE, "The identifier of the session, or empty when the agent gives none."),
)

CHECK_FIELDS = ("name", "when", "on_finding", "script", "patterns", NEEDS_FIELD)
# The settings that every declaration states beside its checks.
SETTING_FIELDS = tuple(setting.name for setting in fields(RunSettings))
# How long the output of a stopped script is waited for: a process that left the script's group can hold it open.
DRAIN_SECONDS = 1

# HELPERS ---------------------------------------------------------------- #


def _message_of(stdout: str, stderr: str) -> str:
    """Join what a script printed on standard error and on standard output."""
    return "\n".join(part.strip() for part in (stderr, stdout) if part.strip())


@contextmanager
def _standard_input(content: Optional[bytes]) -> Iterator[Union[int, IO[bytes]]]:
    """Give what a script reads as its standard input: nothing, or a temporary file with the content, which never blocks when a script leaves it unread, as a pipe can."""
    if content is None:
        yield subprocess.DEVNULL
        return
    with tempfile.TemporaryFile() as stream:
        stream.write(content)
        stream.seek(0)
        yield stream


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


def _corrects(check: dict) -> bool:
    """Tell whether a check corrects the written file."""
    return check["on_finding"] == ON_FINDING_CORRECTS


# CORE - DECLARATION ---------------------------------------------------------------- #


def read_declaration(path: Path) -> dict:
    """Read the declaration of the checks of one event, raising ValueError when it lacks a setting or a field of a check, and OSError when it cannot be read."""
    declaration = json.loads(Path(path).read_text(encoding="utf-8"))
    checks = declaration.get("checks") if isinstance(declaration, dict) else None
    whole = isinstance(checks, list) and checks and all(isinstance(check, dict) and all(field in check for field in CHECK_FIELDS) for check in checks)
    if not whole or not all(name in declaration for name in SETTING_FIELDS):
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


def run_script(check: dict, environment: Mapping[str, str], timeout_seconds: float, content: Optional[bytes]) -> Tuple[Optional[int], str]:
    """Run a check's script within its time limit, with the content on its standard input, giving its exit code and message, or None and a line when it did not finish. A script that is no file never runs, since Python exits with the code of a finding for it. The script runs in a session of its own, so the time limit stops every process that it started."""
    if not Path(check["script"]).is_file():
        return None, f"check {check['name']} could not run: script {check['script']} is not a file"
    try:
        with _standard_input(content) as stdin:
            process = subprocess.Popen(
                script_command(check["script"]),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                errors="replace",
                env=dict(environment),
                stdin=stdin,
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


def script_outcome(check: dict, action: Action, environment: Mapping[str, str], timeout_seconds: float, content: Optional[bytes]) -> Outcome:
    """Run the script of one check for one action and give its outcome: a pass on exit 0, a finding on exit 2, and a failure for anything else, an error of the runner included."""
    try:
        code, message = run_script(check, check_environment(check, action, environment), timeout_seconds, content)
    except Exception as error:  # one check's failure never hides another's finding
        return Outcome(OUTCOME_FAILED, f"check {check['name']} could not run: {type(error).__name__}: {error}")
    if code is None:
        return Outcome(OUTCOME_FAILED, message)
    if code == 0:
        return Outcome(OUTCOME_PASS)
    if code == FINDING_CODE:
        return Outcome(OUTCOME_FINDING, message or f"check {check['name']} {'corrected the file' if _corrects(check) else 'found a problem'}")
    return Outcome(OUTCOME_FAILED, f"check {check['name']} failed with code {code}")


def ordered_outcomes(checks: Sequence[dict], run: Callable[[dict], Outcome]) -> List[Outcome]:
    """Run the checks that correct one after another in their order, so that no two change a file at once, then all others side by side, and give the outcomes in the order of the checks."""
    outcomes = {place: run(check) for place, check in enumerate(checks) if _corrects(check)}
    others = [place for place in range(len(checks)) if place not in outcomes]
    if others:
        with ThreadPoolExecutor(max_workers=len(others)) as pool:
            outcomes.update(zip(others, pool.map(lambda place: run(checks[place]), others)))
    return [outcomes[place] for place in range(len(checks))]


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def run_checks(declaration: dict, action: Action, environment: Mapping[str, str]) -> List[Tuple[dict, Outcome]]:
    """Run the checks of a declaration that apply to the action, and give each with its outcome, in the order declared: a pause that the session has a record of passes, and a message over its limit is given by its start."""
    checks = [check for check in declaration["checks"] if applies(check, action)]
    if not checks:
        return []
    facts = gather_facts(checks, action.fact_sources)

    def run(check: dict) -> Outcome:
        """Run one check, a correction with its file kept safe."""
        run_its_script = partial(script_outcome, check, action, environment, declaration["timeout_seconds"], input_of(check, facts))
        return run_correction(check["name"], action.file, run_its_script) if _corrects(check) else run_its_script()

    # The folder is made at most once, and only for a check that has something to keep there.
    folder_of_checks = lru_cache(maxsize=None)(partial(checks_folder, declaration["sessions_folder"], action.session_id))
    results = settle_pauses(list(zip(checks, ordered_outcomes(checks, run))), action, facts, folder_of_checks)
    limit = declaration["message_limit"]
    return [(check, replace(outcome, message=shown_message(outcome.message, limit, check["name"], action.worker_id, folder_of_checks))) for check, outcome in results]

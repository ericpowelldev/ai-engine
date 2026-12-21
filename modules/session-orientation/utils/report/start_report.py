"""The orientation report of a session: its header, the issues of the last wiring from the wiring's log, then each part of the parts file, a script part run in the folder the session started in. Making the report writes nothing."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Mapping, Optional

from baseline.file_names import WIRING_LOG_FILE_NAME
from baseline.launching.variables import BRAND_VARIABLE, WIRED_FOLDER_VARIABLE
from baseline.scripts.script_session import ScriptSessionError, script_module_key
from baseline.wired_folder.log import WiringLog, read_log
from baseline.wired_folder.places import Places, PlacesError, read_places
from lib.files.python_file import load_python_file
from lib.forms.orientation_report_part import is_script_part, script_part_words
from lib.sessions.values import SESSION_ID_VARIABLE, is_valid_session_id

parts_file = load_python_file(Path(__file__).resolve().parent / "parts_file.py", once=True)
PartsFileError = parts_file.PartsFileError
parts_file_path = parts_file.parts_file_path
read_parts = parts_file.read_parts
report_text = load_python_file(Path(__file__).resolve().parent / "report_text.py", once=True)
PART_NAME_ISSUES = report_text.PART_NAME_ISSUES
issues_part_text = report_text.issues_part_text
render_report = report_text.render_report

# TYPES ---------------------------------------------------------------- #


class ReportError(Exception):
    """The report cannot be made, with the reason as its message."""


@dataclass(frozen=True)
class SessionStart:
    """What the report of one session needs: the session's wired folder, the folder the session started in, the session's identifier when one is known."""

    wired_folder: Path
    start_folder: str
    session_id: Optional[str]


# CONSTANTS ---------------------------------------------------------------- #

# The longest that the script of one part may run.
SCRIPT_PART_TIMEOUT_SECONDS = 10

# The longest that all script parts together may run. It stays under the time limit that a brand's wiring gives the command that prints the report, so the report is never cut off.
REPORT_BUDGET_SECONDS = 45

# HELPERS ---------------------------------------------------------------- #


def _places_of(wired_folder: Path) -> Places:
    """Read the places file of the wired folder, raising ReportError when it is unusable."""
    try:
        return read_places(wired_folder)
    except PlacesError as error:
        raise ReportError(str(error)) from error


def _logged_issues(issues: List[object]) -> List[Dict[str, str]]:
    """Keep the logged issues that have a text source and a text message."""
    return [issue for issue in issues if isinstance(issue, dict) and isinstance(issue.get("source"), str) and isinstance(issue.get("message"), str)]


def _part_failure(reason: str) -> str:
    """Give the text that stands in for a part whose script gave nothing usable."""
    return f"(this part could not be made: {reason})"


def script_environment(environ: Mapping[str, str], wired_folder: Path, brand: str, session_id: Optional[str]) -> Dict[str, str]:
    """Give the environment of a part's script: the one given, with the session's wired folder, brand, and identifier set, and an identifier that is not valid left out."""
    environment = dict(environ)
    environment[WIRED_FOLDER_VARIABLE] = str(wired_folder)
    environment[BRAND_VARIABLE] = brand
    if session_id is not None and is_valid_session_id(session_id):
        environment[SESSION_ID_VARIABLE] = session_id
    else:
        environment.pop(SESSION_ID_VARIABLE, None)
    return environment


# CORE - ISSUES ---------------------------------------------------------------- #


def wiring_log_of(wired_folder: Path) -> WiringLog:
    """Read the wiring's log of the wired folder, raising ReportError when it has none that names a brand."""
    log = read_log(wired_folder / WIRING_LOG_FILE_NAME)
    if log is None or not log.brand:
        raise ReportError(f"{wired_folder} has no usable {WIRING_LOG_FILE_NAME}, so it was never wired")
    return log


# CORE - PARTS ---------------------------------------------------------------- #


def run_script_part(engine_root: str, wired_folder: Path, part: dict, start_folder: str, environment: Mapping[str, str], timeout_seconds: float = SCRIPT_PART_TIMEOUT_SECONDS) -> str:
    """Run a script part of the wired folder through the engine's entry script, in the folder the session started in, and give its output, or a line that says why it gave none."""
    words = script_part_words(engine_root, wired_folder, part)
    working_folder = start_folder if os.path.isdir(start_folder) else None
    try:
        done = subprocess.run(
            words,
            cwd=working_folder,
            env=dict(environment),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
        )
    except subprocess.TimeoutExpired:
        return _part_failure(f"its script ran over {timeout_seconds:g} seconds")
    except OSError as error:
        return _part_failure(f"its script did not start: {error}")
    if done.returncode != 0:
        detail = next((text for text in done.stderr.splitlines() if text.strip()), "")
        return _part_failure(f"its script exited with code {done.returncode}" + (f": {detail.strip()}" if detail else ""))
    return done.stdout


def part_texts(parts: List[dict], places: Places, start: SessionStart, environment: Mapping[str, str], clock: Callable[[], float] = time.monotonic) -> List[Dict[str, str]]:
    """Give each part as a name and a text, a script part by running its script. Each script gets the time left of the report's budget, measured by the clock, up to its own limit, and none once the budget is spent."""
    texts = []
    started = clock()
    for part in parts:
        if not is_script_part(part):
            text = part["text"]
        else:
            time_left = REPORT_BUDGET_SECONDS - (clock() - started)
            if time_left <= 0:
                text = _part_failure("the report ran out of time")
            else:
                text = run_script_part(places.engine_root, start.wired_folder, part, start.start_folder, environment, min(SCRIPT_PART_TIMEOUT_SECONDS, time_left))
        texts.append({"name": part["name"], "text": text})
    return texts


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def start_report(start: SessionStart, environ: Mapping[str, str]) -> str:
    """Give the orientation report of a session: the header that names the folder the session started in, the part `issues` from the wiring's log, then the parts of the parts file, as the wiring chose and cut them. Raises ReportError when the wired folder cannot give a report."""
    log = wiring_log_of(start.wired_folder)
    places = _places_of(start.wired_folder)
    try:
        report_parts = read_parts(start.wired_folder / parts_file_path(script_module_key(environ)))
    except (PartsFileError, ScriptSessionError) as error:
        raise ReportError(str(error)) from error
    environment = script_environment(environ, start.wired_folder, log.brand, start.session_id)
    parts = [{"name": PART_NAME_ISSUES, "text": issues_part_text(_logged_issues(log.issues))}] + part_texts(report_parts.parts, places, start, environment)
    return render_report(parts, report_parts.shown_parts, report_parts.part_chars, WIRING_LOG_FILE_NAME, start.start_folder)

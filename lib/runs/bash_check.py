"""bash_check.py: run a bash script as the script of a check.

A check's `scripts/check.py` calls `main` with the path of its bash script. The script reads CHECK_FILE, CHECK_COMMAND, CHECK_SESSION, CHECK_DIR (the working folder of the process), one CHECK_FOLDER_<NAME> for each variable FOLDER_<NAME>, and CHECK_RANGE and CHECK_TIMEOUT, which are empty unless the caller of `run_bash_script` gives them. It exits 2 with a message on standard error for a finding, and 0 for a pass. Any other exit code is a failure of the script, which blocks nothing.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, Mapping, Optional, Tuple

from lib.sessions.values import SESSION_ID_VARIABLE

# CONSTANTS ---------------------------------------------------------------- #

# The variables of a check's script, in which the runner of a check gives the facts of the action.
COMMAND_VARIABLE = "ENGINE_CHECK_COMMAND"
FILE_VARIABLE = "ENGINE_CHECK_FILE"
WHEN_VARIABLE = "ENGINE_CHECK_WHEN"

# The exit code of a check's script that found a problem.
FINDING_CODE = 2
FAILURE_CODE = 1

BASH_PREFIX = "CHECK_"
FOLDER_PREFIX = "FOLDER_"

# HELPERS ---------------------------------------------------------------- #


def clean_path(path: str) -> str:
    """Give a path with forward slashes and no repeated or trailing slash, and an empty text as it is."""
    return re.sub("/+", "/", path.replace("\\", "/")).rstrip("/")


def find_bash() -> Optional[str]:
    """Give Git for Windows' bash on Windows, where the bash on the PATH can be that of WSL, else the bash on the PATH, or None."""
    git = shutil.which("git") if sys.platform == "win32" else None
    if git:
        for root in (Path(git).parents[1], Path(git).parents[2]):
            if (root / "bin" / "bash.exe").is_file():
                return str(root / "bin" / "bash.exe")
    return shutil.which("bash")


def bash_variables(environ: Mapping[str, str], folder: str) -> Dict[str, str]:
    """Build the CHECK_ variables of a bash script from the variables of a check and the working folder."""
    variables = {
        "CHECK_COMMAND": environ.get(COMMAND_VARIABLE, ""),
        "CHECK_DIR": clean_path(folder),
        "CHECK_FILE": clean_path(environ.get(FILE_VARIABLE, "")),
        "CHECK_RANGE": "",
        "CHECK_SESSION": environ.get(SESSION_ID_VARIABLE, ""),
        "CHECK_TIMEOUT": "",
    }
    for name, value in environ.items():
        if name.startswith(FOLDER_PREFIX):
            variables[BASH_PREFIX + name] = value
    return variables


# CORE - RUN ---------------------------------------------------------------- #


def run_bash_script(script, environ: Mapping[str, str], overrides: Optional[Mapping[str, str]] = None) -> Tuple[int, str]:
    """Run a bash script of a check and give its exit code and message. A script that cannot run, or that bash cannot read, gives the failure code."""
    bash = find_bash()
    if bash is None or not Path(script).is_file():
        return FAILURE_CODE, f"The check script {script} could not run: it or bash is missing."
    script_path = Path(script).as_posix()
    env = {name: value for name, value in environ.items() if not name.startswith(BASH_PREFIX)}
    env.update(bash_variables(environ, os.getcwd()))
    env.update(overrides or {})
    try:
        result = subprocess.run([bash, script_path], env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    except (OSError, ValueError) as error:
        return FAILURE_CODE, f"The check script {script} could not run: {error}"
    code = result.returncode
    message = result.stderr.decode("utf-8", errors="replace").strip()
    # Bash exits with the code of a finding for a syntax error, and names the script first in its message.
    if code < 0 or (code == FINDING_CODE and message.startswith(script_path + ":")):
        code = FAILURE_CODE
    return code, message


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(script, environ: Optional[Mapping[str, str]] = None) -> int:
    """Run a bash script of a check, pass on its message on standard error, and give its exit code."""
    code, message = run_bash_script(script, os.environ if environ is None else environ)
    if message:
        sys.stderr.buffer.write((message + "\n").encode("utf-8"))
    return code

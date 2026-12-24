"""The profile scripts that the versions of PowerShell on this machine run at their start, as each version names its own."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from typing import List, Mapping, Optional, Tuple

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class PowerShellProfile:
    """One version of PowerShell: its program, its profile script, and whether its execution policy lets that script run."""

    program: str
    file: str
    runs_scripts: bool


# CONSTANTS ---------------------------------------------------------------- #

POWERSHELL_PROGRAMS = ("pwsh", "powershell")
PROFILE_QUERY = '[Console]::OutputEncoding = [Text.Encoding]::UTF8; $PROFILE.CurrentUserAllHosts; "$(Get-ExecutionPolicy)"'
QUERY_TIMEOUT_SECONDS = 30

# The execution policies under which an unsigned script of the person's own does not run
REFUSING_POLICIES = ("AllSigned", "Restricted")

# One version of PowerShell cannot load the modules of another, whose folders this variable passes on.
MODULE_PATH_VARIABLE = "PSMODULEPATH"

# HELPERS ---------------------------------------------------------------- #


def read_answer(program: str, answer: bytes) -> Optional[PowerShellProfile]:
    """Read what a PowerShell answered to the query, or None when it is not a file and a policy."""
    lines = [line.strip() for line in answer.decode("utf-8-sig", "replace").splitlines() if line.strip()]
    if len(lines) != 2:
        return None
    return PowerShellProfile(program, lines[0], lines[1] not in REFUSING_POLICIES)


def _ask(program: str, found: str, environ: Mapping[str, str]) -> Optional[PowerShellProfile]:
    """Ask one PowerShell for its profile script and its policy, or give None when it does not answer."""
    environment = {name: value for name, value in environ.items() if name.upper() != MODULE_PATH_VARIABLE}
    try:
        answer = subprocess.run([found, "-NoProfile", "-NonInteractive", "-Command", PROFILE_QUERY], env=environment, stdin=subprocess.DEVNULL, capture_output=True, timeout=QUERY_TIMEOUT_SECONDS)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return read_answer(program, answer.stdout) if answer.returncode == 0 else None


# CORE - POWERSHELL PROFILES ---------------------------------------------------------------- #


def find_powershell_profiles(environ: Mapping[str, str]) -> Tuple[List[PowerShellProfile], List[str]]:
    """Give the profile script of each version of PowerShell on the path that answers, and the programs on the path that do not."""
    programs = [(program, shutil.which(program, path=environ.get("PATH", ""))) for program in POWERSHELL_PROGRAMS]
    answers = [(program, _ask(program, found, environ)) for program, found in programs if found]
    return [answer for _program, answer in answers if answer is not None], [program for program, answer in answers if answer is None]

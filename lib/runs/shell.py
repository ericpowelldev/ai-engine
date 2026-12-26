"""Running a command through a POSIX shell, on Windows too, where the one of Git is used."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Optional

from lib.runs.process_tree import run_within

# CORE - SHELL ---------------------------------------------------------------- #


def find_bash() -> Optional[str]:
    """Give Git for Windows' bash on Windows, where the bash on the PATH can be that of WSL, else the bash on the PATH, or None."""
    git = shutil.which("git") if sys.platform == "win32" else None
    if git:
        for root in list(Path(git).parents)[1:3]:
            if (root / "bin" / "bash.exe").is_file():
                return str(root / "bin" / "bash.exe")
    return shutil.which("bash")


def run_shell_within(command: str, timeout_seconds: float, **options: Any) -> subprocess.CompletedProcess:
    """Run a command as `run_within` does, through a POSIX shell: on Windows Git's bash where it is found, since `cmd.exe` does not read the quotes of the command, else the system's shell."""
    bash = find_bash() if sys.platform == "win32" else None
    if bash:
        return run_within([bash, "-c", command], timeout_seconds, **options)
    return run_within(command, timeout_seconds, shell=True, **options)

"""The texts of a launcher on each platform: a small script that calls the engine's entry script to launch one profile for one brand."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Dict, List

from baseline.launching.path_entry import WINDOWS
from baseline.launching.startup_file import escape_double_quoted

# CONSTANTS ---------------------------------------------------------------- #

# The words of the call that a launcher makes, before the arguments it was started with.
LAUNCH_CALL = ("{engine}/baseline/scripts/run.sh", "launch", "--profile", "{profile}", "--brand", "{brand}", "--")

CMD_SUFFIX = ".cmd"
WRITTEN_NOTE = "Written by the engine when it wires this profile, and written again at every wiring."
BASH_NOT_FOUND = "Git for Windows' bash.exe was not found. Install Git for Windows, then start again."

# Finds Git for Windows' bash.exe in its usual install folders, then beside the git on the path. A bash on the path alone is never used, since it can belong to another system.
FIND_GIT_BASH = r"""set "BASH_EXE="
for %%G in ("%ProgramFiles%\Git" "%ProgramFiles(x86)%\Git" "%LocalAppData%\Programs\Git") do (
  if not defined BASH_EXE if exist "%%~G\bin\bash.exe" set "BASH_EXE=%%~G\bin\bash.exe"
)
if not defined BASH_EXE for /f "delims=" %%G in ('where git 2^>nul') do (
  if not defined BASH_EXE if exist "%%~dpG..\bin\bash.exe" set "BASH_EXE=%%~dpG..\bin\bash.exe"
  if not defined BASH_EXE if exist "%%~dpG..\..\bin\bash.exe" set "BASH_EXE=%%~dpG..\..\bin\bash.exe"
)"""

# HELPERS ---------------------------------------------------------------- #


def launch_words(engine_root: Path, profile_folder: Path, brand: str) -> List[str]:
    """List the words of the launch call for one profile and brand."""
    values = {"brand": brand, "engine": str(engine_root), "profile": str(profile_folder)}
    return [word.format(**values) for word in LAUNCH_CALL]


def _bash_words(words: List[str]) -> str:
    """Write each word as a double-quoted shell word."""
    return " ".join('"%s"' % escape_double_quoted(word) for word in words)


def _cmd_words(words: List[str]) -> str:
    """Write each word as a double-quoted batch word, with each percent sign doubled."""
    return " ".join('"%s"' % word.replace("%", "%%") for word in words)


# CORE - LAUNCHER TEXTS ---------------------------------------------------------------- #


def bash_text(words: List[str]) -> str:
    """Build a launcher as a bash script with LF line endings."""
    return '#!/usr/bin/env bash\n# %s\nexec bash %s "$@"\n' % (WRITTEN_NOTE, _bash_words(words))


def cmd_text(name: str, words: List[str]) -> str:
    """Build a launcher as a batch file with CRLF line endings that makes the same call with Git for Windows' bash."""
    lines = [
        "@echo off",
        "rem " + WRITTEN_NOTE,
        "setlocal",
        FIND_GIT_BASH,
        "if not defined BASH_EXE (",
        "  echo %s: %s 1>&2" % (name, BASH_NOT_FOUND),
        "  exit /b 1",
        ")",
        '"%%BASH_EXE%%" %s %%*' % _cmd_words(words),
        "exit /b %ERRORLEVEL%",
    ]
    return "\r\n".join("\n".join(lines).split("\n")) + "\r\n"


def launcher_texts(platform: str, name: str, engine_root: Path, profile_folder: Path, brand: str) -> Dict[str, str]:
    """Map each file of one launcher to its text: the bash script, and on Windows the batch file too."""
    words = launch_words(engine_root, profile_folder, brand)
    texts = {name: bash_text(words)}
    if platform == WINDOWS:
        texts[name + CMD_SUFFIX] = cmd_text(name, words)
    return texts

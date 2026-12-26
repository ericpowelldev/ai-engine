"""The texts of a launcher on each platform: a small script that starts the engine's entry script with Python to launch one profile for one brand."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import sys
from pathlib import Path
from typing import Dict, List

from baseline.features.launching.machine import WINDOWS
from baseline.features.launching.shell_lines import cmd_word, shell_word
from lib.runs.runs import entry_script_path

# CONSTANTS ---------------------------------------------------------------- #

# The words of the call that a launcher makes after the entry script's path, before the arguments it was started with.
LAUNCH_CALL = ("launch", "--profile", "{profile}", "--brand", "{brand}", "--program", "{program}", "--")

# The command that starts Python in the shell launcher, and in the batch file through the Python launcher of Windows.
SHELL_PYTHON_COMMAND = "python3"
WINDOWS_PYTHON_COMMAND = "py -3"

CMD_SUFFIX = ".cmd"
WRITTEN_NOTE = "Written by the engine when it wires this profile, and written again at every wiring."

# HELPERS ---------------------------------------------------------------- #


def launch_words(engine_root: Path, profile_folder: Path, brand: str, program: str) -> List[str]:
    """List the words of the launch call for one profile and brand: the entry script's path, then the words of `LAUNCH_CALL`."""
    values = {"brand": brand, "profile": str(profile_folder), "program": program}
    return [entry_script_path(engine_root), *(word.format(**values) for word in LAUNCH_CALL)]


# CORE - LAUNCHER TEXTS ---------------------------------------------------------------- #


def shell_text(words: List[str]) -> str:
    """Build a launcher as a POSIX shell script with LF line endings that starts the entry script with Python."""
    return '#!/bin/sh\n# %s\nexec %s %s "$@"\n' % (WRITTEN_NOTE, SHELL_PYTHON_COMMAND, " ".join(shell_word(word) for word in words))


def windows_shell_text(words: List[str], python: str) -> str:
    """Build the shell launcher of Windows, which starts the given Python by its path, and the one on the search path only when that file is gone."""
    lines = [
        "#!/bin/sh\n# " + WRITTEN_NOTE,
        "# The path comes first: a Python that starts through an app execution alias can lose the terminal.",
        "python=" + shell_word(python),
        '[ -x "$python" ] || python=' + SHELL_PYTHON_COMMAND,
        'exec "$python" %s "$@"' % " ".join(shell_word(word) for word in words),
    ]
    return "\n".join(lines) + "\n"


def cmd_text(words: List[str], python: str) -> str:
    """Build a launcher as a batch file with CRLF line endings that makes the same call with the given Python by its path, and with the Python launcher of Windows only when that file is gone."""
    call = " ".join(cmd_word(word) for word in words)
    lines = [
        "@echo off",
        "rem " + WRITTEN_NOTE,
        "if not exist %s goto search" % cmd_word(python),
        "%s %s %%*" % (cmd_word(python), call),
        "exit /b %ERRORLEVEL%",
        ":search",
        "%s %s %%*" % (WINDOWS_PYTHON_COMMAND, call),
        "exit /b %ERRORLEVEL%",
    ]
    # A batch file is read in the console's code page, so a path beyond ASCII needs the one of UTF-8.
    if not "".join(lines).isascii():
        lines.insert(1, "chcp 65001 >nul")
    return "\r\n".join(lines) + "\r\n"


def launcher_texts(platform: str, name: str, engine_root: Path, profile_folder: Path, brand: str, program: str) -> Dict[str, str]:
    """Map each file of one launcher to its text: the shell script, and on Windows the batch file too. The launch call names the program that the launch facts named when the launcher was written, so that the agent starts even when a later wiring fails."""
    words = launch_words(engine_root, profile_folder, brand, program)
    if platform == WINDOWS:
        return {name: windows_shell_text(words, sys.executable), name + CMD_SUFFIX: cmd_text(words, sys.executable)}
    return {name: shell_text(words)}

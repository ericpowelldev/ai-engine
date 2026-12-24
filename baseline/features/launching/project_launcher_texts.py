"""The texts of a project's launchers: a POSIX shell script and a batch file that bring a project's own engine to the version the project records and start it on a project's own profile. They hold only paths relative to their own folder."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import shlex
from typing import List

from baseline.features.launching.launcher_texts import SHELL_PYTHON_COMMAND, WINDOWS_PYTHON_COMMAND
from baseline.features.launching.shell_lines import cmd_word, shell_word
from lib.runs.runs import ENTRY_SCRIPT_FILE_NAME

# CONSTANTS ---------------------------------------------------------------- #

# The note by which the engine knows a launcher of its own, and so may write it again.
WRITTEN_NOTE = "Written by the engine's create-launchers, which writes it again each time it runs."

# The opening lines of a shell launcher.
SHELL_HEAD = "#!/bin/sh\n# %s" % WRITTEN_NOTE

# The Pythons that a launcher tries in order; the first that runs starts the engine.
SHELL_PYTHONS = (SHELL_PYTHON_COMMAND, "python")
WINDOWS_PYTHONS = (WINDOWS_PYTHON_COMMAND, "python", "python3")

WIRED_ONLY_FLAG = "--wired-only"
DESKTOP_FLAG = "--desktop"

# The words of the call that brings the engine to the version the project records. A launcher makes it as a process of its own before the launch, since it replaces the engine's files.
SYNC_WORDS = ("sync-engine", "--folder", ".")

MISSING_ENGINE_LINE = "{name}: {script} is missing. Get it with: git submodule update --init -- {engine}"
MISSING_PYTHON_LINE = "{name}: no Python runs on this machine. Install Python 3 and start this again."

# HELPERS ---------------------------------------------------------------- #


def _call_words(profile: str, brand: str, desktop: bool) -> List[str]:
    """List the words of the launch call that follow the entry script."""
    return ["launch", DESKTOP_FLAG if desktop else WIRED_ONLY_FLAG, "--profile", profile, "--brand", brand, "--"]


def _windows_path(path: str) -> str:
    """Write a relative path with the separator of Windows."""
    return path.replace("/", "\\")


# CORE - SHELL LAUNCHER ---------------------------------------------------------------- #


def shell_text(name: str, engine: str, profile: str, brand: str, desktop: bool) -> str:
    """Build a launcher as a POSIX shell script with LF line endings, from the engine's and the profile's paths relative to the launcher, with `/` between their parts."""
    script = f"{engine}/{ENTRY_SCRIPT_FILE_NAME}"
    missing_engine = MISSING_ENGINE_LINE.format(name=name, script=script, engine=shlex.quote(engine))
    call = " ".join(shell_word(word) for word in [script, *_call_words(profile, brand, desktop)])
    sync_call = " ".join(shell_word(word) for word in [script, *SYNC_WORDS])
    lines = [
        SHELL_HEAD,
        'CDPATH= cd -- "$(dirname -- "$0")" || exit 1',
        f"[ -f {shell_word(script)} ] || git submodule update --init -- {shell_word(engine)}",
        f"if [ ! -f {shell_word(script)} ]; then",
        f"    printf '%s\\n' {shell_word(missing_engine)} >&2",
        "    exit 1",
        "fi",
        f"for python in {' '.join(SHELL_PYTHONS)}; do",
        '    if "$python" -c "" >/dev/null 2>&1; then',
        f'        "$python" {sync_call}',
        f'        exec "$python" {call} "$@"',
        "    fi",
        "done",
        f"printf '%s\\n' {shell_word(MISSING_PYTHON_LINE.format(name=name))} >&2",
        "exit 1",
    ]
    return "\n".join(lines) + "\n"


# CORE - BATCH LAUNCHER ---------------------------------------------------------------- #


def cmd_text(name: str, engine: str, profile: str, brand: str, desktop: bool) -> str:
    """Build a launcher as a batch file with CRLF line endings, from the same paths as the shell script. It pauses on a failure when it was started by a double-click."""
    script = _windows_path(f"{engine}/{ENTRY_SCRIPT_FILE_NAME}")
    folder = _windows_path(engine)
    call = " ".join(cmd_word(word) for word in [script, *_call_words(_windows_path(profile), brand, desktop)])

    # A probe and the sync go through `call`, so that a Python that is itself a batch file returns here.
    probes = [f'call {python} -c "" >nul 2>&1 && set "engine_python={python}"' for python in WINDOWS_PYTHONS]
    probes = probes[:1] + ["if not defined engine_python " + probe for probe in probes[1:]]

    # `call` reads its line twice, so the script's path comes from a variable that only the second reading replaces.
    sync_call = " ".join(['"%%engine_script%%"', *(cmd_word(word) for word in SYNC_WORDS)])

    lines = [
        "@echo off",
        "rem " + WRITTEN_NOTE,
        "setlocal EnableExtensions DisableDelayedExpansion",
        'cd /d "%~dp0" || exit /b 1',
        f"if not exist {cmd_word(script)} git submodule update --init -- {cmd_word(engine)}",
        f"if not exist {cmd_word(script)} goto no_engine",
        'set "engine_python="',
        *probes,
        "if not defined engine_python goto no_python",
        "set " + cmd_word(f"engine_script={script}"),
        f"call %engine_python% {sync_call}",
        f"%engine_python% {call} %*",
        'set "engine_exit=%ERRORLEVEL%"',
        "goto finish",
        ":no_engine",
        "echo " + MISSING_ENGINE_LINE.format(name=name, script=cmd_word(script), engine=cmd_word(folder)),
        "goto failed",
        ":no_python",
        "echo " + MISSING_PYTHON_LINE.format(name=name),
        ":failed",
        'set "engine_exit=1"',
        ":finish",
        'if "%engine_exit%"=="0" exit /b 0',
        # A double-click starts a command line that ends in a space and a quote.
        "setlocal EnableDelayedExpansion",
        'set "engine_line=!CMDCMDLINE!"',
        'set "engine_line=!engine_line:"=Q!"',
        'if "!engine_line:~-2!"==" Q" pause',
        "exit /b %engine_exit%",
    ]
    text = "\r\n".join(lines) + "\r\n"

    # A batch file is read in the console's code page, so a path beyond ASCII needs the one of UTF-8.
    if any(ord(character) > 127 for character in text):
        text = text.replace("cd /d ", "chcp 65001 >nul\r\ncd /d ", 1)
    return text

"""The desktop app of a brand of agent: the line that points it at one wired folder, for the architect to add by hand, and the words that start it on one wired folder. The word `setup` makes the change of the line itself."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from baseline.features.launching.launch_facts import DesktopFacts
from baseline.features.launching.machine import MAC, WINDOWS
from baseline.features.launching.shell_lines import export_line, powershell_literal

# TYPES ---------------------------------------------------------------- #


class DesktopRefusal(Exception):
    """A reason that the desktop-app line cannot be given, or that the app cannot be started."""


# CONSTANTS ---------------------------------------------------------------- #

DEFAULT_APP_LABEL = "the desktop app"
POSIX_DESKTOP_INTRO = "Add this line to the startup file of your shell, in place of any earlier line that sets {variable}, then quit {app} completely and open it again:"
WINDOWS_DESKTOP_INTRO = "Run this line in PowerShell, then quit {app} completely and open it again:"

# The platforms on which the engine starts a desktop app, and the program of macOS that opens one.
START_PLATFORMS = (MAC, WINDOWS)
MAC_OPEN_PROGRAM = "open"

# HELPERS ---------------------------------------------------------------- #


def start_platform_problem(platform: str) -> Optional[str]:
    """Name the problem of a platform on which the engine starts no desktop app, or None on one where it does."""
    if platform in START_PLATFORMS:
        return None
    return f"a desktop app is started only on macOS and Windows, and this machine is {platform}"


def app_of(desktop: Optional[DesktopFacts], platform: str) -> str:
    """Give the desktop app of a platform, or "" when the facts name no variable or no app for it."""
    if desktop is None or not desktop.variable:
        return ""
    return {MAC: desktop.mac_app, WINDOWS: desktop.windows_program}.get(platform, "")


# CORE - DESKTOP START ---------------------------------------------------------------- #


def start_words(desktop: Optional[DesktopFacts], brand: str, wired_folder: Path, platform: str) -> List[str]:
    """Give the words that start the brand's desktop app on a wired folder, the program first, or refuse when the platform or a fact is missing. macOS passes the variable to the app; on Windows the caller sets it in the program's environment."""
    problem = start_platform_problem(platform)
    if problem:
        raise DesktopRefusal(problem)
    if desktop is None or not desktop.variable:
        raise DesktopRefusal(f"the launch facts of the brand {brand!r} name no variable for its desktop app")
    app = app_of(desktop, platform)
    if not app:
        raise DesktopRefusal(f"the launch facts of the brand {brand!r} name no desktop app for this platform")
    if platform == MAC:
        return [MAC_OPEN_PROGRAM, "-a", app, "--env", f"{desktop.variable}={wired_folder}"]
    return [app]


# CORE - DESKTOP LINES ---------------------------------------------------------------- #


def desktop_lines(desktop: DesktopFacts, brand: str, wired_folder: Path, platform: str) -> List[str]:
    """Give the intro line and the line that points the brand's desktop app at a wired folder on this platform, or refuse when the brand names no variable for it."""
    if not desktop.variable:
        raise DesktopRefusal(f"the launch facts of the brand {brand!r} name no variable for its desktop app, so it has no line to give")
    app = desktop.app_label or DEFAULT_APP_LABEL
    if platform == WINDOWS:
        setting = f"[Environment]::SetEnvironmentVariable({powershell_literal(desktop.variable)}, {powershell_literal(str(wired_folder))}, 'User')"
        return [WINDOWS_DESKTOP_INTRO.format(app=app), setting]
    return [POSIX_DESKTOP_INTRO.format(variable=desktop.variable, app=app), export_line(desktop.variable, str(wired_folder))]

"""The desktop-app setting: the line that points the desktop app of a brand of agent at one wired folder, for the architect to add by hand. The word `setup` makes this change itself."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List

from baseline.features.launching.launch_facts import DesktopFacts
from baseline.features.launching.machine import WINDOWS
from baseline.features.launching.shell_lines import export_line, powershell_literal

# TYPES ---------------------------------------------------------------- #


class DesktopRefusal(Exception):
    """A reason that the desktop-app line cannot be given."""


# CONSTANTS ---------------------------------------------------------------- #

DEFAULT_APP_LABEL = "the desktop app"
POSIX_DESKTOP_INTRO = "Add this line to the startup file of your shell, in place of any earlier line that sets {variable}, then quit {app} completely and open it again:"
WINDOWS_DESKTOP_INTRO = "Run this line in PowerShell, then quit {app} completely and open it again:"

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

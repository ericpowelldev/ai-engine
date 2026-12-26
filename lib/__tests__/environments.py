"""The variables that a program needs from the system to start at all, for a test that builds an environment from nothing."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from typing import Dict

# CONSTANTS ---------------------------------------------------------------- #

# The variable without which Windows starts no batch file and no Python of the minimum version.
WINDOWS_SYSTEM_VARIABLE = "SYSTEMROOT"

# CORE - ENVIRONMENTS ---------------------------------------------------------------- #


def system_variables() -> Dict[str, str]:
    """Give the variables that Windows needs to start a program, for a test to lay under its own, and none on another system."""
    return {WINDOWS_SYSTEM_VARIABLE: os.environ[WINDOWS_SYSTEM_VARIABLE]} if os.name == "nt" else {}

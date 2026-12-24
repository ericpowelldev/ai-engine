"""Connectors file of launching: hands what launching Claude needs, the program, the variable that names its configuration folder, and the setting and the start of its desktop app."""

# IMPORTS ---------------------------------------------------------------- #

from baseline.features.launching.launch_facts import (
    CONFIG_FOLDER_VARIABLE_KEY,
    DESKTOP_APP_LABEL_KEY,
    DESKTOP_KEY,
    DESKTOP_MAC_APP_KEY,
    DESKTOP_VARIABLE_KEY,
    DESKTOP_WINDOWS_PROGRAM_KEY,
    LAUNCH_FACTS_HANDOFF,
    PROGRAM_KEY,
)

# CONSTANTS ---------------------------------------------------------------- #

PROGRAM = "claude"
CONFIG_FOLDER_VARIABLE = "CLAUDE_CONFIG_DIR"
DESKTOP_APP_LABEL = "Claude's desktop app"
DESKTOP_MAC_APP = "Claude"
DESKTOP_WINDOWS_PROGRAM = "claude-desktop"

# HELPERS ---------------------------------------------------------------- #


def launch_facts() -> dict:
    """Give the launch facts of Claude in their handed form. The desktop app reads the same variable as the program."""
    return {
        PROGRAM_KEY: PROGRAM,
        CONFIG_FOLDER_VARIABLE_KEY: CONFIG_FOLDER_VARIABLE,
        DESKTOP_KEY: {
            DESKTOP_VARIABLE_KEY: CONFIG_FOLDER_VARIABLE,
            DESKTOP_APP_LABEL_KEY: DESKTOP_APP_LABEL,
            DESKTOP_MAC_APP_KEY: DESKTOP_MAC_APP,
            DESKTOP_WINDOWS_PROGRAM_KEY: DESKTOP_WINDOWS_PROGRAM,
        },
    }


# CORE - LAUNCH FACTS HANDOFF ---------------------------------------------------------------- #


def hand_launch_facts(context) -> None:
    """Hand the launch facts of Claude."""
    context.handoffs.hand(LAUNCH_FACTS_HANDOFF, launch_facts())


HAND = [hand_launch_facts]

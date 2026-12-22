"""Connectors file of a test: hands a hook that starts a script of the feature."""

# IMPORTS ---------------------------------------------------------------- #

from lib.runs.runs import run_line

# CORE - HANDING ---------------------------------------------------------------- #


def hand_hook(context) -> None:
    """Hand the hook as a settings entry."""
    command = run_line(context.places.engine_root, context.writer.wired_folder, context.module_folder, "features/day/scripts/ring.py", ["--loud"])
    context.handoffs.hand("claude_settings", {"settings": {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": command}]}]}}})


HAND = [hand_hook]

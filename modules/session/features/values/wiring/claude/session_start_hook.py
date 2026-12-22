"""The one hook at the start of a session, which does the work of the features `values` and `orientation`: the script `session-start` gets the name of each of the two that is on. The feature `values` hands it, and the feature `orientation` hands it while `values` is off."""

# IMPORTS ---------------------------------------------------------------- #

from typing import List, Mapping, Sequence

from baseline.features.modules.declaration import FEATURES_KEY
from lib.runs.runs import event_run_line

# CONSTANTS ---------------------------------------------------------------- #

# The handoff that the settings file of Claude's wiring reads, in the form `{"settings": <object>}`.
SETTINGS_HANDOFF = "claude_settings"

SESSION_START_EVENT = "SessionStart"
EXPORT_TIMEOUT_SECONDS = 10
# The report runs every script part, so its time limit leaves room for all of them.
REPORT_TIMEOUT_SECONDS = 60

# This module's scripts, by their names in its `module.json`.
SESSION_START_SCRIPT = "session-start"

# The features whose work the hook does, in the order it does it.
VALUES_FEATURE = "values"
ORIENTATION_FEATURE = "orientation"

# HELPERS ---------------------------------------------------------------- #


def features_at_start(switches: Mapping[str, bool]) -> List[str]:
    """List the features that are on among those whose work the hook does."""
    return [feature for feature in (VALUES_FEATURE, ORIENTATION_FEATURE) if switches.get(feature)]


def session_start_hook(engine_root: str, wired_folder: str, module_folder: str, features: Sequence[str]) -> dict:
    """Build the hook entry of the event at a session's start, for every way a session starts, that runs the script `session-start` for the features."""
    command = event_run_line(engine_root, wired_folder, module_folder, SESSION_START_SCRIPT, features)
    timeout = REPORT_TIMEOUT_SECONDS if ORIENTATION_FEATURE in features else EXPORT_TIMEOUT_SECONDS
    return {"hooks": [{"type": "command", "command": command, "timeout": timeout}]}


def session_start_settings(engine_root: str, wired_folder: str, module_folder: str, features: Sequence[str]) -> dict:
    """Build the settings entry of the hook at a session's start."""
    return {"hooks": {SESSION_START_EVENT: [session_start_hook(engine_root, wired_folder, module_folder, features)]}}


# CORE - HAND CONNECTORS ---------------------------------------------------------------- #


def hand_session_start(context) -> None:
    """Hand the settings entry of the hook, built from the session's places, the run's wired folder, the module's folder, and its features."""
    features = features_at_start(context.options[FEATURES_KEY])
    settings = session_start_settings(context.places.engine_root, str(context.writer.wired_folder), context.module_folder, features)
    context.handoffs.hand(SETTINGS_HANDOFF, {"settings": settings})


def hand_session_start_without_values(context) -> None:
    """Hand the hook when the feature `values`, which otherwise hands it, is off."""
    if not context.options[FEATURES_KEY].get(VALUES_FEATURE):
        hand_session_start(context)

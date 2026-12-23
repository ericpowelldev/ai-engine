"""The one hook at the start of a session, which does the work of the features `values`, `cleanup`, and `orientation`: the script `session-start` gets the name of each of them that is on. The first of them that is on hands it."""

# IMPORTS ---------------------------------------------------------------- #

from typing import List, Mapping, Optional, Sequence

from baseline.features.modules.declaration import FEATURES_KEY
from lib.runs.runs import event_run_line

from ....cleanup.cleanup_settings import unused_days_option

# CONSTANTS ---------------------------------------------------------------- #

# The handoff that the settings file of Claude's wiring reads, in the form `{"settings": <object>}`.
SETTINGS_HANDOFF = "claude_settings"

SESSION_START_EVENT = "SessionStart"
EXPORT_TIMEOUT_SECONDS = 10
# The report runs every script part, so its time limit leaves room for all of them.
REPORT_TIMEOUT_SECONDS = 60
# Added for the cleanup, which may look into hundreds of session folders.
CLEANUP_TIMEOUT_SECONDS = 30

# This module's scripts, by their names in its `module.json`.
SESSION_START_SCRIPT = "session-start"

# The features whose work the hook does, in the order it does it.
VALUES_FEATURE = "values"
CLEANUP_FEATURE = "cleanup"
ORIENTATION_FEATURE = "orientation"
FEATURES_IN_ORDER = (VALUES_FEATURE, CLEANUP_FEATURE, ORIENTATION_FEATURE)

# The start of the script's argument that gives the days of the cleanup.
UNUSED_DAYS_ARGUMENT = "--unused-days="

# HELPERS ---------------------------------------------------------------- #


def features_at_start(switches: Mapping[str, bool]) -> List[str]:
    """List the features that are on among those whose work the hook does."""
    return [feature for feature in FEATURES_IN_ORDER if switches.get(feature)]


def is_first_at_start(context, feature: str) -> bool:
    """Tell whether the feature is the first that is on among those whose work the hook does."""
    return features_at_start(context.options[FEATURES_KEY])[:1] == [feature]


def session_start_hook(engine_root: str, wired_folder: str, module_folder: str, features: Sequence[str], unused_days: Optional[int] = None) -> dict:
    """Build the hook entry of the event at a session's start, for every way a session starts, that runs the script `session-start` for the features, with the days of the cleanup when given."""
    arguments = list(features) if unused_days is None else [*features, f"{UNUSED_DAYS_ARGUMENT}{unused_days}"]
    command = event_run_line(engine_root, wired_folder, module_folder, SESSION_START_SCRIPT, arguments)
    timeout = REPORT_TIMEOUT_SECONDS if ORIENTATION_FEATURE in features else EXPORT_TIMEOUT_SECONDS
    if CLEANUP_FEATURE in features:
        timeout += CLEANUP_TIMEOUT_SECONDS
    return {"hooks": [{"type": "command", "command": command, "timeout": timeout}]}


def session_start_settings(engine_root: str, wired_folder: str, module_folder: str, features: Sequence[str], unused_days: Optional[int] = None) -> dict:
    """Build the settings entry of the hook at a session's start."""
    return {"hooks": {SESSION_START_EVENT: [session_start_hook(engine_root, wired_folder, module_folder, features, unused_days)]}}


# CORE - HAND CONNECTORS ---------------------------------------------------------------- #


def hand_session_start(context) -> None:
    """Hand the settings entry of the hook, built from the session's places, the run's wired folder, the module's folder, its features, and the days of the cleanup."""
    features = features_at_start(context.options[FEATURES_KEY])
    unused_days = unused_days_option(context) if CLEANUP_FEATURE in features else None
    settings = session_start_settings(context.places.engine_root, str(context.writer.wired_folder), context.module_folder, features, unused_days)
    context.handoffs.hand(SETTINGS_HANDOFF, {"settings": settings})


def hand_session_start_for_cleanup(context) -> None:
    """Hand the hook when `cleanup` is the first of the hook's features that is on."""
    if is_first_at_start(context, CLEANUP_FEATURE):
        hand_session_start(context)


def hand_session_start_for_orientation(context) -> None:
    """Hand the hook when `orientation` is the first of the hook's features that is on."""
    if is_first_at_start(context, ORIENTATION_FEATURE):
        hand_session_start(context)

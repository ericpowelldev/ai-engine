"""Hand connector: writes the declaration of each check that runs and hands, to Claude's settings file, the hook of the check's event that runs this module's script `check` on the declaration."""

# IMPORTS ---------------------------------------------------------------- #

from typing import List, Optional, Tuple

from baseline.content.entry import Entry, entry_source
from lib.options.number_checks import is_count
from lib.runs.runs import run_line

from ..shared import check_selection, declarations, moments
from . import moment_events

# CONSTANTS ---------------------------------------------------------------- #

# The handoff that the settings file of Claude's wiring reads, in the form `{"settings": <object>}`.
SETTINGS_HANDOFF = "claude_settings"

CHECKS_CONTENT_TYPE = "checks"
CHECK_SCRIPT = "check"
HOOK_TIMEOUT_MARGIN_SECONDS = 5
# The hook never fails the action when the entry script cannot start the check, which a check that cannot run never does either.
NEVER_FAIL_SUFFIX = " || true"

# HELPERS ---------------------------------------------------------------- #


def _source(context) -> str:
    """Name this module as the source of an issue about its options."""
    return f"module {context.module}"


def _each_of(context) -> dict:
    """Give the option `each` when it is an object, else an empty one, reporting a key that names no check or holds no true or false."""
    each = context.options.get("each")
    each = each if isinstance(each, dict) else {}
    names = [entry.name for entry in context.content.get(CHECKS_CONTENT_TYPE, ())]
    for key, problem in check_selection.problems_in_each(names, each):
        context.issues.add(_source(context), f"{key} in each of the options {problem}")
    return each


def _timeout_seconds(context) -> Optional[int]:
    """Give the time limit of a check from the options, or None after reporting one that is not a whole number above zero."""
    value = context.options.get("timeout_seconds")
    if is_count(value, 1):
        return value
    context.issues.add(_source(context), f"timeout_seconds must be a whole number above zero, not {value!r}, so no check is wired")
    return None


def _event_of(context, entry: Entry) -> Optional[Tuple[str, str]]:
    """Give the event and the matcher of a check's moment, or None after reporting a moment that is unknown, has no event of Claude, or has no file while the check names file patterns."""
    moment = entry.fields["when"]
    source = entry_source(entry.module, CHECKS_CONTENT_TYPE, entry.name)
    if not moments.is_moment(moment):
        context.issues.add(source, f"the moment {moment} is unknown, so the check is not wired")
        return None
    if entry.filetypes and not moments.has_file(moment):
        context.issues.add(source, f"filetypes are given for the moment {moment}, which has no file, so the check is not wired")
        return None
    found = moment_events.event_of(moment)
    if found is None:
        context.issues.add(source, f"the moment {moment} has no event of {context.brand}, so the check is not wired")
    return found


def hook_settings(event: str, matcher: str, command: str, timeout_seconds: int) -> dict:
    """Build the settings that hold the hook of one check: one command of the event, with the matcher when it has one."""
    hook = {"type": "command", "command": command, "timeout": timeout_seconds + HOOK_TIMEOUT_MARGIN_SECONDS}
    entry = {"matcher": matcher, "hooks": [hook]} if matcher else {"hooks": [hook]}
    return {"hooks": {event: [entry]}}


def check_command(engine_root: str, wired_folder: str, entry_name: str, declaration_file: str) -> str:
    """Build the command of a check's hook: this module's script `check` of the wired folder on the declaration, through the entry script, never failing the action."""
    return run_line(engine_root, wired_folder, entry_name, CHECK_SCRIPT, [declaration_file]) + NEVER_FAIL_SUFFIX


def _wire_check(context, entry: Entry, timeout_seconds: int) -> None:
    """Write the declaration of one check and hand its hook."""
    found = _event_of(context, entry)
    if found is None:
        return
    event, matcher = found
    path = declarations.declaration_path(entry.name)
    context.writer.write(path, declarations.declaration_text(entry.name, entry.fields, timeout_seconds))
    wired_folder = context.writer.wired_folder
    command = check_command(context.places.engine_root, str(wired_folder), context.module, str(wired_folder / path))
    context.handoffs.hand(SETTINGS_HANDOFF, {"settings": hook_settings(event, matcher, command, timeout_seconds)})


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def hand_check_hooks(context) -> None:
    """Write a declaration and hand a hook for each check that runs. A check is left out, with a wiring issue, when its moment cannot be wired."""
    each = _each_of(context)
    running: List[Entry] = [entry for entry in context.content.get(CHECKS_CONTENT_TYPE, ()) if check_selection.is_enabled(entry.name, entry.fields, each)]
    if not running:
        return
    timeout_seconds = _timeout_seconds(context)
    if timeout_seconds is None:
        return
    for entry in running:
        _wire_check(context, entry, timeout_seconds)

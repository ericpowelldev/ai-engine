"""Hand connector: for each event and matcher of the checks that run, writes the declaration of its checks and hands, to Claude's settings file, the one hook that runs this module's script `check` on that declaration."""

# IMPORTS ---------------------------------------------------------------- #

from typing import Any, Dict, List, Optional, Tuple

from baseline.features.content.entry import Entry, entry_source
from lib.options.number_checks import is_count
from lib.options.settings_file import OptionCheck, add_issue, read_options
from lib.runs.runs import event_run_line

from ..shared import declarations, when_values
from . import when_events

# CONSTANTS ---------------------------------------------------------------- #

# The handoff that the settings file of Claude's wiring reads, in the form `{"settings": <object>}`.
SETTINGS_HANDOFF = "claude_settings"

CHECKS_CONTENT_TYPE = "checks"
CHECK_SCRIPT = "check"
# Time on top of the checks' own limit, for the start of the engine and the stop of a slow script.
HOOK_TIMEOUT_MARGIN_SECONDS = 5

EACH_OPTION = "each"
TIMEOUT_OPTION = "timeout_seconds"

# The options of the module, each by its check.
OPTION_CHECKS = {
    EACH_OPTION: OptionCheck(lambda value: isinstance(value, dict) and all(isinstance(chosen, bool) for chosen in value.values()), "an object"),
    TIMEOUT_OPTION: OptionCheck(lambda value: is_count(value, 1), "a whole number above zero"),
}

# HELPERS ---------------------------------------------------------------- #


def is_enabled(name: str, fields: Dict[str, Any], each: Dict[str, Any]) -> bool:
    """Tell whether a check runs: `each` decides when it names the check with true or false, else the check's own `enabled`, where missing means enabled."""
    chosen = each.get(name)
    if isinstance(chosen, bool):
        return chosen
    return fields.get("enabled") is not False


def _running_checks(context, each: dict) -> List[Entry]:
    """Give the checks that run, in their order, and report each key of `each` that names no check."""
    entries = context.content.get(CHECKS_CONTENT_TYPE, ())
    known = {entry.name for entry in entries}
    for key in each:
        if key not in known:
            add_issue(context, f"{key} in each of the options names no check")
    return [entry for entry in entries if is_enabled(entry.name, entry.fields, each)]


def _event_of(context, entry: Entry) -> Optional[Tuple[str, str]]:
    """Give the event and the matcher of a check's `when`, or None after reporting a value that is unknown, has no event of Claude, or has no file while the check names file patterns."""
    when = entry.fields["when"]
    source = entry_source(context.issues.module_source(entry.module), CHECKS_CONTENT_TYPE, entry.name)
    if not when_values.is_when_value(when):
        context.issues.add(source, f"the value {when!r} of when is no time a check runs at, so the check is not wired")
        return None
    if entry.filetypes and not when_values.has_file(when):
        context.issues.add(source, f"filetypes are given for the value {when!r} of when, which has no file, so the check is not wired")
        return None
    found = when_events.event_of(when)
    if found is None:
        context.issues.add(source, f"the value {when!r} of when has no event of {context.brand}, so the check is not wired")
    return found


def _by_event(context, entries: List[Entry]) -> Dict[Tuple[str, str], List[Entry]]:
    """Group the checks that can be wired by their event and matcher, keeping their order."""
    groups: Dict[Tuple[str, str], List[Entry]] = {}
    for entry in entries:
        found = _event_of(context, entry)
        if found is not None:
            groups.setdefault(found, []).append(entry)
    return groups


def hook_settings(event: str, matcher: str, command: str, timeout_seconds: int) -> dict:
    """Build the settings that hold one hook of checks: one command of the event, with the matcher when it has one."""
    hook = {"type": "command", "command": command, "timeout": timeout_seconds + HOOK_TIMEOUT_MARGIN_SECONDS}
    entry = {"matcher": matcher, "hooks": [hook]} if matcher else {"hooks": [hook]}
    return {"hooks": {event: [entry]}}


def check_command(engine_root: str, wired_folder: str, module_folder: str, declaration_file: str) -> str:
    """Build the command of a hook of checks: this module's script `check` of the wired folder on the declaration, through the entry script."""
    return event_run_line(engine_root, wired_folder, module_folder, CHECK_SCRIPT, [declaration_file])


def _wire_hook(context, event: str, matcher: str, entries: List[Entry], timeout_seconds: int) -> None:
    """Write the declaration of the checks of one event and matcher and hand their hook."""
    path = declarations.declaration_path(entry.fields["when"] for entry in entries)
    context.writer.write(path, declarations.declaration_text([(entry.name, entry.fields) for entry in entries], timeout_seconds))
    wired_folder = context.writer.wired_folder
    command = check_command(context.places.engine_root, str(wired_folder), context.module_folder, str(wired_folder / path))
    context.handoffs.hand(SETTINGS_HANDOFF, {"settings": hook_settings(event, matcher, command, timeout_seconds)})


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def hand_check_hooks(context) -> None:
    """Write a declaration and hand one hook for each event and matcher that has a check to run. An option of the wrong form takes its default, with a wiring issue. A check is left out, with a wiring issue, when its `when` cannot be wired."""
    options = read_options(context, OPTION_CHECKS)
    groups = _by_event(context, _running_checks(context, options[EACH_OPTION]))
    for (event, matcher), entries in groups.items():
        _wire_hook(context, event, matcher, entries, options[TIMEOUT_OPTION])

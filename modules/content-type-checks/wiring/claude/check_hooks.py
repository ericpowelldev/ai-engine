"""Hand connector: writes the declaration of each check that runs and hands, to Claude's settings file, the hook of the check's event that runs this module's script `check` on the declaration."""

# IMPORTS ---------------------------------------------------------------- #

from typing import List, Optional, Tuple

from baseline.content.entry import Entry, entry_source
from lib.options.number_checks import is_count
from lib.options.settings_file import OptionCheck, check_options
from lib.runs.runs import run_line

from ..shared import check_selection, declarations, when_values
from . import when_events

# CONSTANTS ---------------------------------------------------------------- #

# The handoff that the settings file of Claude's wiring reads, in the form `{"settings": <object>}`.
SETTINGS_HANDOFF = "claude_settings"

CHECKS_CONTENT_TYPE = "checks"
CHECK_SCRIPT = "check"
HOOK_TIMEOUT_MARGIN_SECONDS = 5
# The hook never fails the action when the entry script cannot start the check, which a check that cannot run never does either.
NEVER_FAIL_SUFFIX = " || true"

EACH_OPTION = "each"
TIMEOUT_OPTION = "timeout_seconds"

# The options of the module, each by its check.
OPTION_CHECKS = {
    EACH_OPTION: OptionCheck(lambda value: isinstance(value, dict) and all(isinstance(chosen, bool) for chosen in value.values()), "an object"),
    TIMEOUT_OPTION: OptionCheck(lambda value: is_count(value, 1), "a whole number above zero"),
}

# HELPERS ---------------------------------------------------------------- #


def _source(context) -> str:
    """Name this module as the source of an issue about its options."""
    return context.issues.module_source(context.module_key)


def _checked_options(context) -> dict:
    """Check the options, report each of the wrong form, which takes its default, and give the values."""
    checked = check_options(context.options, OPTION_CHECKS, context.option_defaults)
    for problem in checked.problems:
        context.issues.add(_source(context), problem)
    return checked.values


def _each_of(context, each: dict) -> dict:
    """Report each key of `each` that names no check, and give `each`."""
    names = [entry.name for entry in context.content.get(CHECKS_CONTENT_TYPE, ())]
    for key, problem in check_selection.problems_in_each(names, each):
        context.issues.add(_source(context), f"{key} in each of the options {problem}")
    return each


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


def hook_settings(event: str, matcher: str, command: str, timeout_seconds: int) -> dict:
    """Build the settings that hold the hook of one check: one command of the event, with the matcher when it has one."""
    hook = {"type": "command", "command": command, "timeout": timeout_seconds + HOOK_TIMEOUT_MARGIN_SECONDS}
    entry = {"matcher": matcher, "hooks": [hook]} if matcher else {"hooks": [hook]}
    return {"hooks": {event: [entry]}}


def check_command(engine_root: str, wired_folder: str, module_folder: str, declaration_file: str) -> str:
    """Build the command of a check's hook: this module's script `check` of the wired folder on the declaration, through the entry script, never failing the action."""
    return run_line(engine_root, wired_folder, module_folder, CHECK_SCRIPT, [declaration_file]) + NEVER_FAIL_SUFFIX


def _wire_check(context, entry: Entry, timeout_seconds: int) -> None:
    """Write the declaration of one check and hand its hook."""
    found = _event_of(context, entry)
    if found is None:
        return
    event, matcher = found
    path = declarations.declaration_path(entry.name)
    context.writer.write(path, declarations.declaration_text(entry.name, entry.fields, timeout_seconds))
    wired_folder = context.writer.wired_folder
    command = check_command(context.places.engine_root, str(wired_folder), context.module_folder, str(wired_folder / path))
    context.handoffs.hand(SETTINGS_HANDOFF, {"settings": hook_settings(event, matcher, command, timeout_seconds)})


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def hand_check_hooks(context) -> None:
    """Write a declaration and hand a hook for each check that runs. An option of the wrong form takes its default, with a wiring issue. A check is left out, with a wiring issue, when its `when` cannot be wired."""
    options = _checked_options(context)
    each = _each_of(context, options[EACH_OPTION])
    running: List[Entry] = [entry for entry in context.content.get(CHECKS_CONTENT_TYPE, ()) if check_selection.is_enabled(entry.name, entry.fields, each)]
    timeout_seconds = options[TIMEOUT_OPTION]
    for entry in running:
        _wire_check(context, entry, timeout_seconds)

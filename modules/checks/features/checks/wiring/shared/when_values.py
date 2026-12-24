"""The values of `when` at which a check runs, the same names for every brand, and those at which file patterns, each result, and each fact have their meaning."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, List, Mapping

from lib.documents.routing import FILETYPES_KEY

from ...facts import NEEDS_FIELD, NEW_TEXT, OLD_TEXT, PROMPT
from ...outcomes import ON_FINDING_CORRECTS, ON_FINDING_PAUSES

# CONSTANTS ---------------------------------------------------------------- #

# Every value of `when`, in the order a session meets them.
WHEN_VALUES = ("session_start", "prompt", "before_write", "after_write", "before_shell", "after_shell", "session_end")
# The value of `when` whose action is the architect's message itself, so that no transcript is read for it.
PROMPT_WHEN_VALUE = "prompt"

# The values of `when` whose action writes a file, so that a check can name file patterns.
FILE_WHEN_VALUES = ("before_write", "after_write")

# The values of `when` for each result and each fact that does not have its meaning at all of them.
RESULT_WHEN_VALUES = {
    ON_FINDING_CORRECTS: ("after_write",),
    ON_FINDING_PAUSES: ("before_write", "before_shell"),
}
FACT_WHEN_VALUES = {
    NEW_TEXT: ("before_write",),
    OLD_TEXT: ("before_write",),
    PROMPT: ("prompt", "before_write", "after_write", "before_shell", "after_shell"),
}

# CORE - WHEN VALUES ---------------------------------------------------------------- #


def is_when_value(name: str) -> bool:
    """Tell whether a name is a value of `when`."""
    return name in WHEN_VALUES


def has_file(when: str) -> bool:
    """Tell whether the action of a value of `when` writes a file."""
    return when in FILE_WHEN_VALUES


def combination_problems(fields: Mapping[str, Any]) -> List[str]:
    """Give one problem for the result of a check, one for each fact that it needs, and one for its file patterns, that its value of `when` does not allow."""
    when, on_finding = fields["when"], fields["on_finding"]
    problems = []
    if when not in RESULT_WHEN_VALUES.get(on_finding, WHEN_VALUES):
        problems.append(f"a check cannot have the value {on_finding!r} of on_finding at the value {when!r} of when")
    refused = [name for name in fields.get(NEEDS_FIELD, ()) if when not in FACT_WHEN_VALUES[name]]
    problems += [f"the fact {name} is not given at the value {when!r} of when" for name in refused]
    if fields.get(FILETYPES_KEY) and not has_file(when):
        problems.append(f"filetypes are given for the value {when!r} of when, which has no file")
    return problems


def needs_transcript(fields: Mapping[str, Any]) -> bool:
    """Tell whether a check needs the architect's latest message from the session's transcript."""
    return PROMPT in fields.get(NEEDS_FIELD, ()) and fields["when"] != PROMPT_WHEN_VALUE

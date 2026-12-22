"""The pointers of content on demand and the files of loading on demand: the hand connector of the form `on_demand_pointers`, and the write connector of the line added to each prompt and of the guard file that the guard reads."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Dict, List, Tuple

from baseline.features.wiring.wiring_load import wiring_brands
from lib.forms.handed import is_text
from lib.forms.on_demand_pointers import ON_DEMAND_POINTERS, build_on_demand_pointers
from lib.forms.skill import TRIGGERED_BY_AGENT, TRIGGERED_BY_ANY
from lib.options.number_checks import is_count
from lib.options.settings_file import OptionCheck, add_issue, read_options
from lib.patterns.pattern_files import render_patterns

# CONSTANTS ---------------------------------------------------------------- #

# The files in this module's folder of the wired folder.
FEATURE = "on_demand"
GUARD_FILE_NAME = "guarded.json"
PROMPT_LINE_FILE_NAME = "prompt-line.txt"

FILE_POINTERS = "file_pointers"
GUARD = "guard"
LOADED_LOG = "loaded_log"
LOADED_LOG_KEEP_DAYS = "loaded_log_keep_days"
POINTER_LINE = "pointer_line"
PROMPT_LINE = "prompt_line"
PROMPT_LINE_TEXT = "prompt_line_text"

# The group of the module's options that holds those of loading on demand.
OPTION_GROUP = "on_demand"

TRUE_OR_FALSE = OptionCheck(lambda value: isinstance(value, bool), "true or false")
TEXT_WITH_SOMETHING = OptionCheck(is_text, "a text with something in it")

# The check of each option.
OPTION_CHECKS: Dict[str, OptionCheck] = {
    FILE_POINTERS: TRUE_OR_FALSE,
    GUARD: TRUE_OR_FALSE,
    LOADED_LOG: TRUE_OR_FALSE,
    LOADED_LOG_KEEP_DAYS: OptionCheck(lambda value: is_count(value, 1), "a whole number above zero"),
    POINTER_LINE: TEXT_WITH_SOMETHING,
    PROMPT_LINE: TRUE_OR_FALSE,
    PROMPT_LINE_TEXT: TEXT_WITH_SOMETHING,
}

# The skills that the agent may load by itself, the only ones a blocked write can ask it to load.
GUARDED_TRIGGERS = (TRIGGERED_BY_ANY, TRIGGERED_BY_AGENT)

# HELPERS ---------------------------------------------------------------- #


def guarded_skills(skills) -> List[Tuple[str, Tuple[str, ...]]]:
    """Give the name and the file patterns of each skill with file patterns that the agent may load by itself."""
    return [(skill.name, tuple(skill.filetypes)) for skill in skills if skill.filetypes and skill.triggered_by in GUARDED_TRIGGERS]


# CORE - OPTIONS IN EFFECT ---------------------------------------------------------------- #


def loading_options(context, reports: bool = False) -> Dict[str, Any]:
    """Give the options of loading on demand in effect. The guard needs the loaded log, so without it the guard is off. Only the connector that reports adds the issues, so that each is added once."""
    options = read_options(context, OPTION_CHECKS, reports, OPTION_GROUP)
    if options[GUARD] and not options[LOADED_LOG]:
        if reports:
            add_issue(context, f"the option {OPTION_GROUP}.{GUARD} needs the option {OPTION_GROUP}.{LOADED_LOG}, so the guard is off")
        options[GUARD] = False
    return options


# CORE - HAND CONNECTOR ---------------------------------------------------------------- #


def hand_pointers(context) -> None:
    """Hand the pointers of content on demand: whether the files that point to a skill are written, and their line. This connector reports the issues of the options."""
    options = loading_options(context, reports=True)
    context.handoffs.hand(ON_DEMAND_POINTERS, build_on_demand_pointers(options[FILE_POINTERS], options[POINTER_LINE]))


# CORE - WRITE CONNECTOR ---------------------------------------------------------------- #


def write_loading_files(context) -> None:
    """Write the line added to each prompt while it is on, and the guard file while the guard is on. The line is read by a script, never loaded as content, so it states no load."""
    options = loading_options(context)
    if options[PROMPT_LINE]:
        context.writer.write(context.places.wired_module_file(context.module_key, PROMPT_LINE_FILE_NAME), options[PROMPT_LINE_TEXT].strip() + "\n")
    if options[GUARD]:
        guarded = dict(guarded_skills(context.texts.skills.values()))
        if guarded and context.brand not in wiring_brands(context.module_folder, [FEATURE]):
            add_issue(context, f"the write guard has no wiring for the brand {context.brand}, so it blocks no write")
        context.writer.write(context.places.wired_module_file(context.module_key, GUARD_FILE_NAME), render_patterns(guarded))

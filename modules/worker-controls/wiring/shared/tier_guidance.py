"""Hand connector: hands the guidance on which tier of worker fits a task as a piece of the always-on text, with the purpose of each tier and of the explorer."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from lib.forms.always_on_text import ALWAYS_ON_TEXT, build_always_on_text
from lib.forms.worker_tiers import WORKER_TIERS
from lib.options.number_checks import is_whole_number
from lib.options.settings_file import OptionCheck, check_options

# CONSTANTS ---------------------------------------------------------------- #

# The purpose of each tier, by its name, as the guidance and each worker's description state it.
TIER_PURPOSES = {
    "xs": "lookups, searches across files, and inventories, where nothing is decided",
    "sm": "mechanical edits and scripts that a brief specifies in full",
    "md": "building specified steps, and research",
    "lg": "design, judgment, and reviews",
    "xl": "the hardest reasoning, where a mistake costs the most",
}

# The tier whose worker the explorer is, the smallest.
EXPLORER_TIER = WORKER_TIERS[0]
EXPLORER_PURPOSE = "searching and reading to answer a question, changing nothing"

GUIDANCE_HEADING = "## Worker tiers"
PLACE_OPTION = "place"

# The options of the guidance, each by its check.
OPTION_CHECKS = {PLACE_OPTION: OptionCheck(is_whole_number, "a whole number")}

# HELPERS ---------------------------------------------------------------- #


def tier_lines() -> str:
    """Write one line per tier, from the smallest to the largest, with its purpose."""
    return "\n".join(f"- `{tier}`: {TIER_PURPOSES[tier]}." for tier in WORKER_TIERS)


def guidance_text() -> str:
    """Write the guidance: the tiers and their purposes, the explorer, and the cost of a wrong tier."""
    return "\n\n".join(
        (
            GUIDANCE_HEADING,
            "Give each task to the worker of the tier that fits the reasoning it needs. The higher the tier, the more reasoning the task needs.",
            tier_lines(),
            f"The explorer is the `{EXPLORER_TIER}` worker with no tools that write, for {EXPLORER_PURPOSE}.",
            "A larger tier than the task needs spends tokens for nothing, and a smaller one costs a redo.",
        )
    )


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def hand_tier_guidance(context) -> None:
    """Hand the guidance as a piece of the always-on text at the option `place`. A place that is no whole number takes its default, with a wiring issue."""
    checked = check_options(context.options, OPTION_CHECKS, context.option_defaults)
    for problem in checked.problems:
        context.issues.add(context.issues.module_source(context.module_key), problem)
    context.handoffs.hand(ALWAYS_ON_TEXT, build_always_on_text(guidance_text(), checked.values[PLACE_OPTION]))

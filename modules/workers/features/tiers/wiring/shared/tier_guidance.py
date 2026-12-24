"""Hand connector: hands the guidance on which tier of worker fits a task and on how its brief is written as a piece of the always-on text, for a brand whose wiring defines the workers. It holds the purpose of each tier and of the explorer."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from baseline.features.wiring.wiring_load import wiring_brands
from lib.forms.always_on_text import ALWAYS_ON_TEXT, build_always_on_text
from lib.forms.worker_tiers import WORKER_TIERS
from lib.options.number_checks import is_whole_number
from lib.options.settings_file import OptionCheck, read_options

from ....limits.limit_rules import BRIEF_PARTS
from ....limits.limit_settings import BRIEF_LIMIT, LIMIT_GROUP
from .tier_parts import OPTION_GROUP

# CONSTANTS ---------------------------------------------------------------- #

# The purpose of each tier, by its name, as each worker's description states it.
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

# The options of the feature are grouped under its name.
FEATURE = OPTION_GROUP
GUIDANCE_HEADING = "## Worker tiers"
GUIDANCE_TEXT = (
    "Give each task to the worker of the smallest tier that can reason it through. "
    f"The tiers go from `{WORKER_TIERS[0]}` to `{WORKER_TIERS[-1]}`, and each worker's description says what it is for."
)
BRIEF_FORM_TEXT = f"Write a brief in six parts, each opening a line with its name and a colon: {', '.join(BRIEF_PARTS)}."
BRIEF_SIZE_TEXT = "Keep it under {limit} characters."
BRIEF_FILES_TEXT = "Under Files, name the exact lines you know, the project's instruction files that matter, and each path outside the project."
PLACE_OPTION = "place"

# The options of the guidance, each by its check.
OPTION_CHECKS = {PLACE_OPTION: OptionCheck(is_whole_number, "a whole number")}

# HELPERS ---------------------------------------------------------------- #


def brief_text(limit: int) -> str:
    """Write the paragraph on how a brief is written. A limit of 0 states no size."""
    size = [BRIEF_SIZE_TEXT.format(limit=limit)] if limit else []
    return " ".join([BRIEF_FORM_TEXT, *size, BRIEF_FILES_TEXT])


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def hand_tier_guidance(context) -> None:
    """Hand the guidance as a piece of the always-on text at the option `tiers.place`, when the brand has wiring for the tiers. A place that is no whole number takes its default, with a wiring issue."""
    if context.brand not in wiring_brands(context.module_folder, [FEATURE]):
        return
    place = read_options(context, OPTION_CHECKS, group=OPTION_GROUP)[PLACE_OPTION]
    text = "\n\n".join([GUIDANCE_HEADING, GUIDANCE_TEXT, brief_text(context.limits[LIMIT_GROUP][BRIEF_LIMIT])])
    context.handoffs.hand(ALWAYS_ON_TEXT, build_always_on_text(text, place))

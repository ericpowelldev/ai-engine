"""Content step of the skills for Claude: writes each `{{SKILL:<name>}}` in a text as the way to start that skill."""

# IMPORTS ---------------------------------------------------------------- #

from baseline.features.content.collect import Skill
from baseline.features.placeholders.placeholders import write_skill_names
from lib.forms.skill import TRIGGERED_BY_AGENT, TRIGGERED_BY_SKILLS

# CONSTANTS ---------------------------------------------------------------- #

SLASH_NAME = "/{name}"
# A skill hidden from the architect has no slash name to type, so its reference is its name alone.
LOADED_NAME = "the skill {name}"
HIDDEN_TRIGGERS = (TRIGGERED_BY_AGENT, TRIGGERED_BY_SKILLS)

# HELPERS ---------------------------------------------------------------- #


def reference_to(skill: Skill) -> str:
    """Give the text that a reference to a skill becomes."""
    return (LOADED_NAME if skill.triggered_by in HIDDEN_TRIGGERS else SLASH_NAME).format(name=skill.name)


# CORE - CONTENT STEP ---------------------------------------------------------------- #


def fill_skill_names(text: str, facts, _issues) -> str:
    """Write each reference to a skill in a text by who may start that skill."""
    return write_skill_names(text, facts, lambda name: reference_to(facts.skills[name]))

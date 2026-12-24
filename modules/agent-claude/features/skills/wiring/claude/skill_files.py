"""Write connector of the skills: each skill is a skill file of Claude whose frontmatter says who may start it, and while the pointers are on, a skill with file patterns also gets a rule file that points to it whenever Claude works on a matching file."""

# IMPORTS ---------------------------------------------------------------- #

import json
from typing import Dict, List, Optional

from baseline.features.content.collect import Skill
from baseline.features.content.entry import entry_source
from baseline.features.wired_folder.writer import PART_BODY, PART_DESCRIPTION, Load
from lib.forms.handed import handed_forms
from lib.forms.on_demand_pointers import ON_DEMAND_POINTERS, on_demand_pointers_problem
from lib.forms.skill import TRIGGERED_BY_AGENT, TRIGGERED_BY_ANY, TRIGGERED_BY_ARCHITECT, TRIGGERED_BY_SKILLS
from lib.options.settings_file import add_issue

# CONSTANTS ---------------------------------------------------------------- #

SKILL_PATH = "skills/{name}/SKILL.md"
RULE_PATH = "rules/{name}.md"
FRONTMATTER_FENCE = "---"

# The group of a skill's keys per brand that this wiring reads.
BRAND_KEYS_GROUP = "claude"

NAME_KEY = "name"
DESCRIPTION_KEY = "description"
INPUT_KEY = "argument-hint"
# The keys that say who may start a skill. `disable-model-invocation` closes it to the agent, and `user-invocable: false` hides it from the architect's commands.
TRIGGER_KEYS = {
    TRIGGERED_BY_ANY: {},
    TRIGGERED_BY_ARCHITECT: {"disable-model-invocation": True},
    TRIGGERED_BY_AGENT: {"user-invocable": False},
    TRIGGERED_BY_SKILLS: {"user-invocable": False},
}
OPENED_BY_SKILLS_NOTE = "Only another skill opens this one."

# The skills that the agent may load by itself, which a rule file can point to.
POINTED_TRIGGERS = (TRIGGERED_BY_ANY, TRIGGERED_BY_AGENT)
POINTER_NAME_MARKER = "{name}"

# The characters that no file pattern may hold.
UNSAFE_PATTERN_CHARACTERS = ("\t", "\n", "\r")

# HELPERS ---------------------------------------------------------------- #


def written_description(skill: Skill) -> str:
    """Give the description that Claude reads, which says so when only another skill opens the skill."""
    return f"{OPENED_BY_SKILLS_NOTE} {skill.description}" if skill.triggered_by == TRIGGERED_BY_SKILLS else skill.description


def brand_key_values(skill: Skill) -> Dict[str, object]:
    """Give the skill's keys for Claude in name order, each underscore of a key written as a hyphen, as `allowed_tools` becomes `allowed-tools`."""
    keys = skill.brand_keys.get(BRAND_KEYS_GROUP, {})
    return {key.replace("_", "-"): keys[key] for key in sorted(keys)}


def frontmatter_values(skill: Skill) -> Dict[str, object]:
    """Give the frontmatter of a skill in its order, a key for Claude replacing one of the same name."""
    values: Dict[str, object] = {NAME_KEY: skill.name, DESCRIPTION_KEY: written_description(skill)}
    if skill.input is not None:
        values[INPUT_KEY] = skill.input
    return {**values, **TRIGGER_KEYS[skill.triggered_by], **brand_key_values(skill)}


def skill_text(skill: Skill) -> str:
    """Build a skill's file: its frontmatter, each value in JSON's form, which is also valid frontmatter, then its body."""
    lines = [f"{key}: {json.dumps(value, ensure_ascii=False)}" for key, value in frontmatter_values(skill).items()]
    return "\n".join([FRONTMATTER_FENCE, *lines, FRONTMATTER_FENCE, "", skill.body.strip()]).rstrip() + "\n"


def skill_loads(skill: Skill) -> List[Load]:
    """Give the two measured loads of a skill, each counted to the module that brought it: its description and its body."""
    return [
        Load(skill.content_type, PART_DESCRIPTION, skill.module, text=written_description(skill), name=skill.name),
        Load(skill.content_type, PART_BODY, skill.module, text=skill.body.strip(), name=skill.name, kind=skill.kind, added_chars=skill.added_chars),
    ]


def has_unsafe_pattern(skill: Skill) -> bool:
    """Tell whether a file pattern of a skill holds a tab or a line break."""
    return any(character in pattern for pattern in skill.filetypes for character in UNSAFE_PATTERN_CHARACTERS)


def rule_text(skill: Skill, line: str) -> str:
    """Build the rule file that points to a skill: its file patterns, quoted, in the frontmatter, and the pointer line."""
    paths = [f"  - {json.dumps(pattern, ensure_ascii=False)}" for pattern in skill.filetypes]
    return "\n".join([FRONTMATTER_FENCE, "paths:", *paths, FRONTMATTER_FENCE, line]) + "\n"


def pointer_line_of(context) -> Optional[str]:
    """Give the pointer line from the last handed pointers in their form, or None when none are handed or they are off. Each handed value out of the form is an issue."""
    values, problems = handed_forms(context.handoffs, ON_DEMAND_POINTERS, on_demand_pointers_problem)
    for problem in problems:
        add_issue(context, f"{problem}, so it is not used")
    return values[-1]["line"] if values and values[-1]["enabled"] else None


# CORE - SKILL FILES ---------------------------------------------------------------- #


def write_skills(context) -> None:
    """Write each skill, and while the pointers are on, a rule file for each skill with file patterns that the agent may load by itself. A skill with an unsafe file pattern is an issue and is left out."""
    pointer_line = pointer_line_of(context)
    for skill in context.texts.skills.values():
        if has_unsafe_pattern(skill):
            context.issues.add(entry_source(context.issues.module_source(skill.module), skill.content_type, skill.name), "has a file pattern with a tab or a line break, so it is not written")
            continue
        context.writer.write(SKILL_PATH.format(name=skill.name), skill_text(skill), skill_loads(skill))
        if pointer_line is not None and skill.filetypes and skill.triggered_by in POINTED_TRIGGERS:
            line = pointer_line.replace(POINTER_NAME_MARKER, skill.name)
            load = Load(skill.content_type, PART_DESCRIPTION, skill.module, text=line, name=skill.name)
            context.writer.write(RULE_PATH.format(name=skill.name), rule_text(skill, line), load)

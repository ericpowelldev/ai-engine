"""The form of a skill file of Claude: its path in the wired folder and its frontmatter."""

# IMPORTS ---------------------------------------------------------------- #

import json
from typing import Dict

# CONSTANTS ---------------------------------------------------------------- #

SKILL_PATH = "skills/{name}/SKILL.md"

FRONTMATTER_FENCE = "---"

# HELPERS ---------------------------------------------------------------- #


def frontmatter_text(values: Dict[str, object]) -> str:
    """Write frontmatter with each value in JSON's form, which is also valid frontmatter."""
    lines = [f"{key}: {json.dumps(value, ensure_ascii=False)}" for key, value in values.items()]
    return "\n".join([FRONTMATTER_FENCE, *lines, FRONTMATTER_FENCE])

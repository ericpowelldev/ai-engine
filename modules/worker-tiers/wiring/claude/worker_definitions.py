"""Write connector: writes the definition file of the worker of each tier, and of the explorer, in the folder of Claude's agents, with the parts that each tier carries."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from typing import List

from ..shared.tier_guidance import EXPLORER_PURPOSE, EXPLORER_TIER, TIER_PURPOSES
from ..shared.tier_parts import tier_texts
from .tier_models import EFFORT_KEY, MODEL_KEY, tier_models

# CONSTANTS ---------------------------------------------------------------- #

WORKER_FILE = "agents/worker-{tier}.md"
WORKER_NAME = "worker-{tier}"
# The explorer replaces the one that Claude has built in, so it takes that one's name.
EXPLORER_FILE = "agents/explore.md"
EXPLORER_NAME = "Explore"

# The tools that start a worker, which no worker may use, and the tools that write, which the explorer may not use either.
WORKER_DISALLOWED_TOOLS = ("Agent",)
EXPLORER_DISALLOWED_TOOLS = ("Agent", "Edit", "NotebookEdit", "Write")

WORKER_DESCRIPTION = "A lean worker of the {tier} tier, for {purpose}. Give it one bounded task with all the context it needs, and it does that task and reports."
EXPLORER_DESCRIPTION = "A read-only explorer, for {purpose}. It reports what it found."
WORKER_LEAD = "You are a lean worker. Do the task of your brief and nothing else, then report."
EXPLORER_LEAD = "You are a read-only explorer. Search and read to answer the question of your brief, change nothing, then report."

# HELPERS ---------------------------------------------------------------- #


def definition_text(name: str, description: str, entry: dict, disallowed: tuple, body: List[str]) -> str:
    """Render a worker's definition: its frontmatter, the effort left out when empty, then its lead and its parts."""
    lines = ["---", f"name: {name}", f"description: {json.dumps(description)}", f"model: {entry[MODEL_KEY]}"]
    if entry[EFFORT_KEY]:
        lines.append(f"{EFFORT_KEY}: {entry[EFFORT_KEY]}")
    lines += [f"disallowedTools: {', '.join(disallowed)}", "---", ""]
    return "\n".join(lines) + "\n" + "\n\n".join(body) + "\n"


def worker_text(tier: str, entry: dict, texts: List[str]) -> str:
    """Render the definition of the worker of a tier."""
    description = WORKER_DESCRIPTION.format(tier=tier, purpose=TIER_PURPOSES[tier])
    return definition_text(WORKER_NAME.format(tier=tier), description, entry, WORKER_DISALLOWED_TOOLS, [WORKER_LEAD, *texts])


def explorer_text(entry: dict, texts: List[str]) -> str:
    """Render the definition of the explorer, the worker of its tier with no tools that write."""
    description = EXPLORER_DESCRIPTION.format(purpose=EXPLORER_PURPOSE)
    return definition_text(EXPLORER_NAME, description, entry, EXPLORER_DISALLOWED_TOOLS, [EXPLORER_LEAD, *texts])


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def write_worker_definitions(context) -> None:
    """Write the definition of each tier's worker that has a model, and the explorer when its tier has one, reporting each problem of the options or the handed parts."""
    texts = tier_texts(context)
    if texts is None:
        return
    models, problems = tier_models(context.options, context.brand)
    for problem in problems:
        context.issues.add(f"module {context.module}", problem)
    for tier, entry in models.items():
        context.writer.write(WORKER_FILE.format(tier=tier), worker_text(tier, entry, texts[tier]))
    if EXPLORER_TIER in models:
        context.writer.write(EXPLORER_FILE, explorer_text(models[EXPLORER_TIER], texts[EXPLORER_TIER]))

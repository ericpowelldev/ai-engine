"""Last connector: writes the definition file of the worker of each tier, and of the explorer, in the folder of Claude's agents, with the parts that each tier carries."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from typing import List

from baseline.features.wired_folder.writer import PART_ALWAYS_ON, Load
from lib.options.settings_file import add_issue, read_group

from ..shared.tier_guidance import EXPLORER_PURPOSE, EXPLORER_TIER, TIER_PURPOSES
from ..shared.tier_parts import OPTION_GROUP, tier_texts
from .tier_models import EFFORT_KEY, MODEL_KEY, tier_models
from .worker_names import EXPLORER_FILE, EXPLORER_NAME, WORKER_NAME

# CONSTANTS ---------------------------------------------------------------- #

WORKER_FILE = "agents/worker-{tier}.md"

# The content-type and the kind of the load of a definition, by which its limit is named.
DEFINITION_CONTENT_TYPE = "workers"
DEFINITION_KIND = "definition"

# The tools that write, which the explorer may not use.
EXPLORER_DISALLOWED_TOOLS = ("Edit", "NotebookEdit", "Write")

WORKER_DESCRIPTION = "A lean worker of the {tier} tier, for {purpose}. Give it one bounded task with all the context it needs, and it does that task and reports."
EXPLORER_DESCRIPTION = "A read-only explorer of the {tier} tier, for {purpose}. It reports what it found."
WORKER_LEAD = "You are a lean worker. Do the task of your brief and nothing else, then report."
EXPLORER_LEAD = "You are a read-only explorer. Search and read to answer the question of your brief, change nothing, then report."

# HELPERS ---------------------------------------------------------------- #


def definition_body(lead: str, texts: List[str]) -> str:
    """Give the text that a worker gets as its instructions: its lead and its parts."""
    return "\n\n".join([lead, *texts])


def definition_load(body: str) -> Load:
    """Give the load of a definition: its body, which the worker carries as always-on text, without its frontmatter."""
    return Load(DEFINITION_CONTENT_TYPE, PART_ALWAYS_ON, text=body, name=DEFINITION_CONTENT_TYPE, kind=DEFINITION_KIND)


def definition_text(name: str, description: str, entry: dict, disallowed: tuple, body: str) -> str:
    """Render a worker's definition: its frontmatter, the effort and the disallowed tools left out when empty, then its body."""
    lines = ["---", f"name: {name}", f"description: {json.dumps(description)}", f"model: {entry[MODEL_KEY]}"]
    if entry[EFFORT_KEY]:
        lines.append(f"{EFFORT_KEY}: {entry[EFFORT_KEY]}")
    if disallowed:
        lines.append(f"disallowedTools: {', '.join(disallowed)}")
    lines += ["---", ""]
    return "\n".join(lines) + "\n" + body + "\n"


def worker_text(tier: str, entry: dict, body: str) -> str:
    """Render the definition of the worker of a tier."""
    description = WORKER_DESCRIPTION.format(tier=tier, purpose=TIER_PURPOSES[tier])
    return definition_text(WORKER_NAME.format(tier=tier), description, entry, (), body)


def explorer_text(entry: dict, body: str) -> str:
    """Render the definition of the explorer, the worker of its tier with no tools that write."""
    description = EXPLORER_DESCRIPTION.format(tier=EXPLORER_TIER, purpose=EXPLORER_PURPOSE)
    return definition_text(EXPLORER_NAME, description, entry, EXPLORER_DISALLOWED_TOOLS, body)


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def write_worker_definitions(context) -> None:
    """Write the definition of each tier's worker that has a model and a usable entry of the option `tiers.tier_content_types`, and the explorer when its tier has both, reporting each problem of the options or the handed parts."""
    texts = tier_texts(context)
    options, defaults = read_group(context, OPTION_GROUP, reports=False)
    models, problems = tier_models(options, context.brand, defaults)
    for problem in problems:
        add_issue(context, problem)
    for tier, entry in models.items():
        if tier in texts:
            body = definition_body(WORKER_LEAD, texts[tier])
            context.writer.write(WORKER_FILE.format(tier=tier), worker_text(tier, entry, body), definition_load(body))
    if EXPLORER_TIER in models and EXPLORER_TIER in texts:
        body = definition_body(EXPLORER_LEAD, texts[EXPLORER_TIER])
        context.writer.write(EXPLORER_FILE, explorer_text(models[EXPLORER_TIER], body), definition_load(body))

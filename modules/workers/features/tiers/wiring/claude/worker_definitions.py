"""Last connector: writes the definition file of the worker of each tier, and of the explorer, in the folder of Claude's agents, with the parts that each tier carries."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from typing import List, Sequence

from baseline.features.wired_folder.writer import PART_ALWAYS_ON, Load
from lib.options.settings_file import add_issue, read_group

from ....limits.limit_settings import LIMIT_GROUP, REPORT_LIMIT, is_guard_on
from ....limits.wiring.claude.limit_hooks import LAUNCH_TOOL
from ..shared.tier_guidance import EXPLORER_PURPOSE, EXPLORER_TIER, TIER_PURPOSES
from ..shared.tier_parts import OPTION_GROUP, tier_texts
from ..shared.worker_leads import explorer_lead, worker_lead
from .tier_models import EFFORT_KEY, MODEL_KEY, tier_models
from .worker_names import EXPLORER_FILE, EXPLORER_NAME, WORKER_NAME

# CONSTANTS ---------------------------------------------------------------- #

WORKER_FILE = "agents/worker-{tier}.md"

# The content-type and the kind of the load of a definition, by which its limit is named.
DEFINITION_CONTENT_TYPE = "workers"
DEFINITION_KIND = "definition"

# The tool that reports the findings of a code review, which no worker has a use for.
FINDINGS_TOOL = "ReportFindings"
# The tools that write, which the explorer may not use.
EXPLORER_DISALLOWED_TOOLS = ("Edit", "NotebookEdit", "Write")

WORKER_DESCRIPTION = "A lean worker of the {tier} tier, for {purpose}. Give it one bounded task with all the context it needs, and it does that task and reports."
EXPLORER_DESCRIPTION = "A read-only explorer of the {tier} tier, for {purpose}. It reports what it found."

# HELPERS ---------------------------------------------------------------- #


def disallowed_tools(context) -> List[str]:
    """List the tools that no worker can use: the one that starts a subagent, while the guard blocks it, and the one for the findings of a code review."""
    return [*([LAUNCH_TOOL] if is_guard_on(context) else []), FINDINGS_TOOL]


def definition_body(lead: str, texts: List[str]) -> str:
    """Give the text that a worker gets as its instructions: its lead and its parts."""
    return "\n\n".join([lead, *texts])


def definition_load(body: str) -> Load:
    """Give the load of a definition: its body, which the worker carries as always-on text, without its frontmatter."""
    return Load(DEFINITION_CONTENT_TYPE, PART_ALWAYS_ON, text=body, name=DEFINITION_CONTENT_TYPE, kind=DEFINITION_KIND)


def definition_text(name: str, description: str, entry: dict, disallowed: Sequence[str], body: str) -> str:
    """Render a worker's definition: its frontmatter, the effort left out when empty, then its body. `omitClaudeMd` keeps the main agent's always-on text out of the worker's context."""
    lines = ["---", f"name: {name}", f"description: {json.dumps(description)}", f"model: {entry[MODEL_KEY]}"]
    if entry[EFFORT_KEY]:
        lines.append(f"{EFFORT_KEY}: {entry[EFFORT_KEY]}")
    lines += ["omitClaudeMd: true", f"disallowedTools: {', '.join(disallowed)}", "---", ""]
    return "\n".join(lines) + "\n" + body + "\n"


def worker_text(tier: str, entry: dict, disallowed: Sequence[str], body: str) -> str:
    """Render the definition of the worker of a tier."""
    description = WORKER_DESCRIPTION.format(tier=tier, purpose=TIER_PURPOSES[tier])
    return definition_text(WORKER_NAME.format(tier=tier), description, entry, disallowed, body)


def explorer_text(entry: dict, disallowed: Sequence[str], body: str) -> str:
    """Render the definition of the explorer, the worker of its tier with no tools that write."""
    description = EXPLORER_DESCRIPTION.format(tier=EXPLORER_TIER, purpose=EXPLORER_PURPOSE)
    return definition_text(EXPLORER_NAME, description, entry, [*disallowed, *EXPLORER_DISALLOWED_TOOLS], body)


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def write_worker_definitions(context) -> None:
    """Write the definition of each tier's worker that has a model and a usable entry of the option `tiers.tier_content_types`, and the explorer when its tier has both, reporting each problem of the options or the handed parts."""
    texts = tier_texts(context)
    options, defaults = read_group(context, OPTION_GROUP, reports=False)
    models, problems = tier_models(options, context.brand, defaults)
    for problem in problems:
        add_issue(context, problem)
    report_limit = context.limits[LIMIT_GROUP][REPORT_LIMIT]
    disallowed = disallowed_tools(context)
    for tier, entry in models.items():
        if tier in texts:
            body = definition_body(worker_lead(report_limit), texts[tier])
            context.writer.write(WORKER_FILE.format(tier=tier), worker_text(tier, entry, disallowed, body), definition_load(body))
    if EXPLORER_TIER in models and EXPLORER_TIER in texts:
        body = definition_body(explorer_lead(report_limit), texts[EXPLORER_TIER])
        context.writer.write(EXPLORER_FILE, explorer_text(models[EXPLORER_TIER], disallowed, body), definition_load(body))

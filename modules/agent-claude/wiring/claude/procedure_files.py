"""Write connector and content step of the procedures: each procedure is a skill or a command of Claude with the frontmatter that says who may start it, what it is started with, and its keys for Claude, and each `{{PROCEDURE:<name>}}` in a text becomes the slash name Claude starts it by."""

# IMPORTS ---------------------------------------------------------------- #

from typing import Dict, List

from baseline.contributions.collect import PROCEDURES_TEXT_TYPE
from baseline.contributions.procedures import PROCEDURE_REFERENCE, Procedure
from baseline.wired_folder.writer import PART_BODY, PART_DESCRIPTION, Load
from lib.forms.procedure import STARTED_BY_AGENT, STARTED_BY_USER

from .skill_files import SKILL_PATH, frontmatter_text

# CONSTANTS ---------------------------------------------------------------- #

COMMAND_PATH = "commands/{name}.md"
SLASH_NAME = "/{name}"

# The group of a procedure's keys per brand that this wiring reads.
BRAND_KEYS_GROUP = "claude"

# A command file takes no `name` key: Claude names a command by its file.
NAME_KEY = "name"
DESCRIPTION_KEY = "description"
INPUT_KEY = "argument-hint"
# Only the architect may start a skill or a command with this key set to true.
USER_ONLY_KEY = "disable-model-invocation"
# Only Claude may start a skill with this key set to false.
USER_INVOCABLE_KEY = "user-invocable"

# HELPERS ---------------------------------------------------------------- #


def is_command(procedure: Procedure) -> bool:
    """Tell whether a procedure is written as a command: one that only the architect may start."""
    return procedure.started_by == STARTED_BY_USER


def procedure_path(procedure: Procedure) -> str:
    """Give the path of a procedure's file in the wired folder."""
    template = COMMAND_PATH if is_command(procedure) else SKILL_PATH
    return template.format(name=procedure.name)


def brand_key_values(procedure: Procedure) -> Dict[str, object]:
    """Give the procedure's keys for Claude in name order, each underscore of a key written as a hyphen, as `allowed_tools` becomes `allowed-tools`."""
    keys = procedure.brand_keys.get(BRAND_KEYS_GROUP, {})
    return {key.replace("_", "-"): keys[key] for key in sorted(keys)}


def frontmatter_values(procedure: Procedure) -> Dict[str, object]:
    """Give the frontmatter of a procedure's file in its order: the name of a skill, the description, the input, the key that limits who may start it, then its keys for Claude, a key for Claude replacing one of the same name."""
    values: Dict[str, object] = {}
    if not is_command(procedure):
        values[NAME_KEY] = procedure.name
    values[DESCRIPTION_KEY] = procedure.description
    if procedure.input is not None:
        values[INPUT_KEY] = procedure.input
    if is_command(procedure):
        values[USER_ONLY_KEY] = True
    elif procedure.started_by == STARTED_BY_AGENT:
        values[USER_INVOCABLE_KEY] = False
    values.update(brand_key_values(procedure))
    return values


def procedure_text(procedure: Procedure) -> str:
    """Build a procedure's file: its frontmatter, an empty line, and its body."""
    parts: List[str] = [frontmatter_text(frontmatter_values(procedure))]
    body = procedure.body.strip()
    if body:
        parts.append(body)
    return "\n\n".join(parts) + "\n"


def procedure_loads(procedure: Procedure) -> List[Load]:
    """Give the two measured loads of a procedure's file, each counted to the module that brought the procedure: its description and its body."""
    return [
        Load(PROCEDURES_TEXT_TYPE, PART_DESCRIPTION, procedure.module, text=procedure.description, name=procedure.name),
        Load(PROCEDURES_TEXT_TYPE, PART_BODY, procedure.module, text=procedure.body.strip(), name=procedure.name),
    ]


# CORE - PROCEDURE FILES ---------------------------------------------------------------- #


def fill_procedure_names(text: str, facts, issues) -> str:
    """Content step of the fill stage: write each `{{PROCEDURE:<name>}}` as `/<name>`, the name Claude starts a skill or a command by."""
    return PROCEDURE_REFERENCE.sub(lambda match: SLASH_NAME.format(name=match.group(1)), text)


def write_procedures(context) -> None:
    """Write each procedure as one file, its description and its body measured apart."""
    for procedure in context.contributions.procedures.values():
        context.writer.write(procedure_path(procedure), procedure_text(procedure), procedure_loads(procedure))

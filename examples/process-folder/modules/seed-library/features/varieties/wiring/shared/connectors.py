"""Connectors file of the feature `varieties` for every brand: hands each routed variety document as a skill, so that a session loads it when the work needs it."""

# IMPORTS ---------------------------------------------------------------- #

from lib.forms.skill import SKILL, build_skill

# CONSTANTS ---------------------------------------------------------------- #

CONTENT_TYPE = "varieties"

# CORE - HAND PHASE ---------------------------------------------------------------- #


def hand_variety_skills(context) -> None:
    """Hand one skill per variety document, as brought by the module that holds the document."""
    folders = {module.key: str(module.folder) for module in context.modules}
    for entry in context.content.get(CONTENT_TYPE, ()):
        skill = build_skill(
            entry.name,
            entry.fields["description"],
            entry.fields["body"].strip(),
            triggered_by="agent",
            content_type=CONTENT_TYPE,
            module_folder=folders[entry.module],
        )
        context.handoffs.hand(SKILL, skill)


# EXPORTS ---------------------------------------------------------------- #

HAND = [hand_variety_skills]

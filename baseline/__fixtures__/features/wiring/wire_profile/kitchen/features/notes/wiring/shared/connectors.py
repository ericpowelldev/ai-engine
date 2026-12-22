"""Connectors file of the feature that handles notes, for every brand: it hands each routed note as a skill."""

# IMPORTS ---------------------------------------------------------------- #

from lib.forms.skill import SKILL, build_skill

# CORE - HAND ---------------------------------------------------------------- #


def hand_notes(context):
    """Hand each routed note as a skill of the module that brings it."""
    for entry in context.content.get("notes", ()):
        fields = entry.fields
        module_folder = context.places.module_folders[entry.module]
        context.handoffs.hand(SKILL, build_skill(entry.name, fields.get("description", "A note."), fields["body"], filetypes=entry.filetypes, content_type="notes", module_folder=module_folder))


HAND = [hand_notes]

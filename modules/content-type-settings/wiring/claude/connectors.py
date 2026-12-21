"""Connectors file of the wiring for Claude: the hand connector of the settings documents, and the last connector that keeps the copy of the written settings."""

# IMPORTS ---------------------------------------------------------------- #

from . import settings_documents

# CONSTANTS ---------------------------------------------------------------- #

HAND = [settings_documents.hand_settings_documents]
LAST = [settings_documents.write_settings_copy]

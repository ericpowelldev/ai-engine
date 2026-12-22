"""Connectors file of the settings of Claude: the allow rules are handed as a settings entry, and the last phase hands the settings documents and merges every module's entries into the settings file."""

# IMPORTS ---------------------------------------------------------------- #

from .outside_changes import report_outside_changes
from .script_allow_rules import hand_allow_rules
from .settings_documents import hand_model, hand_settings_documents
from .settings_file import write_settings_file

# CONSTANTS ---------------------------------------------------------------- #

HAND = [report_outside_changes]
# The rules are handed in the write phase, when the skills are known and the modules before this one have handed their hooks.
WRITE = [hand_allow_rules]
# The documents are handed after the entries of every module, so that they win over them, and the model after the documents, so that the option wins over a document.
LAST = [hand_settings_documents, hand_model, write_settings_file]

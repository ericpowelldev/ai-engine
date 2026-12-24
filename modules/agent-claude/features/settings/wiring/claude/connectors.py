"""Connectors file of the settings of Claude: the limit on shell output and the allow rules are handed as settings entries, and the last phase hands the settings documents and merges every module's entries into the settings file."""

# IMPORTS ---------------------------------------------------------------- #

from .allow_rules import hand_allow_rules
from .outside_changes import report_outside_changes
from .settings_documents import hand_model, hand_settings_documents
from .settings_file import write_settings_file
from .shell_output import hand_shell_output

# CONSTANTS ---------------------------------------------------------------- #

HAND = [report_outside_changes, hand_shell_output]
# The rules are handed in the write phase, when every module of the session is known.
WRITE = [hand_allow_rules]
# The documents are handed after the entries of every module, so that they win over them, and the model after the documents, so that the option wins over a document.
LAST = [hand_settings_documents, hand_model, write_settings_file]

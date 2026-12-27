"""Connectors file of the feature `wrap` for every brand: the hand connectors of the text on where files go, for the main session and for workers, and the read connector of the wrap's settings file."""

# IMPORTS ---------------------------------------------------------------- #

from . import settings_file, temporary_files

# CONSTANTS ---------------------------------------------------------------- #

HAND = [temporary_files.hand_temporary_files_text, temporary_files.hand_worker_files_text]
"""Hand connectors: hand the text on where files go, as a piece of the always-on text and as a part for a worker."""

READ = [settings_file.write_wrap_settings]
"""Read connector: writes the wrap's settings file, after every module has handed its transcript reader."""

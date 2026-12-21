"""Connectors file of session-usage for every brand: the read connector of the usage settings file."""

# IMPORTS ---------------------------------------------------------------- #

from . import usage_settings_file

# CONSTANTS ---------------------------------------------------------------- #

READ = [usage_settings_file.write_usage_settings]

"""Connectors file of worker-limits for every brand: the read connector of the settings file of the limits."""

# IMPORTS ---------------------------------------------------------------- #

from . import limits_settings_file

# CONSTANTS ---------------------------------------------------------------- #

READ = [limits_settings_file.write_limits_settings]

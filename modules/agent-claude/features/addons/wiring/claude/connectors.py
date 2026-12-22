"""Connectors file of the plugins for Claude: the last connector that installs the enabled plugins."""

# IMPORTS ---------------------------------------------------------------- #

from . import plugin_install

# CONSTANTS ---------------------------------------------------------------- #

LAST = [plugin_install.install_plugins]

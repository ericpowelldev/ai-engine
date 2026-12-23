"""Connectors file of the feature for Claude: the read connector of the idle wrap's hook, which runs after every module has handed its forms."""

# IMPORTS ---------------------------------------------------------------- #

from . import idle_wrap_hook

# CONSTANTS ---------------------------------------------------------------- #

READ = [idle_wrap_hook.hand_idle_wrap_hook]

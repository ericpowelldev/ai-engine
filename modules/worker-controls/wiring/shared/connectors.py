"""Connectors file of worker-controls for every brand: the hand connector of the guidance on worker tiers, and the read connector of the settings file of the limits."""

# IMPORTS ---------------------------------------------------------------- #

from . import limits_settings_file, tier_guidance

# CONSTANTS ---------------------------------------------------------------- #

HAND = [tier_guidance.hand_tier_guidance]
READ = [limits_settings_file.write_limits_settings]

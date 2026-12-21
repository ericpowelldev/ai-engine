"""Connectors file of the wiring for Claude: its connectors in their phases, and its content steps."""

# IMPORTS ---------------------------------------------------------------- #

from baseline.content.steps import STAGE_FILL

from . import always_on_file, claimed_places, launch_facts, on_demand_files, plugins, procedure_files, script_allow_rules, settings_file, transcript_reader_handoff, wake_handoff

# CONSTANTS ---------------------------------------------------------------- #

HAND = [launch_facts.hand_launch_facts, claimed_places.hand_claimed_places, script_allow_rules.hand_script_allow_rules, transcript_reader_handoff.hand_transcript_reader, wake_handoff.hand_wake]
WRITE = [procedure_files.write_procedures, always_on_file.write_always_on, on_demand_files.write_on_demand]
# The settings file is written before the plugins are installed, since installing reads the written settings.
LAST = [settings_file.write_settings_file, plugins.install_plugins]
CONTENT_STEPS = [(STAGE_FILL, procedure_files.fill_procedure_names)]

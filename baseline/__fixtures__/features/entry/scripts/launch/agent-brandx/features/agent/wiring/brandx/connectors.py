"""Connectors file of the fixture module agent-brandx for the invented brand brandx: it hands the launch facts of a fake program."""

# IMPORTS ---------------------------------------------------------------- #

from baseline.features.launching.launch_facts import LAUNCH_FACTS_HANDOFF

# CONSTANTS ---------------------------------------------------------------- #

LAUNCH_FACTS = {"program": "brandx-agent", "config_folder_variable": "BRANDX_HOME"}

# CORE - LAUNCH FACTS HANDOFF ---------------------------------------------------------------- #


def hand_launch_facts(context):
    """Hand what launching the brand's agent needs."""
    context.handoffs.hand(LAUNCH_FACTS_HANDOFF, dict(LAUNCH_FACTS))


HAND = [hand_launch_facts]

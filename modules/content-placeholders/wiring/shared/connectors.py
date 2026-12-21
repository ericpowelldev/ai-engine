"""Connectors file of content-placeholders for every brand: its content steps, one of the fill stage and one of the stage that removes markers."""

# IMPORTS ---------------------------------------------------------------- #

from baseline.content.steps import STAGE_FILL, STAGE_REMOVE_MARKERS

from . import markers, placeholders

# CONSTANTS ---------------------------------------------------------------- #

CONTENT_STEPS = [(STAGE_FILL, placeholders.fill_placeholders), (STAGE_REMOVE_MARKERS, markers.remove_markers)]

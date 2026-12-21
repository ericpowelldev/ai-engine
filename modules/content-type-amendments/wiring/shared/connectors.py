"""Connectors file of content-type-amendments for every brand: its content step."""

# IMPORTS ---------------------------------------------------------------- #

from baseline.content.steps import STAGE_AMEND

from . import amendments_run

# CONSTANTS ---------------------------------------------------------------- #

CONTENT_STEPS = [(STAGE_AMEND, amendments_run.amend_text)]

"""Connectors file of content-type-amendments for every brand: its connectors in their phases, and its content step."""

# IMPORTS ---------------------------------------------------------------- #

from baseline.content.steps import STAGE_AMEND

from . import amendments_run

# CONSTANTS ---------------------------------------------------------------- #

HAND = [amendments_run.prepare_amendments]
READ = [amendments_run.report_amendments]
CONTENT_STEPS = [(STAGE_AMEND, amendments_run.amend_text)]

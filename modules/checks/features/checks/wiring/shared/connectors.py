"""Connectors file of the checks for every brand: the hand connector that reports a brand under which the checks do not run."""

# IMPORTS ---------------------------------------------------------------- #

from . import brand_support

# CONSTANTS ---------------------------------------------------------------- #

HAND = [brand_support.report_unwired_brand]

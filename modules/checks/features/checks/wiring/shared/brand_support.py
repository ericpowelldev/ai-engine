"""Hand connector: reports the brand of a wiring when the checks have no wiring for it, so that no check is dropped unnoticed."""

# IMPORTS ---------------------------------------------------------------- #

from baseline.features.wiring.wiring_load import wiring_brands
from lib.options.settings_file import add_issue

# CONSTANTS ---------------------------------------------------------------- #

FEATURE = "checks"

# CORE - HAND CONNECTOR ---------------------------------------------------------------- #


def report_unwired_brand(context) -> None:
    """Report, once, that the routed checks do not run for a brand that the feature has no wiring for."""
    if context.content.get(FEATURE) and context.brand not in wiring_brands(context.module_folder, [FEATURE]):
        add_issue(context, f"the checks have no wiring for the brand {context.brand}, so they do not run")

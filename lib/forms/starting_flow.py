"""The form of the starting flow: the flow that a session works in when it has selected none."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, List, Optional, Tuple

from lib.forms.handed import handed_forms, text_fields_problem

# CONSTANTS ---------------------------------------------------------------- #

STARTING_FLOW = "starting_flow"
STARTING_FLOW_FIELDS = ("flow",)

# CORE - STARTING FLOW FORM ---------------------------------------------------------------- #


def build_starting_flow(flow: str) -> dict:
    """Build the starting flow."""
    return {"flow": flow}


def starting_flow_problem(value: Any) -> Optional[str]:
    """Return what is wrong with a starting flow, or None."""
    return text_fields_problem(value, STARTING_FLOW_FIELDS)


def handed_starting_flow(handoffs) -> Tuple[str, List[str]]:
    """Give the name of the last starting flow handed, empty when none is, and one problem for each value out of its form."""
    values, problems = handed_forms(handoffs, STARTING_FLOW, starting_flow_problem)
    return values[-1]["flow"] if values else "", problems

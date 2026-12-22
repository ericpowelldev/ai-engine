"""Last connector of the feature `budgets`: judges every measured load and each file's always-on text against its limit, reports each one over it as a wiring issue, and writes the loads file."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Dict, Sequence

from lib.files.files import render_json_object
from lib.options.settings_file import add_issue, read_options

from ...loads_file import LOADS_FILE_NAME
from . import limits

# HELPERS ---------------------------------------------------------------- #


def _with_module_fields(item: Dict[str, Any], module: Any) -> Dict[str, Any]:
    """Add the folder and the label of the load's module, as the definitions of the feature `lookup` hold them. A module that is not loaded has neither."""
    return {**item, "module_folder": str(module.folder) if module else "", "module_label": module.label if module else None}


def loads_file_data(judged: Sequence[Dict[str, Any]], totals: Sequence[Dict[str, Any]], headroom_percent: int) -> Dict[str, Any]:
    """Build the loads file's data: the headroom, every judged load, and each file's always-on total."""
    return {"headroom_percent": headroom_percent, "loads": list(judged), "always_on_totals": list(totals)}


# CORE - JUDGE LOADS ---------------------------------------------------------------- #


def judge_loads(context) -> None:
    """Report each option of the wrong form, which takes its default, then each load and each always-on text over its limit less the headroom, and write every judged load to the loads file, which holds an empty list when nothing was measured."""
    options = read_options(context, limits.OPTION_CHECKS, group=limits.OPTION_GROUP)
    headroom = options[limits.HEADROOM_PERCENT_OPTION]
    loads = context.measured_loads or ()
    modules = {module.key: module for module in context.modules}
    judged = [_with_module_fields(limits.judge_load(load, options), modules.get(load.module)) for load in loads]
    totals = limits.judge_always_on_totals(loads, options)
    for item in judged:
        if item["over"]:
            add_issue(context, limits.over_text(item, headroom, context.issues.module_source(item["module"])))
    for total in totals:
        if total["over"]:
            add_issue(context, limits.total_over_text(total, headroom))
    context.writer.write(context.places.wired_module_file(context.module_key, LOADS_FILE_NAME), render_json_object(loads_file_data(judged, totals, headroom)))

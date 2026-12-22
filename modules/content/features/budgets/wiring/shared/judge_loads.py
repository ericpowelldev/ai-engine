"""Measure connector of the feature `budgets`: judges every measured load and each file's always-on text against its caps, reports each one over a cap as a wiring issue, and writes the loads file."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Dict, Optional, Sequence

from lib.files.files import render_json_object
from lib.options.settings_file import add_issue, read_options

from ...loads_file import LOADS_FILE_NAME
from . import limits

# HELPERS ---------------------------------------------------------------- #


def _with_module_fields(item: Dict[str, Any], module: Any) -> Dict[str, Any]:
    """Add the folder and the label of the load's module, as the definitions of the feature `lookup` hold them. A module that is not loaded has neither."""
    return {**item, "module_folder": str(module.folder) if module else "", "module_label": module.label if module else None}


def loads_file_data(judged: Sequence[Dict[str, Any]], totals: Sequence[Dict[str, Any]], cut_percent: Optional[int]) -> Dict[str, Any]:
    """Build the loads file's data: every judged load, each file's always-on total, and the cut percentage."""
    return {"loads": list(judged), "always_on_totals": list(totals), "cut_percent": cut_percent}


# CORE - JUDGE LOADS ---------------------------------------------------------------- #


def judge_loads(context) -> None:
    """Report each option of the wrong form, which takes its default, and each limit above the hard cap, then each load and each always-on text over a cap, and write every judged load to the loads file, which holds an empty list when nothing was measured."""
    options, problems = limits.lower_to_hard_cap(read_options(context, limits.OPTION_CHECKS, group=limits.OPTION_GROUP))
    for problem in problems:
        add_issue(context, problem)
    loads = context.measured_loads or ()
    modules = {module.key: module for module in context.modules}
    judged = [_with_module_fields(limits.judge_load(load, options), modules.get(load.module)) for load in loads]
    totals = limits.judge_always_on_totals(loads, options)
    for item in judged:
        if item["over"]:
            add_issue(context, limits.over_text(item, context.issues.module_source(item["module"]), context.cut_percent))
    for total in totals:
        if total["over"]:
            add_issue(context, limits.total_over_text(total, context.cut_percent))
    context.writer.write(context.places.wired_module_file(context.module_key, LOADS_FILE_NAME), render_json_object(loads_file_data(judged, totals, context.cut_percent)))

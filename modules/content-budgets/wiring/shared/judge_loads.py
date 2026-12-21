"""Last connector of content-budgets: judges every measured load and each file's always-on text against its limit, reports each one over it as a wiring issue, and writes the loads file."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Sequence

from lib.files.files import render_json_object
from lib.files.python_file import load_python_file

from . import limits

# CONSTANTS ---------------------------------------------------------------- #

LOADS_FILE_MODULE = Path(__file__).resolve().parents[2] / "utils" / "loads" / "loads_file.py"

# HELPERS ---------------------------------------------------------------- #


def _loads_file_path(entry_name: str) -> str:
    """Read the path of the loads file of the module's entry from the module's script folder, which owns it."""
    return load_python_file(LOADS_FILE_MODULE, "content_budgets_loads_file").loads_path(entry_name)


def loads_file_data(judged: Sequence[Dict[str, Any]], totals: Sequence[Dict[str, Any]], headroom_percent: float) -> Dict[str, Any]:
    """Build the loads file's data: the headroom, every judged load, and each file's always-on total."""
    return {"headroom_percent": headroom_percent, "loads": list(judged), "always_on_totals": list(totals)}


# CORE - JUDGE LOADS ---------------------------------------------------------------- #


def judge_loads(context) -> None:
    """Report each load and each always-on text over its limit less the headroom, and write every judged load to the loads file. Options that cannot be used are reported, and then nothing is judged."""
    source = f"module {context.module}"
    problems = limits.option_problems(context.options)
    for problem in problems:
        context.issues.add(source, f"{problem}, so no load is judged")
    if problems:
        return
    headroom = context.options["headroom_percent"]
    loads = context.measured_loads or ()
    judged = [limits.judge_load(load, context.options) for load in loads]
    totals = limits.judge_always_on_totals(loads, context.options)
    for item in judged:
        if item["over"]:
            context.issues.add(source, limits.over_text(item, headroom))
    for total in totals:
        if total["over"]:
            context.issues.add(source, limits.total_over_text(total, headroom))
    if judged:
        context.writer.write(_loads_file_path(context.module), render_json_object(loads_file_data(judged, totals, headroom)))

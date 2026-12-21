"""Hand connector: hands each activity that is not always on as a piece loaded on demand, each always-on activity as a piece of the always-on text, the always-on entries for workers as a part for a worker, the metadata of each entry, and the predicted activities as a part for the orientation report that runs the script `predict`."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Sequence

from baseline.content.entry import Entry, for_role
from baseline.content.route import MAIN_ROLE, WORKERS_ROLE
from lib.files.python_file import load_python_file
from lib.forms.always_on_text import ALWAYS_ON_TEXT, build_always_on_text
from lib.forms.entry_metadata import ENTRY_METADATA, build_entry_metadata
from lib.forms.on_demand_piece import ON_DEMAND_PIECE, build_on_demand_piece
from lib.forms.orientation_report_part import ORIENTATION_REPORT_PART, build_script_part
from lib.forms.worker_part import WORKER_PART, build_worker_part
from lib.names.names import module_file_path
from lib.options.number_checks import is_whole_number
from lib.options.settings_file import OptionCheck, check_options

from . import activity_entries, render
from .activity_entries import CONTENT_TYPE

file_patterns = load_python_file(Path(__file__).resolve().parents[2] / "utils" / "activities" / "file_patterns.py", once=True)

# CONSTANTS ---------------------------------------------------------------- #

PLACE_OPTION = "place"

# The options of the module read here, each by its check.
OPTION_CHECKS = {PLACE_OPTION: OptionCheck(is_whole_number, "a whole number")}

# The part for the orientation report, and the script of this module that gives its text.
PREDICTED_PART_NAME = "predicted activities"
PREDICT_SCRIPT = "predict"

# The file of the wired folder, under a folder named for this module's key, that holds the file patterns of each activity for the script `predict`.
PATTERNS_FILE_NAME = "activity-patterns.json"

# HELPERS ---------------------------------------------------------------- #


def main_groups(entries: Sequence[Entry], always_on: bool) -> Dict[str, List[Entry]]:
    """Give the entries for the main session of the activities that are always on, or of those that are not, grouped by activity."""
    kept = [entry for entry in for_role(entries, MAIN_ROLE) if activity_entries.is_always_on(entry) == always_on]
    return activity_entries.by_activity(kept)


def activity_piece(name: str, group: Sequence[Entry], module_folder: str) -> dict:
    """Build the piece loaded on demand of one activity: its entries in name order, its `load_when` as the description, its file patterns, and the module that brings it."""
    return build_on_demand_piece(
        name,
        CONTENT_TYPE,
        render.render_entries(activity_entries.in_name_order(group)),
        activity_entries.load_when(group),
        activity_entries.filetypes(group),
        module_folder=module_folder,
    )


def patterns_by_activity(groups: Dict[str, List[Entry]]) -> Dict[str, List[str]]:
    """Give the file patterns of each activity that has any, in name order."""
    found = {name: activity_entries.filetypes(group) for name, group in groups.items()}
    return {name: patterns for name, patterns in found.items() if patterns}


def patterns_path(module: str) -> str:
    """Give the path of the patterns file in the wired folder, under a folder named for this module's key."""
    return module_file_path(module, PATTERNS_FILE_NAME)


# CORE - HANDED FORMS ---------------------------------------------------------------- #


def hand_pieces(context, entries: Sequence[Entry]) -> None:
    """Hand each activity that is not always on, with at least one entry for the main session, as a piece loaded on demand."""
    for name, group in main_groups(entries, always_on=False).items():
        context.handoffs.hand(ON_DEMAND_PIECE, activity_piece(name, group, str(context.places.module_folders[activity_entries.bringing_module(group)])))


def hand_always_on(context, entries: Sequence[Entry]) -> None:
    """Hand each always-on activity for the main session as a piece of the always-on text. A place that is no whole number takes its default, with a wiring issue."""
    groups = main_groups(entries, always_on=True)
    if not groups:
        return
    checked = check_options(context.options, OPTION_CHECKS, context.option_defaults)
    for problem in checked.problems:
        context.issues.add(context.issues.module_source(context.module_key), problem)
    for group in groups.values():
        module_folder = str(context.places.module_folders[activity_entries.bringing_module(group)])
        context.handoffs.hand(ALWAYS_ON_TEXT, build_always_on_text(render.render_entries(activity_entries.in_name_order(group)), checked.values[PLACE_OPTION], CONTENT_TYPE, module_folder))


def hand_worker_part(context, entries: Sequence[Entry]) -> None:
    """Hand the entries of always-on activities for workers as one part for a worker."""
    kept = [entry for entry in for_role(entries, WORKERS_ROLE) if activity_entries.is_always_on(entry)]
    if kept:
        context.handoffs.hand(WORKER_PART, build_worker_part(CONTENT_TYPE, render.render_entries(activity_entries.in_name_order(kept))))


def hand_entry_metadata(context, entries: Sequence[Entry]) -> None:
    """Hand the metadata of each entry that has any, with its kind."""
    for entry in entries:
        if "metadata" in entry.fields:
            context.handoffs.hand(ENTRY_METADATA, build_entry_metadata(CONTENT_TYPE, entry.name, entry.fields["kind"], entry.fields["metadata"]))


def hand_predictions(context, entries: Sequence[Entry]) -> None:
    """Write the file patterns of the activities loaded on demand, and hand the part for the orientation report that runs the script `predict` on them, when any activity has file patterns."""
    patterns = patterns_by_activity(main_groups(entries, always_on=False))
    if not patterns:
        return
    path = patterns_path(context.module_key)
    context.writer.write(path, file_patterns.render_patterns(patterns))
    arguments = [str(context.writer.wired_folder / path)]
    context.handoffs.hand(ORIENTATION_REPORT_PART, build_script_part(PREDICTED_PART_NAME, context.module_folder, PREDICT_SCRIPT, arguments))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def hand_activities(context) -> None:
    """Hand what the routed activities give: their pieces, their always-on text, their part for a worker, their entries' metadata, and their predictions."""
    entries = context.content.get(CONTENT_TYPE, ())
    if not entries:
        return
    hand_pieces(context, entries)
    hand_always_on(context, entries)
    hand_worker_part(context, entries)
    hand_entry_metadata(context, entries)
    hand_predictions(context, entries)

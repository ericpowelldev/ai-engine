"""Connectors that hand each activity that is not always on as a skill, each always-on activity as a piece of the always-on text, the always-on entries for workers, their texts finished by the content steps, as a part for a worker, and the predicted activities as a part for the orientation report that runs the script `predict`."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Dict, List, Sequence

from baseline.features.content.entry import Entry, for_role
from baseline.features.content.gather import LIMITS_OPTION
from baseline.features.content.route import MAIN_ROLE, WORKERS_ROLE
from lib.forms.always_on_text import ALWAYS_ON_TEXT, build_always_on_text
from lib.forms.orientation_report_part import ORIENTATION_REPORT_PART, build_script_part
from lib.forms.skill import SKILL, build_skill
from lib.forms.worker_part import WORKER_PART, build_worker_part
from lib.options.settings_file import add_issue

from ....on_demand.pattern_files import render_patterns
from ....options import place_of
from ...validate import LIMIT_GROUPS
from . import activity_entries, render
from .activity_entries import CONTENT_TYPE

# CONSTANTS ---------------------------------------------------------------- #

# The name of the skill of an activity.
SKILL_NAME = "activity-{activity}"

# The part for the orientation report, and the script of this module that gives its text.
PREDICTED_PART_NAME = "predicted activities"
PREDICT_SCRIPT = "predict"

# The file in this module's folder of the wired folder that holds the file patterns of each activity for the script `predict`.
PATTERNS_FILE_NAME = "activity-patterns.json"

# HELPERS ---------------------------------------------------------------- #


def activity_skill_name(activity: str) -> str:
    """Give the name of the skill of an activity."""
    return SKILL_NAME.format(activity=activity)


def main_groups(entries: Sequence[Entry], always_on: bool) -> Dict[str, List[Entry]]:
    """Give the entries for the main session of the activities that are always on, or of those that are not, grouped by activity."""
    kept = [entry for entry in for_role(entries, MAIN_ROLE) if activity_entries.is_always_on(entry) == always_on]
    return activity_entries.by_activity(kept)


def activity_skill(name: str, group: Sequence[Entry], module_folder: str) -> dict:
    """Build the skill of one activity: its entries in name order, its `load_when` as the description, its file patterns, and the module that brings it."""
    return build_skill(
        activity_skill_name(name),
        activity_entries.load_when(group),
        render.render_entries(activity_entries.in_name_order(group)),
        filetypes=activity_entries.filetypes(group),
        content_type=CONTENT_TYPE,
        module_folder=module_folder,
    )


def patterns_by_activity(groups: Dict[str, List[Entry]]) -> Dict[str, List[str]]:
    """Give the file patterns of each activity that has any, in name order, by the name of its skill."""
    found = {activity_skill_name(name): activity_entries.filetypes(group) for name, group in groups.items()}
    return {name: patterns for name, patterns in found.items() if patterns}


# CORE - LIMITS ---------------------------------------------------------------- #


def report_unusable_limits(context) -> None:
    """Report the limits of the activities, or each group of them, that is set and is no object, so that no cap in it holds."""
    by_type = context.options.get(LIMITS_OPTION)
    limits = by_type.get(CONTENT_TYPE, {}) if isinstance(by_type, dict) else {}
    name = f"{LIMITS_OPTION}.{CONTENT_TYPE}"
    found = [name] if not isinstance(limits, dict) else [f"{name}.{group}" for group in LIMIT_GROUPS if not isinstance(limits.get(group, {}), dict)]
    for option in found:
        add_issue(context, f"the option {option} is not an object, so none of its caps holds")


# CORE - HANDED FORMS ---------------------------------------------------------------- #


def hand_skills(context, entries: Sequence[Entry]) -> None:
    """Hand each activity that is not always on, with at least one entry for the main session, as a skill."""
    for name, group in main_groups(entries, always_on=False).items():
        context.handoffs.hand(SKILL, activity_skill(name, group, str(context.places.module_folders[activity_entries.bringing_module(group)])))


def hand_always_on(context, entries: Sequence[Entry]) -> None:
    """Hand each always-on activity for the main session as a piece of the always-on text."""
    groups = main_groups(entries, always_on=True)
    if not groups:
        return
    place = place_of(context, CONTENT_TYPE)
    for group in groups.values():
        module_folder = str(context.places.module_folders[activity_entries.bringing_module(group)])
        context.handoffs.hand(ALWAYS_ON_TEXT, build_always_on_text(render.render_entries(activity_entries.in_name_order(group)), place, CONTENT_TYPE, module_folder))


def hand_entries_for_workers(context, entries: Sequence[Entry]) -> None:
    """Hand the entries of always-on activities for workers as one part for a worker."""
    kept = [entry for entry in for_role(entries, WORKERS_ROLE) if activity_entries.is_always_on(entry)]
    if kept:
        context.handoffs.hand(WORKER_PART, build_worker_part(CONTENT_TYPE, render.render_entries(activity_entries.in_name_order(kept))))


def hand_predictions(context, entries: Sequence[Entry]) -> None:
    """Write the file patterns of the activities that are skills, and hand the part for the orientation report that runs the script `predict` on them, when any activity has file patterns."""
    patterns = patterns_by_activity(main_groups(entries, always_on=False))
    if not patterns:
        return
    path = context.places.wired_module_file(context.module_key, PATTERNS_FILE_NAME)
    context.writer.write(path, render_patterns(patterns))
    arguments = [str(context.writer.wired_folder / path)]
    context.handoffs.hand(ORIENTATION_REPORT_PART, build_script_part(PREDICTED_PART_NAME, context.module_folder, PREDICT_SCRIPT, arguments))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def hand_activities(context) -> None:
    """Report the limits that hold no cap for their form, and hand what the routed activities give before the content steps: their skills, their always-on text, and their predictions."""
    report_unusable_limits(context)
    entries = context.content.get(CONTENT_TYPE, ())
    if not entries:
        return
    hand_skills(context, entries)
    hand_always_on(context, entries)
    hand_predictions(context, entries)


def hand_worker_part(context) -> None:
    """Hand the part for a worker from the finished texts of the activities."""
    hand_entries_for_workers(context, context.texts.content.get(CONTENT_TYPE, ()))

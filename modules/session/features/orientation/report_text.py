"""The text of the orientation report: its header, which names the working folder, the part `issues`, the choice of the parts that show, the cut of each part to its size limit, the line on a whole report over its limit, and the report's layout."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Iterable, List, Mapping, Sequence

from lib.options.number_checks import is_count

# CONSTANTS ---------------------------------------------------------------- #

PART_NAME_ISSUES = "issues"
REPORT_TITLE = "# Orientation report"
# The line of the header that names the folder the session started in, and the fixed line that says how the session learns its working folder.
WORKING_FOLDER_LINE = "Working folder: {folder}"
WORKING_FOLDER_NOTE = "The folder the session started in is the working folder; the report's header names it."
NO_ISSUES_LINE = "No wiring issues."
ISSUES_NOTICE = "Mention these wiring issues to the architect."
ISSUE_LINE_START = "- "
CUT_NOTICE = "\n[cut: this part is over its size limit]"
TOTAL_NOTICE = "[over size: this report has {size} characters, over its limit of {limit}; tell the architect]"

# HELPERS ---------------------------------------------------------------- #


def _issues_left_out_notice(count: int, log_name: str) -> str:
    """Name how many wiring issues the part leaves out, and the wiring's log, which lists all of them."""
    noun, verb = ("issue", "is") if count == 1 else ("issues", "are")
    return f"\n[cut: {count} more wiring {noun} {verb} not shown; the wiring's log {log_name} in the wired folder lists all of them]"


def cut_text(text: str, limit: Any) -> str:
    """Cut a text to the limit, ending with the cut notice. A limit that is no whole number above zero cuts nothing."""
    if not is_count(limit, 1) or len(text) <= limit:
        return text
    return text[: max(0, limit - len(CUT_NOTICE))] + CUT_NOTICE


def cut_issues(text: str, limit: Any, log_name: str) -> str:
    """Cut the text of the part `issues` to the limit by whole issues, ending with the count of the issues left out. A text with no issue line is cut as any part."""
    if not is_count(limit, 1) or len(text) <= limit:
        return text
    head: List[str] = []
    items: List[str] = []
    for line in text.split("\n"):
        if line.startswith(ISSUE_LINE_START):
            items.append(line)
        elif items:
            items[-1] += "\n" + line
        else:
            head.append(line)
    for shown in range(len(items) - 1, -1, -1):
        candidate = "\n".join(head + items[:shown]) + _issues_left_out_notice(len(items) - shown, log_name)
        if len(candidate) <= limit:
            return candidate
    return cut_text(text, limit)


def total_notice(size: int, limit: Any) -> List[str]:
    """Give the line that says that a report of a size is over the limit on the whole, or no line within it. A limit that is no whole number above zero gives none."""
    return [TOTAL_NOTICE.format(size=size, limit=limit)] if is_count(limit, 1) and size > limit else []


# CORE - REPORT TEXT ---------------------------------------------------------------- #


def header_text(start_folder: str) -> str:
    """Give the report's header: the title, the line that names the folder the session started in, and the fixed line that says it is the working folder."""
    return "\n\n".join([REPORT_TITLE, WORKING_FOLDER_LINE.format(folder=start_folder), WORKING_FOLDER_NOTE])


def issues_part_text(issues: Iterable[Mapping[str, str]]) -> str:
    """Give the text of the part `issues`: each distinct wiring issue once, in the order it first comes, under the line that asks the agent to mention them."""
    lines = list(dict.fromkeys(f"{ISSUE_LINE_START}{issue['source']}: {issue['message']}" for issue in issues))
    return "\n".join([ISSUES_NOTICE] + lines) if lines else NO_ISSUES_LINE


def chosen_parts(parts: Sequence[Mapping[str, str]], names: Sequence[str]) -> List[Mapping[str, str]]:
    """Keep the parts that the list of names names, in the order of the parts. An empty list keeps every part."""
    if not names:
        return list(parts)
    return [part for part in parts if part["name"] in names]


def render_report(parts: Sequence[Mapping[str, str]], names: Sequence[str], part_chars: Any, log_name: str, start_folder: str, total_chars: Any) -> str:
    """Give the report: the header, then each chosen part that has a text, under a heading with its name, cut to the size limit (the part `issues` by whole issues). A report over the limit on the whole has a line below its header that says so."""
    header = header_text(start_folder)
    blocks = []
    for part in chosen_parts(parts, names):
        text = part["text"].strip("\n")
        if not text.strip():
            continue
        cut = cut_issues(text, part_chars, log_name) if part["name"] == PART_NAME_ISSUES else cut_text(text, part_chars)
        blocks.append(f"## {part['name']}\n\n{cut}")
    size = len("\n\n".join([header, *blocks]))
    # The notice sits below the header, where a cut of the report's end leaves it.
    return "\n\n".join([header, *total_notice(size, total_chars), *blocks])

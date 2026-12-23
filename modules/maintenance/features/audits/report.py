"""The report of an audit run once its gate is through: the breaks that a second reader kept, by file, those dropped, the breaks of earlier runs that are still open, and all that the run does not prove."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Mapping, Sequence

from lib.files.files import write_whole
from lib.forms.audit_items import UNCHECKED

from .gate_run import NOT_READ, PASSED, GateRun, misjudged_items, read_ledger, refused_files, shown_problems
from .packs import planted_in
from .evidence.ledgers import DROPPED, KEPT, REASON_FIELD, VERDICT_FIELD, normalize, place_of_quote
from .rules.run_folder import REPORT_FILE

# CONSTANTS ---------------------------------------------------------------- #

NONE = "None."

# HELPERS ---------------------------------------------------------------- #


def answers_with(run: GateRun, verdict: str) -> List[str]:
    """Give the ids of the breaks that a second reader kept or dropped."""
    return [name for name in run.breaks if run.answers.get(name, {}).get(VERDICT_FIELD) == verdict]


def counts_line(run: GateRun) -> str:
    """Write the counts of a run: its packs that passed, the verdicts, and the breaks kept and dropped."""
    passed = run.in_state(PASSED)
    verdicts = sum(len(reading.counted) * len(reading.pack["items"]) for reading in passed)
    return f"{len(passed)} of {len(run.readings)} packs, {verdicts} verdicts, {len(answers_with(run, KEPT))} breaks kept, {len(answers_with(run, DROPPED))} dropped"


def _section(title: str, lines: Sequence[str]) -> List[str]:
    """Write a section with a list of lines, or that there is none."""
    return [f"## {title}", "", *(lines or [NONE]), ""]


def _guarded(item: Mapping[str, str]) -> str:
    """Name an item, or the item of an open break, with the principle that it guards when it names one."""
    return f"{item['name']} ({item['principle']})" if item.get("principle") else item["name"]


# CORE - REPORT ---------------------------------------------------------------- #


def break_lines(inventory: Mapping[str, Any], run: GateRun, verdict: str) -> List[str]:
    """Write each break that a second reader kept or dropped under its file, in the order of its lines."""
    by_file: Dict[str, List[tuple]] = {}
    for name in answers_with(run, verdict):
        reading, one = run.breaks[name]
        piece = next(piece for piece in reading.pack["pieces"] if piece["id"] == one.piece)
        path, line = place_of_quote(piece, one.quote, inventory["roots"])
        text = f"- Line {line}, {_guarded(reading.pack['items'][one.question - 1])}: `{normalize(one.quote)}`. {one.reason} Second reader: {run.answers[name][REASON_FIELD]}"
        by_file.setdefault(path, []).append((line, text))
    return [line for path, found in sorted(by_file.items()) for line in (f"**{path}**", "", *(text for _line, text in sorted(found)), "")][:-1]


def open_lines(inventory: Mapping[str, Any]) -> List[str]:
    """Write each break that an earlier run kept and whose piece is unchanged."""
    return [f"- {one['path']}, {_guarded(one)}: `{normalize(one['quote'])}`. {one['reason']}" for one in sorted(inventory["open_breaks"], key=lambda one: one["path"])]


def refusal_lines(run_folder: Path, inventory: Mapping[str, Any], run: GateRun) -> List[str]:
    """Write how often the readings of a pack were refused, with the items that they judged wrong."""
    lines = []
    for reading in run.readings:
        files = refused_files(run_folder, reading.pack)
        if files:
            planted, _is_as_prepared = planted_in(inventory, reading.pack)
            found = [read_ledger(file, inventory, reading.pack) for file in files]
            wrong = sorted({name for breaks, problems in found if not problems for name in misjudged_items(reading.pack, planted, breaks)})
            formless = sum(bool(problems) for _breaks, problems in found)
            lines.append(f"- {reading.pack['id']}: {len(files)} refused, {formless} of them for the form" + (f". Judged wrong on: {', '.join(wrong)}" if wrong else ""))
    return lines


def report_text(run_folder: Path, inventory: Mapping[str, Any], run: GateRun) -> str:
    """Write the report of a run that is over."""
    lines = [f"# The judged audit of {inventory['target']}", "", f"Tier {inventory['tier']}: {counts_line(run)}. {inventory['answered_pieces']} pieces kept their verdicts from earlier runs.", ""]
    lines += _section("Breaks", break_lines(inventory, run, KEPT))
    lines += _section("Breaks of earlier runs, still open", open_lines(inventory))
    lines += _section("Breaks that the second reader dropped", break_lines(inventory, run, DROPPED))
    lines += _section("Packs not read", [f"- {reading.pack['id']}: {shown_problems(reading.problems, inventory['shown_problems'])}" for reading in run.in_state(NOT_READ)])
    lines += _section("Readings that were refused", refusal_lines(run_folder, inventory, run))
    lines += _section("Items with no piece to judge", [f"- {name}" for name in inventory["items_without_piece"]])
    lines += _section("Items with no planted pair, so that nothing proves their verdicts", [f"- {name}" for name in inventory["unproven"]])
    lines += _section("Items that nobody checks", [f"- {item['id']}: {item[UNCHECKED]}" for item in inventory["unchecked"]])
    return "\n".join(lines)


def write_report(run_folder: Path, inventory: Mapping[str, Any], run: GateRun) -> Path:
    """Write the report of a run that is over into its folder, and give the file."""
    file = Path(run_folder) / REPORT_FILE
    write_whole(file, report_text(run_folder, inventory, run))
    return file

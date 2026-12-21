"""The gate's checks: an audit's report is refused until every area was read in full, every audit item is answered with quoted evidence, and every finding has the second reader's verdict.

The ledger folder holds one ledger for each area, `<area id>.json`, and one `verdicts.json`:
- A ledger is `{"files_read": [{"path", "first_line", "last_line"}], "answers": [...], "findings": [...]}`. An answer is `{"item", "status": "answered", "evidence": [<quote>, ...]}` or `{"item", "status": "not-in-area", "reason"}`, and a finding is `{"id", "summary", "file", "quote"}`.
- `verdicts.json` is `{"verdicts": [{"finding": "<area id>/<finding id>", "verdict": "kept" or "dropped", "reason"}]}`.
A quote matches the area's files with white space ignored.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from lib.audits.areas import Segment, segment_text
from lib.documents.documents import read_json_document
from lib.forms.handed import is_text

# TYPES ---------------------------------------------------------------- #


@dataclass
class GateResult:
    """What the gate found: every refusal, and the counts of areas, answers, and findings kept."""

    refusals: List[str] = field(default_factory=list)
    areas: int = 0
    answers: int = 0
    kept: int = 0


# CONSTANTS ---------------------------------------------------------------- #

ANSWERED = "answered"
NOT_IN_AREA = "not-in-area"
KEPT = "kept"
DROPPED = "dropped"
VERDICTS_FILE = "verdicts.json"
LEDGER_SUFFIX = ".json"
FINDING_FIELDS = ("id", "summary", "file", "quote")
SHOWN_CHARS = 60

# HELPERS ---------------------------------------------------------------- #


def _objects_of(value: object) -> List[dict]:
    """Give the objects of a list, or none when the value is not a list."""
    return [entry for entry in value if isinstance(entry, dict)] if isinstance(value, list) else []


def _is_line_number(value: object) -> bool:
    """Tell whether a value is a whole number above zero."""
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def _is_valid_range(entry: dict) -> bool:
    """Tell whether a file entry names a text path and a run of lines that does not run backwards."""
    first, last = entry.get("first_line"), entry.get("last_line")
    return is_text(entry.get("path")) and _is_line_number(first) and _is_line_number(last) and first <= last


def _is_area_in_form(area: object) -> bool:
    """Tell whether an area of an inventory holds a text id, a list of file entries with every field, and a list of items with a text id."""
    if not isinstance(area, dict) or not is_text(area.get("id")):
        return False
    files, items = area.get("files"), area.get("items")
    if not isinstance(files, list) or not isinstance(items, list):
        return False
    fields = ("path", "first_line", "last_line", "chars")
    return all(isinstance(entry, dict) and all(field in entry for field in fields) for entry in files) and all(
        isinstance(item, dict) and is_text(item.get("id")) for item in items
    )


def _describe(value: object) -> str:
    """Show a value of a ledger in a short form for a refusal line."""
    return repr(value)[:SHOWN_CHARS]


def _last_lines_of(segments: List[Segment]) -> Dict[str, int]:
    """Give the last line that the area lists in each file."""
    last: Dict[str, int] = {}
    for segment in segments:
        last[segment.path] = max(last.get(segment.path, 0), segment.last_line)
    return last


def _lines_read(entries: List[dict], last_lines: Dict[str, int]) -> Dict[str, Set[int]]:
    """Give the lines of each file that a ledger says were read, kept within the file's lines. An entry that is not valid reads nothing."""
    read: Dict[str, Set[int]] = {}
    for entry in entries:
        if _is_valid_range(entry) and entry["path"] in last_lines:
            last = min(entry["last_line"], last_lines[entry["path"]])
            read.setdefault(entry["path"], set()).update(range(entry["first_line"], last + 1))
    return read


def _area_text(folder: Path, segments: List[Segment]) -> str:
    """Join the text of an area's runs of lines, read from the audited folder."""
    return "\n".join(segment_text(folder, segment) or "" for segment in segments)


# CORE - CHECKS ---------------------------------------------------------------- #


def normalize(text: str) -> str:
    """Collapse every run of white space to one space, so that a quote matches across line breaks."""
    return " ".join(text.split())


def entry_refusals(area: str, entries: List[dict]) -> List[str]:
    """Refuse each file entry whose path is not a text, or whose run of lines is not whole numbers above zero in order."""
    refusals = []
    for entry in entries:
        if not is_text(entry.get("path")):
            refusals.append(f"{area}: a file entry has a path that is not a text: {_describe(entry.get('path'))}")
        elif not _is_valid_range(entry):
            refusals.append(f"{area}: {entry['path']} has a run of lines that is not whole numbers above zero with the last line at or after the first: {_describe(entry.get('first_line'))} to {_describe(entry.get('last_line'))}")
    return refusals


def unread_refusals(area: str, segments: List[Segment], entries: List[dict]) -> List[str]:
    """Refuse each file entry that is malformed, and each run of lines of the area that the ledger does not cover in full."""
    read = _lines_read(entries, _last_lines_of(segments))
    listed = {entry["path"] for entry in entries if is_text(entry.get("path"))}
    refusals = entry_refusals(area, entries)
    for segment in segments:
        wanted = set(range(segment.first_line, segment.last_line + 1))
        if segment.path not in listed or not wanted <= read.get(segment.path, set()):
            refusals.append(f"{area}: {segment.path} lines {segment.first_line} to {segment.last_line} are not read in full")
    return refusals


def quote_refusals(area: str, item: str, evidence: object, wanted: str) -> List[str]:
    """Refuse an answer with no quote, or with a quote that the area's normalized text does not hold."""
    quotes = evidence if isinstance(evidence, list) else []
    if not quotes or not all(is_text(quote) for quote in quotes):
        return [f"{area}: {item} is answered with no quoted evidence"]
    return [f"{area}: {item} quotes text that the area's files do not hold: {quote.strip()[:SHOWN_CHARS]}" for quote in quotes if normalize(quote) not in wanted]


def answer_refusals(area: str, items: List[dict], answers: List[dict], text: str) -> List[str]:
    """Refuse each item without an answer, each answer without quoted evidence or a reason, and each answer for an item the area lacks."""
    by_item = {answer["item"]: answer for answer in answers if is_text(answer.get("item"))}
    ids = {item["id"] for item in items}
    refusals = [f"{area}: an answer has an item that is not a text: {_describe(answer.get('item'))}" for answer in answers if not is_text(answer.get("item"))]
    refusals += [f"{area}: the answer for {name} names no item of the area" for name in by_item if name not in ids]
    wanted = normalize(text)
    for item in items:
        answer = by_item.get(item["id"])
        if answer is None:
            refusals.append(f"{area}: {item['id']} has no answer")
        elif answer.get("status") == NOT_IN_AREA:
            if not is_text(answer.get("reason")):
                refusals.append(f"{area}: {item['id']} is not in the area and gives no reason")
        elif answer.get("status") != ANSWERED:
            refusals.append(f"{area}: {item['id']} has a status that is neither {ANSWERED} nor {NOT_IN_AREA}")
        else:
            refusals.extend(quote_refusals(area, item["id"], answer.get("evidence"), wanted))
    return refusals


def finding_refusals(area: str, findings: List[dict], text: str, verdicts: Dict[str, dict]) -> List[str]:
    """Refuse each finding that is incomplete, quotes text the area lacks, or has no valid verdict of the second reader."""
    refusals = []
    wanted = normalize(text)
    for position, finding in enumerate(findings, start=1):
        name = finding.get("id")
        if not all(is_text(finding.get(key)) for key in FINDING_FIELDS):
            refusals.append(f"{area}: finding {position} lacks an id, a summary, a file, or a quote")
            continue
        if normalize(finding["quote"]) not in wanted:
            refusals.append(f"{area}: finding {name} quotes text that the area's files do not hold")
        verdict = verdicts.get(f"{area}/{name}")
        if verdict is None:
            refusals.append(f"{area}: finding {name} has no verdict of the second reader")
        elif verdict.get("verdict") not in (KEPT, DROPPED) or not is_text(verdict.get("reason")):
            refusals.append(f"{area}: the verdict on finding {name} must be {KEPT} or {DROPPED}, with a reason")
    return refusals


def verdict_refusals(known: Set[str], verdicts: Dict[str, dict]) -> List[str]:
    """Refuse a verdict that names no finding of any ledger."""
    return [f"verdicts: {name} names no finding of any ledger" for name in verdicts if name not in known]


def read_verdicts(ledgers: Path) -> Dict[str, dict]:
    """Read the second reader's verdicts by finding, giving none when the file is missing or malformed."""
    document, _problem = read_json_document(Path(ledgers) / VERDICTS_FILE)
    entries = _objects_of(document.get("verdicts")) if isinstance(document, dict) else []
    return {entry["finding"]: entry for entry in entries if is_text(entry.get("finding"))}


def check_area(folder: Path, area: dict, ledgers: Path, verdicts: Dict[str, dict]) -> Tuple[List[str], int, Set[str]]:
    """Check one area of an inventory against its ledger, giving the refusals, the number of answers, and the names of its findings as `<area id>/<finding id>`."""
    area_name = area["id"]
    segments = [Segment(**entry) for entry in area["files"]]
    ledger, _problem = read_json_document(Path(ledgers) / f"{area_name}{LEDGER_SUFFIX}")
    if not isinstance(ledger, dict):
        return [f"{area_name}: no ledger"], 0, set()
    text = _area_text(folder, segments)
    findings = _objects_of(ledger.get("findings"))
    answers = _objects_of(ledger.get("answers"))
    refusals = unread_refusals(area_name, segments, _objects_of(ledger.get("files_read")))
    refusals += answer_refusals(area_name, area["items"], answers, text)
    refusals += finding_refusals(area_name, findings, text, verdicts)
    return refusals, len(answers), {f"{area_name}/{finding.get('id')}" for finding in findings}


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def check_gate(inventory: Any, ledgers: Path) -> Tuple[Optional[GateResult], Optional[str]]:
    """Check every area of an inventory against the ledger folder, giving the result, or None and the problem for an inventory that is no inventory or a ledger folder that is missing."""
    if not isinstance(inventory, dict) or not isinstance(inventory.get("areas"), list) or not isinstance(inventory.get("folder"), str):
        return None, "the inventory has no folder or no list of areas"
    if not Path(ledgers).is_dir():
        return None, f"the ledger folder {ledgers} is missing"
    if not all(_is_area_in_form(area) for area in inventory["areas"]):
        return None, "the inventory has an area that is not in the form"
    folder = Path(inventory["folder"])
    verdicts = read_verdicts(ledgers)
    result = GateResult(areas=len(inventory["areas"]))
    known: Set[str] = set()
    for area in inventory["areas"]:
        refusals, answers, findings = check_area(folder, area, ledgers, verdicts)
        result.refusals += refusals
        result.answers += answers
        known |= findings
    result.refusals += verdict_refusals(known, verdicts)
    result.kept = sum(1 for verdict in verdicts.values() if verdict.get("verdict") == KEPT)
    return result, None


def passed_line(result: GateResult) -> str:
    """Write the line that says the gate passed, with its counts."""
    return f"passed: {result.areas} areas, {result.answers} answers, {result.kept} findings kept"


def result_lines(result: GateResult) -> List[str]:
    """Give the lines that report a gate's result: one for each refusal, or the line that says it passed."""
    return list(result.refusals) if result.refusals else [passed_line(result)]


def check_gate_files(inventory_file: Path, ledgers: Path) -> Tuple[Optional[GateResult], Optional[str]]:
    """Read an inventory file and check the ledger folder against it, giving the result, or None and the problem for an inventory that cannot be read or used, or a ledger folder that is missing."""
    inventory, problem = read_json_document(Path(inventory_file))
    if problem:
        return None, f"the inventory {inventory_file} {problem}"
    return check_gate(inventory, Path(ledgers))


# CORE - COMMAND LINE ---------------------------------------------------------------- #


def parse_gate_arguments(program: str, argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line of a gate script: the inventory file of a run, and its folder of ledgers and verdicts."""
    parser = argparse.ArgumentParser(prog=program, description="Check the ledgers of an audit run against its inventory.")
    parser.add_argument("inventory", help="the inventory file of the run")
    parser.add_argument("ledgers", help="the folder of the ledgers and the verdicts")
    return parser.parse_args(list(argv))

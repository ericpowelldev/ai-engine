"""usage_ledger.py: the form of the usage ledger, and the functions that build, read, and join its lines.

A ledger line is one JSON object for one prompt of a session or for one worker. Two lines with the same session and prompt, or the same session and worker, belong together: a transcript can gain entries after the line of its turn was written, and a reader joins them.
It reads nothing but the ledger files it is given.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from lib.transcripts.model import Call, Thread, TokenWeights, add_up, peak_context

# CONSTANTS ---------------------------------------------------------------- #

LEDGER_SUFFIX = ".jsonl"
KIND_PROMPT = "prompt"
KIND_WORKER = "worker"
LABEL_KEYS = ("profile", "project", "flow")
# The keys of a line in order. `worker` and `worker_type` are in a worker's line only.
LINE_KEYS = (
    "kind",
    "session",
    "prompt",
    "worker",
    "worker_type",
    "time",
    *LABEL_KEYS,
    "model",
    "calls",
    "input",
    "cache_write",
    "cache_read",
    "output",
    "weighted",
    "peak_context",
    "procedures",
    "files_read",
    "files_reread",
    "tool_output",
)
FIGURE_KEYS = LINE_KEYS[LINE_KEYS.index("model") :]
TOKEN_KEYS = ("input", "cache_write", "cache_read", "output")
MONTH_FORMAT = "%Y-%m"
END_OF_TIME = "\uffff"

# HELPERS - FIGURES ---------------------------------------------------------------- #


def rounded_weighted(weighted: float) -> float:
    """Give a weighted figure as a line keeps it, rounded to one decimal."""
    return round(weighted, 1)


def sorted_files(files: Dict[str, List[int]]) -> List[dict]:
    """Give the files as `files_read` entries: most reads first, then by path."""
    ordered = sorted(files.items(), key=lambda item: (-item[1][0], item[0]))
    return [{"path": path, "reads": counts[0], "chars": counts[1]} for path, counts in ordered]


def build_figures(
    model: str,
    calls: int,
    tokens: Tuple[int, int, int, int],
    weighted: float,
    peak: int,
    procedures: List[str],
    files: Dict[str, List[int]],
    tool_output: Dict[str, int],
) -> dict:
    """Give the figure keys of a line from their parts, with `files_reread` worked out."""
    files_read = sorted_files(files)
    return {
        "model": model,
        "calls": calls,
        "input": tokens[0],
        "cache_write": tokens[1],
        "cache_read": tokens[2],
        "output": tokens[3],
        "weighted": rounded_weighted(weighted),
        "peak_context": peak,
        "procedures": procedures,
        "files_read": files_read,
        "files_reread": [entry["path"] for entry in files_read if entry["reads"] > 1],
        "tool_output": tool_output,
    }


def figures(thread: Thread, prompt: Optional[int], weights: TokenWeights) -> dict:
    """Give the figure keys for the items of one prompt, or for every item when the prompt is None, with the tokens weighted by the reader's weights."""
    calls = [call for call in thread.calls if prompt is None or call.prompt == prompt]
    tokens = add_up(calls)
    models = Counter(call.model for call in calls)
    files: Dict[str, List[int]] = {}
    for read in thread.file_reads:
        if prompt is None or read.prompt == prompt:
            files.setdefault(read.path, [0, 0])[0] += 1
    tool_output: Dict[str, int] = {}
    for result in thread.tool_results:
        if prompt is None or result.prompt == prompt:
            tool_output[result.tool] = tool_output.get(result.tool, 0) + result.chars
            if result.path:
                files.setdefault(result.path, [0, 0])[1] += result.chars
    procedures = list(dict.fromkeys(use.name for use in thread.procedures if prompt is None or use.prompt == prompt))
    return build_figures(
        models.most_common(1)[0][0] if calls else "",
        tokens.calls,
        (tokens.input_tokens, tokens.cache_write_tokens, tokens.cache_read_tokens, tokens.output_tokens),
        tokens.weighted(weights),
        peak_context(calls),
        procedures,
        files,
        tool_output,
    )


def subtract_call(current: dict, call: Call, weights: TokenWeights) -> dict:
    """Give the figures without one call's tokens, weighted by the reader's weights. The result can hold negative tokens, which correct a call that was counted before."""
    tokens = (
        current["input"] - call.input_tokens,
        current["cache_write"] - call.cache_write_tokens,
        current["cache_read"] - call.cache_read_tokens,
        current["output"] - call.output_tokens,
    )
    result = {key: current[key] for key in FIGURE_KEYS}
    result.update(zip(TOKEN_KEYS, tokens))
    result["calls"] = current["calls"] - 1
    result["weighted"] = rounded_weighted(current["weighted"] - add_up([call]).weighted(weights))
    return result


def merge_figures(first: dict, second: dict) -> dict:
    """Give the sum of two figure sets: calls, tokens, and weighted figures added, the larger peak, and the files and tool output added by name."""
    files: Dict[str, List[int]] = {}
    for entry in first["files_read"] + second["files_read"]:
        counts = files.setdefault(entry["path"], [0, 0])
        counts[0] += entry["reads"]
        counts[1] += entry["chars"]
    tool_output = dict(first["tool_output"])
    for tool, chars in second["tool_output"].items():
        tool_output[tool] = tool_output.get(tool, 0) + chars
    model = second["model"] if second["calls"] > first["calls"] or not first["model"] else first["model"]
    return build_figures(
        model,
        first["calls"] + second["calls"],
        tuple(first[key] + second[key] for key in TOKEN_KEYS),  # type: ignore[arg-type]
        first["weighted"] + second["weighted"],
        max(first["peak_context"], second["peak_context"]),
        list(dict.fromkeys(first["procedures"] + second["procedures"])),
        files,
        tool_output,
    )


def has_content(current: dict) -> bool:
    """Say whether figures hold anything worth a line."""
    return bool(current["calls"] or any(current[key] for key in TOKEN_KEYS) or current["procedures"] or current["files_read"] or current["tool_output"])


def figures_of(source: dict) -> dict:
    """Give the figure keys of a dict that holds them."""
    return {key: source[key] for key in FIGURE_KEYS}


# HELPERS - READING ---------------------------------------------------------------- #


def month_overlaps(path: Path, since: Optional[date], until: Optional[date]) -> bool:
    """Say whether a month file can hold lines in the range. A line's date is in UTC and its file's month is local, so the range is widened by a day."""
    try:
        first = datetime.strptime(path.stem, MONTH_FORMAT).date()
    except ValueError:
        return True
    last = (first + timedelta(days=32)).replace(day=1) - timedelta(days=1)
    return (until is None or first - timedelta(days=1) <= until) and (since is None or last + timedelta(days=1) >= since)


def is_count(value: object) -> bool:
    """Say whether a value is a number that a figure can hold."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def is_file_entry(entry: object) -> bool:
    """Say whether a value is one `files_read` entry."""
    return isinstance(entry, dict) and isinstance(entry.get("path"), str) and is_count(entry.get("reads")) and is_count(entry.get("chars"))


def is_ledger_line(line: object) -> bool:
    """Say whether a parsed value has every key that joining and reading a line index, each of its type."""
    if not isinstance(line, dict) or not all(key in line for key in FIGURE_KEYS):
        return False
    tool_output = line["tool_output"]
    return (
        isinstance(line["model"], str)
        and all(is_count(line[key]) for key in ("calls", *TOKEN_KEYS, "weighted", "peak_context"))
        and isinstance(line["procedures"], list)
        and all(isinstance(name, str) for name in line["procedures"])
        and isinstance(line["files_read"], list)
        and all(is_file_entry(entry) for entry in line["files_read"])
        and isinstance(line["files_reread"], list)
        and isinstance(tool_output, dict)
        and all(isinstance(tool, str) and is_count(chars) for tool, chars in tool_output.items())
    )


def in_range(line: dict, since: Optional[date], until: Optional[date]) -> bool:
    """Say whether a line's day is inside the range, where a line with no day is outside any range."""
    if not (since or until):
        return True
    day = line["time"][:10] if isinstance(line.get("time"), str) else ""
    low, high = (since.isoformat() if since else ""), (until.isoformat() if until else END_OF_TIME)
    return bool(day) and low <= day <= high


# CORE - READING ---------------------------------------------------------------- #


def read_ledger(folder: Path, since: Optional[date] = None, until: Optional[date] = None) -> Tuple[List[dict], int]:
    """Give the lines of a ledger folder in the date range, and the number of lines that are no ledger line, which are skipped."""
    lines: List[dict] = []
    skipped = 0
    for path in sorted(Path(folder).glob(f"*{LEDGER_SUFFIX}")):
        if not month_overlaps(path, since, until):
            continue
        for text in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if not text.strip():
                continue
            try:
                line = json.loads(text)
            except ValueError:
                skipped += 1
                continue
            if not is_ledger_line(line):
                skipped += 1
            elif in_range(line, since, until):
                lines.append(line)
    return lines, skipped


def line_key(line: dict) -> tuple:
    """Give the key of a line: a prompt's kind, session, and number, or a worker's kind, session, and id."""
    if line.get("kind") == KIND_WORKER:
        return (KIND_WORKER, line.get("session"), line.get("worker"))
    return (KIND_PROMPT, line.get("session"), line.get("prompt"))


def merge_lines(lines: List[dict]) -> List[dict]:
    """Join the lines of one key, in the order of first appearance, keeping the earliest time."""
    merged: Dict[tuple, dict] = {}
    for line in lines:
        key = line_key(line)
        first = merged.get(key)
        if first is None:
            merged[key] = dict(line)
            continue
        first.update(merge_figures(figures_of(first), figures_of(line)))
        times = [value for value in (first.get("time"), line.get("time")) if isinstance(value, str) and value]
        first["time"] = min(times) if times else ""
        first["prompt"] = first.get("prompt") or line.get("prompt")
    return list(merged.values())

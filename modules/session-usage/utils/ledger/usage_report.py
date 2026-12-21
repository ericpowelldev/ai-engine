"""usage_report.py: report where the tokens of the sessions in the usage ledger went.

Usage: run.sh run <entry name> usage-report [--ledger <folder>] [--wired <folder>] [--by session|prompt|procedure|flow|file|worker|trend] [--session <id or its start>] [--since YYYY-MM-DD] [--until YYYY-MM-DD] [--top <n>]
The ledger is the folder given with `--ledger`, else the one that the usage settings file of the wired folder names: the folder given with `--wired`, else the session's.
It reads only the ledger, never a transcript, joins the lines of one prompt or one worker, and prints a header line and one table. It changes nothing. Weighted tokens are an estimate.
Tables, chosen with `--by`: session (the default), prompt (of one session, so it needs `--session`), procedure, flow (the flow each line was made under), file, worker, and trend (per week).
Exit codes: 0 when it ran, also with no lines in the range, and 2 when it cannot run: an option that does not parse, `--by prompt` without `--session`, or no ledger known.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Callable, Dict, Hashable, List, Mapping, Optional, Tuple

from lib.files.python_file import load_python_file

usage_ledger = load_python_file(Path(__file__).resolve().parent / "usage_ledger.py", once=True)
report_format = load_python_file(Path(__file__).resolve().parent / "report_format.py", once=True)
render_table = report_format.render_table
share = report_format.share
whole = report_format.whole
usage_settings = load_python_file(Path(__file__).resolve().parent / "usage_settings.py", once=True)
LEDGER_FOLDER_KEY = usage_settings.LEDGER_FOLDER_KEY
script_usage_settings = usage_settings.script_usage_settings
wired_folder_of = usage_settings.wired_folder_of

# TYPES ---------------------------------------------------------------- #


class ReportError(Exception):
    """A problem that stops the script from running, printed on the error output."""


class ReportParser(argparse.ArgumentParser):
    """A parser that raises a `ReportError` instead of exiting."""

    def error(self, message: str):
        """Raise the message as a ReportError, so that a bad argument ends the run with a message."""
        raise ReportError(message)


# CONSTANTS ---------------------------------------------------------------- #

BY_CHOICES = ("session", "prompt", "procedure", "flow", "file", "worker", "trend")
TOP = 10
SESSION_ID_SHOWN = 8
NOTHING = "(none)"
ERROR_EXIT = 2

# HELPERS - LINES ---------------------------------------------------------------- #


def positive_count(text: str) -> int:
    """Give a count of rows above zero, from the command line."""
    number = int(text)
    if number < 1:
        raise ValueError(text)
    return number


def is_worker(line: dict) -> bool:
    """Say whether a line is a worker's."""
    return line.get("kind") == usage_ledger.KIND_WORKER


def weighted(line: dict) -> float:
    """Give the weighted tokens of a line."""
    value = line.get("weighted")
    return value if isinstance(value, (int, float)) else 0


def total_weighted(lines: List[dict]) -> float:
    """Give the weighted tokens of some lines."""
    return sum(weighted(line) for line in lines)


def session_of(line: dict) -> str:
    """Give the session id that a line belongs to."""
    return str(line.get("session", ""))


def day_of(line: dict) -> Optional[date]:
    """Give the date a line's time starts with, or None."""
    text = line.get("time")
    try:
        return date.fromisoformat(text[:10]) if isinstance(text, str) else None
    except ValueError:
        return None


def rereads_of(line: dict) -> int:
    """Give the reads of a line's files beyond the first of each."""
    return sum(max(entry.get("reads", 0) - 1, 0) for entry in line.get("files_read", []))


def largest_tool_output(line: dict) -> Tuple[str, int]:
    """Give the tool with the most output characters in a line, with them, or an empty name and 0."""
    outputs = line.get("tool_output") or {}
    return max(outputs.items(), key=lambda item: item[1], default=("", 0))


def count_of(line: dict, key: str) -> int:
    """Give a whole number of a line, or 0."""
    value = line.get(key)
    return value if isinstance(value, int) else 0


def session_count(lines: List[dict]) -> int:
    """Give the number of sessions that some lines belong to."""
    return len({session_of(line) for line in lines})


def prompt_count(lines: List[dict]) -> int:
    """Give the number of prompt lines among some lines."""
    return sum(1 for line in lines if not is_worker(line))


def prompt_lines(lines: List[dict]) -> List[dict]:
    """Give the prompt lines among some lines, by prompt number."""
    return sorted((line for line in lines if not is_worker(line)), key=lambda line: count_of(line, "prompt"))


def shown_weighted(lines: List[dict]) -> int:
    """Give the weighted tokens of some lines rounded as a table shows them, so that rows showing the same figure sort by name."""
    return round(total_weighted(lines))


def skipped_lines(skipped: int) -> List[str]:
    """Give the line that counts the ledger lines that did not parse, when there are any."""
    return [f"{skipped} ledger lines did not parse and were skipped."] if skipped else []


def by_session(lines: List[dict]) -> Dict[str, List[dict]]:
    """Give the lines grouped by session, in the order of first appearance."""
    groups: Dict[str, List[dict]] = {}
    for line in lines:
        groups.setdefault(session_of(line), []).append(line)
    return groups


def worker_share(lines: List[dict]) -> str:
    """Give the share of the lines' weighted tokens that worker lines hold."""
    return share(total_weighted([line for line in lines if is_worker(line)]), total_weighted(lines))


def percent(part: float, total: float) -> str:
    """Give a share as a whole percentage, `0%` when the total is zero."""
    return f"{round(100 * part / total) if total else 0}%"


def week_of(line: dict) -> str:
    """Give the ISO week of a line as `YYYY-Www`, or an empty text when its time is unknown."""
    day = day_of(line)
    if day is None:
        return ""
    year, week, _ = day.isocalendar()
    return f"{year}-W{week:02d}"


def grouped_table(
    header: List[str],
    lines: List[dict],
    names_of: Callable[[dict], List[Hashable]],
    row_of: Callable[[Hashable, List[dict]], List[str]],
    order: Callable[[Hashable, List[dict]], tuple],
    top: int,
) -> List[str]:
    """Give a table with one row per name that the lines give, ordered and cut to the top rows."""
    groups: Dict[Hashable, List[dict]] = {}
    for line in lines:
        for name in names_of(line):
            groups.setdefault(name, []).append(line)
    ordered = sorted(groups.items(), key=lambda item: order(*item))
    rows = [row_of(name, group) for name, group in ordered[:top]]
    return render_table([header] + rows) if rows else [NOTHING]


# CORE - TABLES ---------------------------------------------------------------- #


def session_rows(lines: List[dict]) -> List[List[str]]:
    """Give one row per session, newest first."""
    rows = []
    for session, group in by_session(lines).items():
        days = [day for day in map(day_of, group) if day is not None]
        first = min(days) if days else None
        profile = next((line["profile"] for line in group if line.get("profile")), "-")
        rows.append(
            (
                first or date.min,
                session,
                [
                    session[:SESSION_ID_SHOWN],
                    first.isoformat() if first else "-",
                    profile,
                    whole(prompt_count(group)),
                    whole(len(group) - prompt_count(group)),
                    whole(total_weighted(group)),
                    worker_share(group),
                    whole(max(count_of(line, "peak_context") for line in group)),
                    whole(sum(rereads_of(line) for line in group)),
                ],
            )
        )
    rows.sort(key=lambda row: (row[0], row[1]), reverse=True)
    return [row[2] for row in rows]


def session_table(lines: List[dict], top: int) -> List[str]:
    """Give the sessions table."""
    header = ["session", "date", "profile", "prompts", "workers", "weighted", "worker share", "peak context", "re-reads"]
    return render_table([header] + session_rows(lines)[:top])


def prompt_table(lines: List[dict], top: int) -> List[str]:
    """Give the prompts of one session, by number."""
    workers: Counter = Counter()
    for line in lines:
        if is_worker(line):
            workers[count_of(line, "prompt")] += weighted(line)
    rows = [["prompt", "time", "model", "calls", "weighted", "workers", "peak context", "procedures", "largest tool output"]]
    for line in prompt_lines(lines)[:top]:
        tool, chars = largest_tool_output(line)
        number = count_of(line, "prompt")
        rows.append(
            [
                str(number),
                str(line.get("time", "")),
                str(line.get("model") or "-"),
                whole(count_of(line, "calls")),
                whole(weighted(line)),
                whole(workers[number]),
                whole(count_of(line, "peak_context")),
                ", ".join(line.get("procedures", [])) or "-",
                f"{tool} {whole(chars)}" if tool else "-",
            ]
        )
    return render_table(rows)


def procedure_table(lines: List[dict], top: int) -> List[str]:
    """Give the procedures, by the weighted tokens of the lines that ran each."""
    return grouped_table(
        ["procedure", "prompts", "sessions", "weighted"],
        lines,
        lambda line: list(dict.fromkeys(line.get("procedures", []))),
        lambda name, group: [name, whole(prompt_count(group)), whole(session_count(group)), whole(total_weighted(group))],
        lambda name, group: (-shown_weighted(group), name),
        top,
    )


def flow_table(lines: List[dict], top: int) -> List[str]:
    """Give the flows, by weighted tokens, with their share of all. A line made under no flow counts under `(none)`."""
    total = total_weighted(lines)
    return grouped_table(
        ["flow", "prompts", "weighted", "share"],
        lines,
        lambda line: [line.get("flow") or NOTHING],
        lambda name, group: [name, whole(prompt_count(group)), whole(total_weighted(group)), share(total_weighted(group), total)],
        lambda name, group: (-shown_weighted(group), name),
        top,
    )


def file_table(lines: List[dict], top: int) -> List[str]:
    """Give the files read, most reads first."""
    reads: Dict[str, List[int]] = {}
    sessions: Dict[str, set] = {}
    for line in lines:
        for entry in line.get("files_read", []):
            counts = reads.setdefault(entry["path"], [0, 0, 0])
            counts[0] += entry.get("reads", 0)
            counts[1] += max(entry.get("reads", 0) - 1, 0)
            counts[2] += entry.get("chars", 0)
            sessions.setdefault(entry["path"], set()).add(session_of(line))
    ordered = sorted(reads.items(), key=lambda item: (-round(item[1][0]), item[0]))
    rows = [[path, whole(counts[0]), whole(counts[1]), whole(len(sessions[path])), whole(counts[2])] for path, counts in ordered[:top]]
    return render_table([["file", "reads", "re-reads", "sessions", "chars"]] + rows) if rows else [NOTHING]


def worker_table(lines: List[dict], top: int) -> List[str]:
    """Give the workers by type and model, by weighted tokens."""
    total = total_weighted(lines)
    return grouped_table(
        ["worker type", "model", "runs", "weighted", "share of all"],
        [line for line in lines if is_worker(line)],
        lambda line: [(line.get("worker_type") or "-", line.get("model") or "-")],
        lambda name, group: [name[0], name[1], whole(len(group)), whole(total_weighted(group)), share(total_weighted(group), total)],
        lambda name, group: (-shown_weighted(group), name[0], name[1]),
        top,
    )


def trend_table(lines: List[dict], top: int) -> List[str]:
    """Give the last weeks, oldest first."""
    weeks: Dict[str, List[dict]] = {}
    for line in lines:
        week = week_of(line)
        if week:
            weeks.setdefault(week, []).append(line)
    rows = []
    for week in sorted(weeks)[-top:]:
        group = weeks[week]
        prompts = prompt_count(group)
        rows.append([week, whole(session_count(group)), whole(prompts), whole(total_weighted(group)), whole(total_weighted(group) / prompts) if prompts else "-", worker_share(group)])
    return render_table([["week", "sessions", "prompts", "weighted", "per prompt", "worker share"]] + rows) if rows else [NOTHING]


# CORE - HEADER ---------------------------------------------------------------- #


def header_lines(lines: List[dict], skipped: int) -> List[str]:
    """Give the header line, and the line that counts skipped ledger lines."""
    days = sorted(day.isoformat() for day in map(day_of, lines) if day is not None)
    workers = [line for line in lines if is_worker(line)]
    total = total_weighted(lines)
    header = (
        f"Usage ledger, {days[0] if days else '-'} to {days[-1] if days else '-'}: "
        f"{session_count(lines)} sessions, {prompt_count(lines)} prompts, {len(workers)} worker runs, "
        f"{whole(total)} weighted tokens, workers {percent(total_weighted(workers), total)} of them."
    )
    return [header] + skipped_lines(skipped)


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def parse_arguments(argv: Optional[List[str]]) -> argparse.Namespace:
    """Read the command line."""
    parser = ReportParser(prog="usage-report", description="Report where the tokens of the sessions in the usage ledger went, from the ledger alone.")
    parser.add_argument("--ledger", help="the ledger's folder, in place of the one the usage settings name")
    parser.add_argument("--wired", help="the wired folder whose usage settings name the ledger, in place of the session's")
    parser.add_argument("--by", choices=BY_CHOICES, default="session", help="the table to print")
    parser.add_argument("--session", help="one session, by its id or the start of it")
    parser.add_argument("--since", type=date.fromisoformat, help="the first day, as YYYY-MM-DD")
    parser.add_argument("--until", type=date.fromisoformat, help="the last day, as YYYY-MM-DD")
    parser.add_argument("--top", type=positive_count, default=TOP, help="the most rows a table prints, at least 1")
    return parser.parse_args(argv)


def ledger_folder(args: argparse.Namespace, environ: Mapping[str, str]) -> Path:
    """Give the ledger's folder: the one given, else the one that the usage settings of the wired folder name."""
    if args.ledger:
        return Path(args.ledger)
    wired = wired_folder_of(args.wired, environ)
    settings = script_usage_settings(wired, environ) if wired is not None else None
    if settings is None:
        raise ReportError("No ledger is given, and no wired folder with a usable usage settings file is known.")
    return Path(settings[LEDGER_FOLDER_KEY])


def select_session(lines: List[dict], start: str) -> List[dict]:
    """Give the lines of the one session whose id starts with the text."""
    matched = [line for line in lines if session_of(line).startswith(start)]
    if session_count(matched) > 1:
        raise ReportError(f"The session start {start} matches more than one session.")
    return matched


def table_lines(args: argparse.Namespace, lines: List[dict]) -> List[str]:
    """Give the table that `--by` names."""
    tables = {
        "session": session_table,
        "prompt": prompt_table,
        "procedure": procedure_table,
        "flow": flow_table,
        "file": file_table,
        "worker": worker_table,
        "trend": trend_table,
    }
    return tables[args.by](lines, args.top)


def run(args: argparse.Namespace, environ: Mapping[str, str]) -> List[str]:
    """Do what the arguments ask, and give the lines to print."""
    if args.by == "prompt" and not args.session:
        raise ReportError("--by prompt needs --session.")
    found, skipped = usage_ledger.read_ledger(ledger_folder(args, environ), args.since, args.until)
    lines = usage_ledger.merge_lines(found)
    if args.session:
        lines = select_session(lines, args.session)
    if not lines:
        return ["No usage is recorded in that range."] + skipped_lines(skipped)
    return header_lines(lines, skipped) + [""] + table_lines(args, lines)


def main(argv: Optional[List[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Run the script and return its exit code: 0, or 2 when it could not run."""
    environ = os.environ if environ is None else environ
    try:
        lines = run(parse_arguments(argv), environ)
    except ReportError as error:
        print(f"usage-report: {error}", file=sys.stderr)
        return ERROR_EXIT
    print("\n".join(lines))
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    sys.exit(main())

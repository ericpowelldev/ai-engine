"""measure_session.py: report where the tokens of one session went, from its transcript and its workers' transcripts.

Usage: engine.py run <module path> measure-session [--transcript <file>] [--session <id>]
The transcript reader is the one that the usage settings file of the session's wired folder names. Without `--transcript`, the session is the one given with `--session`, else the current one, and its transcript is the one the collector last read for it.
The report is short plain text: the model calls and the tokens of each kind for the main session and for the workers, the workers by model and the costliest of them, the main session's context, the calls that rewrote the cache, the tool results by tool, the files read more than once, and the skills that ran. It reads files and changes nothing.
The limits `usage_workers`, `usage_tools`, and `usage_rereads` of `script_output` in the run's profile give how many costliest workers, tools, and files read more than once it lists.
Weighted tokens count each kind by the list-price ratio of a model call's tokens, which is an estimate.
Exit codes: 0 when it ran, and 2 when it cannot run, with a message on the error output.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Tuple

from lib.sessions.values import session_id_of
from lib.transcripts.model import Session, TokenWeights, add_up, peak_context
from lib.transcripts.readers import load_reader, token_weights

from ..report import ReportError, ReportParser, mean, render_table, report_limits, run_report, share, whole
from ..usage_settings import LEDGER_FOLDER_KEY, TRANSCRIPT_READER_KEY, script_usage_settings, session_wired_folder
from ..usage_state import session_transcript

# CONSTANTS ---------------------------------------------------------------- #

# A call rewrote the cache when its cache write is more than this share of its context.
CACHE_REWRITE_SHARE = 0.5
SCRIPT_NAME = "measure-session"
WORKERS_LIMIT = "usage_workers"
TOOLS_LIMIT = "usage_tools"
REREADS_LIMIT = "usage_rereads"
UNKNOWN_MODEL = "(unknown)"

# HELPERS ---------------------------------------------------------------- #


def thread_weighted(thread, weights: TokenWeights) -> float:
    """Give the weighted tokens of one thread's calls."""
    return add_up(thread.calls).weighted(weights)


def weighted_total(session, weights: TokenWeights) -> float:
    """Give the weighted tokens of the main session and the workers together."""
    return sum(thread_weighted(thread, weights) for thread in [session.main] + session.workers)


# CORE - READING THE SESSION ---------------------------------------------------------------- #


def read_settings_of(environ: Mapping[str, str]) -> dict:
    """Give the usage settings of the session's wired folder."""
    folder = session_wired_folder(environ)
    if folder is None:
        raise ReportError("No wired folder is known from the session, so no transcript reader is known.")
    settings = script_usage_settings(folder, environ)
    if settings is None:
        raise ReportError(f"The wired folder {folder} has no usable usage settings file for the entry this script was started under.")
    return settings


def transcript_path(settings: dict, transcript: Optional[str], session: Optional[str], environ: Mapping[str, str]) -> Path:
    """Give the transcript to measure: the file given, else the one the collector last read for the session given or the current one."""
    if transcript:
        return Path(transcript)
    session_id = session or session_id_of(environ)
    if not session_id:
        raise ReportError("No transcript or session is given, and the current session is not known.")
    found = session_transcript(Path(settings[LEDGER_FOLDER_KEY]), session_id)
    if found is None:
        raise ReportError(f"The ledger has read no transcript of the session {session_id}.")
    return found


def read_session(settings: dict, path: Path) -> Tuple[Session, TokenWeights]:
    """Read a session through the transcript reader that the settings name, and give it with the reader's weights."""
    if not path.is_file():
        raise ReportError(f"{path} is not a file.")
    try:
        reader = load_reader(settings[TRANSCRIPT_READER_KEY])
        return reader.read_session(path), token_weights(reader)
    except (ImportError, ValueError, OSError) as error:
        raise ReportError(str(error))


# CORE - REPORTING ---------------------------------------------------------------- #


def totals_lines(session, weights: TokenWeights) -> List[str]:
    """Give the model calls and tokens of the main session and of the workers, with each side's share."""
    main, workers = add_up(session.main.calls), add_up([call for thread in session.workers for call in thread.calls])
    total = main.weighted(weights) + workers.weighted(weights)
    rows = [["", "calls", "input", "cache write", "cache read", "output", "weighted", "share"]]
    for name, tokens in (("main", main), ("workers", workers)):
        rows.append(
            [
                name,
                whole(tokens.calls),
                whole(tokens.input_tokens),
                whole(tokens.cache_write_tokens),
                whole(tokens.cache_read_tokens),
                whole(tokens.output_tokens),
                whole(tokens.weighted(weights)),
                share(tokens.weighted(weights), total),
            ]
        )
    return render_table(rows)


def worker_model_lines(workers: list, total: float, weights: TokenWeights) -> List[str]:
    """Give the workers grouped by model, the costliest model first."""
    by_model: Dict[str, list] = {}
    for thread in workers:
        by_model.setdefault(thread.model, []).append(thread)
    rows = [["worker model", "count", "mean calls", "mean peak context", "weighted share"]]
    for model, threads in sorted(by_model.items(), key=lambda item: -sum(thread_weighted(thread, weights) for thread in item[1])):
        rows.append(
            [
                model or UNKNOWN_MODEL,
                str(len(threads)),
                f"{mean([len(thread.calls) for thread in threads]):.1f}",
                whole(mean([peak_context(thread.calls) for thread in threads])),
                share(sum(thread_weighted(thread, weights) for thread in threads), total),
            ]
        )
    return render_table(rows)


def costliest_worker_lines(workers: list, total: float, weights: TokenWeights, most: int) -> List[str]:
    """Give the costliest workers, one row each."""
    rows = [["costliest workers", "model", "calls", "peak context", "weighted share"]]
    for thread in sorted(workers, key=lambda thread: -thread_weighted(thread, weights))[:most]:
        rows.append([thread.name, thread.model or UNKNOWN_MODEL, str(len(thread.calls)), whole(peak_context(thread.calls)), share(thread_weighted(thread, weights), total)])
    return render_table(rows)


def worker_lines(session, weights: TokenWeights, most: int) -> List[str]:
    """Give the workers grouped by model, then the costliest ones singly."""
    if not session.workers:
        return ["workers: none"]
    total = weighted_total(session, weights)
    return worker_model_lines(session.workers, total, weights) + costliest_worker_lines(session.workers, total, weights, most)


def context_lines(main) -> List[str]:
    """Give the main session's context at its first call, its mean, and its peak, with its compactions."""
    contexts = [call.context for call in main.calls]
    if not contexts:
        return [f"main context: no model calls, compactions {main.compactions}"]
    return [f"main context: first call {whole(contexts[0])}, mean {whole(mean(contexts))}, peak {whole(max(contexts))}, compactions {main.compactions}"]


def cache_rewrite_lines(main) -> List[str]:
    """Give the main session's calls after the first that wrote more than a share of their context to the cache."""
    rewrites = [call for call in main.calls[1:] if call.context and call.cache_write_tokens > CACHE_REWRITE_SHARE * call.context]
    written = sum(call.cache_write_tokens for call in rewrites)
    return [f"cache rewrites: {len(rewrites)} calls, {whole(written)} tokens rewritten"]


def tool_lines(main, most_tools: int, most_rereads: int) -> List[str]:
    """Give the tool results by tool, largest first, and the files read more than once."""
    chars: Counter = Counter()
    counts: Counter = Counter()
    for result in main.tool_results:
        chars[result.tool] += result.chars
        counts[result.tool] += 1
    rows = [["tool results (main)", "results", "characters"]]
    for tool, size in chars.most_common(most_tools):
        rows.append([tool, whole(counts[tool]), whole(size)])
    lines = render_table(rows)
    rereads = [(path, count) for path, count in Counter(read.path for read in main.file_reads).most_common() if count > 1]
    for path, count in rereads[:most_rereads]:
        lines.append(f"read {count} times: {path}")
    if len(rereads) > most_rereads:
        lines.append(f"and {len(rereads) - most_rereads} more files read more than once")
    return lines


def skill_lines(session) -> List[str]:
    """Give the skills the session ran, with how often."""
    skills = Counter(use.name for thread in [session.main] + session.workers for use in thread.skills)
    if not skills:
        return ["skills run: none"]
    return ["skills run: " + ", ".join(f"{name} x{count}" for name, count in skills.most_common())]


def report_lines(path: Path, session, weights: TokenWeights, limits: Mapping[str, int]) -> List[str]:
    """Give the whole report."""
    return (
        [f"session {path.stem}", f"weighted is an estimate: {weights.text}", ""]
        + totals_lines(session, weights)
        + [""]
        + worker_lines(session, weights, limits[WORKERS_LIMIT])
        + [""]
        + context_lines(session.main)
        + cache_rewrite_lines(session.main)
        + [""]
        + tool_lines(session.main, limits[TOOLS_LIMIT], limits[REREADS_LIMIT])
        + [""]
        + skill_lines(session)
    )


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def parse_arguments(argv: Optional[List[str]]) -> argparse.Namespace:
    """Read the command line."""
    parser = ReportParser(prog=SCRIPT_NAME, description="Report where the tokens of one session went.")
    parser.add_argument("--transcript", help="the session's transcript file")
    parser.add_argument("--session", help="the session's identifier, in place of the current session")
    return parser.parse_args(argv)


def measure(argv: Optional[List[str]], environ: Mapping[str, str]) -> List[str]:
    """Do what the arguments ask, and give the lines to print."""
    args = parse_arguments(argv)
    settings = read_settings_of(environ)
    path = transcript_path(settings, args.transcript, args.session, environ)
    session, weights = read_session(settings, path)
    limits = report_limits(SCRIPT_NAME, environ, WORKERS_LIMIT, TOOLS_LIMIT, REREADS_LIMIT)
    return report_lines(path, session, weights, limits)


def main(argv: Optional[List[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Run the script and return its exit code: 0, or 2 when it could not run."""
    environ = os.environ if environ is None else environ
    return run_report(SCRIPT_NAME, lambda: measure(argv, environ))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    sys.exit(main())

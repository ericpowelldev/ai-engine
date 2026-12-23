"""find_mentions.py: print each line that mentions a name, over the loaded modules, the session's profiles, and the engine. It writes nothing.

A name matches whole and ignoring case: `entry` is not found in `entry_context` or `re-entry`. Each name has its own lines, grouped by file with the file's count, and the lines printed of one name stop at the limit, `--limit` or else the limit `script_output.mention_lines` of the profile. A long line is cut to `script_output.mention_line_chars` characters. Hidden files and folders inside a searched folder, Python's caches, and files that are not UTF-8 text are left out.

Usage: engine.py run <module path> find-mentions [--limit <lines>] <name>...
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path
from typing import Iterator, List, Mapping, Optional, Pattern, Sequence, Set, Tuple

from baseline.features.issues.issues import Issues
from baseline.features.profiles.resolve import ResolvedProfile
from baseline.features.entry.script_output import USAGE_EXIT_CODE, say
from baseline.features.entry.script_session import ScriptSessionError, resolve_script_profile, script_engine_root, script_limits
from lib.documents.item import visible_items
from lib.options.limits import ONE_OR_MORE

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "find_mentions"
# The group of the script's limits, and the names of its two.
LIMITS_GROUP = "script_output"
LINES_LIMIT = "mention_lines"
LINE_CHARS_LIMIT = "mention_line_chars"
CUT_MARK = "..."
# The characters that continue a name, so that a match beside one is part of a longer name.
NAME_CHARACTER = r"[\w-]"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line, exiting with the usage code for an empty name or a negative limit."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Print each line that mentions a name, writing nothing.")
    parser.add_argument("names", nargs="+", metavar="name", help="a name to find, quoted when it has spaces")
    parser.add_argument("--limit", type=int, help=f"the most lines to print for one name (default: the limit {LIMITS_GROUP}.{LINES_LIMIT} of the profile)")
    arguments = parser.parse_args(list(argv))
    if (arguments.limit is not None and arguments.limit < 0) or not all(name.strip() for name in arguments.names):
        parser.error("a name is not empty, and the limit is not negative")
    return arguments


def name_pattern(name: str) -> Pattern[str]:
    """Give the pattern of a whole name: an end of the name that could continue has no such character beside it."""
    before = f"(?<!{NAME_CHARACTER})" if re.match(NAME_CHARACTER, name[0]) else ""
    after = f"(?!{NAME_CHARACTER})" if re.match(NAME_CHARACTER, name[-1]) else ""
    return re.compile(before + re.escape(name) + after, re.IGNORECASE)


def shortened(line: str, match_start: int, width: int) -> str:
    """Cut a long line to a window of the width around its match, marking each cut end."""
    start = max(0, min(match_start - width // 3, len(line) - width))
    end = start + width
    return f"{CUT_MARK if start else ''}{line[start:end].strip()}{CUT_MARK if end < len(line) else ''}"


def text_of(path: Path) -> Optional[str]:
    """Read a file as text, or give None when it cannot be read or is not text."""
    try:
        data = path.read_bytes()
        return None if b"\0" in data else data.decode("utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return None


# CORE - FILES ---------------------------------------------------------------- #


def searched_folders(engine_root: str, resolved: ResolvedProfile) -> List[str]:
    """Give the folders to search: the loaded modules, the profile's chain, a project's profile, and the engine, which comes last so that the limit is spent on the others first."""
    project = resolved.project_profile
    profiles = [*resolved.chain, *([project] if project is not None else [])]
    return [*(str(module.folder) for module in resolved.modules), *(str(profile.folder) for profile in profiles), engine_root]


def files_under(folder: Path, seen: Set[str]) -> Iterator[Path]:
    """Give each visible file of a folder at any depth, once across calls that share `seen`, however folders overlap or link."""
    real = os.path.realpath(folder)
    if real in seen:
        return
    seen.add(real)
    if os.path.isfile(real):
        yield folder
    elif os.path.isdir(real):
        for item in visible_items(folder):
            yield from files_under(item, seen)


def searched_texts(folders: Sequence[str]) -> List[Tuple[Path, List[str]]]:
    """Read every text file of the folders once, each as its path and its lines."""
    seen: Set[str] = set()
    found = ((path, text_of(path)) for folder in folders for path in files_under(Path(os.path.realpath(folder)), seen))
    return [(path, text.split("\n")) for path, text in found if text is not None]


# CORE - MENTIONS ---------------------------------------------------------------- #


def mentions_of(name: str, texts: Sequence[Tuple[Path, List[str]]], width: int) -> List[Tuple[Path, List[str]]]:
    """Give each file that names the name, with its `file:line: text` lines."""
    pattern = name_pattern(name)
    mentions = []
    for path, lines in texts:
        matches = ((number, line, pattern.search(line)) for number, line in enumerate(lines, start=1))
        hits = [f"{path}:{number}: {shortened(line.rstrip(), match.start(), width)}" for number, line, match in matches if match]
        if hits:
            mentions.append((path, hits))
    return mentions


def mention_lines(name: str, mentions: Sequence[Tuple[Path, List[str]]], limit: int) -> List[str]:
    """Give the lines of one name: each file's count, its mentions up to the limit, and what the limit left out."""
    total = sum(len(hits) for _path, hits in mentions)
    if not total:
        return [f"# {name}: nothing names it"]
    lines = [f"# {name}: {total} line(s) in {len(mentions)} file(s)"]
    left = limit
    for path, hits in mentions:
        lines += [f"{path}: {len(hits)}", *hits[:left]]
        left = max(0, left - len(hits))
    if total > limit:
        lines.append(f"Left out: {total - limit} line(s) over the limit of {limit}, counted above by file. Raise --limit to see them.")
    return lines


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None, engine_root: Optional[str] = None) -> int:
    """Print the mentions of each name for the session's profile, or print why it cannot and give 2."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    engine_root = script_engine_root(environ, engine_root)
    try:
        resolved = resolve_script_profile(environ, engine_root, Issues())
    except ScriptSessionError as error:
        say(SCRIPT_NAME, str(error))
        return USAGE_EXIT_CODE
    limits = script_limits(resolved, SCRIPT_NAME, LIMITS_GROUP, {LINES_LIMIT: ONE_OR_MORE, LINE_CHARS_LIMIT: ONE_OR_MORE})
    limit = limits[LINES_LIMIT] if arguments.limit is None else arguments.limit
    texts = searched_texts(searched_folders(engine_root, resolved))
    for name in arguments.names:
        mentions = mentions_of(name.strip(), texts, limits[LINE_CHARS_LIMIT])
        print("\n".join(mention_lines(name.strip(), mentions, limit)))
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())

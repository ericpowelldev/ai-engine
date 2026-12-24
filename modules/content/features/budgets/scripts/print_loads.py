"""print_loads.py: print each load of a wired folder with its size, its estimated tokens, and each of its caps with what is left below it, then each file's always-on total, then the warning of each one over a cap. A body that amendments added to has a soft cap on its own text and one on the whole.

With `--path` and `--after` it prints what a change to a wired file would give: each cap that the change counts toward, the size after it, and what is left below the cap, then the warning of each cap that it is over, which names the size to cut to. `--after` is a file with the new text, and `--before` a file with the text that it replaces, left out for added text. Both files hold only the text that the agent gets. With `--amendment` the change is to an amendment, so it counts toward the whole and the added characters, and not toward the own size.

The loads come from the loads file that the wiring wrote in the wired folder for the entry the script was started under, and nothing is changed. The wired folder is the session's.
With `--check` the exit code is 1 when a size is over a cap. A missing or unreadable loads file, a wrong argument, or a path with no load exits 2.

Usage: engine.py run <module path> loads [--check]
       engine.py run <module path> loads --path <wired file> --after <file> [--before <file>] [--amendment] [--check]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import List, Mapping, Optional, Sequence, Tuple

from baseline.features.issues.issues import module_text
from baseline.features.entry.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE, say
from baseline.features.entry.script_session import ScriptSessionError, script_wired_module_folder
from baseline.features.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.features.wired_folder.writer import PART_ALWAYS_ON, PART_DESCRIPTION
from lib.documents.documents import read_document
from lib.options.caps import cut_percent_in

from ..loads_file import LOADS_FILE_NAME, read_loads
from ..wiring.shared.limits import is_over_a_cap, over_text, own_size, total_over_text

# TYPES ---------------------------------------------------------------- #


class ChangeError(Exception):
    """The arguments of a change cannot be used, with the reason as its message."""


# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "loads"
# The key of a skill file's frontmatter that holds its description.
DESCRIPTION_KEY = "description"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the switches `--check` and `--amendment`, and the wired file and the text files of a change."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Print the loads of a wired folder, or what a change to one of its files would give.")
    parser.add_argument("--check", action="store_true", help="exit 1 when a size is over a cap")
    parser.add_argument("--path", help="the wired file that changes")
    parser.add_argument("--after", help="a file with the new text")
    parser.add_argument("--before", help="a file with the text that is replaced, left out for added text")
    parser.add_argument("--amendment", action="store_true", help="the change is to an amendment")
    arguments = parser.parse_args(list(argv))
    if (arguments.path is None) != (arguments.after is None):
        parser.error("--path and --after go together")
    if arguments.before is not None and arguments.path is None:
        parser.error("--before needs --path and --after")
    if arguments.amendment and arguments.path is None:
        parser.error("--amendment needs --path and --after")
    return arguments


def estimated_tokens(chars: int, chars_per_token: int) -> int:
    """Estimate the tokens of a text from its characters, rounded up."""
    return -(-chars // chars_per_token)


def cap_text(size: int, name: str, cap: int) -> str:
    """Write one cap with what is left below it, or how far a size is over it."""
    return f"{name} {cap} ({cap - size} left)" if size <= cap else f"{name} {cap} (over by {size - cap})"


def caps_text(judged: Mapping) -> str:
    """Write each cap of a judged load or total. A size over the hard cap has that cap alone."""
    size, own = judged["chars"], own_size(judged)
    soft, hard = judged["limit"], judged["hard_limit"]
    whole = judged["amended_limit"]
    added = size - own
    if hard is not None and size > hard:
        return cap_text(size, "hard cap", hard)
    found = []
    if judged.get("exempt"):
        found.append("exempt from the soft cap")
    elif soft is not None:
        found.append(cap_text(own, "soft cap", soft))
        if added or whole != soft:
            found.append(cap_text(size, "amended cap", whole))
    if hard is not None:
        found.append(cap_text(size, "hard cap", hard))
    return ", ".join(found) or "no cap of its own"


def load_module_text(load: Mapping) -> str:
    """Write a load's module as its folder with its label."""
    return module_text(load["module_folder"], load["module_label"])


def load_label(load: Mapping) -> str:
    """Name one load by its part, its kind where it has one, its content-type, module, and file."""
    part = f"{load['part']} ({load['kind']})" if load["kind"] else load["part"]
    return f"{part} of {load['content_type']} (module {load_module_text(load)}, {load['path']})"


def added_text(judged: Mapping) -> str:
    """Write how many characters of a judged load amendments added, or nothing when none count apart."""
    added = judged["chars"] - own_size(judged)
    return f" ({added} added by amendments)" if added else ""


def load_line(load: Mapping, chars_per_token: int) -> str:
    """Write one load: its name, size, estimated tokens, and caps, and whether it is over."""
    flag = " OVER" if load["over"] else ""
    return f"{load_label(load)}: {load['chars']} characters{added_text(load)}, about {estimated_tokens(load['chars'], chars_per_token)} tokens, {caps_text(load)}{flag}"


def total_line(total: Mapping, chars_per_token: int) -> str:
    """Write one file's always-on total with its caps, and whether it is over."""
    flag = " OVER" if total["over"] else ""
    return f"always-on text in {total['path']}: {total['chars']} characters, about {estimated_tokens(total['chars'], chars_per_token)} tokens, {caps_text(total)}{flag}"


def report_lines(data: Mapping) -> List[str]:
    """Give every line of the report: the loads, their sum, the always-on totals, how far below a cap a cut goes, then the warning of each load and total over a cap."""
    loads = data["loads"]
    total_chars = sum(load["chars"] for load in loads)
    chars_per_token = data["chars_per_token"]
    lines = [load_line(load, chars_per_token) for load in loads]
    lines.append(f"{len(loads)} loads, {total_chars} characters, about {estimated_tokens(total_chars, chars_per_token)} tokens")
    lines += [total_line(total, chars_per_token) for total in data["always_on_totals"]]
    cut_percent = cut_percent_in(data)
    if cut_percent is not None:
        lines.append(f"the size to cut to is the cap less {cut_percent}%, rounded down")
    lines += [over_text(load, load_module_text(load), cut_percent) for load in loads if load["over"]]
    lines += [total_over_text(total, cut_percent) for total in data["always_on_totals"] if total["over"]]
    return lines


def has_over(items: Sequence[Mapping]) -> bool:
    """Tell whether a load or an always-on total is over a cap."""
    return any(item["over"] for item in items)


# CORE - CHANGE ---------------------------------------------------------------- #


def wired_relative(path: str, wired_folder: Path) -> str:
    """Give a wired file's path from the wired folder, from an absolute path or one from that folder."""
    try:
        relative = os.path.relpath(os.path.realpath(wired_folder / path), os.path.realpath(wired_folder))
    except ValueError as error:
        raise ChangeError(f"{path} is not in the wired folder: {error}") from error
    return Path(relative).as_posix()


def read_text(path: str, option: str) -> str:
    """Read the text of one file of a change, without the line breaks that end it."""
    try:
        return Path(path).read_text(encoding="utf-8-sig").rstrip("\n")
    except (OSError, ValueError) as error:
        raise ChangeError(f"cannot read the file of {option}: {error}") from error


def counted_loads(loads: Sequence[Mapping], wired_file: Path, before: str) -> List[Mapping]:
    """Give the loads of a file that a change counts toward: those of the descriptions or of the other text, by where the replaced text is. Added text counts toward the other text, and toward a description only in a file that has nothing else."""
    descriptions = [load for load in loads if load["part"] == PART_DESCRIPTION]
    others = [load for load in loads if load["part"] != PART_DESCRIPTION]
    if not before:
        return others or descriptions
    metadata, body, problem = read_document(wired_file)
    if problem:
        raise ChangeError(f"{wired_file}: {problem}")
    description = (metadata or {}).get(DESCRIPTION_KEY, body)
    found = descriptions if before in description else []
    found += others if before in body else []
    if not found:
        raise ChangeError(f"the text of --before is in no measured text of {wired_file}")
    return found


def changed(judged: Mapping, delta: int, amendment: bool) -> Mapping:
    """Give a judged load or total with its size after a change, and whether it is then over a cap. A change to an amendment counts toward the added characters too, which never go below 0."""
    after = {**judged, "chars": judged["chars"] + delta}
    if amendment:
        after["added_chars"] = max(0, judged.get("added_chars", 0) + delta)
    return {**after, "over": is_over_a_cap(after)}


def change_report(data: Mapping, path: str, wired_folder: Path, before_file: Optional[str], after_file: str, amendment: bool) -> Tuple[List[str], bool]:
    """Give the lines of what a change to a wired file would give, and whether a size is then over a cap."""
    relative = wired_relative(path, wired_folder)
    loads = [load for load in data["loads"] if load["path"] == relative]
    if not loads:
        raise ChangeError(f"no load is measured in {path}")
    before = "" if before_file is None else read_text(before_file, "--before")
    if before_file is not None and not before:
        raise ChangeError("the file of --before is empty: leave --before out for added text")
    delta = len(read_text(after_file, "--after")) - len(before)
    counted = counted_loads(loads, wired_folder / relative, before)
    pieces = [load for load in counted if load["part"] == PART_ALWAYS_ON and not load["by_itself"]]
    in_several = sum(load["part"] == PART_ALWAYS_ON for load in counted) > 1 or len({load["part"] for load in counted}) > 1
    lines, judged = [], []
    cut_percent = cut_percent_in(data)
    for load in counted:
        after = changed(load, delta, amendment)
        if after["limit"] is None and after["hard_limit"] is None:
            continue
        note = " (counts only if the change is in this piece)" if in_several else ""
        lines.append(f"{load_label(load)}: {load['chars']} -> {after['chars']} characters{added_text(after)}, {caps_text(after)}{note}")
        judged.append((after, over_text(after, load_module_text(load), cut_percent)))
    for total in data["always_on_totals"]:
        if pieces and total["path"] == relative:
            after = changed(total, delta, amendment)
            lines.append(f"always-on text in {relative}: {total['chars']} -> {after['chars']} characters, {caps_text(after)}")
            judged.append((after, total_over_text(after, cut_percent)))
    lines += [f"after the change, {warning}" for _, warning in judged if warning]
    return lines, has_over([item for item, _ in judged])


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Print the loads of the wired folder, or what a change would give, and give the exit code."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    try:
        path = script_wired_module_folder(environ) / LOADS_FILE_NAME
    except ScriptSessionError as error:
        say(SCRIPT_NAME, str(error))
        return USAGE_EXIT_CODE
    data = read_loads(path)
    if data is None:
        say(SCRIPT_NAME, f"no readable {path}")
        return USAGE_EXIT_CODE
    if arguments.path is None:
        lines, over = report_lines(data), has_over([*data["loads"], *data["always_on_totals"]])
    else:
        try:
            lines, over = change_report(data, arguments.path, Path(environ[WIRED_FOLDER_VARIABLE]), arguments.before, arguments.after, arguments.amendment)
        except ChangeError as error:
            say(SCRIPT_NAME, str(error))
            return USAGE_EXIT_CODE
    for line in lines:
        print(line)
    return FAILURE_EXIT_CODE if arguments.check and over else 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())

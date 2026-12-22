"""figures.py: print the group `limits` of the status line from Claude's status line input: the context, then the five-hour and seven-day rate limits.

The status line's input, a JSON object, arrives on standard input. The context counts toward the auto-compact window when the environment sets one, else toward the model's context window. Input without figures prints nothing.

Usage: engine.py run --wired <wired folder> <module path> limits-line
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import sys
from typing import Any, Dict, Mapping, Optional

from lib.files.files import json_object_of
from lib.options.number_checks import is_number

from ...limits_line import UsageFigures, render_usage_line

# CONSTANTS ---------------------------------------------------------------- #

AUTO_COMPACT_WINDOW_VARIABLE = "CLAUDE_CODE_AUTO_COMPACT_WINDOW"
CONTEXT_USAGE_KEYS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")

# HELPERS ---------------------------------------------------------------- #


def number_at(data: Any, *path: str) -> Optional[float]:
    """Give the number at a path of keys, or None when the path is missing or holds no number."""
    for key in path:
        data = data.get(key) if isinstance(data, dict) else None
    return data if is_number(data) else None


# CORE - FIGURES ---------------------------------------------------------------- #


def context_limit(data: Dict[str, Any], environ: Mapping[str, str]) -> Optional[int]:
    """Give the limit that the context counts toward: the auto-compact window when one is set, else the model's context window, or None when neither is known."""
    window = environ.get(AUTO_COMPACT_WINDOW_VARIABLE, "")
    if window.isdigit() and int(window) > 0:
        return int(window)
    size = number_at(data, "context_window", "context_window_size")
    return int(size) if size and size > 0 else None


def context_tokens(data: Dict[str, Any]) -> Optional[float]:
    """Give the tokens in the context: the latest call's input, else the session's total input, or None when unknown."""
    window = data.get("context_window")
    current = window.get("current_usage") if isinstance(window, dict) else None
    if isinstance(current, dict):
        return sum(number_at(current, key) or 0 for key in CONTEXT_USAGE_KEYS)
    return number_at(data, "context_window", "total_input_tokens")


def figures_of(data: Dict[str, Any], environ: Mapping[str, str]) -> UsageFigures:
    """Read the figures of the part from the status line's input."""
    return UsageFigures(
        context_percent=number_at(data, "context_window", "used_percentage"),
        context_tokens=context_tokens(data),
        context_limit=context_limit(data, environ),
        five_hour_percent=number_at(data, "rate_limits", "five_hour", "used_percentage"),
        five_hour_resets_at=number_at(data, "rate_limits", "five_hour", "resets_at"),
        seven_day_percent=number_at(data, "rate_limits", "seven_day", "used_percentage"),
        seven_day_resets_at=number_at(data, "rate_limits", "seven_day", "resets_at"),
    )


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main() -> None:
    """Print the group for the input on standard input."""
    line = render_usage_line(figures_of(json_object_of(sys.stdin.read()), os.environ))
    if line:
        print(line)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    main()

"""limits_line.py: render the group of the status line that shows the limits from its figures: the context, then the five-hour and seven-day rate limits.

Each part is a label, the used percentage in a color that goes from green to red as it nears the limit, and a gray detail: the tokens of the context with their limit, or the time the limit resets. A part whose percentage is unknown is left out.
A brand's wiring reads that agent's status line input into `UsageFigures` and prints what `render_usage_line` gives.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Callable, List, Optional

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class UsageFigures:
    """What the part shows, each None when unknown: the share of the context in use with its tokens and the limit they count toward, and the share of each rate limit in use with the epoch time it resets."""

    context_percent: Optional[float] = None
    context_tokens: Optional[float] = None
    context_limit: Optional[int] = None
    five_hour_percent: Optional[float] = None
    five_hour_resets_at: Optional[float] = None
    seven_day_percent: Optional[float] = None
    seven_day_resets_at: Optional[float] = None


# CONSTANTS ---------------------------------------------------------------- #

GRAY = "\033[1;90m"
GREEN = "\033[1;92m"
RED = "\033[1;91m"
WHITE = "\033[1;97m"
YELLOW = "\033[1;93m"
RESET = "\033[0m"
PART_SEPARATOR = f"{WHITE} / "
CONTEXT_LABEL = "CTX"
FIVE_HOUR_LABEL = "5H"
SEVEN_DAY_LABEL = "7D"
# A used percentage above the first is yellow, and above the second is red.
USED_PERCENT_YELLOW = 60
USED_PERCENT_RED = 80

# HELPERS ---------------------------------------------------------------- #


def used_percent_color(used: float) -> str:
    """Give the color of a used percentage: green, then yellow, then red as it nears the limit."""
    return RED if used > USED_PERCENT_RED else YELLOW if used > USED_PERCENT_YELLOW else GREEN


def one_decimal(value: float) -> str:
    """Give a number with one decimal, and with no decimal when it is zero."""
    text = f"{value:.1f}"
    return text[:-2] if text.endswith(".0") else text


def format_tokens(tokens: float) -> str:
    """Give a token count compactly, such as `482`, `9.3k`, `33k`, `1.1m`, or `10m`. A value that rounds up to the next unit moves to it."""
    count = int(tokens + 0.5)
    if count < 1000:
        return str(count)
    thousands_tenths = int(count / 100 + 0.5) / 10
    if count < 10000 and thousands_tenths < 10:
        return one_decimal(thousands_tenths) + "k"
    thousands = int(count / 1000 + 0.5)
    if count < 1000000 and thousands < 1000:
        return f"{thousands}k"
    millions_tenths = int(count / 100000 + 0.5) / 10
    if count < 10000000 and millions_tenths < 10:
        return one_decimal(millions_tenths) + "m"
    return f"{int(count / 1000000 + 0.5)}m"


def format_clock(seconds: float) -> str:
    """Give an epoch time as a local clock time with no leading zero, such as `7:50pm`."""
    moment = datetime.fromtimestamp(seconds)
    return f"{moment.hour % 12 or 12}:{moment.minute:02d}{'am' if moment.hour < 12 else 'pm'}"


def format_date_and_clock(seconds: float) -> str:
    """Give an epoch time as a local date with no leading zeros and a clock time, such as `8/26 7:50pm`."""
    moment = datetime.fromtimestamp(seconds)
    return f"{moment.month}/{moment.day} {format_clock(seconds)}"


def usage_part(label: str, used: Optional[float], detail: str) -> str:
    """Give one part: a white label, the used percentage in its color, and a gray detail when there is one. Give an empty text without a percentage."""
    if used is None:
        return ""
    return f"{WHITE}{label} {used_percent_color(used)}{used:.0f}%" + (f"{GRAY} ({detail})" if detail else "")


# CORE - PARTS ---------------------------------------------------------------- #


def context_detail(figures: UsageFigures) -> str:
    """Give the tokens in the context and the limit they count toward, such as `33k/200k`, or the tokens alone when the limit is unknown."""
    if figures.context_tokens is None:
        return ""
    if figures.context_limit:
        return f"{format_tokens(figures.context_tokens)}/{format_tokens(figures.context_limit)}"
    return format_tokens(figures.context_tokens)


def limit_part(label: str, used: Optional[float], resets_at: Optional[float], clock: Callable[[float], str]) -> str:
    """Give the part of one rate limit: the share used, with the time it resets."""
    return usage_part(label, used, clock(int(resets_at)) if resets_at is not None else "")


def render_usage_line(figures: UsageFigures) -> str:
    """Give the part: the context, then the five-hour and seven-day rate limits, each when its percentage is known, ending in the reset code. Give an empty text when none is known."""
    parts: List[str] = [
        usage_part(CONTEXT_LABEL, figures.context_percent, context_detail(figures)),
        limit_part(FIVE_HOUR_LABEL, figures.five_hour_percent, figures.five_hour_resets_at, format_clock),
        limit_part(SEVEN_DAY_LABEL, figures.seven_day_percent, figures.seven_day_resets_at, format_date_and_clock),
    ]
    shown = PART_SEPARATOR.join(part for part in parts if part)
    return shown + RESET if shown else ""

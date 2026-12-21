"""Tests of the part `usage` of the status line: its parts in order, the colors, a part left out without its percentage, and the compact token counts."""

# IMPORTS ---------------------------------------------------------------- #

import re
import unittest
from pathlib import Path

from lib.files.python_file import load_python_file

USAGE_LINE_FOLDER = Path(__file__).resolve().parents[3] / "utils" / "usage_line"

usage_line = load_python_file(USAGE_LINE_FOLDER / "usage_line.py", once=True)
UsageFigures = usage_line.UsageFigures

# CONSTANTS ---------------------------------------------------------------- #

COLOR_CODE = re.compile(r"\033\[[0-9;]*m")
RESETS_AT = 1767261000
FIGURES = UsageFigures(
    context_percent=50,
    context_tokens=33000,
    context_limit=200000,
    five_hour_percent=usage_line.USED_PERCENT_RED + 1,
    five_hour_resets_at=RESETS_AT,
    seven_day_percent=usage_line.USED_PERCENT_YELLOW - 1,
    seven_day_resets_at=RESETS_AT,
)

# HELPERS ---------------------------------------------------------------- #


def plain(text: str) -> str:
    """Remove the color codes from a text."""
    return COLOR_CODE.sub("", text)


def labels(text: str) -> list:
    """Give the label of each part of a rendered line."""
    return [part.split()[0] for part in plain(text).split(" / ")]


# CORE - TESTS ---------------------------------------------------------------- #


class UsageLineTest(unittest.TestCase):
    def test_the_parts_are_the_context_then_the_two_limits_with_their_details(self) -> None:
        text = usage_line.render_usage_line(FIGURES)
        self.assertEqual(labels(text), [usage_line.CONTEXT_LABEL, usage_line.FIVE_HOUR_LABEL, usage_line.SEVEN_DAY_LABEL])
        self.assertIn(f"{usage_line.format_tokens(FIGURES.context_tokens)}/{usage_line.format_tokens(FIGURES.context_limit)}", plain(text))
        self.assertIn(usage_line.format_clock(RESETS_AT), plain(text))
        self.assertTrue(text.endswith(usage_line.RESET))

    def test_the_color_follows_how_near_the_limit_is(self) -> None:
        self.assertEqual(usage_line.used_percent_color(FIGURES.five_hour_percent), usage_line.RED)
        self.assertEqual(usage_line.used_percent_color(FIGURES.seven_day_percent), usage_line.GREEN)
        self.assertEqual(usage_line.used_percent_color((usage_line.USED_PERCENT_YELLOW + usage_line.USED_PERCENT_RED) / 2), usage_line.YELLOW)

    def test_a_part_without_its_percentage_is_left_out_and_no_figures_give_nothing(self) -> None:
        figures = UsageFigures(five_hour_percent=10, seven_day_percent=20)
        self.assertEqual(labels(usage_line.render_usage_line(figures)), [usage_line.FIVE_HOUR_LABEL, usage_line.SEVEN_DAY_LABEL])
        self.assertEqual(usage_line.render_usage_line(UsageFigures()), "")

    def test_the_context_without_a_limit_shows_its_tokens_alone(self) -> None:
        figures = UsageFigures(context_percent=5, context_tokens=482)
        self.assertEqual(usage_line.context_detail(figures), usage_line.format_tokens(482))

    def test_tokens_print_compactly_and_round_up_into_the_next_unit(self) -> None:
        cases = {482: "482", 9300: "9.3k", 9960: "10k", 33000: "33k", 999600: "1m", 1100000: "1.1m", 12000000: "12m"}
        for tokens, text in cases.items():
            with self.subTest(tokens=tokens):
                self.assertEqual(usage_line.format_tokens(tokens), text)


if __name__ == "__main__":
    unittest.main()

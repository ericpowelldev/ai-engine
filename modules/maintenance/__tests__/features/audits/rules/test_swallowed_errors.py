"""Tests of the audit `swallowed_errors`: a handler of every error that does nothing and gives no reason is a finding, and one that acts, names its error, or says why is none."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import List, Tuple

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

swallowed_errors = import_module_file(RULES_FOLDER / "swallowed_errors.py")

# CONSTANTS ---------------------------------------------------------------- #

# The part of a handler after the word `except`, which starts at line 5.
SWALLOWS = (
    " Exception:\n        pass",
    ":\n        pass",
    " BaseException:\n        return None",
    " (ValueError, Exception) as error:\n        return []",
    " builtins.Exception:\n        return None, dict()",
    " Exception:\n        rows = []",
    " Exception:  # noqa: BLE001\n        return",
    " Exception:  # noqa: BLE001, S110  # pragma: no cover\n        pass",
    " Exception:  # pylint: disable=broad-except\n        pass  # type: ignore[misc]",
    " Exception:  # ignored\n        pass",
)
FINE = (
    " Exception:  # a broken label never stops the shop\n        pass",
    " Exception:  # noqa: BLE001  a broken label never stops the shop\n        pass",
    " Exception:\n        # A broken label never stops the shop.\n        pass",
    " Exception:\n        pass  # a broken label never stops the shop",
    " ValueError:\n        pass",
    " Exception as error:\n        report(error)",
    " Exception:\n        raise",
    ' Exception:\n        return "no label"',
    " Exception:\n        clean_up()\n        return None",
)

# HELPERS ---------------------------------------------------------------- #


def findings_of(text: str) -> List[Tuple[int, str]]:
    """Give the line and the message of each finding on a file of a text."""
    with tempfile.TemporaryDirectory() as temporary:
        path = Path(temporary) / "label.py"
        path.write_text(text, encoding="utf-8")
        return [(finding.line, finding.message) for finding in swallowed_errors.swallowed_error_findings([path], Path(temporary))]


def handler_text(rest: str) -> str:
    """Give a function with one handler, from what follows its word `except`."""
    return f"def read_label(step):\n    rows = 1\n    try:\n        step()\n    except{rest}\n    return rows\n"


# CORE - TESTS ---------------------------------------------------------------- #


class SwallowedErrorsTest(unittest.TestCase):
    def test_a_broad_handler_that_does_nothing_and_gives_no_reason_is_found_with_its_function(self) -> None:
        for rest in SWALLOWS:
            with self.subTest(rest):
                found = findings_of(handler_text(rest))
                self.assertEqual([line for line, _message in found], [5])
                self.assertIn("read_label", found[0][1])

    def test_a_handler_that_says_why_names_its_error_or_acts_is_no_finding(self) -> None:
        for rest in FINE:
            with self.subTest(rest):
                self.assertEqual(findings_of(handler_text(rest)), [])

    def test_a_block_that_suppresses_every_error_is_found_unless_it_says_why(self) -> None:
        self.assertEqual([line for line, _message in findings_of("with contextlib.suppress(Exception):\n    step()\n")], [1])
        self.assertEqual(findings_of("with suppress(Exception):  # a broken label never stops the shop\n    step()\n"), [])
        self.assertEqual(findings_of("with suppress(KeyError):\n    step()\n"), [])


if __name__ == "__main__":
    unittest.main()

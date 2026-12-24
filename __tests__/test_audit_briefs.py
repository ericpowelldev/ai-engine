"""The two fixed briefs of an audit have every part of a brief and keep under its limit, so that the check of briefs gives no note on them."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import stock_limits
from baseline.features.modules.module_code import import_module_file
from baseline.file_names import ENGINE_ROOT, MODULES_FOLDER_NAME
from lib.documents.headings import section_text

MODULES_FOLDER = Path(ENGINE_ROOT) / MODULES_FOLDER_NAME

limit_rules = import_module_file(MODULES_FOLDER / "workers" / "features" / "limits" / "limit_rules.py")

# CONSTANTS ---------------------------------------------------------------- #

BRIEFS_DOCUMENT = MODULES_FOLDER / "maintenance" / "docs" / "audit-run.md"
BRIEF_HEADINGS = ("The reader's brief", "The second reader's brief")
WORKER = "worker-seedling"

# CORE - AUDIT BRIEFS TESTS ---------------------------------------------------------------- #


class AuditBriefsTest(unittest.TestCase):
    def test_both_fixed_briefs_give_no_note(self) -> None:
        text = BRIEFS_DOCUMENT.read_text(encoding="utf-8")
        for heading in BRIEF_HEADINGS:
            with self.subTest(brief=heading):
                self.assertIsNone(limit_rules.brief_verdict(WORKER, section_text(text, heading), stock_limits()["workers"]["brief"]))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()

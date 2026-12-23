"""Tests of the audit `unnamed_forms`: a form that a module's code uses and its maintenance document leaves out is a finding, and one that the document names, in whatever way, is none."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import List

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

unnamed_forms = import_module_file(RULES_FOLDER / "unnamed_forms.py")

# CONSTANTS ---------------------------------------------------------------- #

# The made-up library of forms: two forms, and a helper that one of them imports.
FORMS = {"bread_part.py": "from lib.forms.shared import rows\n", "oven_claim.py": "", "shared.py": "rows = []\n"}

# HELPERS ---------------------------------------------------------------- #


def forms_missing(code: str, section: str, pointed: str = "") -> List[str]:
    """Write an engine whose module has some code, a section on the forms, and a document, and give the form that each finding names."""
    with tempfile.TemporaryDirectory() as temporary:
        engine = Path(temporary)
        module = engine / "modules" / "shop"
        texts = {
            **{f"lib/forms/{name}": text for name, text in FORMS.items()},
            "modules/shop/till.py": code,
            "modules/shop/MAINTENANCE.md": f"# Maintaining shop\n\n## Tests\n\nThe bread_part has a test.\n\n## Forms that others rely on\n\n{section}\n\n## The engine's maintenance\n\nNothing.\n",
            "modules/shop/docs/forms.md": pointed,
        }
        for relative, text in texts.items():
            (engine / relative).parent.mkdir(parents=True, exist_ok=True)
            (engine / relative).write_text(text, encoding="utf-8")
        return [finding.message.split()[5] for finding in unnamed_forms.unnamed_form_findings([module / "till.py"], module, engine)]


# CORE - TESTS ---------------------------------------------------------------- #


class UnnamedFormsTest(unittest.TestCase):
    def test_a_form_that_the_code_imports_and_the_section_leaves_out_is_found(self) -> None:
        for code in ("from lib.forms.bread_part import rows", "from lib.forms import bread_part", "import lib.forms.bread_part", "def sell():\n    from lib.forms import bread_part"):
            with self.subTest(code=code):
                self.assertEqual(forms_missing(code, "None is handed or read."), ["bread_part"])

    def test_each_form_is_judged_by_itself(self) -> None:
        self.assertEqual(forms_missing("from lib.forms import bread_part, oven_claim", "The form `oven_claim`."), ["bread_part"])

    def test_a_form_that_is_named_in_whatever_way_is_no_finding(self) -> None:
        for section, pointed in (
            ("It hands the form `bread_part`.", ""),
            ("It hands one part for each bread of the shop.", ""),
            ("The handed forms of `docs/forms.md`.", "The form `bread_part` has rows."),
            ("Every form of `lib/forms/` counts.", ""),
        ):
            with self.subTest(section=section):
                self.assertEqual(forms_missing("from lib.forms import bread_part", section, pointed), [])

    def test_a_helper_of_the_forms_is_no_form(self) -> None:
        self.assertEqual(forms_missing("from lib.forms.shared import rows", "None is handed or read."), [])


if __name__ == "__main__":
    unittest.main()

"""Tests of the audit `library_users`: a file of the library that fewer than two parts use is a finding that names the one, and so is a file that runs a job."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import Dict, List

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

findings_rules = import_module_file(RULES_FOLDER / "findings.py")
library_users = import_module_file(RULES_FOLDER / "library_users.py")

# CONSTANTS ---------------------------------------------------------------- #

LIBRARY = {
    "lib/jars/shared.py": "from lib.jars.inner import seal\n",
    "lib/jars/inner.py": "",
    "lib/jars/single.py": '"""Used by one part, and named here."""\n',
}
PARTS = {
    "baseline/start.py": "from lib.jars.shared import fill\nfrom lib.jars import single\n",
    "modules/oven/features/bake.py": "def bake():\n    from lib.jars.shared import fill\n",
    "modules/oven/__tests__/test_bake.py": "from lib.jars.single import one\n",
    "modules/oven/__fixtures__/shelf.py": "from lib.jars.single import one\n",
}

# HELPERS ---------------------------------------------------------------- #


def findings_of(texts: Dict[str, str]) -> List[findings_rules.Finding]:
    """Write files into an engine's root, and give the findings on its library, for the baseline and the module folders written."""
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        for name, text in texts.items():
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_text(text or '"""A file."""\n', encoding="utf-8")
        return library_users.library_user_findings(sorted((root / "lib").rglob("*.py")), root, [root / "baseline", *sorted((root / "modules").iterdir())])


# CORE - TESTS ---------------------------------------------------------------- #


class LibraryUsersTest(unittest.TestCase):
    def test_a_file_that_one_part_uses_is_found_with_the_part_and_a_test_or_a_fixture_is_no_user(self) -> None:
        findings = findings_of({**LIBRARY, **PARTS})
        self.assertEqual([finding.path for finding in findings], ["lib/jars/single.py"])
        self.assertIn("only baseline ", findings[0].message)

    def test_a_file_reached_through_another_file_of_the_library_has_the_users_of_that_file(self) -> None:
        one_user = {**PARTS, "modules/oven/features/bake.py": ""}
        self.assertEqual({finding.path for finding in findings_of({**LIBRARY, **one_user})}, set(LIBRARY))

    def test_a_file_that_no_part_uses_is_found_even_where_the_library_does(self) -> None:
        findings = findings_of({**LIBRARY, **PARTS, "lib/jars/lonely.py": "from lib.jars.friend import one\n", "lib/jars/friend.py": ""})
        self.assertEqual({finding.path for finding in findings if finding.message == library_users.UNUSED_MESSAGE}, {"lib/jars/lonely.py", "lib/jars/friend.py"})

    def test_a_form_that_one_part_uses_is_no_finding_and_one_that_none_uses_is(self) -> None:
        label = f"lib/{library_users.FORMS_FOLDER}/label.py"
        reader = {**PARTS, "baseline/read.py": f"from lib.{library_users.FORMS_FOLDER}.label import seal\n"}
        self.assertNotIn(label, [finding.path for finding in findings_of({**LIBRARY, label: "", **reader})])
        self.assertEqual([finding.message for finding in findings_of({**LIBRARY, label: "", **PARTS}) if finding.path == label], [library_users.UNUSED_MESSAGE])

    def test_a_main_block_and_a_call_of_main_are_jobs_and_a_function_named_main_is_none(self) -> None:
        jobs = {
            "lib/jars/shared.py": 'from lib.jars import inner\n\nif __name__ == "__main__":\n    print("fill")\n',
            "lib/jars/inner.py": "def main():\n    return 1\n\n\nmain()\n",
            "lib/jars/single.py": "def main():\n    return other.main()\n",
        }
        findings = findings_of({**jobs, **PARTS})
        self.assertEqual([(finding.path, finding.line) for finding in findings if finding.message == library_users.JOB_MESSAGE], [("lib/jars/inner.py", 5), ("lib/jars/shared.py", 3)])


if __name__ == "__main__":
    unittest.main()

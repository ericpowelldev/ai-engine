"""Tests of the audit `personal_data`: each kind of personal text is a finding, and a reserved domain is not."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

personal_data = import_module_file(RULES_FOLDER / "personal_data.py")

# CONSTANTS ---------------------------------------------------------------- #

# The planted texts are put together here so that no file of the engine holds them whole.
MAIL_ADDRESS = "@".join(("someone", "planted-mail.net"))
RESERVED_ADDRESS = "@".join(("someone", "example.org"))
REMOTE = "https://" + "@".join(("planted-user:planted-secret", "code.example.net/project.git"))
ACCOUNT = "https://" + "/".join(("github.com", "planted-account", "project"))
AUTHOR_LINE = " ".join(("Author:", "Pat", "Example"))

# CORE - TESTS ---------------------------------------------------------------- #


class PersonalDataTest(unittest.TestCase):
    def test_a_reserved_domain_and_the_shared_git_user_name_nobody(self) -> None:
        self.assertIsNone(personal_data.mail_finding(f"Write to {RESERVED_ADDRESS}."))
        self.assertEqual(personal_data.messages_of("git@github.example:project.git"), [])

    def test_each_kind_is_found_on_its_own_line(self) -> None:
        lines = [f"Mail goes to {MAIL_ADDRESS}.", AUTHOR_LINE, f"Clone from {REMOTE}", f"See {ACCOUNT}/issues", f"Write to {RESERVED_ADDRESS}."]
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            path = folder / "personal.md"
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            findings = personal_data.personal_data_findings([path], folder)
        self.assertEqual([finding.line for finding in findings], [1, 2, 3, 4])
        self.assertEqual({finding.path for finding in findings}, {"personal.md"})


if __name__ == "__main__":
    unittest.main()

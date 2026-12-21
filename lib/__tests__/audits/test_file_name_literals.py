"""Tests of the audit `file_name_literals`: a string literal equal to a name of the names file is a finding, and a docstring, another text, and the names file itself are not."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path

from lib.audits.file_name_literals import file_name_literal_findings, file_name_values

# CONSTANTS ---------------------------------------------------------------- #

NAMES = 'FIRST_FILE_NAME = "first.json"\nSECOND_FOLDER_NAME = "second"\nCOMPUTED = FIRST_FILE_NAME + "x"\n'
CODE = '"""Reads first.json."""\n\n\ndef read(folder):\n    """Read first.json."""\n    return folder / "first.json", "other", f"{folder}/second"\n'

# CORE - TESTS ---------------------------------------------------------------- #


class FileNameLiteralsTest(unittest.TestCase):
    def test_the_values_are_the_texts_that_the_names_file_assigns(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            names = Path(temporary) / "names.py"
            names.write_text(NAMES, encoding="utf-8")
            self.assertEqual(file_name_values(names), {"first.json", "second"})
            self.assertEqual(file_name_values(Path(temporary) / "missing.py"), set())

    def test_a_literal_equal_to_a_name_is_found_and_a_docstring_another_text_and_the_names_file_are_not(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            names = folder / "names.py"
            names.write_text(NAMES, encoding="utf-8")
            (folder / "code.py").write_text(CODE, encoding="utf-8")
            findings = file_name_literal_findings([names, folder / "code.py"], folder, names)
        self.assertEqual([(finding.path, finding.line) for finding in findings], [("code.py", 6)])
        self.assertIn("'first.json'", findings[0].message)

    def test_without_a_names_file_nothing_is_found(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            (folder / "code.py").write_text(CODE, encoding="utf-8")
            self.assertEqual(file_name_literal_findings([folder / "code.py"], folder, folder / "missing.py"), [])


if __name__ == "__main__":
    unittest.main()

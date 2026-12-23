"""Tests of the audit `loads_by_path`: uses of `sys.path` and `sys.modules`, and bare imports of a module's own files."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import Set, Tuple

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

files = import_module_file(RULES_FOLDER / "files.py")
loads_by_path = import_module_file(RULES_FOLDER / "loads_by_path.py")

# HELPERS ---------------------------------------------------------------- #


def write(path: Path, text: str) -> None:
    """Write a file, making the folders above it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


# CORE - TESTS ---------------------------------------------------------------- #


class LoadsByPathTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.module = Path(temporary.name) / "seed-library"

    def found(self) -> Set[Tuple[str, int]]:
        """Give the file and line of each finding on the module's files."""
        listed = files.list_text_files(self.module, (".py",))
        return {(finding.path, finding.line) for finding in loads_by_path.loads_by_path_findings(listed, self.module)}

    def test_each_use_and_each_bare_import_is_found_and_no_fixture_is_read(self) -> None:
        labels = self.module / "utils" / "labels"
        write(labels / "label_text.py", "VALUE = 1\n")
        write(labels / "print_labels.py", "import sys\nsys.path.insert(0, 'labels')\nimport label_text\nfrom label_text import VALUE\n\n\ndef late():\n    import label_text.parts\n")
        write(self.module / "wiring" / "shared" / "label_hooks.py", "from sys import modules\n")
        write(self.module / "wiring" / "shared" / "renamed.py", "import sys as system\nsystem.modules.pop('a', None)\n")
        write(self.module / "__tests__" / "test_labels.py", "import label_text\n")
        write(self.module / files.FIXTURES_FOLDER / "planted.py", "import sys\nimport label_text\nsys.path.append('labels')\n")
        printing = "utils/labels/print_labels.py"
        self.assertEqual(
            self.found(),
            {(printing, 2), (printing, 3), (printing, 4), (printing, 8), ("wiring/shared/label_hooks.py", 1), ("wiring/shared/renamed.py", 2), ("__tests__/test_labels.py", 1)},
        )

    def test_relative_and_library_imports_and_other_uses_of_sys_pass(self) -> None:
        write(self.module / "features" / "a" / "platform.py", "VALUE = 1\n")
        write(self.module / "features" / "a" / "connectors.py", "import platform\nimport sys\nfrom . import platform as own\nfrom .platform import VALUE\nfrom lib.files.python_file import load_python_file\nprint(sys.argv, 'sys.path')\n")
        write(self.module / "features" / "a" / "broken.py", "def (:\n")
        self.assertEqual(self.found(), set())

    def test_the_code_that_does_the_loading_is_judged_for_bare_imports_alone(self) -> None:
        write(self.module / "loader.py", "import sys\nimport two\nsys.path.append('a')\n")
        write(self.module / "two.py", "VALUE = 1\n")
        findings = loads_by_path.loads_by_path_findings([self.module / "loader.py"], self.module, with_import_state=False)
        self.assertEqual([finding.line for finding in findings], [2])

    def test_only_the_files_given_are_judged_against_every_file_of_the_module(self) -> None:
        write(self.module / "one.py", "import two\n")
        write(self.module / "two.py", "import one\n")
        findings = loads_by_path.loads_by_path_findings([self.module / "one.py"], self.module)
        self.assertEqual([finding.path for finding in findings], ["one.py"])


if __name__ == "__main__":
    unittest.main()

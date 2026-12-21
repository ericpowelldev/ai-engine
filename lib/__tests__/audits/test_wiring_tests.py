"""Tests of the audit `wiring_tests`: a wiring folder for a brand without a test, and a script of a topic that no test of the topic names, are findings."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path
from typing import Sequence

from lib.audits.wiring_tests import wiring_test_findings

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT = '"""A script."""\n\nif __name__ == "__main__":\n    pass\n'
LIBRARY = '"""A helper that is no script."""\n\n\ndef helper():\n    return 1\n'

# HELPERS ---------------------------------------------------------------- #


def write(folder: Path, relative: str, text: str = "x\n") -> None:
    """Write a file under a folder, making the folders above it."""
    path = folder / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def found(folder: Path) -> Sequence[str]:
    """Give the paths of the findings for a module, in order."""
    return [finding.path for finding in wiring_test_findings(folder, folder)]


# CORE - TESTS ---------------------------------------------------------------- #


class WiringTestsTest(unittest.TestCase):
    def test_a_brand_folder_needs_a_test_and_the_shared_folder_needs_none(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            module = Path(temporary)
            write(module, "wiring/brandx/connector.py")
            write(module, "wiring/brandy/connector.py")
            write(module, "wiring/shared/common.py")
            write(module, "__tests__/wiring/brandy/test_connector.py")
            self.assertEqual(found(module), ["wiring/brandx"])

    def test_a_script_of_a_topic_needs_a_test_that_names_it_and_a_library_file_or_a_loose_script_needs_none(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            module = Path(temporary)
            write(module, "utils/topic/named.py", SCRIPT)
            write(module, "utils/topic/unnamed.py", SCRIPT)
            write(module, "utils/topic/helper.py", LIBRARY)
            write(module, "utils/loose.py", SCRIPT)
            write(module, "__tests__/utils/topic/test_named.py", "from named import main\n")
            self.assertEqual(found(module), ["utils/topic/unnamed.py"])


if __name__ == "__main__":
    unittest.main()

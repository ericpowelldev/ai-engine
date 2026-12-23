"""Tests of the audit `missing_tests`: a wiring folder for a brand without a test, and a script that no test of its feature or its item names, are findings."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path
from typing import Sequence

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

missing_tests = import_module_file(RULES_FOLDER / "missing_tests.py")

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT = '"""A script."""\n\nif __name__ == "__main__":\n    pass\n'
HELPER = '"""A helper that is no script."""\n\n\ndef helper():\n    return 1\n'

ADAPTER = 'from pathlib import Path\n\nfrom lib.runs.bash_check import main\n\nif __name__ == "__main__":\n    main(Path(__file__).with_name("{target}"))\n'

# HELPERS ---------------------------------------------------------------- #


def write(folder: Path, relative: str, text: str = "x\n") -> None:
    """Write a file under a folder, making the folders above it."""
    path = folder / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def found(module: Path) -> Sequence[str]:
    """Give the paths of the findings for a module, in order."""
    return [finding.path for finding in missing_tests.missing_test_findings(module)]


# CORE - TESTS ---------------------------------------------------------------- #


class MissingTestsTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.module = Path(temporary.name)

    def test_a_brand_folder_needs_a_test_and_the_shared_folder_needs_none(self) -> None:
        write(self.module, "features/till/wiring/brandx/connector.py")
        write(self.module, "features/till/wiring/brandy/connector.py")
        write(self.module, "features/till/wiring/shared/common.py")
        write(self.module, "__tests__/features/till/wiring/brandy/test_connector.py")
        self.assertEqual(found(self.module), ["features/till/wiring/brandx"])

    def test_a_script_of_a_feature_needs_a_test_of_that_feature_that_names_it_and_a_helper_needs_none(self) -> None:
        write(self.module, "features/till/scripts/named.py", SCRIPT)
        write(self.module, "features/till/scripts/unnamed.py", SCRIPT)
        write(self.module, "features/till/scripts/helper.py", HELPER)
        write(self.module, "__tests__/features/till/scripts/test_named.py", "from named import main\n")
        write(self.module, "__tests__/features/other/test_unnamed.py", "from unnamed import main\n")
        self.assertEqual(found(self.module), ["features/till/scripts/unnamed.py"])

    def test_a_script_of_an_item_needs_a_test_of_that_item(self) -> None:
        for name in ("first", "second"):
            write(self.module, f"content/checks/{name}/scripts/check.py", SCRIPT)
        write(self.module, "__tests__/content/checks/first/test_first.py", 'CHECK = "check.py"\n')
        self.assertEqual(found(self.module), ["content/checks/second/scripts/check.py"])

    def test_a_test_of_the_feature_that_an_item_states_proves_its_script_and_one_of_another_feature_does_not(self) -> None:
        for name, feature in (("count", "till"), ("weigh", "scales")):
            write(self.module, f"content/skills/{name}/README.md", f"---\ndescription: A skill.\nfeature: {feature}\n---\n\nText.\n")
            write(self.module, f"content/skills/{name}/scripts/{name}.py", SCRIPT)
        write(self.module, "__tests__/features/till/test_till.py", 'RUN = ["scripts/count", "weigh.py"]\n')
        self.assertEqual(found(self.module), ["content/skills/weigh/scripts/weigh.py"])

    def test_a_test_named_for_a_script_or_loading_it_by_its_path_in_the_folder_proves_it(self) -> None:
        for name in ("named", "loaded"):
            write(self.module, f"features/till/scripts/{name}.py", SCRIPT)
        write(self.module, "__tests__/features/till/scripts/test_named.py", "x = 1\n")
        write(self.module, "__tests__/features/till/test_till.py", 'LOADED = load("scripts/loaded")\n')
        self.assertEqual(found(self.module), [])

    def test_a_bash_check_adapter_is_proven_by_the_tests_of_the_shell_script_it_runs_when_that_exists(self) -> None:
        for name, target in (("sound", "check_sound.sh"), ("broken", "check_gone.sh")):
            write(self.module, f"content/checks/{name}/scripts/check.py", ADAPTER.format(target=target))
            write(self.module, f"content/checks/{name}/scripts/check_{name}.sh")
            write(self.module, f"__tests__/content/checks/{name}/test_{name}.py", f'SCRIPT = "{target}"\n')
        self.assertEqual(found(self.module), ["content/checks/broken/scripts/check.py", "content/checks/broken/scripts/check_broken.sh"])


if __name__ == "__main__":
    unittest.main()

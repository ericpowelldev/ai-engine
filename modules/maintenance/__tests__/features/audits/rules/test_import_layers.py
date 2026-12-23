"""Tests of the audit `import_layers`: an import that breaks the order of the engine's parts is a finding, once for each file and reason, and an import that keeps it is none."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import Dict, List, Tuple

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

import_layers = import_module_file(RULES_FOLDER / "import_layers.py")

# CONSTANTS ---------------------------------------------------------------- #

NEWER_MODULE, FIRST_VERSION = min(import_layers.NEWER_LIBRARY_MODULES.items(), key=lambda item: item[1])
OLD_VERSION = (FIRST_VERSION[0], FIRST_VERSION[1] - 1)

# HELPERS ---------------------------------------------------------------- #


def findings_of(texts: Dict[str, str], folder: str = "", version: Tuple[int, int] = OLD_VERSION) -> List[Tuple[str, int, str]]:
    """Write files into an engine's root, and give the path, line, and message of each finding on the Python files of a folder of it."""
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        for name, text in texts.items():
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_text(text, encoding="utf-8")
        target = root / folder
        return [(finding.path, finding.line, finding.message) for finding in import_layers.import_layer_findings(sorted(target.rglob("*.py")), target, root, version)]


# CORE - TESTS ---------------------------------------------------------------- #


class PackagesTest(unittest.TestCase):
    def test_an_installed_package_is_found_in_code_and_in_tests_guarded_or_not(self) -> None:
        texts = {
            "baseline/read.py": "import json\nimport yaml_like.parts\n",
            "baseline/__tests__/test_read.py": "from checker_like import check\n",
            "lib/names.py": "try:\n    import quick_like\nexcept ImportError:\n    quick_like = None\n",
            "lib/late.py": 'import importlib\n\n\ndef load():\n    return importlib.import_module("late_like.parts")\n',
        }
        found = findings_of(texts)
        self.assertEqual([(path, line) for path, line, _message in found], [("baseline/__tests__/test_read.py", 1), ("baseline/read.py", 2), ("lib/late.py", 5), ("lib/names.py", 2)])
        self.assertIn("yaml_like", found[1][2])

    def test_a_part_of_the_standard_library_newer_than_the_oldest_python_is_found_unless_the_code_does_without(self) -> None:
        plain = {"lib/plain.py": f"import {NEWER_MODULE}\n"}
        guarded = {
            "lib/tried.py": f"try:\n    import {NEWER_MODULE}\nexcept ImportError:\n    {NEWER_MODULE} = None\n",
            "lib/asked.py": f"import sys\n\nif sys.version_info >= {FIRST_VERSION}:\n    import {NEWER_MODULE}\n",
        }
        self.assertEqual([(path, line) for path, line, _message in findings_of(plain)], [("lib/plain.py", 1)])
        self.assertEqual(findings_of(plain, version=FIRST_VERSION), [])
        self.assertEqual(findings_of(guarded), [])

    def test_a_file_of_the_folder_itself_is_no_installed_package(self) -> None:
        self.assertEqual(findings_of({"house/scripts/count.py": "import jars\n", "house/scripts/jars.py": ""}, "house"), [])


class LayersTest(unittest.TestCase):
    def test_the_library_reaches_only_itself_however_it_names_the_baseline_and_is_reported_once_for_a_file(self) -> None:
        texts = {
            "lib/names/names.py": "from baseline.file_names import ROOT\nfrom baseline import other\n",
            "lib/names/typed.py": "from typing import TYPE_CHECKING\n\nif TYPE_CHECKING:\n    from baseline.file_names import ROOT\n",
            "lib/names/loaded.py": 'load_python_file(ROOT / "baseline" / "file_names.py")\n',
            "lib/names/climbs.py": "from ...baseline import file_names\n",
            "lib/names/fine.py": "from lib.names.other import name\nfrom . import other\nfrom ..files import files\n",
            "lib/names/other.py": "",
        }
        found = findings_of(texts)
        self.assertEqual([(path, line) for path, line, _message in found], [("lib/names/climbs.py", 1), ("lib/names/loaded.py", 1), ("lib/names/names.py", 1), ("lib/names/typed.py", 4)])
        self.assertEqual({message for path, _line, message in found if "climbs" not in path}, {import_layers.LIBRARY_MESSAGE})

    def test_the_baseline_and_the_entry_script_know_no_module(self) -> None:
        texts = {
            "baseline/a.py": "from modules.oven import bake\n",
            "baseline/b.py": "import engine_modules\n",
            "baseline/c.py": 'import importlib\n\nimportlib.import_module("modules." + name)\n',
            "baseline/d.py": "import_module_file(Path(ENGINE_ROOT) / MODULES_FOLDER_NAME / name)\n",
            "baseline/e.py": 'import_module_file("engine:modules/oven/bake.py")\n',
            "baseline/features/modules/load.py": "",
            "baseline/f.py": 'from baseline.features.modules.load import read\n\nimport_module_file(HERE / "features" / "modules" / "load.py")\nimport_module_file(path)\n',
            "baseline/__tests__/test_a.py": 'import_module_file(ENGINE_ROOT / "modules" / "oven" / "bake.py")\n',
            "engine.py": "def main():\n    from modules.oven import bake\n",
        }
        found = findings_of(texts)
        self.assertEqual({path for path, _line, _message in found}, {"baseline/a.py", "baseline/b.py", "baseline/c.py", "baseline/d.py", "baseline/e.py", "engine.py"})
        self.assertEqual({message for _path, _line, message in found}, {import_layers.MODULES_MESSAGE})

    def test_a_module_uses_the_baseline_the_library_and_its_own_files_and_a_relative_import_stays_in_it(self) -> None:
        texts = {
            "house/oven/features/bake.py": "import engine\nfrom baseline import file_names\nfrom lib.names import names\nfrom .trays import tray\nfrom ..other import part\n",
            "house/oven/features/leaves.py": "from ...shop.features import till\n",
            "house/oven/features/imports_module.py": "from modules.shop import till\n",
        }
        found = findings_of(texts, "house/oven")
        self.assertEqual([(path, line) for path, line, _message in found], [("features/leaves.py", 1)])


class CirclesTest(unittest.TestCase):
    def test_a_circle_is_found_once_with_its_files_also_through_a_function_and_a_relative_import(self) -> None:
        texts = {
            "house/a.py": "from .b import two\n",
            "house/b.py": "\n\ndef two():\n    from .c import three\n",
            "house/c.py": "from . import a\n",
            "house/outside.py": "from .a import one\n",
        }
        found = findings_of(texts, "house")
        self.assertEqual([(path, line) for path, line, _message in found], [("a.py", 1)])
        self.assertIn("a.py, b.py, c.py, a.py", found[0][2])

    def test_an_import_that_only_a_type_checker_reads_closes_no_circle(self) -> None:
        texts = {
            "baseline/gather.py": "from baseline.route import way\n",
            "baseline/route.py": "from typing import TYPE_CHECKING\n\nif TYPE_CHECKING:\n    from baseline.gather import Gathered\n",
        }
        self.assertEqual(findings_of(texts), [])
        closed = {**texts, "baseline/route.py": "from baseline.gather import Gathered\n"}
        self.assertEqual([path for path, _line, _message in findings_of(closed)], ["baseline/gather.py"])


if __name__ == "__main__":
    unittest.main()

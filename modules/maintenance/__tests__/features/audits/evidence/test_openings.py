"""Tests of what a question opens beyond its piece, on a made-up module in a temporary session: which question is asked again after a change, and what each value of `opens` leads to."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import unittest
from pathlib import Path
from typing import Dict, List, Tuple

from baseline.__tests__.engine_test_helpers import write_json, write_text
from baseline.features.modules.module_code import import_module_file
from baseline.file_names import MODULE_FILE_NAME, PROFILE_FILE_NAME, PROFILE_LIMITS_KEY, stock_profile_folder_of
from lib.forms.audit_items import AUDIT_ITEMS_FILE, OPENS_VALUES

TESTS_FOLDER = Path(__file__).resolve().parent
AUDITS_FOLDER = TESTS_FOLDER.parents[3] / "features" / "audits"

audit_session_case = import_module_file(TESTS_FOLDER.parent / "audit_session_case.py")
collectors = import_module_file(AUDITS_FOLDER / "collectors.py")
openings = import_module_file(AUDITS_FOLDER / "evidence" / "openings.py")
reading_inventory = import_module_file(AUDITS_FOLDER / "reading_inventory.py")
runner_settings = import_module_file(AUDITS_FOLDER / "runner_settings.py")
target_of = import_module_file(AUDITS_FOLDER / "target.py")
verdict_store = import_module_file(AUDITS_FOLDER / "verdict_store.py")

# CONSTANTS ---------------------------------------------------------------- #

RAISING = 'def fill(jar):\n    """Fill a jar."""\n    if not jar:\n        raise ValueError("no jar")\n'
# The caller of the caller is the one that catches.
CALLERS = 'from .jars import fill\n\n\ndef pour(jar):\n    """Pour."""\n    fill(jar)\n\n\ndef serve(jar):\n    """Serve."""\n    try:\n        pour(jar)\n    except ValueError:\n        return None\n'
UNCAUGHT = CALLERS.replace("    try:\n        pour(jar)\n    except ValueError:\n        return None\n", "    pour(jar)\n")

# The sizes of the audits, each large enough to leave nothing out of a made-up module.
LIMITS = runner_settings.AuditLimits(*(1000 for _ in runner_settings.AuditLimits._fields))

# CORE - TESTS ---------------------------------------------------------------- #


class KeptVerdictTest(unittest.TestCase):
    def setUp(self) -> None:
        self.session = audit_session_case.make_audit_session([])
        self.addCleanup(self.session.temporary.cleanup)
        self.engine = self.session.root / "engine"
        self.module = self.session.root / "jars"
        write_json(self.module / MODULE_FILE_NAME, {"name": "jars"})
        write_text(self.module / "README.md", "# Jars\n\nThey hold jam.\n")
        write_text(self.module / "features/jars/jars.py", RAISING)
        write_text(self.module / "features/jars/serve.py", CALLERS)
        write_text(self.engine / "docs/principles.md", "# Principles\n\nBe kind.\n")
        write_text(self.engine / "docs/glossary.md", "# Glossary\n\nJar.\n")

    def ask(self, pack: str, opens: Dict[str, str]) -> None:
        """Set one item of a pack for each name, which opens the value given, or nothing for an empty one."""
        self.items = self.session.root / "asked" / AUDIT_ITEMS_FILE
        write_json(self.items, [{"name": name, "question": f"{name}?", "evidence": "The line", "pack": pack, **({"opens": [value]} if value else {})} for name, value in opens.items()])

    def asked(self) -> List[Tuple[str, List[str]]]:
        """Give each pack that a run hands out with the names of its items."""
        inventory, problems = reading_inventory.make_pack_inventory(str(self.module), None, str(self.items), self.session.environ)
        self.assertEqual(problems, [])
        self.inventory = inventory
        return [(pack["name"], [item["name"] for item in pack["items"]]) for pack in inventory["packs"]]

    def keep(self) -> None:
        """Keep a verdict on every piece of a run."""
        self.asked()
        judged: Dict[str, dict] = {}
        for pack in self.inventory["packs"]:
            for piece in pack["pieces"]:
                for item in pack["items"]:
                    judged.update(verdict_store.new_verdict(piece, pack["name"], item, self.inventory["tier"], []))
        verdict_store.keep_run(verdict_store.read_store(Path(self.inventory["store"])), judged, self.inventory["live"], self.inventory["files"])

    def test_a_catch_removed_above_a_function_asks_its_question_again_and_no_other(self) -> None:
        self.ask("failures", {"stops": "catchers", "silent": ""})
        self.keep()
        self.assertEqual(self.asked(), [])
        write_text(self.module / "features/jars/serve.py", UNCAUGHT)
        self.assertEqual(self.asked(), [("failures", ["stops"])])

    def test_a_changed_engine_document_asks_only_its_question_and_an_unrelated_change_nothing(self) -> None:
        self.ask("documents", {"agrees": "engine_principles", "names": "engine_glossary", "plain": ""})
        self.keep()
        write_text(self.module / "features/jars/serve.py", UNCAUGHT)
        write_text(self.engine / "docs/other.md", "# Other\n")
        self.assertEqual(self.asked(), [])
        write_text(self.engine / "docs/glossary.md", "# Glossary\n\nLid.\n")
        self.assertEqual(self.asked(), [("documents", ["names"])])
        self.keep()
        write_text(self.engine / "docs/principles.md", "# Principles\n\nBe brief.\n")
        self.assertEqual(self.asked(), [("documents", ["agrees"])])

    def test_a_changed_limit_of_the_engine_asks_again_the_question_that_opens_the_options(self) -> None:
        self.ask("documents", {"numbers": "options", "plain": ""})
        self.keep()
        self.assertEqual(self.asked(), [])
        file = Path(stock_profile_folder_of(str(self.engine))) / PROFILE_FILE_NAME
        profile = json.loads(file.read_text(encoding="utf-8"))
        profile[PROFILE_LIMITS_KEY]["general"]["body"] += 1
        write_json(file, profile)
        self.assertEqual(self.asked(), [("documents", ["numbers"])])


class OpeningsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.session = audit_session_case.make_audit_session([])
        self.addCleanup(self.session.temporary.cleanup)
        self.module = self.session.root / "jars"
        write_json(self.module / MODULE_FILE_NAME, {"name": "jars", "options": {"lid": "red"}})
        for path, text in {
            "MAINTENANCE.md": "# Jars\n",
            "features/jars/jars.py": 'def fill(path):\n    """Fill."""\n    path.write_text("jam")\n',
            "content/amendments/pour.md": "# Amendments to pour\n",
            "content/skills/pour/README.md": "# Pour\n\nSee {{SKILL:pour}}.\n",
            "content/glossary/terms.md": "# Terms\n",
            "__tests__/features/jars/test_lid.py": "jars = None\n\n\ndef test_lid():\n    jars.fill('lid')\n",
        }.items():
            write_text(self.module / path, text)
        target, _problem = target_of.choose_target(str(self.module), None, self.session.environ)
        engine = self.session.root / "engine"
        self.evidence = collectors.Evidence(target, engine, [], None, verdict_store.VerdictStore(engine / "none.json"), LIMITS)

    def states(self, value: str, path: str, text: str = "", first_line: int = 1) -> List[str]:
        """Give what a value leads to from a piece of one place."""
        piece = collectors.Piece("", (collectors.Place(path, first_line, first_line, text),))
        return list(openings.Openings(self.evidence).values[value](piece))

    def test_every_value_of_an_item_has_its_function(self) -> None:
        self.assertEqual(sorted(openings.Openings(self.evidence).values), sorted(OPENS_VALUES))

    def test_each_value_leads_from_its_piece_to_what_the_reader_opens(self) -> None:
        cases = {
            "amended": ("content/amendments/pour.md", ""),
            "named": ("content/skills/pour/README.md", "See {{SKILL:pour}}."),
            "maintained": ("MAINTENANCE.md", ""),
            "module_texts": ("content/skills/pour/README.md", ""),
            "module_glossaries": ("content/glossary/terms.md", ""),
            "shown_files": ("features/jars/jars.py", ""),
            "naming_tests": (MODULE_FILE_NAME, "options.lid: \"red\""),
            "item_tests": ("content/skills/pour", "Files:\n__tests__/features/jars/test_lid.py"),
            "resembled": ("features/jars/other.py", "- pour: Pour [resembles fill of features/jars/jars.py]"),
            "called": ("__tests__/features/jars/test_lid.py", ""),
        }
        for value, (path, text) in cases.items():
            with self.subTest(value=value):
                self.assertTrue(self.states(value, path, text, 4 if value == "called" else 1))

    def test_a_piece_that_names_nothing_leads_nowhere(self) -> None:
        for value in ("amended", "callers", "item_tests", "maintained", "named", "resembled"):
            with self.subTest(value=value):
                self.assertEqual(self.states(value, "README.md", "Jam."), [])


if __name__ == "__main__":
    unittest.main()

"""Tests of the audit `readme_levels`: a line of a `README.md` that names what sits deeper than directly beneath it is a finding, and a name of its own level, of another place, or of a kind of thing is none."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from typing import List, Tuple

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

readme_levels = import_module_file(RULES_FOLDER / "readme_levels.py")

# CONSTANTS ---------------------------------------------------------------- #

# The files of a made-up module, beside its `README.md`.
FILES = (
    "content/notes/rye.json",
    "content/settings/brandx.json",
    "content/skills/bake/README.md",
    "content/skills/bake/scripts/weigh.py",
    "docs/oven.md",
    "features/oven/heat.py",
    "features/oven/shelf.json",
    "features/till/shelf.json",
    "features/till/count.py",
    "__tests__/features/till/count.py",
)

# HELPERS ---------------------------------------------------------------- #


def findings_of(text: str, name: str = "README.md") -> List[Tuple[int, str]]:
    """Write the made-up module with a text as one of its documents, and give the line and the message of each finding on it."""
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        for relative in FILES:
            (folder / relative).parent.mkdir(parents=True, exist_ok=True)
            (folder / relative).write_text("x\n", encoding="utf-8")
        (folder / "module.json").write_text(json.dumps({"content_types": {"notes": {}}}), encoding="utf-8")
        (folder / name).write_text(text + "\n", encoding="utf-8")
        return [(finding.line, finding.message) for finding in readme_levels.readme_level_findings([folder / name], folder)]


# CORE - TESTS ---------------------------------------------------------------- #


class ReadmeLevelsTest(unittest.TestCase):
    def test_what_sits_deeper_is_found_by_its_path_or_by_a_name_of_its_own(self) -> None:
        for text, place in (
            ("The oven is heated in `features/oven/heat.py`.", "features/oven/heat.py"),
            ("See [the oven](features/oven/).", "features/oven/"),
            ("Run `python3 ./features/oven/heat.py` first.", "features/oven/heat.py"),
            ("The skill brings a script, `weigh.py`.", "content/skills/bake/scripts/weigh.py"),
            ("`content/` has the settings in `settings/<brand>.json`.", "content/settings/brandx.json"),
            ("- `features/`\n  - `till/`: counts the coins", "features/till/"),
            ("```text\nbakery\n├── features/\n│   └── oven/\n```", "features/oven/"),
            ("The first test is `__tests__/features/till/count.py`.", "__tests__/features/till/count.py"),
        ):
            with self.subTest(text=text):
                found = findings_of(text)
                self.assertEqual(len(found), 1, found)
                self.assertIn(place, found[0][1])

    def test_a_line_that_names_two_deep_places_is_one_finding(self) -> None:
        found = findings_of("# Bakery\n\n`features/oven/` heats, and `features/till/` counts.")
        self.assertEqual([line for line, _message in found], [3])
        self.assertIn("features/oven/ and features/till/", found[0][1])

    def test_its_own_level_a_document_another_place_and_a_kind_of_thing_are_no_finding(self) -> None:
        for text in (
            "`features/` holds the code, and `module.json` declares it.",
            "The document `docs/oven.md` tells more.",
            "Each folder `features/<feature>/` is one feature.",
            "The engine starts it from `../engine/lib/heat.py` or `<engine>/lib/heat.py`.",
            "It is written into `.local/oven/heat.py`.",
            "A shelf is a folder with a `heat.py`.",
            "Every part has its `shelf.json`.",
            "The notes of `content/notes/` are read first.",
            "```text\nbakery\n├── features/\n└── docs/\n```",
        ):
            with self.subTest(text=text):
                self.assertEqual(findings_of(text), [])

    def test_only_a_readme_that_is_no_item_of_the_content_is_judged(self) -> None:
        text = "Weigh it with `features/oven/heat.py`, by `scripts/weigh.py`."
        self.assertEqual(findings_of(text, "docs/oven.md"), [])
        self.assertEqual(findings_of(text, "content/skills/bake/README.md"), [])


if __name__ == "__main__":
    unittest.main()

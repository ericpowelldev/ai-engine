"""The audit items: the `audit/items.json` of every module and the baseline is in the form of the items of an audit, each judged item has a planted pair, and its judged items make packs whose ledgers the gate accepts only with an answer to each question. The items that judge every module and the engine are the register of the principles: each statement of the two documents of principles has a lead of its own, each lead has an item, and each item names a principle, an audit, a pack, and tests that exist."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
import tempfile
import unittest
from pathlib import Path
from typing import Collection, Dict, List, Mapping, Sequence

from baseline.__tests__.engine_test_helpers import write_json
from baseline.features.modules.module_code import import_module_file
from baseline.file_names import BASELINE_FOLDER_NAME, ENGINE_ROOT as BASE_ENGINE_ROOT, MODULES_FOLDER_NAME
from lib.documents.headings import section_text
from lib.forms.audit_items import AUDIT_ITEMS_FILE, DEFAULT_PACK, JUDGED, KIND_FIELDS, NAME_FIELD, OPENS_FIELD, PACK_FIELD, PRINCIPLE_FIELD, SCRIPTED, TARGET_ENGINE, TARGET_FIELD, TARGET_MODULE, TARGETS, UNCHECKED, item_kinds, read_audit_items
from lib.forms.audit_planted import AUDIT_PLANTED_FILE, ITEM_FIELD, read_planted

RULES_FOLDER = Path(BASE_ENGINE_ROOT) / MODULES_FOLDER_NAME / "maintenance" / "features" / "audits" / "rules"

ledgers = import_module_file(RULES_FOLDER.parent / "evidence" / "ledgers.py")
audit_items = import_module_file(RULES_FOLDER.parent / "items.py")
pieces = import_module_file(RULES_FOLDER.parent / "evidence" / "pieces.py")

# CONSTANTS ---------------------------------------------------------------- #

ENGINE_ROOT = Path(BASE_ENGINE_ROOT)
# The characters of a stretch that a mark closes, in the packs made here.
MARK = 200
MODULES_FOLDER = ENGINE_ROOT / MODULES_FOLDER_NAME

# A made-up piece that every judged item can be asked about.
PIECE = {"id": 1, "path": "docs/bread.md", "first_line": 1, "last_line": 1, "hash": "bread", "text": "Rest the dough for an hour.\n", "places": []}

# The module whose items are the register, and the two documents whose statements the register guards.
REGISTER_MODULE = MODULES_FOLDER / "maintenance"
AUDITS_CODE = REGISTER_MODULE / "features" / "audits"
PRINCIPLE_DOCUMENTS = (ENGINE_ROOT / "docs" / "principles.md", REGISTER_MODULE / "content" / "skills" / "engine-standards" / "README.md")

HEADING = re.compile(r"#+ ")
LIST_ENTRY = re.compile(r"\s*(?:[-*]|\d+\.) ")
LEAD = re.compile(r"\*\*(.+?)\*\*")
CLOSING_MARKS = ".,:"
TEST_PATH = re.compile(r"[\w./-]*__tests__/[\w./-]*\.py")
# The words by which a question has its reader open or search something beyond the piece.
SENDS_READER = re.compile(r"\byou (?:open|search|check|find)\b|\bonce you open\b|(?:^|[.:] )(?:Open|Search) |\bby opening\b|\blook at what\b")

# HELPERS ---------------------------------------------------------------- #


def modules_with_items() -> List[Path]:
    """List the folders of the modules that have an audit items file, in name order, and then the baseline."""
    return [*sorted(path.parent.parent for path in MODULES_FOLDER.glob(f"*/{AUDIT_ITEMS_FILE.as_posix()}")), ENGINE_ROOT / BASELINE_FOLDER_NAME]


def items_without_a_pair(module: Path) -> List[str]:
    """List the judged items of a module that no planted pair of it is about."""
    paired = {pair[ITEM_FIELD] for pair in read_planted(module)[0]}
    return [item[NAME_FIELD] for item in read_audit_items(module)[0] if item_kinds(item) == [JUDGED] and item[NAME_FIELD] not in paired]


def items_that_open_unsaid(items: Sequence[Mapping[str, str]]) -> List[str]:
    """List the items whose question has the reader open or search something, and which do not say what it opens."""
    return [item[NAME_FIELD] for item in items if item_kinds(item) == [JUDGED] and SENDS_READER.search(item["question"]) and OPENS_FIELD not in item]


def module_pack(module: Path) -> dict:
    """Give a pack of one made-up piece with the judged items of a module."""
    return {"id": f"{module.name}-1", "items": audit_items.inventory_items(read_audit_items(module)[0], module.name), "pieces": [PIECE]}


def statements_of(text: str) -> List[str]:
    """Give each statement of a document, a paragraph or a list entry, leaving out the metadata, the headings, and the paragraph under the title."""
    statements: List[str] = []
    follows_title = goes_on = is_introduction = False
    for line in (section_text(text) or "").splitlines():
        if not line.strip() or HEADING.match(line):
            follows_title = line.startswith("# ") or (follows_title and not line.strip())
            goes_on = is_introduction = False
            continue
        entry = LIST_ENTRY.match(line)
        if entry or not goes_on:
            is_introduction = follows_title and not entry
            if not is_introduction:
                statements.append(line[entry.end() if entry else 0 :].strip())
        elif not is_introduction:
            statements[-1] += f" {line.strip()}"
        follows_title, goes_on = False, True
    return statements


def lead_of(statement: str) -> str:
    """Give the bold lead that opens a statement, without the mark that closes it, or an empty text."""
    lead = LEAD.match(statement)
    return lead.group(1).rstrip(CLOSING_MARKS) if lead else ""


def lead_problems(statements: Sequence[str]) -> List[str]:
    """List the statements with no lead, and the leads that an earlier statement has, whatever the case."""
    leads = [lead_of(statement).lower() for statement in statements]
    return [f"no lead: {statement}" for statement, lead in zip(statements, leads) if not lead] + [
        f"a repeated lead: {statement}" for number, (statement, lead) in enumerate(zip(statements, leads)) if lead and lead in leads[:number]
    ]


def item_problems(item: Mapping[str, str], leads: Collection[str], audits: Mapping[str, Collection[str]], packs: Collection[str]) -> List[str]:
    """List what one item of the register names that does not exist: its principle, the audit for each target that it judges, its pack, and the tests of its reason."""
    problems = [f"no principle {item[PRINCIPLE_FIELD]}"] if item.get(PRINCIPLE_FIELD, "") not in ("", *leads) else []
    kind = item_kinds(item)[0]
    if kind == SCRIPTED:
        audit = item[KIND_FIELDS[SCRIPTED][0]]
        judged = [item[TARGET_FIELD]] if TARGET_FIELD in item else TARGETS
        problems += [f"no audit {audit} of a target {target}" for target in judged if audit not in audits[target]]
    if kind == JUDGED and item.get(PACK_FIELD, DEFAULT_PACK) not in packs:
        problems.append(f"no pack {item.get(PACK_FIELD, DEFAULT_PACK)}")
    if kind == UNCHECKED:
        problems += [f"no test {path}" for path in TEST_PATH.findall(item[KIND_FIELDS[UNCHECKED][0]]) if not (ENGINE_ROOT / path).is_file()]
    return [f"{item[NAME_FIELD]}: {problem}" for problem in problems]


def register_problems(leads: Sequence[str], items: Sequence[Mapping[str, str]], audits: Mapping[str, Collection[str]], packs: Collection[str]) -> List[str]:
    """List the leads and the audits that no item of a register names, and what its items name that does not exist."""
    guarded = {item.get(PRINCIPLE_FIELD) for item in items}
    named = {item.get(KIND_FIELDS[SCRIPTED][0]) for item in items}
    unnamed = sorted({audit for audits_of_target in audits.values() for audit in audits_of_target} - named)
    return [
        *(f"no item guards: {lead}" for lead in leads if lead not in guarded),
        *(f"no item names the audit {audit}" for audit in unnamed),
        *(problem for item in items for problem in item_problems(item, leads, audits, packs)),
    ]


def engine_audits() -> Dict[str, Collection[str]]:
    """Give the names of the scripted audits by the target that they judge."""
    shared = import_module_file(AUDITS_CODE / "shared_audits.py").SHARED_AUDITS
    return {
        TARGET_ENGINE: {*shared, *import_module_file(AUDITS_CODE / "engine_audits.py").ENGINE_AUDITS},
        TARGET_MODULE: {*shared, *import_module_file(AUDITS_CODE / "module_audits.py").MODULE_AUDITS},
    }


# CORE - AUDIT ITEMS TESTS ---------------------------------------------------------------- #


class AuditItemsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.modules = modules_with_items()

    def test_every_items_file_holds_items_in_the_form_and_no_other(self) -> None:
        for module in self.modules:
            with self.subTest(module=module.name):
                items, problems = read_audit_items(module)
                self.assertEqual([], problems)
                self.assertTrue(items)

    def test_the_item_names_of_each_module_are_distinct(self) -> None:
        for module in self.modules:
            with self.subTest(module=module.name):
                names = [item["name"] for item in read_audit_items(module)[0]]
                self.assertEqual(len(names), len(set(names)))

    def test_every_judged_item_has_a_planted_pair_that_proves_its_verdicts(self) -> None:
        for module in self.modules:
            with self.subTest(module=module.name):
                self.assertEqual([], read_planted(module)[1])
                self.assertEqual([], items_without_a_pair(module))

    def test_a_judged_item_without_a_pair_is_found(self) -> None:
        judged = {"question": "Is it warm?", "evidence": "The oven"}
        with tempfile.TemporaryDirectory() as temporary:
            write_json(Path(temporary) / AUDIT_ITEMS_FILE, [{"name": "bread", **judged}, {"name": "buns", **judged}])
            write_json(Path(temporary) / AUDIT_PLANTED_FILE, [{"item": "bread", "path": "docs/bread.md", "breaks": "cold", "keeps": "warm"}])
            self.assertEqual(["buns"], items_without_a_pair(Path(temporary)))

    def test_a_question_that_has_its_reader_open_something_says_what_it_opens(self) -> None:
        for module in self.modules:
            with self.subTest(module=module.name):
                self.assertEqual([], items_that_open_unsaid(read_audit_items(module)[0]))

    def test_a_question_that_opens_something_unsaid_is_found(self) -> None:
        asked = {"question": "Is it warm? Holds: an oven does it, which you open.", "evidence": "The oven"}
        items = [{"name": "bread", **asked}, {"name": "buns", **asked, OPENS_FIELD: ["callers"]}, {"name": "rolls", "question": "Is the door open?", "evidence": "The door"}]
        self.assertEqual(["bread"], items_that_open_unsaid(items))

    def test_every_judged_item_is_asked_in_its_pack_and_the_gate_refuses_one_left_unanswered(self) -> None:
        for module in self.modules:
            with self.subTest(module=module.name):
                pack = module_pack(module)
                self.assertEqual(len(pack["items"]), sum(item_kinds(item) == [JUDGED] for item in read_audit_items(module)[0]))
                text = pieces.pack_text(pack["items"], pack["pieces"], MARK)
                self.assertEqual([], [item["name"] for number, item in enumerate(pack["items"], start=1) if f"{number}. {item['question']}" not in text])
                ledger = {"pieces": {str(PIECE["id"]): " ".join(pieces.piece_marks(PIECE, MARK))}, "questions": {str(number): [] for number in range(1, len(pack["items"]) + 1)}}
                self.assertEqual([], ledgers.ledger_problems(pack, ledger, [], MARK))
                ledger["questions"].popitem()
                self.assertEqual(1, len(ledgers.ledger_problems(pack, ledger, [], MARK)))


# CORE - REGISTER TESTS ---------------------------------------------------------------- #


class RegisterTest(unittest.TestCase):
    def test_every_statement_of_the_principles_has_a_lead_of_its_own(self) -> None:
        statements = [statement for document in PRINCIPLE_DOCUMENTS for statement in statements_of(document.read_text(encoding="utf-8"))]
        self.assertTrue(statements)
        self.assertEqual([], lead_problems(statements))

    def test_every_principle_and_every_audit_has_an_item_and_no_item_names_what_does_not_exist(self) -> None:
        leads = [lead_of(statement) for document in PRINCIPLE_DOCUMENTS for statement in statements_of(document.read_text(encoding="utf-8"))]
        packs = import_module_file(AUDITS_CODE / "collectors.py").PACK_NAMES
        self.assertEqual([], register_problems(leads, read_audit_items(REGISTER_MODULE)[0], engine_audits(), packs))

    def test_the_statements_are_the_paragraphs_and_the_list_entries_without_metadata_headings_and_introduction(self) -> None:
        text = "---\ndescription: Bread.\n---\n\n# Bread\n\nHow the bread\nis made.\n\n## Dough\n\n**Rest it.** For an hour,\nor two.\n- **Salt last:** always\n  at the end.\n  - Weigh it.\n\nBake it.\n"
        self.assertEqual(["**Rest it.** For an hour, or two.", "**Salt last:** always at the end.", "Weigh it.", "Bake it."], statements_of(text))

    def test_a_second_paragraph_under_the_title_and_one_under_a_later_heading_are_statements(self) -> None:
        self.assertEqual(["Second.", "Third."], statements_of("# Bread\n\nFirst.\n\nSecond.\n\n## Dough\n\nThird.\n"))
        self.assertEqual(["Weigh it."], statements_of("# Bread\n\n- Weigh it.\n"))

    def test_a_statement_with_no_lead_and_a_repeated_lead_are_found(self) -> None:
        problems = lead_problems(["**Salt last.** Always.", "Weigh **it.**", "**Salt Last,** and little."])
        self.assertEqual(["no lead: Weigh **it.**", "a repeated lead: **Salt Last,** and little."], problems)

    def test_a_principle_or_an_audit_with_no_item_is_found(self) -> None:
        items = [{"name": "salt", "principle": "Salt last", "audit": "salt_order"}]
        audits = {TARGET_ENGINE: ["salt_order"], TARGET_MODULE: ["salt_order", "crumbs"]}
        self.assertEqual(["no item guards: Rest it", "no item names the audit crumbs"], register_problems(["Salt last", "Rest it"], items, audits, []))

    def test_an_item_that_names_what_does_not_exist_is_found(self) -> None:
        audits = {TARGET_ENGINE: ["salt_order"], TARGET_MODULE: []}
        judged = {"name": "judged", "question": "Is it salted?", "evidence": "The salt"}
        cases = (
            ({"name": "gone", "principle": "Knead it", "audit": "salt_order", "target": TARGET_ENGINE}, ["gone: no principle Knead it"]),
            ({"name": "unknown", "audit": "crumbs", "target": TARGET_ENGINE}, [f"unknown: no audit crumbs of a target {TARGET_ENGINE}"]),
            ({"name": "elsewhere", "audit": "salt_order"}, [f"elsewhere: no audit salt_order of a target {TARGET_MODULE}"]),
            ({**judged, "pack": "crusts"}, ["judged: no pack crusts"]),
            ({**judged, "pack": "loaves"}, []),
            ({"name": "tasted", "unchecked": "Proven by __tests__/test_no_such_bread.py."}, ["tasted: no test __tests__/test_no_such_bread.py"]),
            ({"name": "weighed", "unchecked": "Only the baker can taste it."}, []),
        )
        for item, problems in cases:
            with self.subTest(item=item["name"]):
                self.assertEqual(problems, item_problems(item, ["Salt last"], audits, ["loaves"]))


if __name__ == "__main__":
    unittest.main()

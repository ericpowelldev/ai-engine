"""Tests of the packs of evidence and the kept verdicts, on a made-up module in a temporary session: what is gathered and planted, what is handed out again after a change, and what stays open."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import unittest
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from baseline.__tests__.engine_test_helpers import write_json, write_text
from baseline.features.modules.module_code import import_module_file
from baseline.file_names import BASELINE_FOLDER_NAME, ENGINE_VERSION_FILE_NAME, MODULE_FILE_NAME, PROFILE_FILE_NAME, PROFILE_LIMITS_KEY
from baseline.features.launching.variables import PROFILE_FOLDER_VARIABLE
from lib.forms.audit_items import AUDIT_ITEMS_FILE
from lib.forms.audit_planted import AUDIT_PLANTED_FILE
from lib.names.names import path_key

TESTS_FOLDER = Path(__file__).resolve().parent
MODULE_FOLDER = TESTS_FOLDER.parents[2]
AUDITS_FOLDER = MODULE_FOLDER / "features" / "audits"

audit_session_case = import_module_file(TESTS_FOLDER / "audit_session_case.py")
collectors = import_module_file(AUDITS_FOLDER / "collectors.py")
ledgers = import_module_file(AUDITS_FOLDER / "evidence" / "ledgers.py")
packs = import_module_file(AUDITS_FOLDER / "packs.py")
planted_pieces = import_module_file(AUDITS_FOLDER / "planted_pieces.py")
reading_inventory = import_module_file(AUDITS_FOLDER / "reading_inventory.py")
verdict_store = import_module_file(AUDITS_FOLDER / "verdict_store.py")

# CONSTANTS ---------------------------------------------------------------- #

BREAK = {"quote": "write_text", "reason": "no place was given", "second": ledgers.KEPT, "second_reason": "true"}
CODE = 'def fill(path):\n    """Fill a jar."""\n    path.write_text("jam")\n\n\ndef empty(path):\n    """Empty a jar."""\n    path.unlink()\n\n\ndef look(options):\n    """Read the lid."""\n    return options["lid"]\n'
TEST_CODE = "def test_look():\n    assert 'lid'\n\n\ndef test_there():\n    pass\n"
PLANTED = {"path": "features/jars/pour.py", "breaks": "def pour(jar):\n    anywhere(jar)\n", "keeps": "def pour(jar):\n    stated(jar)\n"}

# CORE - TESTS ---------------------------------------------------------------- #


class PacksTest(unittest.TestCase):
    def setUp(self) -> None:
        self.session = audit_session_case.make_audit_session([])
        self.addCleanup(self.session.temporary.cleanup)
        self.module = self.session.root / "jars"
        write_json(self.module / MODULE_FILE_NAME, {"name": "jars", "features": {"jars": True}, "options": {"lid": "red"}})
        write_text(self.module / "README.md", "# Jars\n\n`features/jars/jars.py` fills a jar.\n")
        write_text(self.module / "features/jars/jars.py", CODE)
        write_text(self.module / "__tests__/features/jars/test_jars.py", TEST_CODE)
        self.ask(["writes", "changed_code"])

    def ask(self, names: Sequence[str], planted: Sequence[str] = ()) -> None:
        """Set one item for each pack named, with a planted pair for the ones chosen."""
        self.items = self.session.root / "asked" / AUDIT_ITEMS_FILE
        write_json(self.items, [{"name": f"about-{name}", "question": f"Does it hold for {name}?", "evidence": "The line", "pack": name} for name in names])
        write_json(self.items.parent / AUDIT_PLANTED_FILE.name, [{"item": f"about-{name}", **PLANTED} for name in planted])

    def prepare(self, names: Optional[Sequence[str]] = None, with_everything: bool = False) -> dict:
        """Build the inventory of the module, with no item or pair left out."""
        inventory, problems = reading_inventory.make_pack_inventory(str(self.module), None, str(self.items), self.session.environ, names, with_everything)
        self.assertEqual(problems, [])
        return inventory

    def shown(self, inventory: dict) -> Dict[str, List[str]]:
        """Give the first line of the last function of each piece handed out, by the name of its pack."""
        found: Dict[str, List[str]] = {}
        for pack in inventory["packs"]:
            found.setdefault(pack["name"], []).extend(next(line for line in reversed(piece["text"].splitlines()) if line.startswith("def ")) for piece in pack["pieces"])
        return {name: sorted(lines) for name, lines in found.items()}

    def keep(self, inventory: dict, broken: str = "") -> None:
        """Keep a verdict on every piece of a run, with a break where the piece holds a text."""
        judged: Dict[str, dict] = {}
        for pack in inventory["packs"]:
            for piece in pack["pieces"]:
                for item in pack["items"]:
                    judged.update(verdict_store.new_verdict(piece, pack["name"], item, inventory["tier"], [BREAK] if broken and broken in piece["text"] else []))
        verdict_store.keep_run(verdict_store.read_store(Path(inventory["store"])), judged, inventory["live"], inventory["files"])

    # Verdicts And Changes //

    def test_only_a_changed_function_is_handed_out_again(self) -> None:
        first = self.prepare()
        self.assertEqual(self.shown(first), {"writes": ["def empty(path):", "def fill(path):"], "changed_code": ["def empty(path):", "def fill(path):", "def look(options):"]})
        self.keep(first)
        self.assertEqual(self.prepare()["packs"], [])
        write_text(self.module / "features/jars/jars.py", "SIZE = 3\n\n\n" + CODE.replace("path.unlink()", "path.unlink(missing_ok=True)"))
        self.assertEqual(self.shown(self.prepare()), {"writes": ["def empty(path):"], "changed_code": ["def empty(path):"]})

    def test_a_verdict_out_of_form_leaves_no_state_of_the_files_to_count(self) -> None:
        self.keep(self.prepare())
        file = Path(self.prepare()["store"])
        data = json.loads(file.read_text(encoding="utf-8"))
        data["verdicts"][next(iter(data["verdicts"]))] = {}
        write_json(file, data)
        self.assertIsNone(verdict_store.read_store(file).files)

    def test_a_store_that_cannot_be_read_is_moved_aside_over_no_earlier_one_and_said(self) -> None:
        file = Path(self.prepare()["store"])
        for text in ("{half", "[1]"):
            write_text(file, text)
            _inventory, problems = reading_inventory.make_pack_inventory(str(self.module), None, str(self.items), self.session.environ)
            self.assertEqual(len(problems), 1)
        self.assertEqual(sorted(path.read_text(encoding="utf-8") for path in file.parent.iterdir()), ["[1]", "{half"])

    def test_a_section_is_judged_again_when_the_code_it_names_changes_where_its_excerpt_does_not(self) -> None:
        self.ask(["claims"])
        first = self.prepare()
        self.keep(first)
        self.assertEqual(self.prepare()["packs"], [])
        write_text(self.module / "features/jars/jars.py", CODE.replace("path.unlink()", "path.rmdir()"))
        again = self.prepare()
        self.assertEqual([piece["text"] for pack in again["packs"] for piece in pack["pieces"]], [piece["text"] for pack in first["packs"] for piece in pack["pieces"]])

    def test_a_changed_question_asks_again_and_a_run_of_some_packs_records_no_state(self) -> None:
        self.keep(self.prepare(["writes"]))
        again = self.prepare()
        self.assertEqual(list(self.shown(again)), ["changed_code"])
        write_text(self.items, self.items.read_text(encoding="utf-8").replace("hold for writes", "still hold for writes"))
        self.assertEqual(len(self.shown(self.prepare())["writes"]), 2)

    def test_a_kept_break_stays_open_until_its_piece_changes_and_a_dropped_one_never_is(self) -> None:
        self.keep(self.prepare(), broken="write_text")
        again = self.prepare()
        self.assertEqual([(one["pack"], one["path"], one["quote"]) for one in again["open_breaks"]], [(name, "features/jars/jars.py", BREAK["quote"]) for name in ("writes", "changed_code")])
        write_text(self.module / "features/jars/jars.py", CODE.replace('"jam"', '"tea"'))
        changed = self.prepare()
        self.assertEqual(changed["open_breaks"], [])
        self.assertEqual(self.shown(changed), {"writes": ["def fill(path):"], "changed_code": ["def fill(path):"]})
        write_text(self.module / "features/jars/jars.py", CODE)
        store = verdict_store.read_store(Path(again["store"]))
        for verdict in store.verdicts.values():
            for one in verdict["breaks"]:
                one["second"] = ledgers.DROPPED
        verdict_store.write_store(store)
        dropped = self.prepare()
        self.assertEqual((dropped["open_breaks"], dropped["packs"]), ([], []))

    def test_a_kept_break_stays_listed_while_its_piece_is_asked_a_new_question(self) -> None:
        self.keep(self.prepare(), broken="write_text")
        items = json.loads(self.items.read_text(encoding="utf-8"))
        write_json(self.items, [*items, {"name": "new", "question": "Is it new?", "evidence": "The line", "pack": "writes"}])
        again = self.prepare()
        self.assertEqual([item["name"] for pack in again["packs"] for item in pack["items"]], ["new"])
        self.assertEqual([one["name"] for one in again["open_breaks"]], ["about-writes", "about-changed_code"])

    def test_a_complete_run_forgets_the_verdict_of_a_piece_that_is_gone(self) -> None:
        self.keep(self.prepare())
        store_file = Path(self.prepare()["store"])
        before = len(verdict_store.read_store(store_file).verdicts)
        write_text(self.module / "features/jars/jars.py", CODE.partition("\n\n\ndef empty")[0] + "\n")
        self.keep(self.prepare(["writes"]))
        self.assertEqual(len(verdict_store.read_store(store_file).verdicts), before)
        self.keep(self.prepare())
        self.assertLess(len(verdict_store.read_store(store_file).verdicts), before)

    # The Sizes Of What Is Shown //

    def test_an_option_is_shown_with_as_much_of_its_code_tests_and_documents_as_the_limits_allow(self) -> None:
        sizes = {"option_readers": 1, "option_tests": 2, "option_document_lines": 3, "whole_function": 40}
        written = max(sizes["option_readers"], sizes["option_tests"], sizes["option_document_lines"]) + 1
        reader = 'def read_{number}(options):\n    """Read the lid."""\n    unrelated = {number}\n    return options["lid"]\n'
        test = 'def test_{number}():\n    unrelated = {number}\n    assert "lid"\n'
        write_text(self.module / "features/jars/jars.py", "\n\n".join(reader.format(number=number) for number in range(written)))
        write_text(self.module / "__tests__/features/jars/test_jars.py", "\n\n".join(test.format(number=number) for number in range(written)))
        write_text(self.module / "README.md", "# Jars\n\n" + "".join(f"Line {number}: the `lid` is the color of each jar.\n\n" for number in range(written)))
        profile_file = Path(self.session.environ[PROFILE_FOLDER_VARIABLE]) / PROFILE_FILE_NAME
        profile = json.loads(profile_file.read_text(encoding="utf-8"))
        write_json(profile_file, {**profile, PROFILE_LIMITS_KEY: {"audits": sizes}})
        self.ask(["options"])
        text = next(piece["text"] for pack in self.prepare()["packs"] for piece in pack["pieces"] if "options.lid" in piece["text"])
        self.assertEqual(text.count('return options["lid"]'), sizes["option_readers"])
        self.assertEqual(text.count('assert "lid"'), sizes["option_tests"])
        self.assertEqual(text.count("is the color of each jar"), sizes["option_document_lines"])
        self.assertNotIn("unrelated", text)

    # Planted Pieces //

    def test_planted_pieces_look_like_the_others_and_are_told_from_the_source_files(self) -> None:
        self.ask(["writes", "failures"], planted=["writes"])
        write_text(self.module / "features/jars/lids.py", "def close():\n    raise ValueError\n")
        inventory = self.prepare()
        self.assertEqual(inventory["unproven"], [f"{path_key(self.items.parent.parent)}:about-failures"])
        pack = next(pack for pack in inventory["packs"] if pack["name"] == "writes")
        self.assertEqual({frozenset(piece) for piece in pack["pieces"]}, {frozenset(pack["pieces"][0])})
        self.assertEqual([piece["id"] for piece in pack["pieces"]], list(range(1, len(pack["pieces"]) + 1)))
        expected, is_as_prepared = packs.planted_in(inventory, pack)
        self.assertTrue(is_as_prepared)
        texts = {piece["id"]: piece["text"] for piece in pack["pieces"]}
        self.assertEqual({texts[number]: [one.verdict for one in wanted] for number, wanted in expected.items()}, {PLANTED["breaks"]: [verdict_store.BREAKS], PLANTED["keeps"]: [verdict_store.HOLDS]})
        self.assertNotIn("planted", json.dumps(inventory))

    def test_a_planted_pair_changed_or_gone_since_the_run_was_prepared_is_noticed(self) -> None:
        self.ask(["writes"], planted=["writes"])
        inventory = self.prepare()
        for pairs in ([{"item": "about-writes", **PLANTED, "breaks": "def pour():\n    spill()\n"}], []):
            with self.subTest(pairs=len(pairs)):
                write_json(self.items.parent / AUDIT_PLANTED_FILE.name, pairs)
                expected, is_as_prepared = packs.planted_in(inventory, inventory["packs"][0])
                self.assertEqual((len(expected), is_as_prepared), (len(pairs), False))

    def test_the_two_pieces_of_a_pair_never_show_one_path_and_a_piece_of_a_whole_file_starts_at_its_first_line(self) -> None:
        self.ask(["writes", "texts", "placement"], planted=["writes", "texts", "placement"])
        write_text(self.module / "content/notes/lid.md", "Keep the lid on.\n")
        inventory = self.prepare(with_everything=True)
        self.assertGreater(len(inventory["packs"]), 3)
        for pack in inventory["packs"]:
            shown = [piece for piece in pack["pieces"] if piece["id"] in packs.planted_in(inventory, pack)[0]]
            with self.subTest(pack=pack["id"]):
                self.assertEqual(len({piece["path"] for piece in shown}), 2)
                self.assertEqual({piece["first_line"] == 1 for piece in shown}, {pack["name"] in planted_pieces.WHOLE_FILE_PACKS})
        readme = planted_pieces.other_path("content/skills/bake/README.md", "text")
        self.assertRegex(readme, r"^content/skills/bake-\w+/README\.md$")

    def test_the_two_pieces_of_a_pair_share_a_path_where_every_piece_of_the_pack_does(self) -> None:
        pair = {"path": MODULE_FILE_NAME, "breaks": "The lid is red.\n", "keeps": "The jar is full.\n"}
        made = planted_pieces.planted_pieces(planted_pieces.ONE_FILE_PACK, [("about-options", pair)], planted_pieces.Planted({}, self.module, [""]))
        self.assertEqual([piece.path for piece, _expected in made], [MODULE_FILE_NAME] * 2)

    def test_a_planted_text_is_shown_at_the_places_that_its_own_lines_say(self) -> None:
        self.ask(["writes"])
        one = {**PLANTED, "item": "about-writes", "breaks": "--- features/jars/tip.py, lines 31 to 32 ---\n" + PLANTED["breaks"]}
        two = "--- features/jars/fill.py, lines 8 to 9 ---\ndef fill(jar):\n    stated(jar)\n\n--- docs/jars.md, lines 3 to 3 ---\nA jar is filled.\n"
        write_json(self.items.parent / AUDIT_PLANTED_FILE.name, [{**one, "keeps": two}])
        pack = self.prepare()["packs"][0]
        shown = {piece["path"]: piece for piece in pack["pieces"]}
        tip, fill = shown["features/jars/tip.py"], shown["features/jars/fill.py"]
        self.assertEqual((tip["first_line"], tip["last_line"], tip["text"]), (31, 32, PLANTED["breaks"]))
        self.assertEqual((fill["text"], [place["path"] for place in fill["places"]]), (two, ["features/jars/fill.py", "docs/jars.md"]))

    def test_a_planted_path_of_a_module_is_shown_where_the_target_holds_such_files(self) -> None:
        engine = self.session.root / "mill"
        for place in ("baseline/features/heat", "baseline/__tests__/features", "__tests__", "docs", "examples/shop/modules/till/content/skills"):
            (engine / place).mkdir(parents=True)
        homes = ["", "baseline", "examples/shop/modules/till"]
        for path, shown in (
            ("features/jars/pour.py", "baseline/features/jars/pour.py"),
            ("__tests__/features/jars/test_pour.py", "baseline/__tests__/features/jars/test_pour.py"),
            ("content/skills/bake/README.md", "examples/shop/modules/till/content/skills/bake/README.md"),
            ("docs/jars.md", "docs/jars.md"),
            ("lids.md", "lids.md"),
        ):
            with self.subTest(path=path):
                self.assertEqual(planted_pieces.path_in_target(path, engine, homes), shown)
                self.assertEqual(planted_pieces.path_in_target(path, self.module, [""]), path)

    def test_every_pack_has_a_planted_pair_also_in_the_full_read(self) -> None:
        self.ask(["writes", "failures", "texts"], planted=["writes", "failures", "texts"])
        profile_file = Path(self.session.environ[PROFILE_FOLDER_VARIABLE]) / PROFILE_FILE_NAME
        profile = json.loads(profile_file.read_text(encoding="utf-8"))
        write_json(profile_file, {**profile, PROFILE_LIMITS_KEY: {"audits": {"pack": 200}}})
        inventory = self.prepare(with_everything=True)
        self.assertGreater(sum(pack["name"] == collectors.EVERYTHING for pack in inventory["packs"]), 1)
        proven = set()
        for pack in inventory["packs"]:
            expected, is_as_prepared = packs.planted_in(inventory, pack)
            self.assertTrue(is_as_prepared)
            self.assertEqual({one.verdict for wanted in expected.values() for one in wanted}, {verdict_store.BREAKS, verdict_store.HOLDS})
            proven.update(one.item for wanted in expected.values() for one in wanted if pack["name"] == collectors.EVERYTHING)
        self.assertEqual(len(proven), 3)

    # Collectors //

    def test_an_option_comes_with_its_readers_and_its_tests(self) -> None:
        self.ask(["options"])
        texts = [piece["text"] for pack in self.prepare()["packs"] for piece in pack["pieces"]]
        lid = next(text for text in texts if "options.lid" in text)
        self.assertIn("def look(options)", lid)
        self.assertIn("def test_look()", lid)
        feature = next(text for text in texts if "features.jars" in text)
        self.assertIn("features/jars/jars.py", feature)

    def pack_text(self, name: str) -> str:
        """Give everything that one pack shows of the module."""
        self.ask([name])
        return "\n".join(piece["text"] for pack in self.prepare([name])["packs"] for piece in pack["pieces"])

    def test_the_texts_that_code_hands_to_an_agent_are_gathered_and_those_of_problems_are_not(self) -> None:
        wiring = "from lib.forms.always_on_text import build_always_on_text\n\nLEAD = 'Label every jar.'\n\n\ndef shelf_line():\n    return 'Keep the lids dry.'\n\n\ndef hand(context):\n    context.issues.add('jars', 'the shelf is not known')\n    context.handoffs.hand('always_on_text', build_always_on_text(LEAD + shelf_line(), 1))\n"
        write_text(self.module / "features/jars/wiring/shared/hand.py", wiring)
        write_text(self.session.root / "engine/lib/forms/always_on_text.py", "def build_always_on_text(text, place):\n    return {'text': text, 'place': place}\n")
        shown = self.pack_text("texts")
        self.assertIn("Label every jar.", shown)
        self.assertIn("Keep the lids dry.", shown)
        self.assertNotIn("the shelf is not known", shown)

    def test_a_neutral_function_that_types_a_key_of_an_event_is_gathered(self) -> None:
        write_text(self.module / "features/jars/listen.py", "def jar_of(event):\n    return event.get('jar_id')\n\n\ndef lid_of(jar):\n    return jar.get('lid_id')\n")
        shown = self.pack_text("brand_shapes")
        self.assertIn("jar_id", shown)
        self.assertNotIn("lid_id", shown)

    def test_what_a_writer_asks_about_a_place_and_a_path_of_another_modules_state_are_gathered(self) -> None:
        code = "def is_ours(path) -> bool:\n    return path.suffix == '.jar'\n\n\ndef clear(path):\n    if is_ours(path):\n        path.unlink()\n"
        write_text(self.module / "features/jars/clear.py", code)
        write_text(self.module / "features/jars/count.py", "def shelf_count(data_folder):\n    return (data_folder / 'shelves').exists()\n")
        shown = self.pack_text("writes")
        self.assertIn("def is_ours", shown)
        self.assertIn("def shelf_count", shown)

    def test_a_function_that_puts_a_feature_back_is_gathered_with_the_issues(self) -> None:
        write_text(self.module / "features/jars/keep.py", "def keep_on(features):\n    features['jars'] = True\n")
        self.assertIn("def keep_on", self.pack_text("issues"))

    def test_an_option_comes_with_the_lines_of_the_documents_that_say_what_it_does(self) -> None:
        write_text(self.module / "docs/lids.md", "The key `lid` sets the colour and the size of every lid.\n\n| `lid` | `red` |\n")
        shown = self.pack_text("options")
        self.assertIn("sets the colour and the size", shown)
        self.assertNotIn("| `lid` |", shown)

    def test_a_weak_test_is_judged_on_a_first_run_and_the_others_only_when_changed(self) -> None:
        self.ask(["tests"])
        first = self.prepare()
        self.assertEqual(self.shown(first), {"tests": ["def test_there():"]})
        self.keep(first)
        write_text(self.module / "__tests__/features/jars/test_jars.py", TEST_CODE.replace("assert 'lid'", "assert 'jar'"))
        self.assertEqual(self.shown(self.prepare()), {"tests": ["def test_look():"]})

    def test_the_settings_document_of_a_brand_is_judged_by_the_items_of_its_agent_module(self) -> None:
        brand = audit_session_case.BRAND
        agent = self.session.root / "modules" / f"agent-{brand}"
        write_json(agent / AUDIT_ITEMS_FILE, [{"name": "setting-has-a-why", "question": "Has it a why?", "evidence": "The why"}])
        write_json(self.module / "content" / "settings" / f"{brand}.json", {"enforce": []})
        inventory, _problems = reading_inventory.make_pack_inventory(str(self.module), None, None, self.session.environ, ["content"])
        asked = {(item["source"], piece["path"]) for pack in inventory["packs"] for item in pack["items"] for piece in pack["pieces"]}
        self.assertEqual(asked, {(path_key(agent), f"content/settings/{brand}.json")})

    def test_the_amendments_of_a_module_are_judged_by_the_items_of_the_baseline(self) -> None:
        baseline = self.session.root / "engine" / BASELINE_FOLDER_NAME
        write_json(baseline / MODULE_FILE_NAME, {"name": "base", "features": {"amendments": True}, "content_types": {"amendments": {"feature": "amendments"}}})
        write_json(baseline / AUDIT_ITEMS_FILE, [{"name": "amendment-is-new", "question": "Is it new?", "evidence": "The section"}])
        amendment = "content/amendments/bake.md"
        for is_amended in (False, True):
            with self.subTest(is_amended=is_amended):
                if is_amended:
                    write_text(self.module / amendment, "# Amendments to bake\n")
                inventory, _problems = reading_inventory.make_pack_inventory(str(self.module), None, None, self.session.environ, ["content"])
                asked = {(item["name"], piece["path"]) for pack in inventory["packs"] if pack["group"] == path_key(baseline) for item in pack["items"] for piece in pack["pieces"]}
                self.assertEqual(asked, {("amendment-is-new", amendment)} if is_amended else set())

    def test_another_engine_is_read_by_its_own_code_also_with_no_root(self) -> None:
        engine = self.session.root / "second"
        write_text(engine / ENGINE_VERSION_FILE_NAME, "1\n")
        write_text(engine / "lib" / "jars.py", CODE)
        made = [reading_inventory.make_pack_inventory(str(engine), root, str(self.items), self.session.environ)[0] for root in (None, str(engine))]
        self.assertEqual(*[(inventory["roots"], [piece["text"] for pack in inventory["packs"] for piece in pack["pieces"]]) for inventory in made])

    def test_the_verdicts_on_a_file_of_items_are_kept_apart(self) -> None:
        given = self.prepare()["store"]
        inventory, _problems = reading_inventory.make_pack_inventory(str(self.module), None, None, self.session.environ)
        self.assertNotEqual(inventory["store"], given)

    def test_a_pack_that_does_not_exist_is_refused_by_name_and_reported_in_an_item(self) -> None:
        inventory, problems = reading_inventory.make_pack_inventory(str(self.module), None, str(self.items), self.session.environ, ["lids"])
        self.assertIsNone(inventory)
        self.assertIn("lids", problems[0])
        self.ask(["lids"])
        _inventory, problems = reading_inventory.make_pack_inventory(str(self.module), None, str(self.items), self.session.environ)
        self.assertEqual(len(problems), 1)
        self.assertIn("lids", problems[0])

    def test_each_pack_is_written_as_the_file_that_a_reader_gets(self) -> None:
        inventory = self.prepare(["writes"])
        (file,) = packs.write_packs(inventory, self.session.root / "run")
        text = file.read_text(encoding="utf-8")
        self.assertIn("Does it hold for writes?", text)
        self.assertIn('    path.write_text("jam")\n', text)


if __name__ == "__main__":
    unittest.main()

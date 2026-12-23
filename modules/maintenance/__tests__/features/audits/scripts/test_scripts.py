"""Tests of the scripts of an audit, run in this process in a temporary session."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import json
import unittest
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple
from unittest import mock

from baseline.__tests__.engine_test_helpers import write_json, write_text
from baseline.features.entry.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE
from baseline.features.launching.variables import BRAND_VARIABLE, PROFILE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from baseline.features.modules.module_code import import_module_file
from baseline.features.wired_folder.places import places_of, read_places
from baseline.file_names import ENGINE_ROOT, MODULE_FILE_NAME, PLACES_PATH, PROFILE_FILE_NAME, PROFILE_LIMITS_KEY
from lib.files.files import render_json_object
from lib.names.names import path_key

MODULE_FOLDER = Path(__file__).resolve().parents[4]
SCRIPTS_FOLDER = MODULE_FOLDER / "features" / "audits" / "scripts"

audit_session_case = import_module_file(Path(__file__).resolve().parents[1] / "audit_session_case.py")
audits = import_module_file(SCRIPTS_FOLDER / "audits.py")
gate = import_module_file(SCRIPTS_FOLDER / "gate.py")
gate_run = import_module_file(SCRIPTS_FOLDER.parent / "gate_run.py")
audit_items = import_module_file(SCRIPTS_FOLDER.parent / "items.py")
inventory_script = import_module_file(SCRIPTS_FOLDER / "inventory.py")
links = import_module_file(SCRIPTS_FOLDER / "links.py")
pieces = import_module_file(SCRIPTS_FOLDER.parent / "evidence" / "pieces.py")
prepare = import_module_file(SCRIPTS_FOLDER / "prepare.py")
reading_inventory = import_module_file(SCRIPTS_FOLDER.parent / "reading_inventory.py")
run_folder_script = import_module_file(SCRIPTS_FOLDER / "run_folder.py")
runner_settings = import_module_file(SCRIPTS_FOLDER.parent / "runner_settings.py")
settings_script = import_module_file(SCRIPTS_FOLDER / "settings.py")
target = import_module_file(SCRIPTS_FOLDER.parent / "target.py")
verdict_store = import_module_file(SCRIPTS_FOLDER.parent / "verdict_store.py")
wire_copy = import_module_file(SCRIPTS_FOLDER / "wire_copy.py")

# CONSTANTS ---------------------------------------------------------------- #

CLEAN = "clean-module"
FAULTY = "faulty-module"
HANDLER = "notes-handler"
OFF = "off-module"

# A function that breaks an item calls `wrong_<item>`, in the audited module and in the planted pieces alike.
ITEM_PACKS = {"stated": "writes", "whole": "writes", "simple": "changed_code"}
JARS = 'def fill(path):\n    """Fill a jar."""\n    wrong_stated(path)\n    path.write_text("jam")\n\n\ndef empty(path):\n    """Empty a jar."""\n    path.unlink()\n'

# HELPERS ---------------------------------------------------------------- #


def run(script, arguments: Sequence[object], *environ: Mapping[str, str]) -> Tuple[int, List[str], str]:
    """Run a script's main, giving its exit code, its printed lines, and its errors."""
    output, errors = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
        code = script.main([str(argument) for argument in arguments], *environ)
    return code, output.getvalue().splitlines(), errors.getvalue()


def snapshot(folder: Path) -> Dict[str, Tuple[int, int]]:
    """Give every file under a folder with its size and its time of change."""
    return {path.relative_to(folder).as_posix(): (path.stat().st_size, path.stat().st_mtime_ns) for path in folder.rglob("*") if path.is_file() and path.suffix != ".pyc"}


# CORE - TESTS ---------------------------------------------------------------- #


class ScriptsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.session = audit_session_case.make_audit_session([HANDLER, CLEAN])
        self.addCleanup(self.session.temporary.cleanup)
        self.environ = self.session.environ
        self.no_session = {name: value for name, value in self.environ.items() if name != WIRED_FOLDER_VARIABLE}

    def set_options(self, options: dict) -> None:
        """Set the options of this module's group `audits` in the session's profile."""
        profile_file = Path(self.environ[PROFILE_FOLDER_VARIABLE]) / PROFILE_FILE_NAME
        audit_session_case.configure(profile_file, MODULE_FOLDER, {"options": {"audits": options}})

    def set_limits(self, limits: dict) -> None:
        """Set the limits of the group `audits` in the session's profile."""
        profile_file = Path(self.environ[PROFILE_FOLDER_VARIABLE]) / PROFILE_FILE_NAME
        profile = json.loads(profile_file.read_text(encoding="utf-8"))
        write_json(profile_file, {**profile, PROFILE_LIMITS_KEY: {"audits": limits}})

    # Prepare And Inventory //

    def test_the_items_come_from_this_module_the_target_and_the_handler_of_its_content_and_fit_the_target(self) -> None:
        read_session, resolve = prepare.read_session(self.environ)[0], target.resolve_target

        def items_of(session, audited) -> List[dict]:
            """Give the items of a target, none of which is left out."""
            items, problems = reading_inventory.target_items(session, audited)
            self.assertEqual(problems, [])
            return items

        own = path_key(MODULE_FOLDER)
        module_items = items_of(read_session, resolve(self.session.modules[CLEAN])[0])
        handler = path_key(self.session.modules[HANDLER])
        self.assertEqual({item["source"] for item in module_items}, {own, handler})
        self.assertIn(audit_items.item_id(handler, "note-is-short"), [item["id"] for item in module_items])
        engine_items = items_of(read_session, resolve(self.session.root / "engine")[0])
        self.assertEqual({item["source"] for item in engine_items}, {own})
        by_target = [{item["id"] for item in module_items if item["source"] == own}, {item["id"] for item in engine_items}]
        self.assertTrue(by_target[0] - by_target[1] and by_target[1] - by_target[0] and by_target[0] & by_target[1])
        itself = [item["id"] for item in items_of(read_session, resolve(MODULE_FOLDER)[0])]
        self.assertEqual(len(itself), len(set(itself)))

    def test_prepare_refuses_no_target_no_session_and_unusable_options_and_writes_nothing(self) -> None:
        self.assertEqual(run(prepare, [self.session.root], self.environ)[0], USAGE_EXIT_CODE)
        self.assertEqual(run(prepare, [self.session.modules[CLEAN]], self.no_session)[0], USAGE_EXIT_CODE)
        self.set_options({"kept_runs": 0, "tiers": {"reader": "huge"}})
        code, lines, errors = run(prepare, [self.session.modules[CLEAN]], self.environ)
        self.assertEqual((code, lines), (USAGE_EXIT_CODE, []))
        self.assertIn("kept_runs", errors)
        self.assertIn("tiers.reader", errors)
        self.set_options({})
        self.assertEqual(run(prepare, [self.session.modules[CLEAN], "--pack", "lids"], self.environ)[0], USAGE_EXIT_CODE)
        self.assertEqual(list(self.session.root.rglob(prepare.INVENTORY_FILE)), [])

    def test_each_run_folder_is_new_and_empty_in_the_data_folder_of_this_module(self) -> None:
        first, second = (Path(run(run_folder_script, [], self.environ)[1][0]) for _ in range(2))
        self.assertNotEqual(first, second)
        data_folder = read_places(self.session.wired).data_folder(path_key(MODULE_FOLDER))
        for folder in (first, second):
            self.assertEqual((folder.parent, list(folder.iterdir())), (data_folder, []))
        self.assertEqual(run(run_folder_script, [], self.no_session)[0], USAGE_EXIT_CODE)

    def test_a_run_folder_is_made_in_a_session_that_does_not_load_this_module(self) -> None:
        places = places_of(Path(self.environ[PROFILE_FOLDER_VARIABLE]), Path(ENGINE_ROOT), {})
        wired = self.session.root / "wired-without-maintenance"
        write_text(wired / PLACES_PATH, render_json_object(places.to_dict()))
        code, lines, errors = run(run_folder_script, [], {**self.environ, WIRED_FOLDER_VARIABLE: str(wired)})
        self.assertEqual((code, errors), (0, ""))
        self.assertEqual(Path(lines[0]).parent, places.data_folder(path_key(MODULE_FOLDER)))

    def test_a_run_folder_is_refused_when_the_places_name_another_engine_root(self) -> None:
        places = places_of(Path(self.environ[PROFILE_FOLDER_VARIABLE]), self.session.root / "another-engine", {})
        wired = self.session.root / "wired-for-another-engine"
        write_text(wired / PLACES_PATH, render_json_object(places.to_dict()))
        code, lines, errors = run(run_folder_script, [], {**self.environ, WIRED_FOLDER_VARIABLE: str(wired)})
        self.assertEqual((code, lines), (USAGE_EXIT_CODE, []))
        self.assertTrue(errors)

    # Items And Settings //

    def test_an_items_file_replaces_the_items_names_its_source_and_a_bad_item_is_reported_and_left_out(self) -> None:
        items_file = self.session.root / "pantry" / "audit" / "items.json"
        items_file.parent.mkdir(parents=True)
        items_file.write_text(json.dumps([{"name": "jars", "question": "Are the jars labelled?", "evidence": "Each label", "pack": "placement"}, {"name": "lids"}]), encoding="utf-8")
        key = path_key(self.session.root / "pantry")
        for case, script in (("inventory", inventory_script), ("prepare", prepare)):
            with self.subTest(case=case):
                code, lines, errors = run(script, [self.session.modules[CLEAN], "--items", items_file], self.environ)
                text = "\n".join(lines) if script is inventory_script else (Path(lines[0].split(": ", 1)[1]) / prepare.INVENTORY_FILE).read_text(encoding="utf-8")
                self.assertEqual(code, 0)
                self.assertIn("audit item 2", errors)
                self.assertEqual([(item["id"], item["source"]) for item in json.loads(text)["packs"][0]["items"]], [(audit_items.item_id(key, "jars"), key)])
        items_file.write_text("{}", encoding="utf-8")
        self.assertEqual(run(inventory_script, [self.session.modules[CLEAN], "--items", items_file], self.environ)[:2], (USAGE_EXIT_CODE, []))
        self.assertEqual(run(inventory_script, [self.session.modules[CLEAN]], self.no_session)[:2], (USAGE_EXIT_CODE, []))

    def test_the_inventory_of_a_root_leaves_out_its_modules_and_no_pack_is_over_the_size_but_one_piece(self) -> None:
        engine, items_file = self.session.root / "made-up-engine", self.session.root / "asked" / "audit" / "items.json"
        for relative in ("README.md", "modules/README.md", "lib/big.md", "lib/__fixtures__/left-out.md", "modules/stock/README.md", f"modules/stock/{MODULE_FILE_NAME}"):
            write_text(engine / relative, "A line of the engine.\n" * 5)
        write_json(items_file, [{"name": "lines", "question": "Is it a line?", "evidence": "The line"}])
        self.set_limits({"pack": 60})
        code, lines, errors = run(inventory_script, ["--root", engine, "--items", items_file, "--pack", "everything"], self.environ)
        self.assertEqual((code, errors), (0, ""))
        found = json.loads("\n".join(lines))["packs"]
        self.assertTrue(all(pack["chars"] <= 60 for pack in found))
        self.assertEqual({piece["path"] for pack in found for piece in pack["pieces"]}, {"README.md", "modules/README.md", "lib/big.md"})

    def test_the_settings_in_effect_show_the_profile_over_the_defaults_and_a_bad_one_fails(self) -> None:
        tier = json.loads((MODULE_FOLDER / MODULE_FILE_NAME).read_text(encoding="utf-8"))["options"]["audits"]["tiers"]["verifier"]
        self.set_options({"kept_runs": 70, "tiers": {"reader": "lg"}})
        code, lines, errors = run(settings_script, [], self.environ)
        self.assertEqual((code, errors), (0, ""))
        for start in ("audits.kept_runs = 70  [", 'audits.tiers.reader = "lg"  [', f"audits.tiers.verifier = {json.dumps(tier)}  ["):
            self.assertTrue(any(line.startswith(start) for line in lines), lines)
        self.set_options({"kept_runs": 0, "tiers": {"verifier": "huge"}})
        code, _lines, errors = run(settings_script, [], self.environ)
        self.assertEqual(code, FAILURE_EXIT_CODE)
        self.assertIn("kept_runs", errors)
        self.assertIn("tiers.verifier", errors)

    def test_outside_a_session_the_settings_are_the_defaults_from_the_module_file(self) -> None:
        code, lines, errors = run(settings_script, [], {})
        self.assertEqual((code, errors), (0, ""))
        self.assertTrue(lines and all(line.endswith(f"[{MODULE_FILE_NAME}]") for line in lines), lines)

    def test_each_count_and_each_tier_is_checked(self) -> None:
        settings = {"audits": {"zero": 0, "text": "5", "flag": True, "good": 5}}
        self.assertEqual([problem.split()[2] for problem in runner_settings.count_problems(settings, ["good", "zero", "text", "flag", "missing"])], ["audits.zero", "audits.text", "audits.flag", "audits.missing"])
        self.assertEqual(len(runner_settings.tier_problems({"audits": {"tiers": {"reader": "largest"}}})), len(runner_settings.TIER_ROLES))
        self.assertEqual(runner_settings.tier_problems({"audits": {"tiers": []}}), ["the option audits.tiers is not an object"])

    def test_an_inventory_holds_the_limits_of_the_profile_and_an_unusable_one_is_said_and_takes_the_engine_value(self) -> None:
        self.set_limits({"mark": 0, "shown_piece": 71})
        code, lines, errors = run(inventory_script, [self.session.modules[CLEAN]], self.environ)
        self.assertEqual(code, 0)
        self.assertIn("audits.mark", errors)
        inventory = json.loads("\n".join(lines))
        self.assertEqual((inventory["shown_piece"], inventory["mark"] > 0), (71, True))

    def test_the_problems_of_a_pack_are_shown_up_to_the_limit_of_the_profile(self) -> None:
        self.set_limits({"shown_problems": 1})
        code, lines, _errors = run(inventory_script, [self.session.modules[CLEAN]], self.environ)
        self.assertEqual(code, 0)
        shown = gate_run.shown_problems(["first", "second", "third"], json.loads("\n".join(lines))["shown_problems"])
        self.assertEqual(("first" in shown, "second" in shown, "2 more" in shown), (True, False, True))

    # The Wired Copy //

    def test_wire_copy_prints_the_issues_of_a_real_wiring_and_leaves_nothing_behind(self) -> None:
        copies = self.session.root / "copies"
        copies.mkdir()
        before = snapshot(self.session.root)
        wired = []

        def keep(*arguments, **options):
            """Wire the copy, and keep how much it wrote."""
            result = wire_copy_function(*arguments, **options)
            wired.append(len(result.changes))
            self.assertTrue(result.wired_folder.is_relative_to(copies) and result.wired_folder.is_dir())
            return result

        wire_copy_function = wire_copy.wire_copy
        with mock.patch("tempfile.tempdir", str(copies)), mock.patch.object(wire_copy, "wire_copy", keep):
            code, lines, errors = run(wire_copy, [self.session.modules[FAULTY]], self.environ)
        self.assertEqual((code, errors), (0, ""))
        self.assertIn("loose", "\n".join(lines))
        self.assertGreater(wired[0], 0)
        self.assertEqual(list(copies.iterdir()), [])
        self.assertEqual(snapshot(self.session.root), before)

    def test_wire_copy_keeps_the_settings_of_a_module_the_profile_loads_and_turns_on_one_it_does_not(self) -> None:
        loaded = audit_session_case.make_audit_session([HANDLER, OFF])
        self.addCleanup(loaded.temporary.cleanup)
        for session, turned_on in ((loaded, False), (self.session, True)):
            with self.subTest(turned_on=turned_on):
                code, lines, errors = run(wire_copy, [session.modules[OFF]], session.environ)
                self.assertEqual((code, errors), (0, ""))
                self.assertEqual("docs/nowhere.md" in "\n".join(lines), turned_on, lines)

    def test_wire_copy_refuses_no_module_an_engine_no_session_and_no_brand(self) -> None:
        no_brand = {name: value for name, value in self.environ.items() if name != BRAND_VARIABLE}
        module = self.session.modules[CLEAN]
        for case, folder, environ in (("no module", self.session.root, self.environ), ("an engine", self.session.root / "engine", self.environ), ("no session", module, self.no_session), ("no brand", module, no_brand)):
            with self.subTest(case=case):
                self.assertEqual(run(wire_copy, [folder], environ)[:2], (USAGE_EXIT_CODE, []))

    # Audits And Links //

    def test_the_audits_print_a_line_for_each_finding_and_nothing_else(self) -> None:
        code, lines, _errors = run(audits, [self.session.modules[FAULTY], "--audit", "work_markers"], self.environ)
        self.assertEqual((code, len(lines)), (0, 1))
        self.assertTrue(lines[0].startswith("work_markers: README.md:3: "))
        self.assertEqual(run(audits, [self.session.modules[CLEAN], "--audit", "work_markers"], self.environ), (0, [], ""))
        self.assertEqual(run(audits, [self.session.root], self.environ)[0], USAGE_EXIT_CODE)

    def test_an_out_file_gets_the_findings_whole_and_nothing_is_printed(self) -> None:
        out = self.session.root / "findings.txt"
        self.assertEqual(run(audits, [self.session.modules[FAULTY], "--audit", "work_markers", "--audit", "python_commands", "--out", out], self.environ), (0, [], ""))
        self.assertEqual({line.split(": ")[0] for line in out.read_text(encoding="utf-8").splitlines()}, {"work_markers", "python_commands"})

    def test_covered_findings_are_counted_the_open_ones_are_shown_and_the_rest_on_request(self) -> None:
        module = self.session.modules[CLEAN]
        for name in ("flour", "water"):
            (module / "docs" / f"{name}.md").write_text(f"One clause {chr(0x2014)} and another.\n", encoding="utf-8")
        entries = []
        for line, reason in zip(run(audits, [module, "--audit", "writing"], self.environ)[1], ("Open: the flour is due.", "The water is quoted.")):
            audit, place, text = line.split(": ", 2)
            entries.append({"audit": audit, "path": place.rsplit(":", 1)[0], "text": text, "reason": reason})
        (module / "audit").mkdir()
        (module / "audit" / "exceptions.json").write_text(json.dumps(entries), encoding="utf-8")
        code, lines, errors = run(audits, [module, "--audit", "writing"], self.environ)
        self.assertEqual((code, len(lines)), (0, 1))
        self.assertTrue(lines[0].endswith("[Open: the flour is due.]"), lines)
        self.assertIn("2 findings are covered", errors)
        self.assertIn("1 of them open", errors)
        self.assertEqual([line.rsplit("[", 1)[1] for line in run(audits, [module, "--audit", "writing", "--with-exceptions"], self.environ)[1]], [f"{entry['reason']}]" for entry in entries])

    def test_with_no_folder_the_engine_of_the_root_or_of_the_session_is_audited(self) -> None:
        other = self.session.root / "other"
        for engine in (other, self.session.root / "engine"):
            engine.mkdir(exist_ok=True)
            (engine / f"{engine.name}.md").write_text(f"One clause {chr(0x2014)} and another.\n", encoding="utf-8")
        for arguments, name in (([], "engine.md"), (["--root", other], "other.md")):
            code, lines, _errors = run(audits, [*arguments, "--audit", "writing"], self.environ)
            self.assertEqual((code, [line.split(":")[1].strip() for line in lines]), (0, [name]))
        for arguments in (["--root", self.session.root / "absent"], [self.session.root / "engine", "--root", other], ["--path", other / "absent.md"]):
            self.assertEqual(run(audits, arguments, self.environ)[0], USAGE_EXIT_CODE)

    def test_each_place_that_names_a_name_prints_name_by_name_and_never_from_a_fence(self) -> None:
        code, lines, _errors = run(links, ["knead", "docs/oven.md", "docs/oven.md#Heat", "docs/absent.md", "tally"], self.environ)
        clean = path_key(self.session.modules[CLEAN])
        skill = f"{clean}: content/skills/bake/README.md"
        self.assertEqual(code, 0)
        self.assertEqual(
            lines,
            [f"knead: {skill}:6: skill", f"docs/oven.md: {skill}:10: include", f"docs/oven.md#Heat: {skill}:10: include"],
        )
        self.assertEqual(run(links, ["knead"], self.no_session)[0], USAGE_EXIT_CODE)


class RunTest(unittest.TestCase):
    """Whole runs on a made-up module, whose readers are written by the test."""

    def setUp(self) -> None:
        self.session = audit_session_case.make_audit_session([])
        self.addCleanup(self.session.temporary.cleanup)
        self.module = self.session.root / "jars"
        write_json(self.module / MODULE_FILE_NAME, {"name": "jars", "features": {"jars": True}})
        write_text(self.module / "features/jars/jars.py", JARS)
        self.items = self.session.root / "asked" / "audit" / "items.json"
        write_json(self.items, [{"name": name, "question": f"Is it {name}?", "evidence": "The line", "pack": pack} for name, pack in ITEM_PACKS.items()] + [{"name": "shelf", "unchecked": "The shelf is out of reach."}])
        self.plant()

    def plant(self, names: Sequence[str] = tuple(ITEM_PACKS)) -> None:
        """Write a planted pair for each item named."""
        texts = {name: [f"def seal(jar):\n    {word}_{name}(jar)\n    jar.close()\n" for word in ("wrong", "right")] for name in names}
        write_json(self.items.parent / "planted.json", [{"item": name, "path": f"features/jars/seal_{name}.py", "breaks": breaks, "keeps": keeps} for name, (breaks, keeps) in texts.items()])

    def prepare(self, *arguments: object) -> dict:
        """Prepare a run on the module, giving its inventory, and keep its folder and its packs by name."""
        code, self.lines, errors = run(prepare, [self.module, "--items", self.items, *arguments], self.session.environ)
        self.assertEqual((code, errors), (0, ""))
        self.run_folder = Path(self.lines[0].split(": ", 1)[1])
        self.inventory = json.loads((self.run_folder / prepare.INVENTORY_FILE).read_text(encoding="utf-8"))
        self.packs = {pack["name"]: pack for pack in self.inventory["packs"]}
        return self.inventory

    def write(self, pack: dict, breaks: Mapping[int, List[dict]], marks: Optional[str] = None) -> dict:
        """Write the ledger of a pack with some breaks by question, and with its marks or one text in their place."""
        ledger = {"pieces": {str(piece["id"]): marks or " ".join(pieces.piece_marks(piece, self.inventory["mark"])) for piece in pack["pieces"]}, "questions": {str(number): breaks.get(number, []) for number in range(1, len(pack["items"]) + 1)}}
        write_json(self.run_folder / f"{pack['id']}.json", ledger)
        return ledger

    def read(self, name: str) -> dict:
        """Write the ledger of a reader who judges every piece of a pack right."""
        pack = self.packs[name]
        broken = {number: [{"piece": piece["id"], "quote": f"wrong_{item['name']}(", "reason": f"It is not {item['name']} at all."} for piece in pack["pieces"] if f"wrong_{item['name']}" in piece["text"]] for number, item in enumerate(pack["items"], start=1)}
        return self.write(pack, broken)

    def answer(self, reasons: Sequence[str], verdict: str = "kept") -> None:
        """Answer the breaks handed to the second reader last, one with each reason."""
        file = max(self.run_folder.glob("second-*.md"))
        names = [line.split(" ")[2].rstrip(":") for line in file.read_text(encoding="utf-8").splitlines() if line.startswith("=== break ")]
        write_json(file.with_suffix(".json"), {name: {"verdict": verdict, "reason": reason} for name, reason in zip(names, reasons)})

    def store(self):
        """Read what is kept of the module."""
        return verdict_store.read_store(Path(self.inventory["store"]))

    # Runs //

    def test_a_run_goes_from_its_packs_to_the_report_and_keeps_each_pack_that_passed(self) -> None:
        self.prepare()
        self.assertEqual([line.split(": ")[0] for line in self.lines[1:3]], ["reader tier", "second reader tier"])
        handed = [line for line in self.lines if line.startswith("read: ")]
        self.assertEqual([(self.run_folder / line.split(" ")[1]).is_file() for line in handed], [True, True])
        code, lines, _errors = run(gate, [self.run_folder])
        self.assertEqual((code, [line.split(" (")[0] for line in handed]), (FAILURE_EXIT_CODE, [line.rsplit(": ", 1)[0] for line in lines]))

        self.read("writes")
        self.write(self.packs["changed_code"], {})
        code, lines, _errors = run(gate, [self.run_folder])
        self.assertEqual((code, [line.split(": ")[0] for line in lines]), (FAILURE_EXIT_CODE, ["read", "check"]))
        self.assertIn("changed_code-1.md", lines[0])
        self.assertFalse([piece["path"] for piece in self.packs["changed_code"]["pieces"] if piece["path"] in lines[0]])
        self.assertEqual({verdict["pack"] for verdict in self.store().verdicts.values()}, {"writes"})
        self.assertIsNone(self.store().files)
        second = (self.run_folder / "second-1.md").read_text(encoding="utf-8")
        self.assertIn("wrong_stated(path)", second)
        self.assertNotIn("seal", second)

        self.answer(["The place is typed there."])
        self.read("changed_code")
        code, lines, _errors = run(gate, [self.run_folder])
        self.assertEqual((code, [line.split(": ")[0] for line in lines]), (0, ["passed", "report"]))
        report = Path(lines[1].split(": ", 1)[1]).read_text(encoding="utf-8")
        for text in ("**features/jars/jars.py**", "Line 3, stated", "It is not stated at all.", "The place is typed there.", "shelf: The shelf is out of reach."):
            self.assertIn(text, report)
        self.assertNotIn("seal", report)
        self.assertNotIn("seal", Path(self.inventory["store"]).read_text(encoding="utf-8"))
        self.assertIsNotNone(self.store().files)

    def test_a_run_with_nothing_changed_hands_out_no_piece_and_reports_the_break_that_is_still_open(self) -> None:
        self.prepare()
        self.read("writes")
        self.read("changed_code")
        run(gate, [self.run_folder])
        self.answer(["The place is typed there."])
        self.assertEqual(run(gate, [self.run_folder])[0], 0)
        self.assertEqual(self.prepare()["packs"], [])
        self.assertFalse([line for line in self.lines if line.startswith("read: ")])
        code, lines, _errors = run(gate, [self.run_folder])
        self.assertEqual(code, 0)
        opened = Path(lines[-1].split(": ", 1)[1]).read_text(encoding="utf-8").partition("still open")[2]
        self.assertIn("features/jars/jars.py, stated: `wrong_stated(`", opened)

    def test_the_gate_says_where_it_moved_a_store_that_it_cannot_read_and_keeps_the_verdicts_of_the_run(self) -> None:
        self.prepare()
        file = Path(self.inventory["store"])
        write_text(file, "{half")
        self.read("writes")
        lines = run(gate, [self.run_folder])[1]
        moved = [path for path in file.parent.iterdir() if path != file]
        self.assertEqual([path.read_text(encoding="utf-8") for path in moved], ["{half"])
        self.assertIn(verdict_store.set_aside_line(moved[0]), lines)
        self.assertEqual({verdict["pack"] for verdict in self.store().verdicts.values()}, {"writes"})

    def test_a_finished_run_leaves_as_many_finished_runs_as_the_option_says_and_each_unfinished_one(self) -> None:
        kept = 2
        audit_session_case.configure(Path(self.session.environ[PROFILE_FOLDER_VARIABLE]) / PROFILE_FILE_NAME, MODULE_FOLDER, {"options": {"audits": {runner_settings.KEPT_RUNS_OPTION: kept}}})
        self.prepare()
        unfinished, finished = self.run_folder, []
        for _ in range(kept + 1):
            self.prepare("--pack", "aliases")
            self.assertEqual(run(gate, [self.run_folder])[0], 0)
            finished.append(self.run_folder)
        self.assertEqual(set(unfinished.parent.glob("run-*")), {unfinished, *finished[-kept:]})

    def test_each_ledger_of_a_reader_who_did_not_judge_is_refused_and_says_nothing_of_the_planted_pieces(self) -> None:
        self.prepare()
        pack = self.packs["writes"]
        first_lines = {piece["id"]: piece["text"].splitlines()[0] for piece in pack["pieces"]}
        flagged = {number: [{"piece": piece, "quote": line, "reason": "It breaks what is asked."} for piece, line in first_lines.items()] for number in (1, 2)}
        copied = [{"piece": next(number for number, line in first_lines.items() if "seal" in line), "quote": 'path.write_text("jam")', "reason": "It names no place."}]
        for case, breaks, marks, problem in (
            ("written without reading", {}, "holds", "other marks"),
            ("only holds", {}, None, gate_run.NOT_PROVEN),
            ("all flagged", flagged, None, gate_run.NOT_PROVEN),
            ("a quote of another piece", {1: copied}, None, "does not hold"),
        ):
            with self.subTest(case=case):
                self.prepare("--pack", "writes")
                self.write(pack, breaks, marks)
                code, lines, _errors = run(gate, [self.run_folder])
                self.assertEqual((code, len(lines)), (FAILURE_EXIT_CODE, 1))
                self.assertIn(problem, lines[0])
                self.assertNotIn("seal", lines[0])
                self.assertFalse((self.run_folder / f"{pack['id']}.json").exists())
                self.assertEqual(self.store().verdicts, {})

    def test_a_pack_refused_as_often_as_it_may_be_read_ends_the_run_incomplete_and_costs_no_other_pack(self) -> None:
        self.prepare()
        self.read("changed_code")
        for count in range(gate_run.MOST_READINGS):
            self.assertEqual(run(gate, [self.run_folder])[1][-1].split(": ")[0], "read", count)
            self.write(self.packs["writes"], {})
        code, lines, _errors = run(gate, [self.run_folder])
        self.assertEqual((code, [line.split(": ")[0] for line in lines]), (FAILURE_EXIT_CODE, ["not read", "incomplete", "report"]))
        self.assertIn("Judged wrong on: stated, whole", Path(lines[-1].split(": ", 1)[1]).read_text(encoding="utf-8"))
        self.assertEqual({verdict["pack"] for verdict in self.store().verdicts.values()}, {"changed_code"})
        self.assertIsNone(self.store().files)
        self.assertEqual(run(gate, [self.run_folder])[:2], (code, lines))

    def test_a_pack_whose_planted_pairs_changed_after_it_was_prepared_is_not_read(self) -> None:
        self.prepare("--pack", "writes")
        self.read("writes")
        self.plant(["stated"])
        code, lines, _errors = run(gate, [self.run_folder])
        self.assertEqual((code, lines[0].split(": ")[0]), (FAILURE_EXIT_CODE, "not read"))
        self.assertIn("prepare a new run", lines[0])
        self.assertEqual(self.store().verdicts, {})

    def test_a_break_waits_until_a_second_reader_gives_it_a_reason_of_its_own(self) -> None:
        write_text(self.module / "features/jars/lids.py", JARS.replace("jam", "lid"))
        self.prepare("--pack", "writes")
        self.read("writes")
        self.assertEqual([line.split(": ")[0] for line in run(gate, [self.run_folder])[1]], ["check"])
        self.answer(["This is a real break."] * 2)
        code, lines, _errors = run(gate, [self.run_folder])
        self.assertEqual((code, [line.split(": ")[0] for line in lines]), (FAILURE_EXIT_CODE, ["check", "not usable", "not usable"]))
        self.assertIn("second-2.md", lines[0])
        self.answer(["The jam has a stated place.", "The lid has a stated place."], "dropped")
        code, lines, _errors = run(gate, [self.run_folder])
        self.assertEqual(code, 0, lines)
        self.assertIn("0 breaks kept, 2 dropped", lines[0])
        self.assertEqual(self.prepare("--pack", "writes")["open_breaks"], [])

    def test_the_form_of_one_ledger_is_checked_for_its_reader_and_changes_nothing(self) -> None:
        self.prepare("--pack", "writes")
        name = self.packs["writes"]["id"]
        self.write(self.packs["writes"], {})
        before = snapshot(self.run_folder)
        code, lines, _errors = run(gate, [self.run_folder, "--form", name])
        self.assertEqual((code, len(lines)), (0, 1))
        self.write(self.packs["writes"], {1: [{"piece": 1, "quote": "", "reason": "It names no place."}]})
        self.assertEqual(run(gate, [self.run_folder, "--form", name])[:2], (FAILURE_EXIT_CODE, ["question 1, piece 1: the break has no quote"]))
        self.assertEqual(set(snapshot(self.run_folder)), set(before))
        self.assertEqual(run(gate, [self.run_folder, "--form", "lids-1"])[0], USAGE_EXIT_CODE)

    def test_the_gate_refuses_a_folder_with_no_inventory_of_packs(self) -> None:
        self.assertEqual(run(gate, [self.session.root])[0], USAGE_EXIT_CODE)
        write_json(self.session.root / prepare.INVENTORY_FILE, {"packs": "none"})
        self.assertEqual(run(gate, [self.session.root])[0], USAGE_EXIT_CODE)

    def test_the_packs_and_the_tier_of_a_run_are_chosen_by_its_arguments(self) -> None:
        self.assertEqual(set(self.prepare() and self.packs), {"writes", "changed_code"})
        self.assertEqual(set(self.prepare("--pack", "writes") and self.packs), {"writes"})
        self.assertFalse(self.inventory["is_complete"])
        self.assertEqual(set(self.prepare("--everything") and self.packs), {"writes", "changed_code", "everything"})
        self.assertEqual(set(self.prepare("--pack", "everything") and self.packs), {"everything"})
        other = next(tier for tier in ("sm", "lg") if tier != self.inventory["tier"])
        self.assertEqual(self.prepare("--tier", other)["tier"], other)
        self.assertIn(f"reader tier: {other}", self.lines)


if __name__ == "__main__":
    unittest.main()

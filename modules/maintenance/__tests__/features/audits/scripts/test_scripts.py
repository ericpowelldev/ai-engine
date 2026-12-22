"""Tests of the scripts of an audit, run in this process in a temporary session."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import json
import unittest
from pathlib import Path
from typing import Dict, List, Mapping, Sequence, Tuple
from unittest import mock

from baseline.features.entry.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE
from baseline.features.launching.variables import BRAND_VARIABLE, PROFILE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from baseline.features.modules.module_code import import_module_file
from baseline.file_names import MODULE_FILE_NAME, PROFILE_FILE_NAME
from lib.audits.inventory import item_id
from lib.names.names import path_key

MODULE_FOLDER = Path(__file__).resolve().parents[4]
SCRIPTS_FOLDER = MODULE_FOLDER / "features" / "audits" / "scripts"

audit_session_case = import_module_file(Path(__file__).resolve().parents[1] / "audit_session_case.py")
audits = import_module_file(SCRIPTS_FOLDER / "audits.py")
gate = import_module_file(SCRIPTS_FOLDER / "gate.py")
inventory_script = import_module_file(SCRIPTS_FOLDER / "inventory.py")
links = import_module_file(SCRIPTS_FOLDER / "links.py")
prepare = import_module_file(SCRIPTS_FOLDER / "prepare.py")
reading_inventory = import_module_file(SCRIPTS_FOLDER.parent / "reading_inventory.py")
run_folder_script = import_module_file(SCRIPTS_FOLDER / "run_folder.py")
runner_settings = import_module_file(SCRIPTS_FOLDER.parent / "runner_settings.py")
settings_script = import_module_file(SCRIPTS_FOLDER / "settings.py")
target = import_module_file(SCRIPTS_FOLDER.parent / "target.py")
wire_copy = import_module_file(SCRIPTS_FOLDER / "wire_copy.py")

# CONSTANTS ---------------------------------------------------------------- #

CLEAN = "clean-module"
FAULTY = "faulty-module"
HANDLER = "notes-handler"
OFF = "off-module"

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

    # Prepare And Gate //

    def test_a_prepared_run_passes_the_gate_only_once_every_area_is_read(self) -> None:
        code, lines, errors = run(prepare, [self.session.modules[CLEAN]], self.environ)
        self.assertEqual((code, errors), (0, ""))
        run_folder = Path(lines[0].split(": ", 1)[1])
        self.assertEqual(run_folder.parent.name, path_key(MODULE_FOLDER))
        self.assertEqual([line.split(": ")[0] for line in lines[1:3]], ["reader tier", "verifier tier"])
        inventory = json.loads((run_folder / prepare.INVENTORY_FILE).read_text(encoding="utf-8"))
        self.assertEqual([line.split(": ")[0] for line in lines[3:]], [area["id"] for area in inventory["areas"]])
        code, refusals, _errors = run(gate, [run_folder])
        self.assertEqual(code, FAILURE_EXIT_CODE)
        self.assertIn("no ledger", refusals[0])
        for area in inventory["areas"]:
            ledger = {
                "files_read": [{"path": entry["path"], "first_line": 1, "last_line": max(entry["last_line"], 1)} for entry in area["files"]],
                "answers": [{"item": item["id"], "status": "not-in-area", "reason": "a reason"} for item in area["items"]],
                "findings": [],
            }
            (run_folder / f"{area['id']}.json").write_text(json.dumps(ledger), encoding="utf-8")
        code, passed, _errors = run(gate, [run_folder])
        self.assertEqual(code, 0, passed)
        self.assertTrue(passed[0].startswith("passed"))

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
        self.assertIn(item_id(handler, "note-is-short"), [item["id"] for item in module_items])
        engine_items = items_of(read_session, resolve(self.session.root / "engine")[0])
        self.assertEqual({item["source"] for item in engine_items}, {own})
        by_target = [{item["id"] for item in module_items if item["source"] == own}, {item["id"] for item in engine_items}]
        self.assertTrue(by_target[0] - by_target[1] and by_target[1] - by_target[0] and by_target[0] & by_target[1])
        itself = [item["id"] for item in items_of(read_session, resolve(MODULE_FOLDER)[0])]
        self.assertEqual(len(itself), len(set(itself)))

    def test_prepare_refuses_no_target_no_session_and_unusable_options_and_writes_nothing(self) -> None:
        self.assertEqual(run(prepare, [self.session.root], self.environ)[0], USAGE_EXIT_CODE)
        self.assertEqual(run(prepare, [self.session.modules[CLEAN]], self.no_session)[0], USAGE_EXIT_CODE)
        self.set_options({"area_chars": 0, "tiers": {"reader": "huge"}})
        code, lines, errors = run(prepare, [self.session.modules[CLEAN]], self.environ)
        self.assertEqual((code, lines), (USAGE_EXIT_CODE, []))
        self.assertIn("area_chars", errors)
        self.assertIn("tiers.reader", errors)
        self.assertEqual(list(self.session.root.rglob(prepare.INVENTORY_FILE)), [])

    def test_the_gate_refuses_a_folder_with_no_inventory_a_missing_ledger_folder_and_files_not_named(self) -> None:
        listed = self.session.root / "listed.json"
        self.assertEqual(run(inventory_script, [self.session.modules[CLEAN], "--out", listed], self.environ)[0], 0)
        self.assertEqual(run(gate, [self.session.root])[0], USAGE_EXIT_CODE)
        self.assertEqual(run(gate, ["--inventory", listed, "--ledgers", self.session.root / "absent"])[0], USAGE_EXIT_CODE)
        with self.assertRaises(SystemExit) as refused, contextlib.redirect_stderr(io.StringIO()):
            gate.main(["--inventory", str(listed)])
        self.assertEqual(refused.exception.code, USAGE_EXIT_CODE)

    def test_an_inventory_and_a_folder_of_ledgers_apart_reach_the_gate(self) -> None:
        listed, ledgers = self.session.root / "listed.json", self.session.root / "ledgers"
        ledgers.mkdir()
        self.assertEqual(run(inventory_script, [self.session.modules[CLEAN], "--out", listed], self.environ), (0, [], ""))
        code, refusals, _errors = run(gate, ["--inventory", listed, "--ledgers", ledgers])
        areas = json.loads(listed.read_text(encoding="utf-8"))["areas"]
        self.assertEqual((code, len(refusals)), (FAILURE_EXIT_CODE, len(areas)))

    def test_each_run_folder_is_new_and_empty_in_the_data_folder_of_this_module(self) -> None:
        first, second = (Path(run(run_folder_script, [], self.environ)[1][0]) for _ in range(2))
        self.assertNotEqual(first, second)
        for folder in (first, second):
            self.assertEqual((folder.parent.name, list(folder.iterdir())), (path_key(MODULE_FOLDER), []))
        self.assertEqual(run(run_folder_script, [], self.no_session)[0], USAGE_EXIT_CODE)

    # Inventory And Settings //

    def test_an_items_file_replaces_the_items_names_its_source_and_a_bad_item_is_reported_and_left_out(self) -> None:
        items_file = self.session.root / "pantry" / "audit" / "items.json"
        items_file.parent.mkdir(parents=True)
        items_file.write_text(json.dumps([{"name": "jars", "question": "Are the jars labelled?", "evidence": "Each label"}, {"name": "lids"}]), encoding="utf-8")
        key = path_key(self.session.root / "pantry")
        for case, script in (("inventory", inventory_script), ("prepare", prepare)):
            with self.subTest(case=case):
                code, lines, errors = run(script, [self.session.modules[CLEAN], "--items", items_file], self.environ)
                text = "\n".join(lines) if script is inventory_script else (Path(lines[0].split(": ", 1)[1]) / prepare.INVENTORY_FILE).read_text(encoding="utf-8")
                self.assertEqual(code, 0)
                self.assertIn("audit item 2", errors)
                self.assertEqual([(item["id"], item["source"]) for item in json.loads(text)["areas"][0]["items"]], [(item_id(key, "jars"), key)])
        items_file.write_text("{}", encoding="utf-8")
        self.assertEqual(run(inventory_script, [self.session.modules[CLEAN], "--items", items_file], self.environ)[:2], (USAGE_EXIT_CODE, []))

    def test_the_inventory_of_a_root_leaves_out_modules_and_an_unusable_area_size_is_refused(self) -> None:
        engine = self.session.root / "made-up-engine"
        for relative in ("README.md", "lib/big.md", "lib/__fixtures__/left-out.md", "modules/stock/README.md"):
            (engine / relative).parent.mkdir(parents=True, exist_ok=True)
            (engine / relative).write_text("A line of the engine.\n" * 5, encoding="utf-8")
        self.set_options({"area_chars": 60})
        code, lines, errors = run(inventory_script, ["--root", engine], self.environ)
        self.assertEqual((code, errors), (0, ""))
        areas = json.loads("\n".join(lines))["areas"]
        self.assertGreater(len(areas), 1)
        self.assertTrue(all(area["chars"] <= 60 for area in areas))
        self.assertEqual({entry["path"] for area in areas for entry in area["files"]}, {"README.md", "lib/big.md"})
        self.set_options({"area_chars": "many"})
        code, _lines, errors = run(inventory_script, ["--root", engine], self.environ)
        self.assertEqual(code, USAGE_EXIT_CODE)
        self.assertIn("area_chars", errors)

    def test_the_settings_in_effect_show_the_profile_over_the_defaults_and_a_bad_one_fails(self) -> None:
        tier = json.loads((MODULE_FOLDER / MODULE_FILE_NAME).read_text(encoding="utf-8"))["options"]["audits"]["tiers"]["verifier"]
        self.set_options({"area_chars": 70, "tiers": {"reader": "lg"}})
        code, lines, errors = run(settings_script, [], self.environ)
        self.assertEqual((code, errors), (0, ""))
        for start in ("audits.area_chars = 70  [", 'audits.tiers.reader = "lg"  [', f"audits.tiers.verifier = {json.dumps(tier)}  ["):
            self.assertTrue(any(line.startswith(start) for line in lines), lines)
        self.set_options({"area_chars": 0, "tiers": {"verifier": "huge"}})
        code, _lines, errors = run(settings_script, [], self.environ)
        self.assertEqual(code, FAILURE_EXIT_CODE)
        self.assertIn("area_chars", errors)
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


if __name__ == "__main__":
    unittest.main()

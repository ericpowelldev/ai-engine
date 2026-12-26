"""Tests of the audits of a module: a clean module of a session gives nothing, a faulty one is found by each audit that `EXPECTED` names, and an audit that needs the session says so without one."""

# IMPORTS ---------------------------------------------------------------- #

import json
import unittest
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from baseline.__tests__.engine_test_helpers import module_text_of, stock_limits, write_json, write_stock_profile, write_text
from baseline.features.launching.variables import ENGINE_ROOT_VARIABLE, PROFILE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from baseline.features.modules.module_code import import_module_file
from baseline.features.wired_folder.places import places_of
from baseline.file_names import PLACES_PATH
from lib.files.files import render_json_object
from lib.names.names import path_key

MODULE_FOLDER = Path(__file__).resolve().parents[3]
AUDIT_FOLDER = MODULE_FOLDER / "features" / "audits"

audit_session_case = import_module_file(Path(__file__).resolve().parent / "audit_session_case.py")
findings_rules = import_module_file(AUDIT_FOLDER / "rules" / "findings.py")
module_audits = import_module_file(AUDIT_FOLDER / "module_audits.py")
runner = import_module_file(AUDIT_FOLDER / "runner.py")
target = import_module_file(AUDIT_FOLDER / "target.py")
wired_copy = import_module_file(AUDIT_FOLDER / "wired_copy.py")

# CONSTANTS ---------------------------------------------------------------- #

BRAND = audit_session_case.BRAND
CLEAN = "clean-module"
FAULTY = "faulty-module"
HANDLER = "notes-handler"
OFF = "off-module"

# A line of a document of the faulty module, written again in a document of the session's engine.
ENGINE_DOCUMENT_LINE = "The brandx agent keeps the oven schedule of the bakery."

# A form of the engine's library that the faulty module uses and that no document of it names.
FORM_FILE = "lib/forms/bread_part.py"
FORM_TEXT = "def read_parts(handed):\n    return handed\n"

# The planted texts that name a person or a machine, put together here so that no file of the engine holds them whole.
HOME_FOLDER = "/".join(("", "Users", "someone", "notes"))
MAIL_ADDRESS = "@".join(("someone", "planted-mail.net"))
PLANTED_DOCUMENTS = {
    "docs/personal.md": f"Mail goes to {MAIL_ADDRESS}.",
    "docs/paths.md": f"The notes sit in {HOME_FOLDER} on one machine.",
    "docs/dashes.md": f"One clause {chr(0x2014)} and another.",
}

# What each audit finds in the faulty module: a part of each of its lines, in order. The audits `code_form` and `layout` have more, which tests of their own count.
EXPECTED = {
    "brand_words": [f"README.md:3: names the brand {BRAND}", f"docs/agent.md:3: names the brand {BRAND}"],
    "content_cuts": ["features/checked/shelf.py:14: cuts content"],
    "dead_code": ["features/checked/twin.py", "features/weights/reach.py", "features/weights/twin.py", "features/weights/scripts/weigh.py:4: no other line names the function weigh"],
    "engine_words": ["docs/words.md:3"],
    "file_name_literals": ["features/weights/reach.py:13"],
    "fixed_engine_root": ["features/checked/scripts/tidy.py:19"],
    "foreign_scripts": ["content/skills/study/README.md:9: the line names a path into the module notes-handler"],
    "import_layers": ["features/weights/bake.py:7: imports flour_scales"],
    "loads_by_path": ["features/weights/bake.py:14: uses sys.path"],
    "machine_paths": ["docs/paths.md:1: the path of a home"],
    "markdown_fences": ["docs/fences.md:7"],
    "missing_tests": ["features/weights/wiring/brandx: the wiring", "features/weights/scripts/weigh.py: no test"],
    "module_imports": ["features/weights/reach.py:5: the file imports", "features/weights/reach.py:12: the file loads code"],
    "module_names": ["features/weights/bake.py:19: types clean-module"],
    "named_parts": ["docs/parts.md:3: the name OVEN_MINUTES is not in", "docs/unread.md: no other document"],
    "named_paths": ["docs/missing.md:3: the path docs/nowhere.md"],
    "names_of_tests": [f"__tests__/features/checked/{name}.py: no code of the test names" for name in ("test_failing", "test_hanging", "test_kettle", "test_weak")],
    "newer_python": ["features/weights/bake.py:25: uses a union of types"],
    "older_forms": ["features/weights/bake.py:19: reads one value by the key module or the key box"],
    "option_owners": ["features/checked/shelf.py:29: the feature checked reads the option give_up_seconds"],
    "options_table": ["README.md: the generated table"],
    "outside_places": ["features/weights/reach.py:13"],
    "passing_functions": ["features/checked/shelf.py:22: the function parts_of"],
    "personal_data": ["docs/personal.md:1: an address of mail"],
    "places_of_tests": ["features/unlisted/__fixtures__: "],
    "python_commands": ["docs/commands.md:3"],
    "real_places": ["__tests__/features/checked/test_kettle.py:13: a test asks Path.home()"],
    "references": [
        "content/skills/study/README.md:5: names the skill nowhere",
        "content/skills/study/README.md:6: the include docs/first.md#Missing has no such heading",
        "content/skills/study/README.md:6: the include ../outside.md must stay inside",
        "content/skills/study/README.md:7: the env SECRET_KEY is a secret",
        "content/skills/study/README.md:7: the env NOT_SET is not set",
        "content/skills/study/README.md:7: the script gone is neither",
        "content/skills/study/README.md:8: the file docs/absent.md is not a file",
    ],
    "repeated_functions": ["features/checked/twin.py:4: the function twice_the_gains has the same body as double_positive of features/weights/twin.py", "features/weights/twin.py:4: the function double_positive"],
    "restated_defaults": ["features/weights/bake.py:21: types a fallback for the option give_up_seconds", "docs/words.md:5: states the default of the option weights.give_up_seconds"],
    "scripts_by_path": ["content/skills/study/README.md:15: starts the script tidy.py", "docs/commands.md:3: starts the script weigh.py"],
    "session_exits": ["features/weights/bake.py:20: the function bake ends the process"],
    "swallowed_errors": ["features/weights/bake.py:17: the function bake catches every error"],
    "system_checks": ["features/weights/bake.py:26: asks sys.platform"],
    "typed_caps": ["features/checked/shelf.py:19: holds a size"],
    "unnamed_forms": ["MAINTENANCE.md: the module uses the form bread_part"],
    "unused_options": ["module.json: no code of the module names the option weights.loaves"],
    "weak_tests": [f"__tests__/features/checked/{name}.py:{line}: " for name, line in (("test_failing", 7), ("test_hanging", 8), ("test_weak", 7))],
    "work_markers": ["README.md:3"],
    "writing": ["docs/dashes.md:1: an em-dash"],
}

# VARIABLES ---------------------------------------------------------------- #

session: Optional[audit_session_case.AuditSession] = None
faulty_lines: Dict[str, List[str]] = {}

# HELPERS ---------------------------------------------------------------- #


def snapshot(folder: Path) -> Dict[str, Tuple[int, int]]:
    """Give every file under a folder with its size and its time of change."""
    return {path.relative_to(folder).as_posix(): (path.stat().st_size, path.stat().st_mtime_ns) for path in folder.rglob("*") if path.is_file() and path.suffix != ".pyc"}


def lines_of(folder: Path, *named: str, environ: Optional[dict] = None) -> Dict[str, List[str]]:
    """Run the audits named, or all of them, on a folder, giving their lines without the audit's name, by audit."""
    run, problem = runner.run_audits(folder, named, session.environ if environ is None else environ)
    assert run is not None, problem
    grouped: Dict[str, List[str]] = {}
    for finding in run.findings:
        grouped.setdefault(finding.audit, []).append(findings_rules.render_finding(finding).split(": ", 1)[1])
    return grouped


def setUpModule() -> None:
    """Make the session, which loads the handler and the clean module, plant a form in its engine and the texts in the faulty module, and run every audit on it once."""
    global session, faulty_lines
    session = audit_session_case.make_audit_session([HANDLER, CLEAN])
    documents = session.root / "engine" / "docs"
    documents.mkdir()
    (documents / "bakery.md").write_text(ENGINE_DOCUMENT_LINE + "\n", encoding="utf-8")
    write_text(session.root / "engine" / FORM_FILE, FORM_TEXT)
    for relative, line in PLANTED_DOCUMENTS.items():
        (session.modules[FAULTY] / relative).write_text(line + "\n", encoding="utf-8")
    faulty_lines = lines_of(session.modules[FAULTY])


def tearDownModule() -> None:
    """Remove the session."""
    session.temporary.cleanup()


# CORE - TESTS ---------------------------------------------------------------- #


class ModuleAuditsTest(unittest.TestCase):
    def test_a_module_with_nothing_wrong_gives_nothing(self) -> None:
        self.assertEqual(lines_of(session.modules[CLEAN]), {})

    def test_a_document_of_a_module_that_restates_a_limit_of_the_engine_is_found(self) -> None:
        own = audit_session_case.make_audit_session([CLEAN])
        self.addCleanup(own.temporary.cleanup)
        value = stock_limits()["general"]["body"]
        write_text(own.modules[CLEAN] / "docs" / "sizes.md", f"# Sizes\n\nThe limit `general.body` is {value} unless set.\n")
        found = lines_of(own.modules[CLEAN], "restated_defaults", environ=own.environ)
        self.assertIn("general.body", "\n".join(found.get("restated_defaults", [])), found)

    def test_a_limit_of_zero_is_no_value_that_a_document_could_restate(self) -> None:
        own = audit_session_case.make_audit_session([CLEAN])
        self.addCleanup(own.temporary.cleanup)
        write_stock_profile(Path(own.environ[ENGINE_ROOT_VARIABLE]), limits={"general": {"body": 0}})
        write_text(own.modules[CLEAN] / "docs" / "sizes.md", "# Sizes\n\nThe limit `general.body` is 0 unless set.\n")
        self.assertEqual(lines_of(own.modules[CLEAN], "restated_defaults", environ=own.environ), {})

    def test_every_audit_finds_its_fault_and_none_breaks(self) -> None:
        judged_in_the_engine_only = {"readme_levels"}
        self.assertEqual(set(faulty_lines), set(runner.audits_of(target.resolve_target(session.modules[FAULTY])[0])) - judged_in_the_engine_only)
        self.assertFalse([line for lines in faulty_lines.values() for line in lines if "the audit failed" in line])

    def test_a_readme_is_held_to_its_own_level_only_in_a_module_inside_the_engine(self) -> None:
        module = session.modules[FAULTY]
        for engine, expected in ((module.parents[1], ["README.md"]), (session.root / "engine", [])):
            with self.subTest(engine=engine.name):
                run, problem = runner.run_audits(module, ("readme_levels",), session.environ, root=str(engine))
                assert run is not None, problem
                self.assertEqual([finding.path for finding in run.findings if finding.audit == "readme_levels"], expected)

    def test_each_audit_finds_its_planted_faults_and_no_more(self) -> None:
        for audit, expected in EXPECTED.items():
            with self.subTest(audit=audit):
                self.assertEqual(len(faulty_lines[audit]), len(expected), faulty_lines[audit])
                for line, start in zip(faulty_lines[audit], expected):
                    self.assertTrue(line.startswith(start), line)

    def test_code_form_finds_the_function_file_with_no_separator(self) -> None:
        self.assertIn("features/weights/scripts/weigh.py:1: the file has no section separator", faulty_lines["code_form"])

    def test_repeated_lines_finds_the_line_of_two_documents_and_the_one_that_the_engine_repeats(self) -> None:
        self.assertEqual(len(faulty_lines["repeated_lines"]), 3)
        text = "\n".join(faulty_lines["repeated_lines"])
        self.assertRegex(text, r"docs/first\.md:3: .*docs/first\.md, docs/second\.md")
        self.assertRegex(text, r"docs/agent\.md:3: .*engine:docs/bakery\.md")
        self.assertRegex(text, r"content/notes/faulty\.json:\d+: .*faulty\.json, content/notes/faulty\.json")

    def test_tests_finds_the_failing_file_and_the_one_over_the_time_limit(self) -> None:
        failing, hanging = faulty_lines["tests"]
        self.assertIn("test_failing.py: ", failing)
        self.assertNotIn("time limit", failing)
        self.assertIn(f"test_hanging.py: ran over its time limit of {audit_session_case.TEST_TIMEOUT_SECONDS} seconds", hanging)

    def test_name_clashes_names_the_other_module_that_defines_the_entry(self) -> None:
        self.assertEqual(faulty_lines["name_clashes"], [f"the notes entry Proofing is also defined by {module_text_of(session.modules[HANDLER])}"])

    def test_validity_gives_the_wiring_issue_of_a_module_that_the_profile_does_not_load(self) -> None:
        self.assertTrue(any("loose" in line for line in faulty_lines["validity"]), faulty_lines["validity"])

    def test_validity_reports_a_module_that_the_order_of_a_projects_profile_leaves_out(self) -> None:
        own = audit_session_case.make_audit_session([HANDLER, CLEAN])
        self.addCleanup(own.temporary.cleanup)
        project = own.root / "cakes" / ".profile"
        write_json(project / "profile.json", {"load_order": ["maintenance", f"agent-{BRAND}"]})
        profile, engine = Path(own.environ[PROFILE_FOLDER_VARIABLE]), Path(own.environ[ENGINE_ROOT_VARIABLE])
        loaded = (own.modules[HANDLER], own.modules[CLEAN], own.root / "modules" / f"agent-{BRAND}", MODULE_FOLDER)
        folders = {path_key(folder): folder for folder in loaded}
        write_text(own.wired / PLACES_PATH, render_json_object(places_of(profile, engine, folders, project).to_dict()))
        found = lines_of(own.modules[CLEAN], "validity", environ=own.environ)
        self.assertTrue(any(wired_copy.NOT_LOADED in line for line in found.get("validity", [])), found)

    def test_validity_checks_what_is_off_whether_the_module_is_listed_or_not(self) -> None:
        listed = audit_session_case.make_audit_session([HANDLER, OFF], disabled=[OFF])
        self.addCleanup(listed.temporary.cleanup)
        for case, chosen in (("not listed", session), ("listed and turned off", listed)):
            with self.subTest(case=case):
                found = lines_of(chosen.modules[OFF], "validity", environ=chosen.environ)
                self.assertTrue(any("docs/nowhere.md" in line for line in found.get("validity", [])), found)

    def test_validity_keeps_to_the_module_and_says_which_issue_only_every_feature_brings(self) -> None:
        own = audit_session_case.make_audit_session([HANDLER, CLEAN, FAULTY, OFF])
        self.addCleanup(own.temporary.cleanup)
        self.assertEqual(lines_of(own.modules[CLEAN], "validity", environ=own.environ), {})
        only = lines_of(own.modules[OFF], "validity", environ=own.environ)["validity"]
        self.assertTrue(all(line.endswith(wired_copy.ONLY_WITH_EVERY_FEATURE) for line in only), only)
        always = lines_of(own.modules[FAULTY], "validity", environ=own.environ)["validity"]
        self.assertFalse([line for line in always if line.endswith(wired_copy.ONLY_WITH_EVERY_FEATURE)], always)

    def test_layout_and_references_accept_the_documents_that_skills_share(self) -> None:
        own = audit_session_case.make_audit_session([HANDLER, CLEAN])
        self.addCleanup(own.temporary.cleanup)
        module = own.modules[CLEAN]
        skill = module / "content" / "skills" / "bake" / "README.md"
        (module / "content" / "skills" / "~shared").mkdir()
        (module / "content" / "skills" / "~shared" / "cooling.md").write_text("# Cooling\n\nLet the trays rest on the rack.\n", encoding="utf-8")
        skill.write_text(skill.read_text(encoding="utf-8") + "\nRead {{FILE:~shared/cooling.md}}.\n", encoding="utf-8")
        self.assertEqual(lines_of(module, "layout", "references", environ=own.environ), {})
        skill.write_text(skill.read_text(encoding="utf-8") + "Read {{FILE:~shared/gone.md}}.\n", encoding="utf-8")
        found = lines_of(module, "layout", "references", environ=own.environ)
        self.assertEqual(list(found), ["references"])
        self.assertEqual(len(found["references"]), 1, found)

    def test_references_finds_an_env_that_only_another_module_lists_also_in_an_included_section(self) -> None:
        own = audit_session_case.make_audit_session([HANDLER, CLEAN])
        self.addCleanup(own.temporary.cleanup)
        declaration = own.modules[HANDLER] / "module.json"
        declared = json.loads(declaration.read_text(encoding="utf-8"))
        write_json(declaration, {**declared, "envs": {"TILL_FOLDER": {"description": "Where the till is."}}})
        module = own.modules[CLEAN]
        write_text(module / "docs" / "till.md", "# Till\n\n## Folder\n\nThe till is at {{ENV:TILL_FOLDER}}.\n")
        skill = module / "content" / "skills" / "bake" / "README.md"
        skill.write_text(skill.read_text(encoding="utf-8") + "\nSee {{ENV:TILL_FOLDER}}.\n\n{{INCLUDE:docs/till.md#Folder}}\n", encoding="utf-8")
        found = lines_of(module, "references", environ=own.environ)["references"]
        unlisted = [line for line in found if "TILL_FOLDER is not listed in envs" in line]
        self.assertEqual(len(unlisted), 2, found)

    def test_the_wired_copy_leaves_the_session_and_the_modules_untouched(self) -> None:
        before = snapshot(session.root)
        lines_of(session.modules[FAULTY], *module_audits.SESSION_AUDITS)
        self.assertEqual(snapshot(session.root), before)

    def test_without_a_session_the_audits_that_need_it_say_so_and_the_others_run(self) -> None:
        environ = {name: value for name, value in session.environ.items() if name != WIRED_FOLDER_VARIABLE}
        found = lines_of(session.modules[FAULTY], *module_audits.SESSION_AUDITS, "work_markers", environ=environ)
        for audit in module_audits.SESSION_AUDITS:
            self.assertEqual([("needs the session's profile" in line) for line in found[audit]], [True])
        self.assertEqual(found["work_markers"], faulty_lines["work_markers"])

    def test_references_without_a_session_judges_the_files_and_the_scripts_and_says_what_it_left(self) -> None:
        environ = {name: value for name, value in session.environ.items() if name != WIRED_FOLDER_VARIABLE}
        *judged, last = lines_of(session.modules[FAULTY], "references", environ=environ)["references"]
        self.assertEqual(judged, [line for line in faulty_lines["references"] if "the skill" not in line and "the env" not in line])
        self.assertIn("were not checked", last)

    def test_an_option_that_only_a_when_marker_of_the_content_names_is_used(self) -> None:
        own = audit_session_case.make_audit_session([HANDLER, CLEAN])
        self.addCleanup(own.temporary.cleanup)
        module = own.modules[FAULTY]
        marked = "<!-- when: weights.loaves=2 -->\nBake a second loaf.\n<!-- /when -->\n"
        (module / "docs" / "marked.md").write_text(marked, encoding="utf-8")
        self.assertIn("unused_options", lines_of(module, "unused_options", environ=own.environ))
        skill = module / "content" / "skills" / "study" / "README.md"
        skill.write_text(skill.read_text(encoding="utf-8") + marked, encoding="utf-8")
        self.assertEqual(lines_of(module, "unused_options", environ=own.environ), {})

    # The Choice Of Audits And Files //

    def test_the_option_leaves_an_audit_out_of_a_run_that_names_none_and_a_name_runs_it_anyway(self) -> None:
        module = target.resolve_target(session.modules[FAULTY])[0]
        off = {name: False for name in runner.audits_of(module) if name != "layout"}
        for named, option, expected in (((), off, ["layout"]), (("tests",), off, ["tests"]), ((), {}, list(runner.audits_of(module)))):
            audits, notes = runner.choose_audits(module, named, option)
            self.assertEqual((list(audits), notes), (expected, []))

    def test_the_option_never_turns_off_the_audits_that_every_run_on_the_engine_makes(self) -> None:
        engine = target.resolve_target(session.root / "engine")[0]
        off = dict.fromkeys(runner.audits_of(engine), False)
        self.assertEqual(set(runner.choose_audits(engine, (), off)[0]), set(runner.ENGINE_ALWAYS))

    def test_a_limit_keeps_the_findings_about_its_file_and_a_repeated_line_is_found_there(self) -> None:
        folder = session.modules[FAULTY]
        findings = runner.run_audits(folder, ("repeated_lines", "work_markers", "validity"), session.environ, limits=[str(folder / "docs" / "second.md")])[0].findings
        self.assertEqual([(finding.audit, finding.path) for finding in findings if finding.path], [("repeated_lines", "docs/second.md")])
        self.assertIn("validity", {finding.audit for finding in findings if not finding.path})
        self.assertIsNone(runner.run_audits(folder, (), session.environ, limits=[str(folder / "missing.md")])[0])

    def test_a_folder_that_is_neither_and_an_unknown_audit_are_refused(self) -> None:
        self.assertIsNone(runner.run_audits(session.root, (), session.environ)[0])
        run, problem = runner.run_audits(session.modules[CLEAN], ("spelling",), session.environ)
        self.assertIsNone(run)
        self.assertIn("spelling", problem)


if __name__ == "__main__":
    unittest.main()

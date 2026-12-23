"""Tests of which names a link to a skill may name, in a temporary session with flows: a skill of a flow by its skill name, also while its feature is off, and never by its text name."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import write_agent_module, write_text
from baseline.features.modules.module_code import import_module_file

MODULE_FOLDER = Path(__file__).resolve().parents[3]

audit_session_case = import_module_file(Path(__file__).resolve().parent / "audit_session_case.py")
runner = import_module_file(MODULE_FOLDER / "features" / "audits" / "runner.py")

# CONSTANTS ---------------------------------------------------------------- #

FLOWS_MODULE = MODULE_FOLDER.parent / "flows"

# CORE - TESTS ---------------------------------------------------------------- #


class SkillLinksTest(unittest.TestCase):
    def test_a_flow_skill_is_named_by_its_skill_name_with_its_feature_off_and_never_by_its_text_name(self) -> None:
        session = audit_session_case.make_audit_session(["notes-handler", "clean-module"], others=[FLOWS_MODULE])
        self.addCleanup(session.temporary.cleanup)
        flow = session.modules["notes-handler"] / "content" / "flows" / "swap"
        write_text(flow / "README.md", "---\nfeature: notes\ndescription: Swap seeds.\n---\n\nSwap.\n")
        write_text(flow / "skills" / "set" / "README.md", "---\ndescription: Set out the tables.\n---\n\nSet them out.\n")
        clean = session.modules["clean-module"]
        readme = clean / "content" / "skills" / "bake" / "README.md"
        with readme.open("a", encoding="utf-8") as file:
            file.write("\nThen {{SKILL:swap-set}}, not {{SKILL:swap--set}}.\n")
        profile_file = session.root / "profiles" / audit_session_case.PROFILE_NAME / audit_session_case.PROFILE_FILE_NAME
        audit_session_case.switch_feature_off(profile_file, session.modules["notes-handler"], "notes")

        run, problem = runner.run_audits(clean, ("references",), session.environ)

        self.assertIsNotNone(run, problem)
        messages = [finding.message for finding in run.findings]
        self.assertEqual(len(messages), 1, messages)
        self.assertIn("swap--set", messages[0])

    def test_a_flow_skill_routed_to_a_second_brand_is_named(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        first = write_agent_module(Path(temporary.name), "brandy")
        session = audit_session_case.make_audit_session(["notes-handler", "clean-module"], others=[FLOWS_MODULE, first])
        self.addCleanup(session.temporary.cleanup)
        flow = session.modules["notes-handler"] / "content" / "flows" / "swap"
        write_text(flow / "README.md", "---\ndescription: Swap seeds.\n---\n\nSwap.\n")
        write_text(flow / "skills" / "set" / "README.md", f"---\ndescription: Set out the tables.\nwiring:\n  agent_brands: [\"{audit_session_case.BRAND}\"]\n---\n\nSet them out.\n")
        clean = session.modules["clean-module"]
        with (clean / "content" / "skills" / "bake" / "README.md").open("a", encoding="utf-8") as file:
            file.write("\nThen {{SKILL:swap-set}}.\n")

        run, problem = runner.run_audits(clean, ("references",), session.environ)

        self.assertEqual([finding.message for finding in (run.findings if run is not None else ())], [], problem)
        self.assertIsNotNone(run, problem)


if __name__ == "__main__":
    unittest.main()

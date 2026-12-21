"""Tests of the procedure form: who starts it, and the name of its texts."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest

from lib.forms.procedure import STARTED_BY_ARCHITECT, STARTED_BY_FIELD, TEXT_NAME_FIELD, build_procedure, procedure_problem

# CORE - PROCEDURE TESTS ---------------------------------------------------------------- #


class ProcedureStartedByTest(unittest.TestCase):
    def test_started_by_is_absent_or_architect(self) -> None:
        anyone = build_procedure("wrap", "Wrap.", None, "Steps.")
        self.assertIsNone(procedure_problem(anyone))
        self.assertNotIn(STARTED_BY_FIELD, anyone)
        self.assertIsNone(procedure_problem(build_procedure("wrap", "Wrap.", STARTED_BY_ARCHITECT, "Steps.")))
        self.assertIsNotNone(procedure_problem(dict(anyone, started_by="user")))


class ProcedureTextNameTest(unittest.TestCase):
    def test_a_procedure_may_name_its_texts_and_a_name_that_is_no_text_is_a_problem(self) -> None:
        named = build_procedure("flow-order", "Bake to order.", None, "Steps.", text_name="order--README")
        self.assertEqual(named[TEXT_NAME_FIELD], "order--README")
        self.assertIsNone(procedure_problem(named))
        self.assertNotIn(TEXT_NAME_FIELD, build_procedure("flow-order", "Bake to order.", None, "Steps."))
        for bad in ("", "  ", 5):
            self.assertIsNotNone(procedure_problem({**named, TEXT_NAME_FIELD: bad}))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()

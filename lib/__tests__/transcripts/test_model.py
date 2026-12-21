"""Tests of the neutral model of a session's transcript: the stored cursor, the token counts, and the parent prompt of a worker."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import unittest

from lib.transcripts.model import (
    Call,
    Cursor,
    PendingUse,
    Session,
    Thread,
    Tokens,
    TokenWeights,
    WorkerLaunch,
    add_up,
    parent_prompt,
    peak_context,
)

# HELPERS ---------------------------------------------------------------- #


def make_call(input_tokens: int, cache_write: int = 0, cache_read: int = 0, output: int = 0) -> Call:
    """Build a call of one model with the tokens given."""
    return Call("model-a", input_tokens, cache_write, cache_read, output, prompt=1, message_id="m", timestamp=5.0)


# CORE - CURSOR ---------------------------------------------------------------- #


class CursorTest(unittest.TestCase):
    def test_a_cursor_survives_a_round_trip_through_json(self) -> None:
        cursor = Cursor(120, 3, "m9", make_call(10, 2, 3, 4), {"u1": PendingUse("read", "/a", 2, 7.5, True)})
        stored = json.loads(json.dumps(cursor.to_dict()))
        self.assertEqual(Cursor.from_dict(stored), cursor)

    def test_a_malformed_stored_cursor_gives_a_fresh_one(self) -> None:
        good = Cursor(5, 1, "m", None, {}).to_dict()
        broken = [None, [], {}, {**good, "offset": "5"}, {**good, "offset": True}, {**good, "last_call": {"model": "m"}}, {**good, "pending": []}]
        for data in broken:
            with self.subTest(data=data):
                self.assertEqual(Cursor.from_dict(data), Cursor())

    def test_negative_stored_counts_are_clamped_to_zero(self) -> None:
        stored = {**Cursor().to_dict(), "offset": -4, "prompts": -1}
        self.assertEqual(Cursor.from_dict(stored), Cursor())


# CORE - TOKEN COUNTS ---------------------------------------------------------------- #


class TokenCountsTest(unittest.TestCase):
    def test_calls_are_added_up_by_kind(self) -> None:
        total = add_up([make_call(1, 2, 3, 4), make_call(10, 20, 30, 40)])
        self.assertEqual(total, Tokens(2, 11, 22, 33, 44))
        self.assertEqual(add_up([]), Tokens())

    def test_the_peak_context_is_the_largest_context_of_a_call(self) -> None:
        calls = [make_call(1, 2, 3, 100), make_call(5, 5, 5, 1)]
        self.assertEqual(peak_context(calls), 15)
        self.assertEqual(calls[1].context, 15)
        self.assertEqual(peak_context([]), 0)

    def test_each_kind_of_token_counts_by_its_own_weight(self) -> None:
        weights = TokenWeights(input=2, cache_write=3, cache_read=0.5, output=7)
        tokens = Tokens(1, 10, 100, 1000, 10000)
        self.assertEqual(tokens.weighted(weights), 10 * 2 + 100 * 3 + 1000 * 0.5 + 10000 * 7)

    def test_equal_weights_count_every_kind_alike(self) -> None:
        spread, one_kind = Tokens(1, 10, 100, 1000, 10000), Tokens(1, 0, 0, 0, 11110)
        self.assertEqual(spread.weighted(TokenWeights()), one_kind.weighted(TokenWeights()))


# CORE - THREADS ---------------------------------------------------------------- #


class ThreadTest(unittest.TestCase):
    def test_a_worker_s_parent_prompt_is_the_prompt_of_its_launch(self) -> None:
        main = Thread("main", launches=[WorkerLaunch("t1", 2), WorkerLaunch("t2", 4)])
        worker = Thread("w", launch_id="t2")
        session = Session(main, [worker])
        self.assertEqual(parent_prompt(session, worker), 4)
        self.assertEqual(parent_prompt(session, Thread("other", launch_id="t9")), 0)

    def test_a_thread_s_model_is_its_first_call_s(self) -> None:
        self.assertEqual(Thread("t", calls=[make_call(1)]).model, "model-a")
        self.assertEqual(Thread("t").model, "")


if __name__ == "__main__":
    unittest.main()

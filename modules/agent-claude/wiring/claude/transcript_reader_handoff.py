"""Hand connector: hands the place of the reader of Claude's transcripts, in the form of `lib/forms/transcript_reader.py`."""

# IMPORTS ---------------------------------------------------------------- #

from pathlib import Path

from lib.forms.transcript_reader import TRANSCRIPT_READER, build_transcript_reader

# CONSTANTS ---------------------------------------------------------------- #

READER_FILE = Path(__file__).resolve().with_name("transcripts.py")

# CORE - TRANSCRIPT READER HANDOFF ---------------------------------------------------------------- #


def hand_transcript_reader(context) -> None:
    """Hand, as an offer, the brand of this wiring and the absolute path of its transcript reader."""
    context.handoffs.hand(TRANSCRIPT_READER, build_transcript_reader(context.brand, READER_FILE), offer=True)

# Forms

## The guidance on which tier fits a task

Every session has the guidance on which tier fits a task, as a piece of the always-on text at the place that the option `place` sets: one line per tier with its purpose, from `TIER_PURPOSES` of `wiring/shared/tier_guidance.py`, and the explorer's purpose.

## The transcript reader

The module reads the handed form `transcript_reader` of the engine's library for the brand being wired: the brand and the absolute path of a Python file that reads that brand's transcripts into the library's neutral model, with each worker's transcript. When several are handed for the brand, the last one counts. The soft token limit and the turn limit need it.

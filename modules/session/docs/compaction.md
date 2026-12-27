# Compaction

A compaction replaces a session's conversation with a summary of it, when the architect asks for one or when the agent does it by itself. The feature `compaction` gives instructions for that summary, so that what no file has yet survives it. It costs no tokens in a session that is never compacted.

The script `summary-instructions` prints the instructions, `SUMMARY_INSTRUCTIONS` of `features/compaction/scripts/summary_instructions.py`. They ask the summary to keep:

- each decision that waits for the architect, with its options and the default;
- what the architect settled that no file has yet;
- the step in progress, the next one, and what waits on it;
- each claim that is not verified yet;
- each worker and program that still runs, with its identifier.

Instructions that the architect gives for one compaction stand: where they disagree with these, they win.

Each brand's wiring runs the script before a compaction (`features/compaction/wiring/<brand>/README.md`). The script reads no argument and no input, and exits 0 even when it cannot print, so no problem of it stops a compaction.

The values of the session are not part of the instructions: the orientation report repeats them after a compaction (`values.md`).

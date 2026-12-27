# The hook before a compaction of a Claude session

One hook of the event `PreCompact` asks the summary of a compaction to keep what `docs/compaction.md` of the module lists. It has no matcher, so it runs for a compaction that the architect starts and for one that Claude starts.

## What it hands

`connectors.py` runs the hand connector `hand_pre_compact`, which hands the hook under `claude_settings` as `{"settings": <object>}`. Its command starts the script `summary-instructions` through the engine's entry script with `--wired` and the wired folder, and its time limit is `TIMEOUT_SECONDS`. The command exits 0 without starting anything when the engine's entry script is gone.

## Claude's features it uses

- The hook event `PreCompact`.
- A command hook's standard output, which Claude takes as instructions for the summary of the compaction when the hook exits 0.
- The exit code of the hook: only 2 blocks a compaction, and neither the script nor the entry script exits with it.
- The hook's `timeout`.
